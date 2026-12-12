# 1.2 The chips that run edge AI: CPU, GPU, NPU and microcontrollers
# Example "roof" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# The roofline: a layer is limited either by compute or by memory, whichever is slower
def layer_time_ms(ops, bytes_moved, peak_tops, bandwidth_gbs):
    compute = ops / (peak_tops * 1e12)
    memory = bytes_moved / (bandwidth_gbs * 1e9)
    bound = "compute" if compute > memory else "memory"
    return max(compute, memory) * 1000, bound

# a 3x3 convolution on a 56x56 picture with 64 channels in and out, int8 weights and activations
ops = 2 * 56 * 56 * 64 * 64 * 9
bytes_moved = 56 * 56 * 64 * 2 + 64 * 64 * 9
print("conv layer:", layer_time_ms(ops, bytes_moved, peak_tops=35, bandwidth_gbs=60))

# one token of a 1 billion parameter language model at 4 bits: every weight is read once, 2 operations each
ops = 2 * 1e9
bytes_moved = 1e9 * 0.5
print("LLM token: ", layer_time_ms(ops, bytes_moved, peak_tops=35, bandwidth_gbs=60))
