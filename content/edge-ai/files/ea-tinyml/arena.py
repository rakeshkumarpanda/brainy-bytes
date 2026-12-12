# 2.1 TinyML: neural networks on microcontrollers
# Example "arena" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# How much RAM does a tiny network need while it runs? Only the tensors alive at the same time count
layers = [                      # (name, output shape) for a small keyword spotting network, int8 = 1 byte each
    ("input (49 x 10 features)", (49, 10, 1)),
    ("conv 1", (25, 5, 64)),
    ("depthwise separable 1", (25, 5, 64)),
    ("depthwise separable 2", (25, 5, 64)),
    ("average pool", (1, 1, 64)),
    ("fully connected", (12,)),
]

def size(shape):
    n = 1
    for d in shape:
        n *= d
    return n

peak = 0
for (a, sa), (b, sb) in zip(layers, layers[1:]):
    live = size(sa) + size(sb)                       # a layer needs its input and its output at once
    peak = max(peak, live)
    print(f"{b:24s} in {size(sa):5d} B + out {size(sb):5d} B = {live:5d} B")
print(f"peak activation memory: {peak} bytes = {peak / 1024:.1f} KB of RAM")
