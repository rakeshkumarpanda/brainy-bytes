# 3.1 AI PCs: NPUs, Windows ML and Apple silicon
# Example "unified" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Unified memory: does the model fit, and how fast can it be read?
def plan(name, mem_gb, bw_gbs, model_gb):
    fits = model_gb <= mem_gb * 0.7                       # leave room for the system and apps
    tps = bw_gbs / model_gb
    return f"{name:28s} model {model_gb:4.1f} GB: {'fits' if fits else 'too big'}, decode limit {tps:5.1f} tokens/s"

for args in [("laptop, 16 GB, 120 GB/s", 16, 120, 4.9), ("laptop, 16 GB, 120 GB/s", 16, 120, 16.0),
             ("Mac with 64 GB, 400 GB/s", 64, 400, 16.0), ("Mac with 64 GB, 400 GB/s", 64, 400, 40.0)]:
    print(plan(*args))
