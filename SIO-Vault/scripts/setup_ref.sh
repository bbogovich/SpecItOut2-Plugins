#!/bin/sh
# Install sio-ref's PDF helper (macOS): build ref-pdf from native/ref-pdf/main.swift (swiftc, PDFKit — OS only).
#     setup_ref.sh [--prefix ~/.specitout]
# EPUBs need nothing beyond Python; without the helper, PDF-only titles are reported as failed at build.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PREFIX="$HOME/.specitout"
[ "$1" = "--prefix" ] && PREFIX="$2"
command -v swiftc >/dev/null || { echo "swiftc not found: install the Xcode command line tools (xcode-select --install)" >&2; exit 1; }
mkdir -p "$PREFIX/bin"
swiftc -O -framework PDFKit "$ROOT/native/ref-pdf/main.swift" -o "$PREFIX/bin/ref-pdf"
echo "ref-pdf ready: $PREFIX/bin/ref-pdf — next: sio-ref build" >&2
