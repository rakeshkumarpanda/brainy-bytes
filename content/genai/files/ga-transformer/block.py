# 2.1 The transformer inside an LLM: attention, blocks and the KV cache
# Example "block" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# One decoder block: attention, then a feed forward network, each with a residual connection and layer norm
import numpy as np

def layer_norm(x, eps=1e-5):
    return (x - x.mean(-1, keepdims=True)) / np.sqrt(x.var(-1, keepdims=True) + eps)

def attention(x):                       # stand in: average over the current and earlier tokens
    n = len(x)
    w = np.tril(np.ones((n, n))) / np.arange(1, n + 1)[:, None]
    return w @ x

def feed_forward(x, W1, W2):
    return np.maximum(0, x @ W1) @ W2   # widen, ReLU, narrow back

rng = np.random.default_rng(0)
d = 4
x = rng.normal(size=(3, d))
W1, W2 = rng.normal(size=(d, 4 * d)) * 0.5, rng.normal(size=(4 * d, d)) * 0.5
h = x + attention(layer_norm(x))        # residual: add the result to the input
y = h + feed_forward(layer_norm(h), W1, W2)
print("input shape", x.shape, "-> output shape", y.shape, "(same shape, so blocks can be stacked)")
