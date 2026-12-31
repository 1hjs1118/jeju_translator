#!/usr/bin/env python3
"""Build vendor/inline-assets.js for file:// mode.

Chrome/Edge/Firefox block <script type="module"> imports, fetch() and WASM loading from file:// pages.
Classic <script src> tags DO work from file://, so the JS library, the ORT loader (.mjs) and the
WASM binary are wrapped as strings in one classic script. index.html turns them into Blob URLs.
Run again only if you update the files in vendor/.
"""
import base64, json
from pathlib import Path
v = Path(__file__).resolve().parent.parent / "vendor"
lib = (v / "transformers.min.js").read_text(encoding="utf-8")
mjs = (v / "ort-wasm-simd-threaded.mjs").read_text(encoding="utf-8")
wasm = base64.b64encode((v / "ort-wasm-simd-threaded.wasm").read_bytes()).decode()
out = v / "inline-assets.js"
out.write_text(
    "window.__JEJU_VENDOR=" + json.dumps({"lib": lib, "ortMjs": mjs, "wasmB64": wasm}) + ";\n",
    encoding="utf-8")
print(out, out.stat().st_size, "bytes")
