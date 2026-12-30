#!/usr/bin/env python3
"""Offline smoke tests for this repository. Uses disposable synthetic samples.
Run: python3 tools/verify.py --only flow --workdir YOUR_EXISTING_DIRECTORY
Python 3.9+. Offline by default. Only --setup-ffmpeg fetches a pinned package.
Exit codes: 0 all selected checks passed, 1 failure, 2 missing prerequisite or invalid arguments.
"""
import argparse
from functools import partial
import hashlib
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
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
FF = None
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", NO_PROXY="127.0.0.1,localhost",
           no_proxy="127.0.0.1,localhost")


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


def photo_check(folder, skill):
    """Exercise the offline studio on a disposable box and bent cable, never a user's photo."""
    node = executable("node")
    if not node:
        print("Single-photo test unavailable (Node.js missing). Flow tools still work.")
        return
    tool = skill / "photo_studio.mjs"
    raw = folder / "接口 test.png"
    run(FF, "-v", "error", "-f", "lavfi", "-i",
        "color=0x7C8084:s=640x480,drawbox=x=64:y=144:w=192:h=192:color=0x234599:t=fill",
        "-frames:v", "1", "-threads", "1", raw)
    shape = dict(product="Geometry check", uncertain=["rear"], parts=[
        dict(name="plug", axis="x", shape="box", depth=0.4, rows=[[100,300,700],[400,300,700]]),
        dict(name="cord", shape="tube", path=[[400,500,27],[600,500,27],[720,550,27],[900,700,27]])])
    spec = folder / "shape.json"
    spec.write_text(json.dumps(shape), encoding="utf-8")
    out = folder / "模型 check"
    command = [node, tool, raw, "--ffmpeg", FF, "--spec", spec, "--out", out, "--no-text"]
    run(*command)
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    model = (out / "product.glb").read_bytes()
    need(model[:4] == b"glTF" and int.from_bytes(model[8:12], "little") == len(model), "Invalid model")
    need(report["video"]["frames"] == 450 and report["video"]["decoded"] and report["triangles"] > 0,
         "Incomplete photo render")
    for filename in ("product.glb", "white.png", "review.jpg", "showcase.mp4"):
        need(hashlib.sha256((out / filename).read_bytes()).hexdigest() == report["sha256"][filename],
             "Mismatched photo export")
    run(*command, negative=True)
    shape["source_sha256"] = "0" * 64
    spec.write_text(json.dumps(shape), encoding="utf-8")
    run(node, tool, raw, "--ffmpeg", FF, "--spec", spec, "--out", folder / "wrong", negative=True)
    need(not (folder / "wrong" / "product.glb").exists(), "Accepted different photo")


def media(folder):
    # Single-file users and ZIP users must receive the same renderer.
    skill = BASE.parent / "flow-product-video"
    if not (skill / "SKILL.md").is_file():
        skill = BASE.parent  # Standalone ZIP: SKILL.md and tools/ are siblings.
    photo_check(folder, skill)
    guide = (skill / "SKILL.md").read_text(encoding="utf-8")
    embedded = guide.split("```python\n")[1].split("```")[0]
    need(embedded == (BASE/"render.py").read_text(encoding="utf-8"), "Guide/renderer versions differ")
    run(PY, "-B", skill / "prepare_upload.py", "--self-test")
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
        "sine=frequency=440:sample_rate=48000:duration=2", project/"final-audio.wav")
    path = project/"plan.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    script("render", project, "--expect-frames", "60", "--require-audio")
    dest, = project.glob("render-*")
    report = json.loads((dest/"report.json").read_text(encoding="utf-8"))
    clip = dest/"review.mp4"
    need(report["frames"] == 60 and report["audio_status"] == "non_silent" and not report["alerts"] and (dest/"overview.jpg").stat().st_size and
         hashlib.sha256(clip.read_bytes()).hexdigest() == report["sha256"], "Render mismatch")
    run(FF, "-v", "error", "-xerror", "-i", clip, "-map", "0:v", "-map", "0:a", "-f", "null", "-")
    script("render", project, "--expect-frames", "450", negative=True)
    plan["audio"] = None
    path.write_text(json.dumps(plan), encoding="utf-8")
    script("render", project, "--require-audio", negative=True)
    plan["shots"][0]["frames"] = 31
    path.write_text(json.dumps(plan), encoding="utf-8")
    script("render", project, negative=True)
    need(len(list(project.glob("render-*/review.mp4"))) == 1, "Unexpected output for invalid plan")
    plan = dict(audio="silent.wav", shots=[dict(file="01.mp4", frames=12)])
    run(FF, "-v", "error", "-nostdin", "-n", "-f", "lavfi", "-i",
        "anullsrc=r=48000:cl=stereo:d=1", project/"silent.wav")
    path.write_text(json.dumps(plan), encoding="utf-8")
    script("render", project, "--require-audio", negative=True)
    reports = [json.loads(p.read_text(encoding="utf-8")) for p in project.glob("render-*/report.json")]
    need(any(r["audio_status"] == "silent" for r in reports), "Missing silent-track detection")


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


# Published wheel hashes from PyPI. Pip picks the platform, no source builds.
WHEELS = {
    "0.6.0": [
        "9d2baaf867088508d4a3458e61eeb30e945c4ad8016025545f66c4b5aaef0a61",
        "b1ae3173414b5fc5f538a726c4e48ea97edc0d2cdc11f103afee655c463fa742",
        "1d47bebd83d2c5fc770720d211855f208af8a596c82d17730aa51e815cdee6dc",
        "c7e46fcec401dd990405049d2e2f475e2b397779df2519b544b8aab515195282",
        "196faa79366b4a82f95c0f4053191d2013f4714a715780f0ad2a68ff37483cc2",
        "02fa47c83703c37df6bfe4896aab339013f62bf02c5ebf2dce6da56af04ffc0a"
    ],
    "0.8.2": [
        "f9cbd6416cf0238f0e94167d91b3326b22d4588eeae1fd788c2e7cac9fc0c7c5",
        "113f7c0b6ea4bbc67005ddb0d8b63ed27a35b01c13c79ea9c459442f627aa4f3",
        "adc2265a001ea60b92b11898c01e47a4d1f3ff8443d7d5992c8e907dbfe8da92",
        "4749aa8d7c46c0c194373e97d0dba0b8cee66cd1c4fcea84a91ac37d46f79dc1",
        "e969f58f6aff16028943ee3185728a689cb9b74f7d7a43156a7d94318c1ed2cd",
        "c5d528e1daa9c17c71d7a600c31e1a0983ca739a20dd014159b2b7431b0b1ea7",
        "bfff5584740caa1e84375f53d3e7dc2dd12051d5c56e3bc3611c76c6e2300c76"
    ]
}


def setup_ffmpeg(work):
    version = "0.8.2" if sys.version_info >= (3, 10) else "0.6.0"
    dest = work / ("flow-ffmpeg-" + version)
    need(not dest.exists() and not dest.is_symlink(),
         "Destination exists. Reuse a verified executable with --ffmpeg or choose a new workdir.")
    with tempfile.TemporaryDirectory(dir=work) as staging:
        scratch = Path(staging)
        spec = scratch / "requirements.txt"
        spec.write_text("imageio-ffmpeg==" + version + "".join(
            " --hash=sha256:" + h for h in WHEELS[version]) + "\n", encoding="ascii")
        target = scratch / "package"
        # Keep the wheel and pip temporary files out of the user's global environment.
        env = dict(os.environ, TMPDIR=str(scratch), TMP=str(scratch), TEMP=str(scratch))
        cmd = [PY, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "install",
               "--index-url", "https://pypi.org/simple", "--no-input", "--no-cache-dir",
               "--only-binary=:all:", "--no-deps", "--require-hashes", "--no-compile",
               "--target", str(target), "-r", str(spec)]
        subprocess.run(cmd, check=True, cwd=scratch, env=env, timeout=300)
        binaries = [f for f in (target/"imageio_ffmpeg/binaries").glob("ffmpeg-*") if f.is_file()]
        need(len(binaries) == 1, "No unique FFmpeg in platform wheel")
        # Preserve the whole distribution including attribution and license files.
        exe = binaries[0].with_name("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
        need(not exe.exists(), "Existing FFmpeg in package")
        binaries[0].rename(exe)
        need(shutil.which(str(exe)), "FFmpeg is not executable on the chosen volume")
        relative = exe.relative_to(target)
        need(not dest.exists() and not dest.is_symlink(), "Destination changed during setup")
        target.rename(dest)
    return str(dest / relative)


def executable(value):
    item = shutil.which(value)
    return str(Path(item).resolve()) if item else None


def flow_encoder():
    """Check PATH and a short list of local installations, never scan home or downloads."""
    paths = [executable("ffmpeg")]
    if sys.platform == "darwin":
        paths += ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/opt/local/bin/ffmpeg"]
        # An app may ship extra, unrelated binaries. Only allow the known FFmpeg build.
        tools = Path("/Applications/Hermes Agent.app/Contents/Resources/agent-payload/tools")
        candidate = tools / "ffmpeg-9.0.1-darwin-arm64/ffmpeg"
        try:
            if (candidate.is_file() and candidate.resolve() == candidate
                    and candidate.stat().st_size == 66335104):
                checksum = hashlib.sha256()
                with candidate.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        checksum.update(chunk)
                if checksum.hexdigest() == "35e40cd578d7e7bb10e3b167df3cae169a39039a52c2227249067ec78e55b050":
                    paths.append(str(candidate))
        except OSError:
            pass
    elif os.name == "nt":
        if os.environ.get("ProgramFiles"):
            paths.append(str(Path(os.environ["ProgramFiles"]) / "FFmpeg/bin/ffmpeg.exe"))
    else:
        paths += ["/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg"]
    for path in dict.fromkeys(paths):
        item = executable(path) if path else None
        if not item:
            continue
        try:
            encoders = run(item, "-hide_banner", "-encoders")
            filters = run(item, "-hide_banner", "-filters")
            if (all(re.search(r"\s" + key + r"\s", encoders) for key in ("libx264", "aac"))
                    and re.search(r"\sass\s+V->V", filters)):
                return item
        except (ValueError, OSError, subprocess.SubprocessError):
            pass
    return None


def check_guides():
    slugs = ("flow-product-video website-builder motionsites-web-builder motion-site-studio "
             "cinematic-scroll-websites walk-in github-daily-digest video-downloader "
             "work-session-closeout orchestration orca-cli").split()
    root = BASE.parent
    index = (root / "README.md").read_text(encoding="utf-8")
    for slug in slugs:
        text = (root / slug / "SKILL.md").read_text(encoding="utf-8")
        need(text.startswith("---\nname: " + slug + "\ndescription: ") and
             "\n---\n" in text and text.count("```") % 2 == 0, "Invalid guide " + slug)
        need("/" + slug + "/SKILL.md" in index, "Missing entry " + slug)
        raw = "https://raw.githubusercontent.com/ainooo9/claude-skills/master/"
        archive = "https://github.com/ainooo9/claude-skills/archive/refs/heads/master.zip"
        links = re.findall(r"\]\((https://[^)\s]+)\)", text)
        targets = [url[len(raw):].split("#")[0] for url in links if url.startswith(raw)]
        need(targets or archive in links, "Missing standalone tools link in " + slug)
        for target in targets:
            parts = target.split("/")
            need(all(part not in ("", ".", "..") for part in parts)
                 and (root / target).is_file(), f"Missing companion file in {slug}: {target}")


def main():
    global FF
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--only", choices=["all", "flow", "site", "motion", "download", "daily", "guides", "pages", "orca"],
                     default="all", help="Check only the requested task. No unrelated dependencies.")
    cli.add_argument("--workdir", type=Path, help="Existing writable scratch directory, e.g. on your SSD")
    cli.add_argument("--strict", action="store_true", help="Compatibility option. Checks are now strict by default.")
    cli.add_argument("--orca", type=Path, help="Verified Orca developer CLI for local status only")
    cli.add_argument("--yt-dlp", help="Path to a trusted yt-dlp executable")
    ff = cli.add_mutually_exclusive_group()
    ff.add_argument("--ffmpeg", help="Path to a trusted FFmpeg executable")
    ff.add_argument("--setup-ffmpeg", action="store_true",
                    help="With consent, fetch pinned imageio-ffmpeg into a NEW directory under --workdir")
    opt = cli.parse_args()
    if sys.version_info < (3, 9):
        cli.error("Python 3.9+ required")
    if opt.only == "orca" and not opt.orca:
        cli.error("Use --orca with a verified absolute path to the Orca developer CLI")
    if opt.orca and opt.only not in ("all", "orca"):
        cli.error("--orca may be combined only with all or orca")
    if opt.workdir is not None:
        opt.workdir = opt.workdir.expanduser().resolve()
        if not opt.workdir.is_dir():
            cli.error("Choose an existing workdir. Check that your external drive is mounted.")
    if opt.setup_ffmpeg:
        if not opt.workdir or opt.only not in ("flow", "motion", "download", "all"):
            cli.error("--setup-ffmpeg needs --workdir and a media task")
        try:
            FF = setup_ffmpeg(opt.workdir)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print("FFmpeg setup failed. Check pip, network, platform and disk. Or pass --ffmpeg.", error)
            return 1
    elif opt.only == "flow" and not (opt.ffmpeg or os.environ.get("FFMPEG")):
        FF = flow_encoder()
    else:
        FF = executable(opt.ffmpeg or os.environ.get("FFMPEG") or "ffmpeg")
    ytdlp = executable(opt.yt_dlp or os.environ.get("YT_DLP") or "yt-dlp")
    if FF:
        ENV["FFMPEG"] = FF
        if opt.only in ("all", "flow", "motion", "download"):
            print("FFMPEG=" + FF, flush=True)
    if ytdlp:
        ENV["YT_DLP"] = ytdlp
    def selected(group):
        return opt.only in ("all", group)
    jobs = []
    if selected("guides"):
        jobs.append(("11 guide entries and structure", check_guides, None))
    if selected("pages"):
        jobs.append(("HTML structure and offline links", pages, None))
    for group, names in [("flow", ["flow_prepare"]), ("site", ["catalog_import", "site_tools"]),
                         ("motion", ["motion_tools"]), ("daily", ["session_tools", "digest", "notes", "faq_tools"])]:
        if selected(group):
            for name in names:
                flag = "--selftest" if name in ("digest", "flow_prepare") else "selftest"
                jobs.append((name, partial(script, name, flag), None))
    if opt.orca:
        jobs.append(("Orca local status", partial(orca, opt.orca), None))
    with tempfile.TemporaryDirectory(prefix="tool-check-", dir=opt.workdir) as d:
        folder = Path(d).resolve()
        ENV.update(TMPDIR=str(folder), TEMP=str(folder), TMP=str(folder))
        if selected("flow"):
            jobs.append(("photo studio if Node present, frame staging, ZIP, audio cues, edit, decode", partial(media, folder),
                         None if FF else "ffmpeg"))
        if selected("download"):
            missing = [name for name, found in (("ffmpeg", FF), ("yt-dlp", ytdlp)) if not found]
            jobs.append(("loopback download", partial(downloader, folder), " + ".join(missing)))
        failed, skipped = [], []
        for name, test, missing in jobs:
            if missing:
                print("SKIP", name, "needs", missing)
                skipped.append(name)
                continue
            try:
                output = test()
                if isinstance(output, str) and any(row.startswith("SKIP") for row in output.splitlines()):
                    print("PARTIAL", name, output.strip())
                    skipped.append(name)
                    continue
                print("PASS", name)
            except Exception as error:
                failed.append(name)
                print("FAIL", name, str(error))
    print("PASS", len(jobs)-len(failed)-len(skipped), "SKIP", len(skipped), "FAIL", len(failed))
    if skipped:
        print("INCOMPLETE. Use --only for your task. Supply verified --ffmpeg or --yt-dlp paths as needed.")
    if selected("flow"):
        print("Local tests only. Check actual Flow access, project, uploads, downloads and budget separately.")
    return 1 if failed else 2 if skipped else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as error:
        sys.exit("Check available space and write access: " + str(error))
