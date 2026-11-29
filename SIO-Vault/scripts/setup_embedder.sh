#!/bin/sh
# Install the vault's optional embedder (R-VAULT-027): build vg-embed and fetch the pinned model.
#
#   scripts/setup_embedder.sh [--prefix ~/.specitout] [--model arctic|bge-small] [--skip-build] [--skip-model]
#                             [--reranker]
#
# --model arctic (default from SIO-Vault 0.13) fetches Snowflake/snowflake-arctic-embed-m-v1.5 (Apache-2.0,
#   109M, 768 dimensions, 436 MB); --model bge-small fetches BAAI/bge-small-en-v1.5 (MIT, 33M, 384), the
#   0.12 model. arctic + enrichment keys was x2 in the 2026-11-28 efficacy analysis (answer in top 3 on real
#   queries 72.5 -> 77.7). The client uses arctic once it is installed, bge-small until then.
# --reranker also fetches cross-encoder/ms-marco-MiniLM-L6-v2 (Apache-2.0, 22M, pinned) for the opt-in
# rerank stage (VG_RERANK=1 or `reranker.enabled` in the configuration); vg-embed runs it ("op":"rerank").
#
# macOS: vg-embed is built from native/vg-embed/main.swift (swiftc, Accelerate, SQLite3 — OS only).
# Linux: the Python embedder (native/vg-embed-py) needs onnxruntime and numpy in its own venv;
#        this script creates it at <prefix>/embed-venv and installs a vg-embed launcher.
# Models are fetched at a pinned revision; every file is checked by SHA-256.
# Afterwards: `sio-vault vectors build` for the initial load (arctic: about 11 minutes on an M1 Max for
# ~2,600 notes with keys), then `sio-vault vectors sync` (also run at session start) keeps it current.
set -eu
PREFIX="$HOME/.specitout"; BUILD=1; MODEL=1; RERANKER=0; WHICH=arctic
while [ $# -gt 0 ]; do
  case "$1" in
    --prefix) PREFIX="$2"; shift ;;
    --model) WHICH="$2"; shift ;;
    --skip-build) BUILD=0 ;;
    --skip-model) MODEL=0 ;;
    --reranker) RERANKER=1 ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
  shift
done
ROOT=$(cd "$(dirname "$0")/.." && pwd)
case "$WHICH" in
  arctic)
    REV=e58a8f756156a1293d763f17e3aae643474e9b8a
    URL="https://huggingface.co/Snowflake/snowflake-arctic-embed-m-v1.5/resolve/$REV"
    DIR="$PREFIX/models/snowflake-arctic-embed-m-v1.5" ;;
  bge-small)
    REV=5c38ec7c405ec4b44b94cc5a9bb96e735b38267a
    URL="https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/$REV"
    DIR="$PREFIX/models/bge-small-en-v1.5" ;;
  *) echo "unknown model $WHICH (arctic, bge-small)" >&2; exit 2 ;;
esac
mkdir -p "$PREFIX/bin" "$DIR"

fetch() {  # file sha256
  f="$DIR/$1"
  if [ -f "$f" ] && [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$2" ]; then return 0; fi
  echo "fetching $1" >&2
  curl -fsSL -o "$f.part" "$URL/$1"
  got=$(shasum -a 256 "$f.part" | cut -d' ' -f1)
  [ "$got" = "$2" ] || { rm -f "$f.part"; echo "checksum mismatch for $1: $got" >&2; exit 1; }
  mv "$f.part" "$f"
}

OS=$(uname -s)
if [ $MODEL = 1 ] && [ "$WHICH" = arctic ]; then
  fetch config.json d2dddc06af0aeeb7fd3289a3dee1ac76dce0c3df2467cadd26f5f731f8d7919b
  fetch vocab.txt 07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3
  fetch tokenizer_config.json 0e83e9d7206b3ade43f8f2aeef523cf5d5b4a25b67af21b273de21972c0f58b7
  if [ "$OS" = Darwin ]; then
    fetch model.safetensors 463d27a3e88a748997316367c419bbdab4d809300a5f24b9b19ba9b2dc08ffdd
  else
    # vg-embed-py reads <model>/model.onnx
    (URL="$URL/onnx"; fetch model.onnx bc6f7662487a0796e6f86229c8e5c3ab2f7059e08e0bb2f524125273f72171c4)
  fi
  printf '%s apache-2.0\n' "$REV" > "$DIR/REVISION"
elif [ $MODEL = 1 ]; then
  fetch config.json 094f8e891b932f2000c92cfc663bac4c62069f5d8af5b5278c4306aef3084750
  fetch vocab.txt 07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3
  if [ "$OS" = Darwin ]; then
    fetch model.safetensors 3c9f31665447c8911517620762200d2245a2518d6e7208acc78cd9db317e21ad
  else
    mkdir -p "$DIR/onnx"
    curl -fsSL -o "$DIR/model.onnx" "$URL/onnx/model.onnx"
  fi
fi

if [ $RERANKER = 1 ]; then
  RDIR="$PREFIX/models/ms-marco-MiniLM-L6-v2"
  RURL="https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/resolve/233902d25c440f23af6f7d6e94d2946bac0bee0a"
  mkdir -p "$RDIR"
  rfetch() {  # file sha256
    f="$RDIR/$1"
    if [ -f "$f" ] && [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$2" ]; then return 0; fi
    echo "fetching reranker $1" >&2
    curl -fsSL -o "$f.part" "$RURL/$1"
    got=$(shasum -a 256 "$f.part" | cut -d' ' -f1)
    [ "$got" = "$2" ] || { rm -f "$f.part"; echo "checksum mismatch for $1: $got" >&2; exit 1; }
    mv "$f.part" "$f"
  }
  rfetch config.json 380e02c93f431831be65d99a4e7e5f67c133985bf2e77d9d4eba46847190bacc
  rfetch vocab.txt 07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3
  rfetch model.safetensors 821d1aa69520101d6e0737f78a042ae25b19e5cb9160701909d10434f4aeb0ae
fi

if [ $BUILD = 1 ]; then
  if [ "$OS" = Darwin ]; then
    command -v swiftc >/dev/null || { echo "swiftc not found: install the Xcode command line tools (xcode-select --install)" >&2; exit 1; }
    swiftc -O -Xcc -DACCELERATE_NEW_LAPACK -framework Accelerate -lsqlite3 \
      "$ROOT/native/vg-embed/main.swift" -o "$PREFIX/bin/vg-embed"
  else
    python3 -m venv "$PREFIX/embed-venv"
    "$PREFIX/embed-venv/bin/pip" install -q 'onnxruntime>=1.19,<2' 'numpy>=1.26,<3'
    cp "$ROOT/native/vg-embed-py/vg_embed.py" "$PREFIX/bin/vg_embed.py"
    printf '#!/bin/sh\nexec "%s/embed-venv/bin/python" -I "%s/bin/vg_embed.py" "$@"\n' "$PREFIX" "$PREFIX" > "$PREFIX/bin/vg-embed"
    chmod +x "$PREFIX/bin/vg-embed"
  fi
fi
"$PREFIX/bin/vg-embed" --model "$DIR" --info
echo "embedder ready: $PREFIX/bin/vg-embed ($WHICH) — next: sio-vault vectors build" >&2
