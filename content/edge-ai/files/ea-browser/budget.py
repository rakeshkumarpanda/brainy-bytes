# 2.2 AI in the web browser: ONNX Runtime Web, WebGPU and WebNN
# Example "budget" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A browser AI budget: how long the first visit waits, and how much a returning visitor saves with a cache
def first_visit(model_mb, runtime_mb, mbps):
    total_mb = model_mb + runtime_mb
    return total_mb * 8 / mbps                     # megabits divided by megabits per second

for name, model_mb in [("digits demo (10 KB)", 0.01), ("small vision model", 14), ("1B language model at 4 bits", 700)]:
    for mbps in [10, 100]:
        t = first_visit(model_mb, 15, mbps)
        print(f"{name:28s} at {mbps:3d} Mbit/s: first visit {t:7.1f} s, later visits read from the cache")
