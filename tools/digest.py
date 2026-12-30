#!/usr/bin/env python3
"""匿名查询 GitHub 公开仓库和 Trending 日榜。仅供初筛，不读取或运行仓库代码。

查询词会发送给 GitHub，请只使用公开关键词。历史清单仅在本机读取。
默认输出到终端，-o 仅创建新 Markdown。完整响应退出 0，部分结果退出 1，
两项均失败或参数错误退出 2。限流或页面变化时请打开输出中的原始链接核实。
"""
import argparse
import datetime as dt
from html.parser import HTMLParser
from http.client import HTTPException
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler

DAILY = "https://github.com/trending?since=daily"
REPO = r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.{1,2}$)[A-Za-z0-9._-]{1,100}"
HISTORY = re.compile(r"^<!-- candidate (\d+|-) (" + REPO + r") -->$", re.M)
DEFAULT = "topic:automation language:Python"


class Direct(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url):
    request = Request(url, headers={"User-Agent": "PublicRepoDigest/1.0", "Accept-Language": "en"})
    with build_opener(Direct).open(request, timeout=15) as response:
        raw = response.read(4_000_001)
        if len(raw) > 4_000_000:
            raise ValueError("response too large")
        return raw.decode("utf-8")


class Daily(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.active = self.heading = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article" and "Box-row" in (attrs.get("class") or "").split():
            self.active, self.heading, self.name, self.stars = True, False, None, None
        if not self.active:
            return
        if tag == "h2":
            self.heading = True
        if self.heading and tag == "a":
            href = attrs.get("href") or ""
            if re.fullmatch("/" + REPO, href):
                self.name = href[1:]

    def handle_data(self, data):
        if self.active:
            match = re.fullmatch(r"([0-9][0-9,]*) stars? today", data.strip())
            if match:
                self.stars = match[1]

    def handle_endtag(self, tag):
        if tag == "h2":
            self.heading = False
        if self.active and tag == "article":
            self.rows.append((self.name, self.stars))
            self.active = False


def trend(html):
    page = Daily()
    page.feed(html)
    page.close()
    return page.rows[:5]


def selected(items, history, count):
    ids = {rid for rid, _ in history if rid != "-"}
    names = {name.lower() for _, name in history}
    result = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("bad row")
        name = item.get("full_name")
        rid = item.get("id")
        rid = str(rid) if type(rid) is int and rid > 0 else "-"
        if (not isinstance(name, str) or not re.fullmatch(REPO, name)
                or any(item.get(k) is not False for k in ("private", "archived", "fork"))
                or name.lower() in names or rid in ids):
            continue
        if rid != "-":
            ids.add(rid)
        names.add(name.lower())
        result.append((rid, name, item))
        if len(result) == count:
            break
    return result


def safe(value):
    # Never interpolate free-form repository descriptions or remote HTML.
    if value is None:
        return "待核"
    token = str(value)
    return token if re.fullmatch(r"[\w .:+#-]{1,64}", token) else "待核"


def problem(error):
    if isinstance(error, HTTPError):
        return f"HTTP {error.code}，请检查限流、服务状态和查询条件。"
    return "网络或返回格式异常，请打开原始页面核实。"


def build(query, count, history, get=fetch):
    q = query.strip() + " archived:false is:public"
    api = "https://api.github.com/search/repositories?" + urlencode(
        dict(q=q, sort="stars", order="desc", per_page=max(15, count)), quote_via=quote)
    search = "https://github.com/search?type=repositories&q=" + quote(q, safe="")
    stamp = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    out = ["# GitHub 项目候选清单", "", "开始查询　" + stamp, "",
           "仅根据匿名公开信息初筛。许可证、实际功能、上手成本和维护状态仍需逐项核实。",
           "下方许可字段来自搜索元数据，推送时间不代表发版日期。", "",
           f"## [公开搜索]({search}) · [原始数据]({api})", "",
           f"按总星数取首屏，排除归档项目、派生仓库和重复项。已读历史条目 {len(history)} 条。", ""]
    status = 0
    failures = 0
    candidates = set()
    try:
        data = json.loads(get(api))
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise ValueError("bad response")
        rows = selected(data["items"], history, count)
        if data.get("incomplete_results") is not False:
            status = 1
            out.extend(["搜索结果可能不完整。", ""])
        if not rows:
            out.append("本页没有可列出的新候选项。")
        for rid, name, row in rows:
            candidates.add(name.lower())
            licence = row.get("license")
            code = licence.get("spdx_id") if isinstance(licence, dict) else None
            code = "待核" if code == "NOASSERTION" else safe(code)
            out += [f"<!-- candidate {rid} {name} -->",
                    f"### [{name}](https://github.com/{name})", "",
                    f"- 语言 {safe(row.get('language'))} · 总星数 {safe(row.get('stargazers_count'))}",
                    f"- 最近推送 {safe(row.get('pushed_at'))} · 许可标识 {code}",
                    f"- [说明](https://github.com/{name}#readme) · [发布记录](https://github.com/{name}/releases)", ""]
    except (OSError, HTTPException, ValueError, RecursionError) as exc:
        out.append("未取得搜索结果。" + problem(exc))
        failures += 1
    out += ["", f"## [GitHub Trending 今日榜]({DAILY})", ""]
    try:
        ranks = trend(get(DAILY))
        if not ranks:
            raise ValueError("page structure changed")
        for i, (name, stars) in enumerate(ranks, 1):
            if not name:
                status = 1
                out.append(f"{i}. 该名次解析失败")
                continue
            plus = f" · 今日新增 {stars} 星" if stars else ""
            flag = " · 同为候选项" if name.lower() in candidates else ""
            out.append(f"{i}. [{name}](https://github.com/{name}){plus}{flag}")
        if len(ranks) < 5:
            status = 1
            out.append("本次可读取的名次少于五项。")
    except (OSError, HTTPException, ValueError, RecursionError) as exc:
        out.append("未取得榜单。" + problem(exc))
        failures += 1
    return "\n".join(out) + "\n", max(status, failures)


def selftest():
    base = dict(private=False, archived=False, fork=False)
    items = [dict(base, id=1, full_name="demo/a"), dict(base, id=1, full_name="new/name"),
             dict(base, full_name="demo/A"), dict(base, full_name="demo/b"),
             dict(base, full_name="demo/c", license=None), dict(base, full_name="../bad"),
             dict(base, full_name="org/n", **{"id": 9})]
    items[-1]["fork"] = True
    rows = selected(items, [], 10)
    if [row[1] for row in rows] != ["demo/a", "demo/b", "demo/c"]:
        raise ValueError("dedup failed")
    html = "".join(f'<article class="Box-row"><h2><a href="/demo/{n}">X</a></h2>'
                   '<span>1,000 stars today</span></article>' for n in "abcdef")
    def fake(url):
        return html if url == DAILY else json.dumps(dict(items=items, incomplete_results=False))
    md, code = build("a&b", 2, [], fake)
    if (code or "1,000" not in md or "demo/f" in md or "同为候选项" not in md or
            "a%26b" not in md or len(selected(items, HISTORY.findall(md), 3)) != 1):
        raise ValueError("history or parsing failed")
    if build("t", 3, [], lambda url: "" if url == DAILY else fake(url))[1] != 1:
        raise ValueError("missing page not diagnosed")
    if build("t", 3, [], lambda url: "")[1] != 2:
        raise ValueError("error status missing")
    print("PASS digest")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("-q", "--query", default=DEFAULT, help="公开搜索词，默认 " + DEFAULT)
    cli.add_argument("-n", "--count", type=int, default=3, help="候选数 1 到 30，默认 3")
    cli.add_argument("--history", type=Path, action="append", default=[],
                     help="本工具曾生成的候选清单，可重复指定，忽略历史榜单部分")
    cli.add_argument("-o", "--output", type=Path, help="在已有目录下新建 .md 文件")
    cli.add_argument("--selftest", action="store_true", help="只运行离线自检")
    args = cli.parse_args()
    if args.selftest:
        selftest()
        return 0
    if not (1 <= args.count <= 30 and 0 < len(args.query.strip()) <= 220 and args.query.isprintable()):
        cli.error("请使用单行公开搜索词和 1 到 30 的数量")
    dest = args.output
    if dest and (dest.suffix.lower() != ".md" or dest.exists() or dest.is_symlink()
                 or not dest.parent.is_dir()):
        cli.error("请指定已有目录下未使用的 .md 文件名")
    history = []
    try:
        for path in args.history:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
                cli.error("历史需为不超过 2 MB 的常规文件")
            old = path.read_text(encoding="utf-8-sig")
            if not old.startswith("# GitHub 项目候选清单\n"):
                cli.error("历史文件格式不匹配")
            history.extend(HISTORY.findall(old))
        md, status = build(args.query, args.count, history)
        if dest and status < 2:
            raw = md.encode("utf-8")
            with dest.open("xb") as stream:
                stream.write(raw)
            if dest.read_bytes() != raw:
                cli.error("保存后核对失败")
            print("已保存", dest)
        else:
            print(md, end="")
        if status:
            print("有数据未能取得，请检查清单中的说明和链接。", file=sys.stderr)
        return status
    except (OSError, ValueError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
