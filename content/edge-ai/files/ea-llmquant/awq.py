# 2.1 LLM quantisation: groups, GPTQ, AWQ and GGUF
# Example "awq" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# The AWQ idea: scale up the few weight columns that meet large activations, so rounding hurts them less
import numpy as np

rng = np.random.default_rng(2)
W = rng.normal(0, 0.05, size=(8, 16))
x = rng.normal(0, 1, size=(500, 16))
x[:, 3] *= 20                                          # channel 3 carries large activations: its weights are salient

def q4(M):                                             # int4 per output row (per channel)
    s = np.abs(M).max(axis=1, keepdims=True) / 7
    return np.clip(np.round(M / s), -7, 7) * s

def err(Wq): return float(((x @ W.T - x @ Wq.T) ** 2).mean())

scale = np.ones(16); scale[3] = 4.0                    # AWQ searches this per channel scale from activation sizes
W_awq = q4(W * scale) / scale                          # scale weights up before rounding, divide back after
print("plain int4 output error:", round(err(q4(W)), 6))
print("AWQ style  output error:", round(err(W_awq), 6))
