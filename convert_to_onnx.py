#!/usr/bin/env python3
"""postcn/Jeju-Standard_Korean_Translator -> Q8 dynamic-quantized ONNX (Transformers.js layout).

Output (default ./model):
  config.json, generation_config.json, tokenizer.json, tokenizer_config.json,
  special_tokens_map.json, onnx/model_quantized.onnx

Usage:
  pip install "optimum[onnxruntime]" transformers sentencepiece torch onnx
  python convert_to_onnx.py [--source postcn/Jeju-Standard_Korean_Translator | local dir] [--out model]

The script verifies every file size and fails (exit 1) if the ONNX file is >= 100 MB
(plan target) or >= 100 MiB-ish GitHub hard limit (100 * 1024 * 1024 bytes).
"""
import argparse, os, shutil, sys, tempfile
from pathlib import Path

GITHUB_LIMIT = 100 * 1024 * 1024  # GitHub rejects single files > 100 MiB on normal git push
PLAN_TARGET = 100 * 1000 * 1000   # plan says "< 100MB"; check decimal MB too

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="postcn/Jeju-Standard_Korean_Translator")
    ap.add_argument("--out", default="model")
    ap.add_argument("--keep-tmp", action="store_true")
    a = ap.parse_args()

    from transformers import AutoTokenizer
    from optimum.onnxruntime import ORTModelForCausalLM, ORTQuantizer
    from optimum.onnxruntime.configuration import AutoQuantizationConfig

    out = Path(a.out).resolve()
    tmp = Path(tempfile.mkdtemp(prefix="jeju_onnx_"))
    fp32 = tmp / "fp32"
    try:
        print("[1/4] Exporting to ONNX (single decoder graph with KV cache)...")
        # use_cache=True -> single decoder graph that accepts past_key_values
        model = ORTModelForCausalLM.from_pretrained(a.source, export=True, use_cache=True)
        model.save_pretrained(fp32)
        tok = AutoTokenizer.from_pretrained(a.source)  # converts tokenizer.model -> fast tokenizer.json
        tok.save_pretrained(fp32)

        src_onnx = fp32 / "model.onnx"
        for cand in ("model.onnx", "decoder_model_merged.onnx"):
            if (fp32 / cand).exists():
                src_onnx = fp32 / cand
                break
        print("      graph:", src_onnx.name, src_onnx.stat().st_size, "bytes")

        print("[2/4] Dynamic int8 quantization (AutoQuantizationConfig.avx2(is_static=False))...")
        qdir = tmp / "q"
        quantizer = ORTQuantizer.from_pretrained(fp32, file_name=src_onnx.name)
        qconfig = AutoQuantizationConfig.avx2(is_static=False, per_channel=False)
        quantizer.quantize(save_dir=qdir, quantization_config=qconfig)
        qfile = next(qdir.glob("*.onnx"))

        print("[3/4] Writing Transformers.js layout to", out)
        if out.exists():
            shutil.rmtree(out)
        (out / "onnx").mkdir(parents=True)
        shutil.copy2(qfile, out / "onnx" / "model_quantized.onnx")
        for f in ("config.json", "generation_config.json", "tokenizer.json",
                  "tokenizer_config.json", "special_tokens_map.json"):
            if (fp32 / f).exists():
                shutil.copy2(fp32 / f, out / f)
    finally:
        if not a.keep_tmp:
            shutil.rmtree(tmp, ignore_errors=True)

    print("[4/4] Size verification")
    total, ok = 0, True
    for p in sorted(out.rglob("*")):
        if p.is_file():
            s = p.stat().st_size
            total += s
            print(f"  {s:>12,d} B  {s/1e6:8.2f} MB  {s/2**20:8.2f} MiB  {p.relative_to(out)}")
    print(f"  {total:>12,d} B  {total/1e6:8.2f} MB  {total/2**20:8.2f} MiB  TOTAL")
    big = out / "onnx" / "model_quantized.onnx"
    s = big.stat().st_size
    if s >= GITHUB_LIMIT:
        print("FAIL: model_quantized.onnx exceeds GitHub 100 MiB single-file limit"); ok = False
    if s >= PLAN_TARGET:
        print("FAIL: model_quantized.onnx is not < 100 MB (decimal) plan target"); ok = False
    print("RESULT:", "PASS (<100MB, plain git OK)" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
