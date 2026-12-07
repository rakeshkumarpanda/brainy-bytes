# 2.3 Low rank, weight sharing and palettisation: the rest of the toolbox
# Example "lora" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Why LoRA adapters are tiny: a rank r update to a d x d layer has 2 d r numbers
d = 4096
for r in (4, 8, 16, 64):
    full = d * d
    lora = 2 * d * r
    print(f"rank {r:3d}: {lora:9,d} numbers instead of {full:,d}  ({lora / full:.2%})")
