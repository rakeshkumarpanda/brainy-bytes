# 1.2 Small language models: big ideas in a few billion parameters
# Example "pick" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Pick the biggest small language model that fits a memory budget at 4 bits, with room for the KV cache
catalog = [("SmolLM2 360M", 0.36), ("Qwen3 0.6B", 0.6), ("Gemma 3 1B", 1.0), ("Llama 3.2 1B", 1.24),
           ("Qwen3 1.7B", 1.7), ("Llama 3.2 3B", 3.2), ("Phi-4-mini 3.8B", 3.8)]

def pick(budget_mb, bits=4, extra_mb=400):
    best = None
    for name, b in catalog:
        need = b * 1e9 * bits / 8 / 1e6 + extra_mb
        if need <= budget_mb:
            best = (name, round(need))
    return best

for budget in (800, 1500, 2500, 4000):
    print(f"budget {budget} MB ->", pick(budget))
