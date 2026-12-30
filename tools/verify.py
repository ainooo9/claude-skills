#!/usr/bin/env python3
"""Offline smoke tests for this repository. Uses disposable synthetic samples.
Run: python3 tools/verify.py [--strict] [--orca PATH_TO_VERIFIED_ORCA]
Requires Python 3.9+. Nothing is installed. Optional tools must be on PATH.
"""
import argparse
from functools import partial
import hashlib
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile

BASE = Path(__file__).resolve().parent
DL = BASE.parent / "video-downloader" / "scripts" / "download_video.py"
PAGES = "copy_check sku_batches contact_sheet photo_brief site_brief web_check shop_check".split()
PY = sys.executable
FF = shutil.which("ffmpeg")
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", NO_PROXY="127.0.0.1,localhost",
           no_proxy="127.0.0.1,localhost")
if FF:
    ENV["FFMPEG"] = FF


def need(test, why):
    if not test:
        raise ValueError(why)


def run(*args, negative=False, quiet=False):
    result = subprocess.run([str(v) for v in args], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            stdin=subprocess.DEVNULL, timeout=180, env=ENV, cwd=BASE.parent)
    if (result.returncode == 0) == negative:
        message = "Unexpected exit " + str(result.returncode)
        if not quiet:
            message += " " + result.stderr.decode("utf-8", "replace")[-350:]
        raise ValueError(message)
    return result.stdout.decode("utf-8", "replace")


def script(name, *args, **kwargs):
    return run(PY, "-B", BASE / (name + ".py"), *args, **kwargs)


class CheckPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.seen = set()
        self.headings = 0

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if "id" in props:
            need(props["id"] not in self.seen, "Duplicate HTML id")
            self.seen.add(props["id"])
        if tag == "h1":
            self.headings += 1
        if "src" in props:
            need(not props["src"] or props["src"].startswith("data:"), "External src")


def pages():
    landing = (BASE/"index.html").read_text(encoding="utf-8")
    for page in PAGES:
        name = page + ".html"
        need('href="' + name + '"' in landing, "Missing link " + name)
        text = (BASE / name).read_text(encoding="utf-8")
        parser = CheckPage()
        parser.feed(text)
        parser.close()
        need(parser.headings == 1 and "connect-src 'none'" in text, "Review " + name)


def sample(dest, flip=False):
    run(FF, "-v", "error", "-nostdin", "-n", "-f", "lavfi", "-i",
        "testsrc2=size=180x320:rate=30:duration=1", "-f", "lavfi", "-i",
        "anullsrc=r=48000:cl=stereo:d=1", "-vf", "hflip" if flip else "null",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", dest)


def media(folder):
    run(PY, "-B", BASE.parent / "flow-product-video/prepare_upload.py", "--self-test")
    for name in ("flow_import", "beat_check"):
        script(name, "--selftest")
    first, second = folder/"first.mp4", folder/"second.mp4"
    sample(first)
    sample(second, True)
    src = folder/"clips.zip"
    with zipfile.ZipFile(src, "x") as z:
        z.write(second, "02.mp4")
        z.write(first, "01.mp4")
        z.write(first, "03.mp4")
    script("flow_import", src, "--out", folder)
    project, = folder.glob("Flow-Import-*")
    info = json.loads((project/"manifest.json").read_text(encoding="utf-8"))
    need(len(info["duplicates"]) == 1 and info["final"]["frames"] == 60, "ZIP mismatch")
    plan = dict(audio="final-audio.wav", shots=[dict(file="01.mp4", frames=30, title="First"),
                                              dict(file="02.mp4", frames=30, sub="Second")])
    run(FF, "-v", "error", "-nostdin", "-n", "-f", "lavfi", "-i",
        "anullsrc=r=48000:cl=stereo:d=2", project/"final-audio.wav")
    path = project/"plan.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    script("render", project)
    dest, = project.glob("render-*")
    report = json.loads((dest/"report.json").read_text(encoding="utf-8"))
    clip = dest/"review.mp4"
    need(report["frames"] == 60 and not report["alerts"] and (dest/"overview.jpg").stat().st_size and
         hashlib.sha256(clip.read_bytes()).hexdigest() == report["sha256"], "Render mismatch")
    run(FF, "-v", "error", "-xerror", "-i", clip, "-map", "0:v", "-map", "0:a", "-f", "null", "-")
    plan["shots"][0]["frames"] = 31
    path.write_text(json.dumps(plan), encoding="utf-8")
    script("render", project, negative=True)
    need(len(list(project.glob("render-*/review.mp4"))) == 1, "Unexpected output for short clip")


class Fixture(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def downloader(folder):
    source = folder/"input"
    source.mkdir()
    sample(source/"fixture.mp4")
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Fixture, directory=str(source))) as http:
        worker = threading.Thread(target=http.serve_forever, daemon=True)
        worker.start()
        try:
            url = "http://127.0.0.1:%d/fixture.mp4" % http.server_port
            run(PY, DL, "--list-formats", url)
            run(PY, DL, "-o", folder/"output", url)
        finally:
            http.shutdown()
            worker.join()
    result, = (folder/"output").glob("*/*.mp4")
    run(FF, "-v", "error", "-xerror", "-i", result, "-f", "null", "-")


def orca(path):
    need(path.is_absolute() and path.is_file(), "Supply the path to your verified Orca CLI")
    obj = json.loads(run(path, "status", "--environment", "local", "--json", quiet=True))
    need(obj.get("ok") is True and "runtime" in obj.get("result", {}), "Orca local status unavailable")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--strict", action="store_true", help="Fail for missing video or download dependencies")
    cli.add_argument("--orca", type=Path, help="Optional, verified Orca developer CLI, local status only")
    opt = cli.parse_args()
    if sys.version_info < (3, 9):
        cli.error("Python 3.9+ required")
    jobs = [("HTML structure and offline links", pages, None)]
    for name in ("flow_prepare", "session_tools", "catalog_import", "site_tools",
                 "motion_tools", "digest", "notes", "faq_tools"):
        flag = "--selftest" if name in ("digest", "flow_prepare") else "selftest"
        jobs.append((name, partial(script, name, flag), None))
    if opt.orca:
        jobs.append(("Orca local status", partial(orca, opt.orca), None))
    with tempfile.TemporaryDirectory(prefix="tool-check-") as d:
        folder = Path(d).resolve()
        jobs.extend([("frame staging, ZIP, audio cues, edit, decode", partial(media, folder), None if FF else "ffmpeg"),
                     ("loopback download", partial(downloader, folder),
                      "ffmpeg" if not FF else None if shutil.which("yt-dlp") else "yt-dlp")])
        failed, skipped = [], []
        for name, test, missing in jobs:
            if missing:
                print("SKIP", name, "needs", missing)
                skipped.append(name)
                continue
            try:
                test()
                print("PASS", name)
            except Exception as error:
                failed.append(name)
                print("FAIL", name, str(error))
    print("PASS", len(jobs)-len(failed)-len(skipped), "SKIP", len(skipped), "FAIL", len(failed))
    return int(bool(failed or (opt.strict and skipped)))


if __name__ == "__main__":
    sys.exit(main())
