# 2.1 Latency, memory and energy budgets: will it fit?
# Example "kv" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# The KV cache of a language model grows with every token it remembers
def kv_cache_mb(layers, kv_heads, head_dim, tokens, bytes_per_value=2):
    return 2 * layers * kv_heads * head_dim * tokens * bytes_per_value / 1e6   # 2 = one key and one value

# Llama 3.2 1B: 16 layers, 8 key value heads, head size 64
for tokens in (512, 2048, 8192, 32768):
    print(f"{tokens:6d} tokens: {kv_cache_mb(16, 8, 64, tokens):8.1f} MB in float16,"
          f" {kv_cache_mb(16, 8, 64, tokens, 1):8.1f} MB in int8")
