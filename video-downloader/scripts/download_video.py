#!/usr/bin/env python3
"""Save one authorized public video via local yt-dlp. No installation or login."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


def public_url(value):
    try:
        parsed = urlsplit(value)
        if (parsed.scheme in ("http", "https") and parsed.hostname
                and parsed.username is None and not any(c.isspace() for c in value)):
            return value
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("Use one public HTTP(S) video URL without credentials")


def video_format(quality):
    if quality in ("best", "worst"):
        return f"{quality}video*+{quality}audio/{quality}/{quality}video"
    # A strict ceiling cannot be verified for a source with unknown height.
    limit = f"[height<={int(quality[:-1])}]"
    return f"bv*{limit}+ba/b{limit}/bv{limit}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", type=public_url)
    parser.add_argument("-o", "--output", type=Path, default=Path("downloads"),
                        help="Parent folder for a new subdirectory (default: ./downloads)")
    parser.add_argument("-q", "--quality", default="best",
                        choices=["best", "2160p", "1440p", "1080p", "720p", "480p", "360p", "worst"],
                        help="Select by source height. Does not resize video.")
    parser.add_argument("-f", "--format", default="mp4", choices=["mp4", "webm", "mkv"])
    parser.add_argument("-a", "--audio-only", action="store_true", help="Extract MP3 instead of video")
    parser.add_argument("--list-formats", action="store_true", help="Inspect only, without downloading")
    args = parser.parse_args()
    tool = shutil.which(os.environ.get("YT_DLP") or "yt-dlp")
    if not tool:
        parser.error("yt-dlp missing. See https://github.com/yt-dlp/yt-dlp#installation")
    cmd = [str(Path(tool).resolve()), "--ignore-config", "--no-plugin-dirs", "--no-playlist", "-I", "1",
           "--no-overwrites", "--socket-timeout", "20", "--retries", "2"]
    if args.list_formats:
        return subprocess.run(cmd + ["-F", "--", args.url]).returncode
    ff = shutil.which(os.environ.get("FFMPEG") or "ffmpeg")
    if not ff:
        parser.error("FFmpeg missing. Install it for merging and conversion, or use --list-formats.")
    cmd += ["--ffmpeg-location", str(Path(ff).resolve())]
    ext = "mp3" if args.audio_only else args.format
    if args.audio_only:
        cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0"]
    else:
        cmd += ["-f", video_format(args.quality), "--merge-output-format", ext, "--remux-video", ext]

    base = args.output.expanduser().resolve()
    base.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="video-", dir=str(base)))
    print("Directory:", dest, flush=True)
    # Isolate each attempt. A previous download can never count as a new success.
    cmd += ["--windows-filenames", "-o", "%(title).90s [%(id).60s].%(ext)s",
            "--print", "after_move:%(filepath)j", "--no-simulate", "--", args.url]
    proc = subprocess.run(cmd, cwd=dest, stdout=subprocess.PIPE)
    if proc.returncode:
        return proc.returncode
    paths = proc.stdout.splitlines()
    if len(paths) != 1:
        sys.exit("Expected one completed file. Check the output directory.")
    path = (dest / json.loads(paths[0])).resolve()
    if (path.parent != dest or not path.is_file() or not path.stat().st_size
            or path.suffix.lower() != "." + ext):
        sys.exit("No verified output in the requested format. Inspect the directory.")
    print(path, path.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        sys.exit(f"Download failed: {exc}")
