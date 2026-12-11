# 2.1 LLM quantisation: groups, GPTQ, AWQ and GGUF
# Example "group" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Group wise int4 quantisation: one scale per group of weights. Smaller groups fence off outliers.
import numpy as np

rng = np.random.default_rng(0)
w = rng.normal(0, 0.02, 256)
w[[17, 140]] = [0.35, -0.30]                           # two outlier weights, as LLMs often have

def int4_groups(w, g):
    out = np.empty_like(w)
    for i in range(0, len(w), g):
        blk = w[i:i + g]
        s = np.abs(blk).max() / 7                      # symmetric 4 bit: levels -7 to 7
        out[i:i + g] = np.clip(np.round(blk / s), -7, 7) * s
    return out

for g in (256, 128, 64, 32):
    err = np.abs(w - int4_groups(w, g)).mean()
    bpw = 4 + 16 / g                                   # a float16 scale per group costs extra bits
    print(f"group {g:3d}: mean error {err:.5f}   bits per weight {bpw:.3f}")
