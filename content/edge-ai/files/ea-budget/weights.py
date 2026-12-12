# 2.1 Latency, memory and energy budgets: will it fit?
# Example "weights" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# How much memory do the weights of a model need? parameters x bits per weight / 8 bytes
models = {"MobileNet V2": 3.5e6, "BERT base": 110e6, "Llama 3.2 1B": 1.24e9, "a 4B phone LLM": 4e9, "a 70B model": 70e9}
for name, params in models.items():
    row = []
    for bits in (32, 16, 8, 4):
        gb = params * bits / 8 / 1e9
        row.append(f"{bits:2d} bit {gb:8.3f} GB")
    print(f"{name:15s}", "   ".join(row))
