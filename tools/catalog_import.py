#!/usr/bin/env python3
"""将审核过的公开商品表转换为 UTF-8 JSON。Python 3.9+，仅需标准库。

  python3 catalog_import.py products.csv dist/catalog.json --currency USD
  python3 site_tools.py catalog dist/catalog.json
  python3 catalog_import.py selftest

输入为 UTF-8 CSV、TSV 或 JSON 对象数组，一行一个 SKU。示例
商品名,SKU,规格,币种,售价,库存,可购买,主图,替代文字
示例杯,C-1,白色,CNY,29.90,3,是,images/cup.png,白色杯子正面

先在输出目录准备好图片。使用相对图片路径。支持以下英文列名
name,sku,label,currency,price,priceMinor,stock,canBuy,image,alt
售价 price 用十进制，priceMinor 用最小货币单位整数，两者只填一项。
支持 USD/CNY/EUR/GBP/HKD/CAD/AUD/SGD、JPY/KRW、KWD/BHD，其他币种直接填 priceMinor。
不做汇率换算。缺价、缺库存或缺购买许可的行只做展示。未知列、重复 SKU、
缺少图片或必要信息时不写入。报告只输出行号和字段，不回显敏感单元格。
请先移除内部资料，逐项检查允许列中是否仍有隐私内容。该工具不审核图片内容。
"""
import argparse
import csv
import io
import json
import re
import stat
import sys
import tempfile
from pathlib import Path

ALIASES = {
    "name": "商品名 商品名称 产品名称 名称 品名",
    "sku": "规格编码 货号 商品编码",
    "label": "规格 款式 变体",
    "currency": "币种 货币",
    "price": "单价 售价 价格",
    "priceMinor": "最小单位价格 售价分 分价",
    "stock": "库存 可售库存",
    "canBuy": "可购买 可选购 是否可购买",
    "image": "主图 商品图 图片",
    "alt": "替代文字 图片描述 图片说明",
}
NAMES = {alias.casefold(): key for key, other in ALIASES.items() for alias in [key, *other.split()]}
PRECISION = dict.fromkeys("USD CNY EUR GBP HKD CAD AUD SGD".split(), 2)
PRECISION.update(JPY=0, KRW=0, KWD=3, BHD=3)
MAX_INT = 2**53 - 1
LIMIT = 8 * 1024**2


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(pairs):
    out = {}
    for key, value in pairs:
        column = NAMES.get(key.strip().casefold())
        require(column, "出现未授权列，请先移除私有列及未列明字段")
        require(column not in out, f"重复的列 {column}")
        out[column] = value
    return out


def reject_constant(_):
    raise ValueError("无效的 JSON 数字")


def read_rows(source):
    info = source.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_size <= LIMIT and not
            (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),
            "请使用不超过 8 MiB 的普通文件")
    text = source.read_text(encoding="utf-8-sig")
    ext = source.suffix.casefold()
    if ext == ".json":
        rows = json.loads(text, object_pairs_hook=fields, parse_float=str, parse_constant=reject_constant)
        require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows),
                "JSON 应为对象数组，每行一个 SKU")
    else:
        require(ext in (".csv", ".tsv"), "只接受 CSV、TSV、JSON")
        table = csv.reader(io.StringIO(text, newline=""), delimiter="\t" if ext == ".tsv" else ",", strict=True)
        header = next(table, [])
        names = list(fields((key, None) for key in header))
        rows = []
        for values in table:
            if not values:
                continue
            require(len(values) == len(names), f"第 {table.line_num} 行列数有误")
            rows.append(dict(zip(names, values)))
    require(rows, "没有可导入的商品")
    return rows


def number(text, field, errors):
    if not text:
        return None
    if not re.fullmatch(r"[0-9]{1,16}", text) or int(text) > MAX_INT:
        errors.append(field)
        return None
    return int(text)


def money(row, currency, errors):
    major, minor = row.get("price"), row.get("priceMinor")
    if not major:
        return number(minor, "priceMinor", errors)
    digits = PRECISION.get(currency)
    parsed = re.fullmatch(r"([0-9]{1,16})(?:\.([0-9]+))?", major)
    if minor or digits is None or not parsed or len(parsed[2] or "") > digits:
        errors.append("price")
        return None
    value = int(parsed[1]) * 10**digits + int((parsed[2] or "").ljust(digits, "0") or 0)
    if value > MAX_INT:
        errors.append("price")
        return None
    return value


def image_ok(base, name):
    parts = name.removeprefix("./").split("/")
    if not re.search(r"(?i)\.(png|jpg|jpeg|gif|svg|avif|webp|ico)$", name):
        return False
    try:
        for i, part in enumerate(parts):
            if (not part or part.startswith(".") or part != part.strip().rstrip(".")
                    or re.search(r'[\x00-\x1f<>:"/\\|?*#%]', part)
                    or re.match(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\.|$)", part)
                    or part.casefold() in {"node_modules", "package.json", "package-lock.json", "__pycache__"}):
                return False
            base /= part
            info = base.lstat()
            if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                return False
            if i < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
                return False
        return stat.S_ISREG(info.st_mode) and info.st_size > 0
    except (ValueError, OSError):
        return False


def convert(source, target, default=""):
    require(target.suffix.lower() == ".json" and target.parent.is_dir(), "请选已有目录下的新 JSON 文件")
    require(not target.exists() and not target.is_symlink(), "目标文件已存在，拒绝覆盖")
    default = default.strip().upper()
    require(not default or re.fullmatch("[A-Z]{3}", default), "默认币种格式有误")
    rows, seen, problems, notes = [], set(), {}, {}
    for i, raw in enumerate(read_rows(source), 1):
        errors, pending, row = [], [], {}
        for key, val in raw.items():
            if val is None:
                continue
            if type(val) not in (str, int) and not (key == "canBuy" and type(val) is bool):
                errors.append(key)
                continue
            val = str(val).strip()
            if val in ("", "未知", "待核", "待确认", "询价", "暂无"):
                continue
            if re.search(r"[\x00-\x1f<>]|[\ud800-\udfff]", val):
                errors.append(key)
                continue
            row[key] = val
        for key in ("sku", "name", "alt"):
            if key not in row:
                errors.append(key)
        sku = row.get("sku")
        if sku in seen:
            errors.append("sku")
        seen.add(sku)
        if not image_ok(target.parent, row.get("image", "")):
            errors.append("image")
        cur = row.get("currency", default).upper()
        if not re.fullmatch("[A-Z]{3}", cur):
            errors.append("currency")
        price = money(row, cur, errors)
        stock = number(row.get("stock"), "stock", errors)
        flag = row.get("canBuy", "").casefold()
        yes = {"true", "1", "是", "可购买"}
        if flag not in yes | {"false", "0", "否", "不可购买", ""}:
            errors.append("canBuy")
        if errors:
            problems[i] = sorted(set(errors))
            continue
        for field, value in (("priceMinor", price), ("stock", stock), ("canBuy", flag)):
            if not value:
                pending.append(field)
        if pending:
            notes[i] = pending
        item = {k: row[k] for k in ("name", "sku", "label", "image", "alt") if k in row}
        item.update(priceMinor=price, currency=cur, stock=stock, canBuy=flag in yes and not pending)
        rows.append(item)
    report = {"written": 0, "invalid_rows": problems, "missing_or_zero": notes}
    if not problems:
        payload = (json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        require(len(payload) <= LIMIT, "输出超过 8 MiB，请分批导入")
        with target.open("xb") as stream:
            stream.write(payload)
        report.update(written=len(rows), buyable=sum(r["canBuy"] for r in rows))
    return report


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        csv_path, output = base / "demo.csv", base / "catalog.json"
        (base / "a.svg").write_bytes(b'<svg xmlns="http://www.w3.org/2000/svg"/>')
        header = "商品名,SKU,主图,替代文字,售价,库存,可购买\n"
        example = "示例,A,a.svg,侧面,0.29,1,是\n示例,B,a.svg,正面,,,是\n"
        csv_path.write_text(header + example, encoding="utf-8-sig")
        report = convert(csv_path, output, "CNY")
        rows = json.loads(output.read_text(encoding="utf8"))
        require(report["written"] == 2 and rows[0]["priceMinor"] == 29 and rows[0]["canBuy"]
                and not rows[1]["canBuy"] and report["missing_or_zero"], "金额或停售状态错误")
        for text in (header.replace("SKU", "采购价") + example, header.replace("SKU", "商品名称") + example):
            csv_path.write_text(text, encoding="utf8")
            try:
                convert(csv_path, base / "invalid.json", "USD")
            except ValueError:
                continue
            raise AssertionError("未拒绝私有列或重复列")
        for bad in ("0.291", "-1", "1e20"):
            csv_path.write_text(header + example.replace("0.29", bad), encoding="utf8")
            result = convert(csv_path, base / "invalid.json", "USD")
            require(result["invalid_rows"] and not (base / "invalid.json").exists(), "价格格式校验失败")
        j = base / "rows.json"
        j.write_text(json.dumps([dict(rows[0], priceMinor=None, price="1.001", currency="KWD")]))
        other = base / "other.json"
        convert(j, other)
        require(json.loads(other.read_text(encoding="utf8"))[0]["priceMinor"] == 1001, "三位小数转换失败")
    return {"selftest": "PASS"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", nargs="?", type=Path)
    parser.add_argument("--currency", default="", help="仅用于未指定币种的行")
    args = parser.parse_args()
    if args.target is None:
        if str(args.source) == "selftest":
            return selftest()
        parser.error("请指定输出目录下的新 JSON 文件")
    return convert(args.source, args.target, args.currency)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        report = main()
        print(json.dumps(report, ensure_ascii=False, indent=2))
        sys.exit(int(bool(report.get("invalid_rows"))))
    except (UnicodeError, csv.Error, json.JSONDecodeError, RecursionError):
        sys.exit("请检查输入格式与 UTF-8 编码")
    except (ValueError, OSError) as exc:
        sys.exit(f"导入失败  {exc}")
