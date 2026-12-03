# 1.2 LoRA, QLoRA and efficient fine tuning
# Example "lowrank" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# LoRA in numbers: W stays frozen, the change is B @ A with a small rank r
import numpy as np

rng = np.random.default_rng(0)
d, r = 8, 2
W = rng.normal(size=(d, d))             # frozen pretrained weights
A = rng.normal(size=(r, d)) * 0.1       # small random start
B = np.zeros((d, r))                    # zero start, so B @ A adds nothing at first
x = rng.normal(size=d)

print("change at start:", np.abs(B @ A @ x).max())
B[:, 0] = 0.5                           # pretend training has updated B
y = W @ x + B @ A @ x                   # the adapted layer
print("trained numbers:", A.size + B.size, "instead of", W.size)
print("rank of the change:", np.linalg.matrix_rank(B @ A))
W_merged = W + B @ A                    # merge for serving: no extra cost at run time
print("merged gives same output:", np.allclose(W_merged @ x, y))
