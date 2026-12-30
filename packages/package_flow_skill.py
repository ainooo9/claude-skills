"""Build the standalone Flow skill from the public repository's canonical files.

Usage: python3 packages/package_flow_skill.py /path/to/flow-product-video.zip
"""
import argparse
import hashlib
from pathlib import Path
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parent.parent
SKILL = "flow-product-video"
# Explicit members keep local accounts, product media and unrelated tools out.
MEMBERS = {
    "SKILL.md": ROOT / SKILL / "SKILL.md",
    "photo_studio.mjs": ROOT / SKILL / "photo_studio.mjs",
    "prepare_upload.py": ROOT / SKILL / "prepare_upload.py",
    **{f"tools/{name}.py": ROOT / "tools" / f"{name}.py"
       for name in ("beat_check", "flow_import", "flow_prepare", "render", "verify")},
}


def build(output):
    if output.suffix.lower() != ".zip":
        raise ValueError("Choose a .zip output file")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as staging:
        archive = Path(staging) / "flow-product-video.zip"
        with zipfile.ZipFile(archive, "x") as bundle:
            for name, source in MEMBERS.items():
                if source.resolve() != source or not source.is_file():
                    raise ValueError(f"Missing or linked source: {name}")
                # Fixed date, LF and stored entries give identical bytes across OSes.
                entry = zipfile.ZipInfo(f"{SKILL}/{name}", (1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                bundle.writestr(entry, source.read_text(encoding="utf-8").encode("utf-8"))
        with zipfile.ZipFile(archive) as check:
            if check.testzip() is not None:
                raise ValueError("Archive readback failed")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        archive.replace(output)
        return digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination ZIP to create or update")
    args = parser.parse_args()
    try:
        print(build(args.output), args.output)
    except (ValueError, OSError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Cannot build standalone skill: {error}\n")
