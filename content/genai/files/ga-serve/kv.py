# 2.1 Serving LLMs at scale
# Example "kv" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# KV cache size: every token keeps a key and a value vector in every layer
def kv_bytes(layers, kv_heads, head_dim, bytes_per, tokens):
    return 2 * layers * kv_heads * head_dim * bytes_per * tokens

per_token = kv_bytes(32, 8, 128, 2, 1)                 # Llama 3 8B shape, 16 bit values
print("per token:", per_token, "bytes =", per_token // 1024, "KiB")
for tokens in [1_000, 8_000, 128_000]:
    print(f"{tokens:>7,} tokens: {kv_bytes(32, 8, 128, 2, tokens) / 2**30:5.2f} GiB")
print("16 users with 8,000 tokens each:", round(16 * kv_bytes(32, 8, 128, 2, 8000) / 2**30, 1), "GiB on top of the weights")
