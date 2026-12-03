# 1.1 What generative AI is: models that make new things
# Example "params" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# How big is "large"? Memory needed just to hold a model's numbers (its parameters)
models = {"tiny demo": 1_000_000, "small open model": 8_000_000_000, "GPT-3 (2020)": 175_000_000_000}
for name, n in models.items():
    for bits in (16, 4):
        gb = n * bits / 8 / 1e9
        print(f"{name:18s} {n:>16,} parameters at {bits:2d} bits = {gb:8.2f} GB")
