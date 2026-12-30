#!/usr/bin/env python3
"""Offline Google Flow ZIP → verified, silent MP4 clips and automatic concatenation.

python3 flow_import.py clips.zip --out exports
python3 flow_import.py --selftest

Requires Python 3.9+ and FFmpeg with -fps_mode and framehash. Supply local
ZIP files of short video clips you have permission to use. Deduplication
compares decoded frames and nominal frame rate. Review timing and order before
using the result, particularly for variable-rate recordings."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unicodedata
import zipfile


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ffmpeg_path():
    candidate = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if candidate and Path(candidate).is_file() and os.access(candidate, os.X_OK):
        return str(Path(candidate).resolve())
    raise ValueError("需要支持 -fps_mode 和 framehash 的 FFmpeg。可通过 PATH 或环境变量 FFMPEG 指定。")


def run(ff, cwd, args):
    p = subprocess.run([ff, "-nostdin", "-hide_banner", "-nostats", "-n", "-xerror",
                        "-protocol_whitelist", "file", *args], cwd=cwd,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       timeout=1200, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise ValueError("FFmpeg 处理失败，未写入这一批结果。\n" + p.stderr[-900:])
    return p.stdout, p.stderr.split("Stream mapping:")[0]


def inspect_video(ff, path, silent_copy=None):
    # Decode every video frame. When converting the source, also stream-copy the video.
    args = ["-err_detect", "explode", "-f", "mov", "-i", path.name]
    if silent_copy:
        args += ["-map", "0:v:0", "-map_metadata", "-1", "-map_chapters", "-1",
                 "-an", "-c:v", "copy", "-movflags", "+faststart", silent_copy]
    frames, info = run(ff, path.parent, args + [
        "-map", "0:v:0", "-an", "-fps_mode", "passthrough", "-f", "framehash", "-hash", "sha256", "-"])
    if not silent_copy and "Audio:" in info:
        raise ValueError("静音检查失败")
    track = next((l for l in info.splitlines() if "Video: " in l), "")
    codec = re.search(r"Video: (\w+)", track)
    rate = re.search(r"([.\d]+) fps", track)
    timescale = re.search(r"([.\d]+k?) tbn", track)
    size = re.search(r"#dimensions 0: (\d+x\d+)", frames)
    frame_ids = re.findall(r"^0,.*?([a-f0-9]{64})$", frames, flags=re.M)
    if not (codec and rate and size and frame_ids) or float(rate[1]) <= 0:
        raise ValueError("未识别有效的 Flow MP4 视频流")
    return {"codec": codec[1], "size": size[1], "fps": float(rate[1]),
            "timescale": timescale[1] if timescale else "", "frames": len(frame_ids),
            "sha256": digest(path.parent / silent_copy if silent_copy else path)}, frame_ids


def clips_in(z):
    entries = z.infolist()
    if len(entries) > 1000 or sum(x.file_size for x in entries) > 8 * 1024**3:
        raise ValueError("压缩包过大，请拆分到每批不超过 1000 项和 8 GiB")
    clips, names = [], set()
    for x in entries:
        name = unicodedata.normalize("NFC", x.filename.replace("\\", "/"))
        parts = PurePosixPath(name).parts
        if (not parts or name.startswith("/") or ".." in parts or ":" in name
                or any(c in x.orig_filename for c in ("\x00", "\r", "\n"))
                or any(ord(c) < 32 for c in name) or stat.S_ISLNK(x.external_attr >> 16)
                or x.flag_bits & 1):
            raise ValueError("压缩包含不安全路径、链接或加密条目")
        if x.is_dir() or "__MACOSX" in parts or parts[-1].startswith("._"):
            continue
        if not name.lower().endswith(".mp4"):
            continue
        key = "/".join(parts).casefold()
        if key in names:
            raise ValueError("压缩包有重名视频，请分开命名")
        names.add(key)
        if x.file_size > 1024**3 or x.file_size > 200 * max(x.compress_size, 1):
            raise ValueError("单个视频过大或压缩比例异常")
        prefix = re.match(r"^(\d{1,6})(?!\d)", parts[-1])
        clips.append((int(prefix[1]) if prefix else None, parts[-1].casefold(), name, x))
    if not clips:
        raise ValueError("压缩包中没有可处理的 MP4 文件")
    numbered = all(c[0] is not None for c in clips) and len(set(c[0] for c in clips)) == len(clips)
    clips.sort(key=lambda c: (c[0] if numbered else 0, c[1], c[2]))
    return clips, "文件名前缀数字排序" if numbered else "文件名字母排序（缺少唯一数字前缀）"


def build(src, stage, h, ff):
    rows, dup, seen, ids = [], [], {}, []
    temp = stage / "in.mp4"
    with zipfile.ZipFile(src) as z:
        files, order = clips_in(z)
        if len(files) > 200:
            raise ValueError("请将视频拆分为每批不超过 200 条")
        for _, _, original, x in files:
            # Never extract a ZIP pathname. Read by entry and write only to a fixed temporary path.
            with z.open(x) as f, temp.open("xb") as out:
                shutil.copyfileobj(f, out, 1 << 20)
            name = f"{len(rows)+1:02d}.mp4"
            meta, hashes = inspect_video(ff, temp, name)
            temp.unlink()
            key = (meta["size"], meta["fps"], hashlib.sha256("".join(hashes).encode()).hexdigest())
            if key in seen:
                (stage / name).unlink()
                dup.append({"source": original, "same_as": seen[key]})
                continue
            seen[key] = name
            rows.append(dict(meta, source=original, file=name))
            ids.extend(hashes)
    same = len({(r["size"], r["fps"], r["codec"], r["timescale"]) for r in rows}) == 1
    final = None
    if same:
        listing = stage / "clips.txt"
        listing.write_text("".join("file " + row["file"] + "\n" for row in rows), encoding="ascii")
        run(ff, stage, ["-f", "concat", "-safe", "1", "-i", listing.name, "-an", "-map", "0:v:0",
                        "-c:v", "copy", "-movflags", "+faststart", "final.mp4"])
        listing.unlink()
        meta, merged = inspect_video(ff, stage / "final.mp4")
        if ids != merged:
            raise ValueError("拼接结果逐帧核验失败，未写入成片。")
        final = dict(meta, file="final.mp4")
    else:
        for item in rows:
            inspect_video(ff, stage / item["file"])
    report = {"zip_sha256": h, "order": order, "notice": "请核对镜头顺序，未识别分镜语义。",
              "clips": rows, "duplicates": dup, "final": final,
              "status": "已拼接，静音和逐帧顺序核验通过" if final else "规格不一致，仅输出静音分段"}
    (stage / "manifest.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    return report


def reuse(folder, h):
    manifest = folder/"manifest.json"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("已有目录缺少有效清单，请另选输出目录")
    report = json.loads(manifest.read_text(encoding="utf-8"))
    if h != report["zip_sha256"] or not report["clips"]:
        raise ValueError("已有输出与本批不一致，请另选输出目录")
    items = report["clips"] + ([report["final"]] if report["final"] else [])
    for row in items:
        fn = row["file"]
        if not re.fullmatch(r"(?:[0-9]+|final)\.mp4", fn) or (folder/fn).is_symlink() or not (folder/fn).is_file() or digest(folder/fn) != row["sha256"]:
            raise ValueError("已有输出被改动，为避免覆盖，请另选输出目录")
    return report


def import_zip(src, out):
    src = src.expanduser().resolve(strict=True)
    if out.expanduser().is_symlink():
        raise ValueError("输出目录不能是链接")
    out = out.expanduser().resolve()
    if not src.is_file() or not zipfile.is_zipfile(src):
        raise ValueError("输入必须是完整 ZIP 压缩包")
    h = digest(src)
    out.mkdir(parents=True, exist_ok=True)
    folder = out / ("Flow-Import-" + h[:12])
    if folder.is_symlink():
        raise ValueError("目标文件夹不能是链接")
    if folder.exists():
        return folder, reuse(folder, h), True
    ff = ffmpeg_path()
    with tempfile.TemporaryDirectory(dir=out) as temp:
        stage = Path(temp) / "stage"
        stage.mkdir()
        report = build(src, stage, h, ff)
        if digest(src) != h:
            raise ValueError("输入文件在处理期间有变化，请重新运行。")
        stage.rename(folder)
    return folder, report, False


def selftest():
    def check(ok):
        if not ok:
            raise ValueError("Flow import selftest failed")

    def reject(action):
        try:
            action()
        except ValueError:
            return
        check(False)

    ff = ffmpeg_path()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        src, out = root/"batch.zip", root/"exports"
        for num, size in enumerate(["160x90", "160x90", "320x180"]):
            color = ("blue", "red", "green")[num]
            subprocess.run([ff, "-nostdin", "-hide_banner", "-v", "error", "-n",
                            "-f", "lavfi", "-i", f"color={color}:s={size}:r=10:d=0.5",
                            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=0.5",
                            "-c:a", "aac", "-c:v", "mpeg4", f"{num}.mp4"],
                           cwd=root, check=True, timeout=60)
        with zipfile.ZipFile(src, "w") as z:
            z.write(root/"0.mp4", "nested/10-blue.mp4")
            z.write(root/"1.mp4", "nested/2-red.mp4")
            z.write(root/"0.mp4", "nested/11-again.mp4")
        dest, report, reused = import_zip(src, out)
        check(not reused and report["final"]["frames"] == 10 and len(report["clips"]) == 2)
        check(report["clips"][0]["source"].endswith("2-red.mp4"))
        check(len(report["duplicates"]) == 1 and report["duplicates"][0]["same_as"] == "02.mp4")
        check(import_zip(src, out)[2])
        (dest/"01.mp4").write_bytes(b"changed")
        reject(lambda: import_zip(src, out))
        check((dest/"01.mp4").read_bytes() == b"changed")
        with zipfile.ZipFile(src, "w") as z:
            z.write(root/"0.mp4", "01.mp4")
            z.write(root/"2.mp4", "02.mp4")
        folder, report, _ = import_zip(src, out)
        check(report["final"] is None and not (folder/"final.mp4").exists())
        link = zipfile.ZipInfo("link.mp4")
        link.create_system = 3
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        for name in ["../escape.mp4", "folder\\..\\escape.mp4", "C:/escape.mp4",
                     "/escape.mp4", link, "invalid.mp4", "01.MP4"]:
            with zipfile.ZipFile(src, "w") as z:
                z.write(root/"0.mp4", "01.mp4")
                z.writestr(name, b"invalid")
            reject(lambda: import_zip(src, out))
        check(len(list(out.iterdir())) == 2)
    print("PASS MP4 ZIP, sorting, silence, frame order, deduplication, mixed sizes, reuse, "
          "tamper detection, malformed clips, unsafe paths and links")


def main():
    if sys.argv[1:] in (["selftest"], ["--selftest"]):
        selftest()
        return
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("zip", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    folder, report, reused = import_zip(a.zip, a.out)
    if reused:
        print("已核对并复用同一批结果。")
    print(f"保留 {len(report['clips'])} 条，去重 {len(report['duplicates'])} 条。{report['status']}。")
    print(report["order"] + "。" + report["notice"])
    print(folder)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, subprocess.SubprocessError,
            KeyError, TypeError, EOFError) as exc:
        sys.exit(f"未完成 {exc}")
