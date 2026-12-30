#!/usr/bin/env python3
"""Stage local frame candidates for visual review. Never contacts Flow.

python3 prepare_upload.py --source images --sku DEMO --shots 9 --out review-01
python3 prepare_upload.py --self-test

Use Python 3.9+ and FFmpeg on PATH or set FFMPEG to its executable.
Keep report.json private. Only reviewed files in frames/ may be selected.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile


FRAME = re.compile(r"S(\d{2})_(start|end)\.(png|jpe?g|webp)", re.I | re.ASCII)
CODECS = {"png": "png", "jpg": "mjpeg", "jpeg": "mjpeg", "webp": "webp"}
MAX_BYTES = 32 * 1024 * 1024


def decodes(ff, data, ext):
    """Force still image decoder on bytes, with no path or network input."""
    try:
        result = subprocess.run(
            [ff, "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "pipe",
             "-f", "image2pipe", "-c:v", CODECS[ext], "-i", "pipe:0", "-frames:v", "1",
             "-vf", "scale=16:16", "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15)
    except subprocess.TimeoutExpired:
        return False
    return result.returncode == 0 and len(result.stdout) == 16 * 16 * 3


def sku_conflict(path, sku):
    # Keep explicit model labels intact, including hyphenated identifiers.
    tags = re.findall(r"(?:^|[_ -])sku[ _-]*([a-z0-9]+(?:-[a-z0-9]+)*)(?=[_. -]|$)",
                      path.name, re.I | re.ASCII)
    if any(tag.casefold() != sku.casefold() for tag in tags):
        return True
    if not sku.isdecimal():
        return False
    # Ignore dates and common video sizes without masking adjacent model numbers.
    name = re.sub(r"(?<!\d)(?:19|20)\d\d[-_.](?:0?[1-9]|1[0-2])[-_.](?:0?[1-9]|[12]\d|3[01])(?!\d)",
                  " ", path.name)
    for w, h in ((480, 640), (540, 960), (720, 1280), (1080, 1080), (1080, 1350),
                 (1080, 1920), (1440, 2560), (2160, 3840), (2160, 4096), (4320, 7680)):
        name = re.sub(rf"(?<!\d)(?:{w}[xX×_ -]{h}|{h}[xX×_ -]{w})(?!\d)", " ", name)
    numbers = re.findall(r"(?:^|[_ -])(\d{4,6})(?=[_. -]|$)", name)
    return any(n != sku for n in numbers)


def prepare(source, out, sku, shots, ff):
    if not sku.strip() or not 1 <= shots <= 99:
        raise ValueError("需要型号及 1–99 的镜头数")
    if source.is_symlink() or not source.is_dir():
        raise ValueError("请选择真实图片目录，不能是链接")
    source = source.resolve(strict=True)
    if out.is_symlink() or out.exists():
        raise FileExistsError("输出目录已存在，请使用新名称")
    out = out.resolve()
    if source in out.parents:
        raise ValueError("输出目录应放在图片目录外")
    folder_conflict = any(sku_conflict(p, sku) for p in (source, source.parent))
    slots = {f"S{i:02}_{role}": [] for i in range(1, shots + 1) for role in ("start", "end")}
    excluded, candidates = [], {}

    def reject(p, reason):
        excluded.append({"path": str(p), "reason": reason})

    for p in sorted(source.iterdir()):
        info = p.lstat()
        match = FRAME.fullmatch(p.name)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
            reject(p, "链接或非常规文件")
        elif folder_conflict or sku_conflict(p, sku):
            reject(p, "疑似型号冲突，请核实")
        elif p.name.lower().startswith("ref"):
            reject(p, "参考图须单独核实型号及用途")
        elif not match or not 1 <= int(match[1]) <= shots:
            reject(p, "命名、格式或镜头编号不符合要求")
        else:
            slots[f"S{match[1]}_{match[2].lower()}"].append(p)

    out.mkdir(mode=0o700)
    frames = out / "frames"
    frames.mkdir(mode=0o700)
    for slot, paths in slots.items():
        if len(paths) > 1:
            for p in paths:
                reject(p, "同一镜头槽位有多张图")
        elif paths:
            p = paths[0]
            if p.stat().st_size > MAX_BYTES:
                reject(p, "超过 32 MiB，请单独检查")
                continue
            data = p.read_bytes()
            if not decodes(ff, data, p.suffix[1:].lower()):
                reject(p, "解码失败或超时")
                continue
            target = frames / p.name
            with target.open("xb") as f:
                f.write(data)
            candidates[slot] = str(target)
    report = {"sku": sku, "shots": shots, "source": str(source),
              "visual_review_required": True, "candidates": candidates,
              "missing": [s for s in slots if s not in candidates], "excluded": excluded}
    with (out / "report.json").open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return report


def self_test(ff):
    def check(ok, reason):
        if not ok:
            raise AssertionError(reason)

    for name, sku, expected in (
        ("2026-12-30", "7777", False), ("Project_1080_1920", "7777", False),
        ("Project_1920x1080", "7777", False), ("SKU-DP-ABC-01", "DP-ABC-01", False),
        ("sku-dp-abc-02", "DP-ABC-01", True), ("sku_8888", "7777", True),
        ("8888-商品", "7777", True), ("ref_real_8888_usba.jpg", "7777", True),
        ("7777_1080_1920", "7777", False), ("2026-12-30_1080_1920_8888", "7777", True)):
        check(sku_conflict(Path(name), sku) == expected, "SKU check failed for " + name)
    png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAIAAABLbSncAAAACXBIWXMAAAABAAAAAQBPJcTW"
        "AAAAE0lEQVR4nGNkqGfACliwCw9WCQBuugCdUIdhGwAAAABJRU5ErkJggg==")
    with tempfile.TemporaryDirectory() as tmp:
        source, out = Path(tmp) / "2026-12-30" / "Project_1080_1920", Path(tmp) / "review"
        source.mkdir(parents=True)
        for name in ("S01_start.png", "S02_START.PNG", "S02_start.jpg", "ref_8888.png",
                     "ref_real.png", "S09_end.png", "S03_end.jpg", "notes.txt"):
            (source / name).write_bytes(png)
        (source / "S01_end.png").write_bytes(b"broken")
        result = prepare(source, out, "7777", 3, ff)
        check(result == json.loads((out / "report.json").read_text(encoding="utf-8")), "Report mismatch")
        check(list(result["candidates"]) == ["S01_start"] and len(result["missing"]) == 5,
              "Incorrect frame candidates or missing slots")
        check(len(result["excluded"]) == 8 and (out / "frames/S01_start.png").read_bytes() == png,
              "Incorrect exclusions or copied bytes")
        try:
            prepare(source, out, "7777", 3, ff)
        except FileExistsError:
            pass
        else:
            raise AssertionError("Existing output must be refused")
    print("PASS: local staging only, visual review still required")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--sku")
    parser.add_argument("--shots", type=int, default=9)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--self-test", "--selftest", action="store_true")
    args = parser.parse_args()
    ff = shutil.which(os.environ.get("FFMPEG") or "ffmpeg")
    if not ff:
        parser.error("找不到 FFmpeg，请检查 PATH 或设置 FFMPEG")
    if args.self_test:
        return self_test(ff)
    if not (args.source and args.sku and args.out):
        parser.error("需要 --source、--sku 和 --out")
    try:
        report = prepare(args.source, args.out, args.sku, args.shots, ff)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"待目检 {len(report['candidates'])} 张，隔离 {len(report['excluded'])} 项。未上传。")
    print(args.out.resolve() / "report.json")


if __name__ == "__main__":
    main()
