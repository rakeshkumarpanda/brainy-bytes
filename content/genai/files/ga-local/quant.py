# 2.1 Open models and running LLMs locally
# Example "quant" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Symmetric 8 bit and 4 bit quantization of a few weights
weights = [0.12, -0.53, 0.91, -0.07, 0.33, -0.88]

def quantize(ws, bits):
    levels = 2 ** (bits - 1) - 1                 # 127 for 8 bit, 7 for 4 bit
    scale = max(abs(w) for w in ws) / levels     # one scale for the whole group
    q = [round(w / scale) for w in ws]           # small whole numbers, stored cheaply
    return q, scale

for bits in (8, 4):
    q, scale = quantize(weights, bits)
    back = [round(v * scale, 3) for v in q]
    err = max(abs(a - b) for a, b in zip(weights, back))
    print(f"{bits} bit: stored {q}")
    print(f"       back {back}  biggest error {err:.3f}")
