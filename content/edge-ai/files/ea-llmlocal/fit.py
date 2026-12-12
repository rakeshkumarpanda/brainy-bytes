# 1.2 Running language models locally: memory, speed and engines
# Example "fit" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Will a model fit? Weights from bits per weight, plus the KV cache for the context you want
def weights_gb(params_b, bpw):
    return params_b * 1e9 * bpw / 8 / 1e9

def kv_gb(layers, kv_heads, head_dim, ctx, bytes_per=2):
    return 2 * layers * kv_heads * head_dim * ctx * bytes_per / 1e9   # 2 = keys and values

# A Llama 3.1 8B shape: 32 layers, 8 KV heads of size 128
for name, bpw in [("F16", 16), ("Q8_0", 8.5), ("Q4_K_M", 4.89), ("Q2_K", 3.16)]:
    w = weights_gb(8.03, bpw)
    for ctx in [4096, 32768]:
        kv = kv_gb(32, 8, 128, ctx)
        print(f"{name:7s} weights {w:5.2f} GB + KV cache for {ctx:5d} tokens {kv:4.2f} GB = {w + kv:5.2f} GB")
