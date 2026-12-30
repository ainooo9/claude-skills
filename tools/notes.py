#!/usr/bin/env python3
"""只处理明确指定的本地笔记库。Python 3.9+，免安装，不联网，不查聊天记录。

init 要求全新目录和已存在的父目录。请在代码仓库和云同步目录之外保存笔记。
owner 是防止串用的标签，不能鉴权或加密。请另行设置系统访问权限。
note 省略 --text 时从标准输入读取。私密文本不宜作为命令参数留在历史中。
search 仅查本工具创建的记录，关键词按字面匹配，不执行笔记中的内容。
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent if HERE.name.lower() == "tools" else HERE
MARK = ".local-notes.json"
FILE = re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{32}\.md")
MAX_BYTES = 262144


def check(ok, message):
    if not ok:
        raise ValueError(message)


def label(value):
    check(isinstance(value, str) and re.fullmatch(r"[\w-]{1,48}", value),
          "owner 和 tag 仅支持 1 到 48 个文字、数字、下划线或连字符")
    return value


def link(path):
    st = path.lstat()
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) &
                                          stat.FILE_ATTRIBUTE_REPARSE_POINT)


def destination(raw, create=False):
    path = Path(raw).expanduser()
    check(path.name and ".." not in path.parts and not path.drive.startswith("\\\\"),
          "请明确指定本地目录，不使用上级跳转或网络路径")
    parent = path.parent.resolve(strict=True)
    check(parent.is_dir(), "父目录不存在")
    root = parent / path.name
    check(not root.is_symlink(), "拒绝符号链接")
    if create:
        check(not root.exists(), "初始化必须使用全新目录")
    else:
        check(not link(root) and root.is_dir(), "需要普通笔记目录")
        root = root.resolve(strict=True)
    for p in (root, *root.parents):
        check(p != SHARED and not (p.exists() and p.samefile(SHARED)),
              "请把个人笔记放在工具包之外")
        check(not (p / ".git").exists() and not (p / ".git").is_symlink(),
              "请把个人笔记放在 Git 仓库之外")
    return root


def read_plain(path, limit):
    st = path.lstat()
    check(stat.S_ISREG(st.st_mode) and not link(path) and st.st_nlink == 1,
          "拒绝链接或非常规文件")
    with path.open("rb") as f:
        check(os.path.samestat(st, os.fstat(f.fileno())), "文件已变更，请重试")
        data = f.read(limit + 1)
    check(len(data) <= limit, "笔记或标记文件超过大小限制")
    return data.decode("utf-8")


def save(path, text):
    raw = text.encode("utf-8")
    check(len(raw) <= MAX_BYTES, "单篇笔记含元数据最多 256 KiB")
    fd = os.open(path, os.O_WRONLY | os.O_EXCL | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
    check(read_plain(path, MAX_BYTES) == text, "写入后核对失败")
    return path


def vault(folder, owner, create=False):
    owner = label(owner)
    root = destination(folder, create)
    marker = root / MARK
    if create:
        root.mkdir(mode=0o700)
        save(marker, json.dumps({"format": "local-notes-v1", "owner": owner,
                                 "id": uuid.uuid4().hex}, ensure_ascii=False) + "\n")
    meta = json.loads(read_plain(marker, 2048))
    check(isinstance(meta, dict) and meta.get("format") == "local-notes-v1"
          and isinstance(meta.get("id"), str) and re.fullmatch("[a-f0-9]{32}", meta["id"]),
          "不是受支持的笔记库")
    check(meta.get("owner") == owner, "owner 标签不匹配，未访问笔记")
    return root, meta


def add(root, meta, title, tags, body):
    title = title.strip()
    check(0 < len(title) <= 160 and title.replace("　", " ").isprintable(),
          "标题需要 1 到 160 个可打印字符")
    tags = list(dict.fromkeys(map(label, tags)))
    check(len(tags) <= 24, "标签最多 24 个")
    check(body.strip() and all(c.isprintable() or c in "\n\r\t　" for c in body),
          "正文不能为空或含有控制字符")
    now = dt.datetime.now(dt.timezone.utc)
    path = root / (now.strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex + ".md")
    info = dict(vault=meta["id"], owner=meta["owner"], tags=tags, created=now.isoformat())
    header = "<!-- local-note " + json.dumps(info, ensure_ascii=False) + " -->"
    text = body.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    return save(path, f"{header}\n# {title}\n\n{text}\n")


def records(root, meta):
    paths = sorted((p for p in root.iterdir() if FILE.fullmatch(p.name)), reverse=True)
    for path in paths:
        head, sep, text = read_plain(path, MAX_BYTES).partition("\n")
        check(sep and head.startswith("<!-- local-note ") and head.endswith(" -->")
              and text.startswith("# "), "笔记格式异常")
        info = json.loads(head[len("<!-- local-note "):-4])
        check(isinstance(info, dict) and info.get("vault") == meta["id"]
              and info.get("owner") == meta["owner"], "发现其他笔记库或 owner 的文件")
        check(isinstance(info.get("tags"), list), "标签格式异常")
        yield path, [label(tag) for tag in info["tags"]], text


def search(root, meta, query, tag, limit):
    q = query.strip().casefold()
    check(q or tag, "请指定关键词或 --tag")
    if tag:
        label(tag)
    check(1 <= limit <= 100, "结果数量必须在 1 到 100 之间")
    results = []
    for path, tags, text in records(root, meta):
        if tag and tag not in tags:
            continue
        for n, line in enumerate(text.splitlines(), 2):
            where = line.casefold().find(q)
            if where >= 0:
                # Strip terminal control characters from edited notes.
                snippet = "".join(c if c.isprintable() else " " for c in line)
                start = max(0, where - 30)
                results.append(f"{path.name}:{n}  {snippet[start:start+140]}")
                break
        if len(results) == limit:
            break
    return results


def selftest():
    def denied(fn):
        try:
            fn()
        except (OSError, ValueError):
            return
        raise AssertionError("未拒绝无效请求")
    denied(lambda: destination(HERE / ("reject-" + uuid.uuid4().hex), True))
    with tempfile.TemporaryDirectory() as temp:
        root, meta = vault(Path(temp) / "笔记 space", "alice", True)
        denied(lambda: vault(root, "alice", True))
        denied(lambda: vault(root, "bob"))
        denied(lambda: vault(Path(temp) / "../other", "alice", True))
        a = add(root, meta, "素材", ["图"], "可用 SKU 1")
        b = add(root, meta, "素材", ["视频"], "可用 SKU 2")
        check(a != b and len(search(root, meta, "sku", None, 5)) == 2, "检索失败")
        check(len(search(root, meta, "素材", "图", 2)) == 1, "标签筛选失败")
        denied(lambda: add(root, meta, "标题", [], ""))
        denied(lambda: add(root, meta, "标题", [], "x" * MAX_BYTES))
        denied(lambda: save(a, "覆盖"))
        foreign, other = vault(Path(temp) / "foreign", "bob", True)
        copy = add(foreign, other, "测试", [], "其他人")
        save(root / copy.name, read_plain(copy, MAX_BYTES))
        denied(lambda: list(records(root, meta)))
    print("PASS notes")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--selftest", action="store_true", help="用临时目录离线自检")
    sub = cli.add_subparsers(dest="command")
    sub.add_parser("selftest", help="用临时目录离线自检")
    for command, description in [("init", "初始化新库"), ("status", "核对笔记数量"),
                                 ("note", "添加 Markdown 笔记"), ("search", "检索笔记")]:
        p = sub.add_parser(command, help=description)
        p.add_argument("folder", type=Path)
        p.add_argument("--owner", required=True)
        if command == "note":
            p.add_argument("--title", required=True)
            p.add_argument("--tag", action="append", default=[])
            p.add_argument("--text", help="省略时从标准输入读取")
        if command == "search":
            p.add_argument("query", nargs="?", default="")
            p.add_argument("--tag")
            p.add_argument("--limit", type=int, default=10)
    args, extra = cli.parse_known_args()
    if (args.command == "search" and not args.query and len(extra) == 1
            and not extra[0].startswith("-")):
        # Allow the optional keyword after --owner as well as before it.
        args.query = extra.pop()
    if extra:
        cli.error("多余参数，请核对命令格式")
    try:
        if args.selftest or args.command == "selftest":
            selftest()
            return
        if not args.command:
            cli.error("请先选择子命令")
        root, meta = vault(args.folder, args.owner, args.command == "init")
        if args.command == "init":
            print("已创建", root)
        elif args.command == "status":
            print("已核对笔记", sum(1 for _ in records(root, meta)), "篇")
        elif args.command == "note":
            body = args.text if args.text is not None else sys.stdin.read(MAX_BYTES + 1)
            print("已保存", add(root, meta, args.title, args.tag, body))
        else:
            matches = search(root, meta, args.query, args.tag, args.limit)
            print("\n".join(matches) or "未匹配到笔记")
    except (ValueError, OSError, RecursionError, RuntimeError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
