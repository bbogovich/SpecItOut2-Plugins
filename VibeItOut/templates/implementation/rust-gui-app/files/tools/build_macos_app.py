#!/usr/bin/env python3
"""Build an ad-hoc-signed macOS .app bundle from the release binary. Standard library only.

    python3 tools/build_macos_app.py [--skip-build] [--out dist]

Runs `cargo build --release --locked`, lays out dist/{{name}}.app (Contents/MacOS, Contents/Resources,
Info.plist), copies assets/ (if present) into Resources, and signs it ad hoc (`codesign -s -`), which
is enough to run locally. Distribution needs a Developer ID signature, the hardened runtime and
notarization instead (policy impl-macos).
"""
import argparse
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_NAME = "{{name}}"
BINARY = "{{lower}}"
BUNDLE_ID = "{{bundle}}"


def version() -> str:
    for line in (ROOT / "Cargo.toml").read_text().splitlines():
        if line.startswith("version"):
            return line.split("=", 1)[1].strip().strip('"')
    return "0.1.0"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--out", default="dist")
    a = ap.parse_args()
    if sys.platform != "darwin":
        print("macOS only", file=sys.stderr)
        return 2
    if not a.skip_build:
        subprocess.run(["cargo", "build", "--release", "--locked"], cwd=ROOT, check=True)
    app = ROOT / a.out / f"{APP_NAME}.app"
    if app.exists():
        shutil.rmtree(app)
    macos, res = app / "Contents" / "MacOS", app / "Contents" / "Resources"
    macos.mkdir(parents=True)
    res.mkdir(parents=True)
    shutil.copy2(ROOT / "target" / "release" / BINARY, macos / BINARY)
    if (ROOT / "assets").is_dir():
        shutil.copytree(ROOT / "assets", res / "assets")
    info = {
        "CFBundleName": APP_NAME, "CFBundleDisplayName": APP_NAME, "CFBundleIdentifier": BUNDLE_ID,
        "CFBundleExecutable": BINARY, "CFBundlePackageType": "APPL", "CFBundleVersion": version(),
        "CFBundleShortVersionString": version(), "LSMinimumSystemVersion": "12.0",
        "NSHighResolutionCapable": True,
    }
    with open(app / "Contents" / "Info.plist", "wb") as f:
        plistlib.dump(info, f)
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(app)], check=True)
    print(app)
    return 0


if __name__ == "__main__":
    sys.exit(main())
