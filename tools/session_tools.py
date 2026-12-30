#!/usr/bin/env python3
"""按依赖核对任务，将指定的 UTF-8 JSON 转成交接文档。Python 3.9+，无需联网。

先用 init tasks.json 取得示例，再按实际情况修改。使用不同的 project 短名区分项目。
任务状态为 todo、doing、blocked 或 done。完成须有 evidence，阻塞须有 blocker。
程序只验证记录是否自洽，不检查外部证据或分派工作。分享前自行去除敏感内容。
"""
import argparse
import datetime as dt
import difflib
import json
import re
import sys
import tempfile
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


def example():
    return dict(project="demo", date=dt.date.today().isoformat(), scope="示例数据，请替换",
                goal="完成商品页预览", decisions=["只测试模拟结算"], tasks=[
        dict(id="A", title="核对商品规格", owner="编辑", depends=[], status="done",
             acceptance="每项有来源", evidence="示例规格表 v1 第 2 行"),
        dict(id="B", title="核实素材", owner="设计", depends=[], status="todo",
             acceptance="每张图有使用授权"),
        dict(id="C", title="组装商品页", owner="开发", depends=["A", "B"], status="todo",
             acceptance="选款、加入购物车并完成模拟结算") ])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def line(value, field):
    require(isinstance(value, str) and value.strip() and len(value) <= 2000
            and value.replace("　", " ").isprintable(), field + " 必须为单行非空文字，最长 2000 字")
    value.encode("utf-8")
    return value


def short(value):
    require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", line(value, "标识")),
            "标识须以英文字母或数字开头，限字母、数字、连字符与下划线，最长 48 字符")
    return value


def unique(items):
    obj = dict(items)
    require(len(items) == len(obj), "JSON 有重复字段")
    return obj


def load(path):
    require(path.is_file() and not path.is_symlink(), "请提供常规 JSON 文件")
    with path.open("rb") as source:
        raw = source.read(2_000_001)
    require(len(raw) <= 2_000_000, "输入超过 2 MB，请按项目拆分")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)


def plan(data):
    require(isinstance(data, dict), "需要 JSON 对象")
    require(set(data) <= {"project", "date", "scope", "goal", "decisions", "tasks"},
            "项目含未知字段，请对照 init 示例")
    short(data.get("project"))
    date = line(data.get("date"), "date")
    require(dt.date.fromisoformat(date).isoformat() == date, "日期格式须为 YYYY-MM-DD")
    for key in ("scope", "goal"):
        line(data.get(key), key)
    require(isinstance(data.get("decisions", []), list), "decisions 应为数组")
    for note in data.get("decisions", []):
        line(note, "decisions")
    tasks = data.get("tasks")
    require(isinstance(tasks, list) and 0 < len(tasks) <= 500, "tasks 需要 1 到 500 条任务")
    table = {}
    for task in tasks:
        require(isinstance(task, dict), "任务必须为 JSON 对象")
        tid = short(task.get("id"))
        require(tid not in table, "任务编号重复 " + tid)
        table[tid] = task
        require(set(task) <= {"id", "title", "owner", "acceptance", "depends",
                              "status", "evidence", "blocker"}, tid + " 含未知字段")
        for key in ("title", "owner", "acceptance", "status"):
            line(task.get(key), tid + "." + key)
        status = task["status"]
        require(status in ("todo", "doing", "blocked", "done"), tid + " 状态无效")
        if status == "done" or "evidence" in task:
            line(task.get("evidence"), tid + ".evidence")
        if status == "blocked":
            line(task.get("blocker"), tid + ".blocker")
        else:
            require("blocker" not in task, tid + " 有未解决阻碍，请设置 blocked")
        deps = task.get("depends")
        require(isinstance(deps, list), tid + ".depends 应为数组")
        for dep in deps:
            short(dep)
        require(len(deps) == len(set(deps)), tid + " 依赖重复")
    for tid, task in table.items():
        missing = set(task["depends"]) - table.keys()
        require(not missing, tid + " 未知依赖 " + ", ".join(sorted(missing)))
    try:
        order = list(TopologicalSorter({k: v["depends"] for k, v in table.items()}).static_order())
    except CycleError as exc:
        raise ValueError("循环依赖 " + " → ".join(exc.args[1])) from exc
    rows = []
    for tid in order:
        task = table[tid]
        waiting = [dep for dep in task["depends"] if table[dep]["status"] != "done"]
        require(not waiting or task["status"] in ("todo", "blocked"), tid + " 前置任务尚未完成")
        rows.append((task, waiting))
    return rows


def escape(text):
    return re.sub(r"([\\`*_~<>\[\]()|&!#])", r"\\\1", text)


def report(data):
    rows = plan(data)
    out = [f"# {data['project']} · {data['date']} 工作交接", "",
           "记录范围　" + escape(data["scope"]), "", "目标　" + escape(data["goal"]), "",
           "以下内容来自指定的任务记录。外部成果尚需复核，记录不授予额外权限。", ""]
    if data.get("decisions"):
        out += ["## 已决定事项", ""] + ["- " + escape(x) for x in data["decisions"]] + [""]
    out += ["## 任务与证据", "", "|编号|任务|负责人|依赖|记录状态|验收条件|证据或阻碍|",
            "|---|---|---|---|---|---|---|"]
    ready = []
    for task, waiting in rows:
        state = task["status"]
        status = dict(todo="待开始", doing="进行中", done="记录已完成", blocked="受阻")[state]
        if state in ("todo", "doing") and not waiting:
            ready.append((state == "todo", task))
        if waiting:
            status += "，等待 " + ", ".join(waiting)
        notes = [task.get("evidence", "未提供证据")]
        if "blocker" in task:
            notes.append("受阻于 " + task["blocker"])
        cells = [task["id"], task["title"], task["owner"], ", ".join(task["depends"]) or "无",
                 status, task["acceptance"], " / ".join(notes)]
        out.append("|" + "|".join(map(escape, cells)) + "|")
    out += ["", "## 下次从这里开始", ""]
    for _, t in sorted(ready, key=lambda item: item[0]):
        out.append("- " + escape(f"{t['id']} · {t['owner']} · {t['title']}。验收条件为 {t['acceptance']}"))
    if not ready:
        out.append("先核对受阻事项并解除阻碍。" if any(t["status"] != "done" for t, _ in rows)
                   else "所有任务均记录为完成。交付前请复查证据。")
    return "\n".join(out) + "\n"


def write_new(path, text):
    raw = text.encode("utf-8")
    with path.open("xb") as stream:
        stream.write(raw)
    require(path.read_bytes() == raw, "写入后复查失败")
    return path


def archive(folder, data, body):
    require(not folder.is_symlink(), "归档目录不能是符号链接")
    folder.mkdir(parents=True, exist_ok=True)
    project, date = data["project"], data["date"]
    pattern = re.compile(r"(\d{4}-\d{2}-\d{2})-" + re.escape(project) + r"-v(\d{2,6})\.md")
    versions = []
    for item in folder.iterdir():
        match = pattern.fullmatch(item.name)
        if match:
            versions.append((match[1], int(match[2]), item))
    version, prefix = 1, ""
    if versions:
        day, number, last = max(versions)
        require(day <= date, "该项目已有更新日期的记录，请核对日期")
        require(last.is_file() and not last.is_symlink() and last.stat().st_size <= 8_000_000,
                "前一版文件异常")
        previous = last.read_text(encoding="utf-8")
        require(previous.startswith(f"# {project} · {day} 工作交接\n"), "前版标题不符，请核对项目")
        old = previous.partition("\n## 版本记录\n")[0]
        if old == body:
            return last, "复用"
        version = number + 1 if day == date else 1
        require(version <= 999999, "版本数超限")
        changes = list(difflib.unified_diff(old.splitlines(), body.splitlines(),
                                             fromfile="previous", tofile="current", n=0, lineterm=""))
        # Do not copy removed data (e.g. personal details) into a newer handoff.
        added = [x[1:] for x in changes[2:] if x.startswith("+") and x[1:].strip()]
        removed = sum(x.startswith("-") for x in changes[2:])
        prefix = f"\n## 版本记录\n\n[前一版](./{last.name})。已移除或更新 {removed} 行。\n\n"
        if added:
            prefix += "新增或更新的内容（最多 10 行）\n\n" + "\n".join("    " + x for x in added[:10]) + "\n"
    target = folder / f"{date}-{project}-v{version:02d}.md"
    return write_new(target, body + prefix), "新增"


def selftest():
    def reject(fn):
        try:
            fn()
        except (OSError, ValueError):
            return
        raise AssertionError("无效输入未被拒绝")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        source = write_new(root / "tasks.json", json.dumps(example(), ensure_ascii=False))
        reject(lambda: write_new(source, ""))
        d = load(source)
        body = report(d)
        require("等待 B" in body and "- B · 设计" in body and "- C ·" not in body, "依赖状态异常")
        path, _ = archive(root, d, body)
        require(archive(root, d, body) == (path, "复用"), "重复生成")
        d["tasks"][0]["evidence"] = "新版 | <v2>"
        new = report(d)
        second, _ = archive(root, d, new)
        require(path.read_text(encoding="utf-8") == body and path != second and
                path.name in second.read_text(encoding="utf-8") and
                "示例规格表" not in second.read_text(encoding="utf-8") and
                r"\| \<v2\>" in new and archive(root, d, new) == (second, "复用"), "版本异常")
        for index, change in [(0, dict(id="B")), (2, dict(depends=["D"])),
                              (1, dict(depends=["C"])), (0, dict(evidence="")),
                              (1, dict(status="blocked")), (2, dict(status="doing")),
                              (0, dict(title="x\ny")), (1, dict(depends=["A", "A"]))]:
            data = example()
            data["tasks"][index].update(change)
            reject(lambda: report(data))
        reject(lambda: report(dict(example(), project="../other")))
        reject(lambda: unique([("goal", "a"), ("goal", "b")]))
    print("PASS session_tools")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = cli.add_subparsers(dest="action", required=True)
    for command, help_text in [("init", "新建任务示例"), ("check", "只检查格式和依赖"),
                               ("render", "预览或保存交接文档")]:
        p = sub.add_parser(command, help=help_text)
        p.add_argument("file", type=Path)
        if command == "render":
            p.add_argument("-o", "--output", type=Path, help="指定归档目录，省略时只预览")
    sub.add_parser("selftest", help="使用临时示例运行自检")
    args = cli.parse_args()
    try:
        if args.action == "selftest":
            selftest()
        elif args.action == "init":
            print(write_new(args.file, json.dumps(example(), ensure_ascii=False, indent=2) + "\n"))
        else:
            data = load(args.file)
            if args.action == "check":
                rows = plan(data)
                print("OK 依赖顺序", ", ".join(t["id"] for t, _ in rows))
            elif args.output is None:
                print(report(data), end="")
            else:
                path, action = archive(args.output, data, report(data))
                print(action, path)
    except (OSError, ValueError, RecursionError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
