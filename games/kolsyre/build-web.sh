#!/usr/bin/env bash
# Builds the browser version into games/dist/kolsyre/: open index.html from a
# local web server (e.g. `python3 -m http.server -d ../dist/kolsyre`), since
# browsers won't fetch the .wasm from a file:// URL.
set -euo pipefail
cd "$(dirname "$0")"
out=../dist/kolsyre

cargo build --release --target wasm32-unknown-unknown
rm -rf "$out"
mkdir -p "$out"
cp ../target/wasm32-unknown-unknown/release/kolsyre.wasm web/index.html "$out"/

# The JS half of miniquad must match its Rust half, so take it from the crate
# version Cargo.lock resolved rather than vendoring a copy that can drift.
miniquad_dir=$(cargo metadata --format-version 1 | python3 -c '
import json, os, sys
pkg = next(p for p in json.load(sys.stdin)["packages"] if p["name"] == "miniquad")
print(os.path.dirname(pkg["manifest_path"]))')
cp "$miniquad_dir/js/gl.js" "$out"/
cp -r assets "$out"/
echo "built $out ($(du -h "$out/kolsyre.wasm" | cut -f1) wasm)"
