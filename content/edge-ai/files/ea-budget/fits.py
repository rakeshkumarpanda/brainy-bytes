# 2.1 Latency, memory and energy budgets: will it fit?
# Example "fits" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Does it fit? Weights + KV cache + activations + runtime, against the memory an app may really use
def fits(params, bits, kv_mb, act_mb, runtime_mb, app_limit_mb):
    weights_mb = params * bits / 8 / 1e6
    total = weights_mb + kv_mb + act_mb + runtime_mb
    return round(total), total <= app_limit_mb

print("1B model, 4 bit, phone app limit 2,000 MB:", fits(1.24e9, 4, 67, 50, 80, 2000))
print("4B model, 4 bit, phone app limit 2,000 MB:", fits(4e9, 4, 134, 80, 80, 2000))
print("4B model, 4 bit, laptop limit 8,000 MB:   ", fits(4e9, 4, 134, 80, 80, 8000))
