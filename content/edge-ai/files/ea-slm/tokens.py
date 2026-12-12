# 1.2 Small language models: big ideas in a few billion parameters
# Example "tokens" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Chinchilla says about 20 training tokens per parameter is compute optimal. Small models go far beyond it.
models = {"Chinchilla 70B (2022)": (70e9, 1.4e12), "Llama 3.2 1B (2024)": (1.24e9, 9e12),
          "SmolLM2 1.7B (2024)": (1.7e9, 11e12), "phi-3-mini 3.8B (2024)": (3.8e9, 3.3e12)}
for name, (params, tokens) in models.items():
    ratio = tokens / params
    print(f"{name:24s} {ratio:8.0f} tokens per parameter  ({ratio / 20:6.1f} x Chinchilla)")
print("Training longer costs more once, but every later inference is cheaper. For phones that trade is worth it.")
