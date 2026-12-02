# 2.1 Open models and running LLMs locally
# Example "mem" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Will it fit? Rough memory for model weights at different bit widths, plus 20 percent extra
models = {"Llama 3.2 3B": 3.2, "Qwen3 8B": 8.2, "Gemma 3 27B": 27, "Llama 3.3 70B": 70}
for name, billions in models.items():
    row = []
    for bits in (16, 8, 4):
        gb = billions * bits / 8 * 1.2
        row.append(f"{bits:2d} bit {gb:6.1f} GB")
    print(f"{name:14s}", " | ".join(row))
