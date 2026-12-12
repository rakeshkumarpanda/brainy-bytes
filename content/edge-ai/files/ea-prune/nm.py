# 2.2 Pruning and sparsity: removing what the model does not need
# Example "nm" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# 2:4 structured sparsity: in every group of 4 weights keep the 2 largest. Hardware can skip the zeros.
import numpy as np

rng = np.random.default_rng(1)
w = np.round(rng.normal(0, 1, 12), 2)

def prune_2_4(w):
    out = w.copy()
    for i in range(0, len(w), 4):
        grp = np.abs(w[i:i + 4])
        drop = np.argsort(grp)[:2]                   # the 2 smallest in this group
        out[i + drop] = 0.0
    return out

print("weights:", w)
print("2:4    :", prune_2_4(w))
