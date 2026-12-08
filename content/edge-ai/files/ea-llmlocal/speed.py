# 1.2 Running language models locally: memory, speed and engines
# Example "speed" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Two phases: reading the prompt (prefill) is limited by compute, writing each new token (decode) by memory bandwidth
def decode_tps(weights_gb, bandwidth_gbs):
    return bandwidth_gbs / weights_gb              # every new token reads all the weights once

def prefill_s(prompt_tokens, params_b, tops):
    flops = 2 * params_b * 1e9 * prompt_tokens     # about 2 operations per weight per token
    return flops / (tops * 1e12)

for dev, bw, tops in [("phone", 60, 10), ("laptop", 120, 30), ("Apple M-series Max", 400, 30)]:
    w = 8.03 * 4.89 / 8                            # 8B at Q4_K_M, in GB
    print(f"{dev:18s} decode at most {decode_tps(w, bw):5.1f} tokens/s, "
          f"a 1000 token prompt needs at least {prefill_s(1000, 8.03, tops):5.2f} s")
