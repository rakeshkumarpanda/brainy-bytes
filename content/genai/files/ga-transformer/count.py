# 2.1 The transformer inside an LLM: attention, blocks and the KV cache
# Example "count" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Rough parameter count of a decoder only transformer: about 12 * layers * d^2, plus the embedding table
def params(layers, d, vocab):
    per_block = 4 * d * d + 8 * d * d          # attention (Q, K, V, output) + feed forward (d -> 4d -> d)
    return layers * per_block + vocab * d

for name, L, d, V in [("GPT-2 small", 12, 768, 50257), ("Llama 2 7B like", 32, 4096, 32000), ("GPT-3", 96, 12288, 50257)]:
    print(f"{name:16s} layers={L:3d} d={d:6d} -> about {params(L, d, V) / 1e9:7.2f} billion parameters")
