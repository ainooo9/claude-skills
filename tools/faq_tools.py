#!/usr/bin/env python3
"""离线客服问答质检与草稿查询。只用 Python 3.9+ 标准库。不连接平台、不发消息。

  python3 faq_tools.py template sample.csv
  python3 faq_tools.py check sample.csv
  python3 faq_tools.py ask sample.csv --sku DEMO-A --question "怎么清洁？"
  python3 faq_tools.py selftest

UTF-8 CSV、TSV 或 JSON 对象数组，每条至少包含 SKU、问题、答案。
支持英文 sku,question,answer 及可选 model,spec,source（型号、规格、依据）。
SKU 必须唯一标识可售规格。同 SKU 多行的型号、规格需一致，若填写则每行填全。
只查询用户审核过的公开问答，请勿输入客户原话、联系方式、订单、密钥等资料。
样例为通用 CSV，不对应特定软件。检查无法判定事实、隐私或语义是否正确。
记录号从 1 开始，不计表头。仅问题精确命中时展示待人工确认的草稿。
模糊查询只返回同一 SKU 的记录号。退出码 0 表示已执行，1 表示需修正或转人工。
"""
import argparse
import csv
import io
import json
import re
import stat
import sys
import tempfile
import unicodedata
from pathlib import Path

COLUMNS = {
    "sku": "sku 商品编码 规格编码 货号",
    "question": "question 问题 提问 咨询内容",
    "answer": "answer 答案 回答 回复 答复",
    "model": "model 型号 商品型号",
    "spec": "spec 规格 变体 商品规格",
    "source": "source 来源 依据",
}
NAMES = {k: key for key, names in COLUMNS.items() for k in names.split()}
DEMO = [
    ["SKU", "型号", "规格", "问题", "答案", "依据"],
    ["DEMO-A", "T1", "布面", "怎么清洁？", "样例：请使用干燥软刷清理。", "虚构示例"],
    ["DEMO-B", "T2", "玻璃面", "怎么清洁？", "样例：请使用镜布擦拭。", "虚构示例"],
    ["DEMO-A", "T1", "布面", "可以水洗吗？", "样例：请勿水洗。", "虚构示例"],
]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def obj(pairs):
    row = {}
    for key, value in pairs:
        field = NAMES.get(key.strip().casefold())
        need(field and field not in row, "仅接受公开问答字段，请移除未知或重复列")
        row[field] = value
    return row


def load(path):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= 4 * 1024**2
         and not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),
         "需要 4 MiB 以内的普通文件")
    raw = path.read_text(encoding="utf-8-sig")
    kind = path.suffix.lower()
    if kind == ".json":
        records = json.loads(raw, object_pairs_hook=obj)
        need(isinstance(records, list) and all(type(r) is dict for r in records), "JSON 应为对象数组")
    else:
        need(kind in {".csv", ".tsv"}, "仅接受 CSV、TSV、JSON")
        table = csv.reader(io.StringIO(raw, newline=""), delimiter="\t" if kind == ".tsv" else ",", strict=True)
        fields = list(obj((k, "") for k in next(table, [])))
        records = []
        for data in table:
            if data:
                need(len(data) == len(fields), f"第 {table.line_num} 行列数有误")
                records.append(dict(zip(fields, data)))
    need(1 <= len(records) <= 20000, "需要 1 至 20000 条问答")
    return records


def question_key(value):
    return unicodedata.normalize("NFC", value).strip().rstrip("。?!？！").strip()


def validate(rows):
    issues = []
    identity, seen = {}, {}
    for i, row in enumerate(rows, 1):
        invalid = []
        for key in set(row) | {"sku", "question", "answer"}:
            v = row.get(key)
            if (not isinstance(v, str) or v != v.strip() or
                    len(v) > (4096 if key == "answer" else 512)
                    or re.search(r"[\x00-\x1f\x7f\ud800-\udfff]", v)
                    or (key in {"sku", "question", "answer"} and not question_key(v))):
                invalid.append(key)
        if invalid:
            issues.append({"row": i, "invalid_fields": sorted(invalid)})
            continue
        sku = row["sku"]
        item = (sku, row.get("model", ""), row.get("spec", ""))
        normalized = unicodedata.normalize("NFKC", sku).casefold()
        pos, original = identity.setdefault(normalized, (i, item))
        if original != item:
            issues.append({"rows": [pos, i], "error": "sku_or_variant_conflict"})
        key = (sku, unicodedata.normalize("NFKC", question_key(row["question"])).casefold())
        pos, previous = seen.setdefault(key, (i, row["answer"]))
        if pos != i:
            issues.append({"rows": [pos, i], "error": "duplicate" if previous == row["answer"]
                           else "answer_conflict"})
    return {"rows": len(rows), "skus": len(identity), "issues": issues}


def grams(s):
    return {s[i:i+2] for i in range(len(s)-1)}


def ask(rows, sku, question, model=None, spec=None):
    report = validate(rows)
    if report["issues"]:
        return {"status": "blocked", **report}
    key = question_key(question)
    need(key and len(question) <= 512, "请使用 1 至 512 字的简短问题")
    pool = [(i, r) for i, r in enumerate(rows, 1) if r["sku"] == sku
            and (model is None or r.get("model") == model)
            and (spec is None or r.get("spec") == spec)]
    if not pool:
        return {"status": "review", "reason": "unknown_sku_or_variant"}
    selected = pool[0][1]
    folded = unicodedata.normalize("NFKC", key).casefold()
    for name in ("sku", "model", "spec"):
        marker = selected.get(name, "")
        others = {r.get(name) for r in rows if r["sku"] != sku}
        if any(x and x != marker and unicodedata.normalize("NFKC", x).casefold() in folded
               for x in others):
            return {"status": "review", "reason": "other_variant_mentioned"}
    scores = []
    words = grams(key)
    for i, row in pool:
        other = question_key(row["question"])
        if key == other:
            return {"status": "draft", "human_review": True, "row": i, "draft": row["answer"],
                    "source": row.get("source", "")}
        tokens = grams(other)
        common = len(words & tokens)
        if common:
            scores.append((-common / len(words | tokens), i))
    return {"status": "review", "reason": "no_exact_match",
            "candidate_rows": [i for _, i in sorted(scores)[:3]]}


def template(path):
    need(path.suffix.lower() == ".csv", "请指定新的 .csv 文件")
    with path.open("x", encoding="utf-8-sig", newline="") as out:
        csv.writer(out).writerows(DEMO)
    return {"sample_rows": len(DEMO)-1, "fictional": True}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "sample.csv"
        template(path)
        rows = load(path)
        need(not validate(rows)["issues"], "样例检查失败")
        for sku, expected in (("DEMO-A", 1), ("DEMO-B", 2)):
            result = ask(rows, sku, "怎么清洁?")
            need(result.get("row") == expected and result.get("draft") == DEMO[expected][4], "规格匹配错误")
        for bad in (rows[0], dict(rows[0], answer="另一种说法"), dict(rows[0], spec="另一规格"),
                    dict(rows[0], answer=""), {"sku": "X"}):
            need(ask(rows + [bad], "DEMO-A", "怎么清洁")["status"] == "blocked", "未拦截无效数据")
        need(ask(rows, "DEMO-A", "清洁流程")["candidate_rows"] == [1], "候选范围错误")
        need(ask(rows, "DEMO-A", "怎么清洁", model="T2")["status"] == "review", "错误型号")
        need(ask(rows, "DEMO", "怎么清洁")["status"] == "review", "SKU 未精确匹配")
        need(ask(rows, "DEMO-A", "DEMO-B怎么清洁")["status"] == "review", "未拦截跨规格咨询")
    return {"selftest": "PASS"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_subparsers(required=True, dest="action")
    actions.add_parser("selftest")
    for name in ("template", "check", "ask"):
        cmd = actions.add_parser(name)
        cmd.add_argument("path", type=Path)
    cmd.add_argument("--sku", required=True)
    cmd.add_argument("--question", required=True)
    cmd.add_argument("--model")
    cmd.add_argument("--spec")
    args = parser.parse_args()
    if args.action == "selftest":
        return selftest()
    if args.action == "template":
        return template(args.path)
    rows = load(args.path)
    if args.action == "check":
        return validate(rows)
    return ask(rows, args.sku, args.question, args.model, args.spec)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        report = main()
        print(json.dumps(report, ensure_ascii=False, indent=2))
        sys.exit(int(bool(report.get("issues")) or report.get("status") in {"review", "blocked"}))
    except (csv.Error, UnicodeError, RecursionError, json.JSONDecodeError):
        sys.exit("无法读取，检查表格和 UTF-8 编码")
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
