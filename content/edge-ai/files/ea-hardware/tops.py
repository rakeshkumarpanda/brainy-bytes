# 1.2 The chips that run edge AI: CPU, GPU, NPU and microcontrollers
# Example "tops" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# How long does one inference take on each chip, if only compute mattered?
model_gops = 0.6          # MobileNet V2 needs about 0.3 billion multiply adds, so about 0.6 billion operations

chips = {                 # peak operations per second, in TOPS (trillions), and a realistic share of it you get
    "phone CPU (4 big cores)": (0.5, 0.5),
    "phone GPU": (2.0, 0.4),
    "phone NPU": (35.0, 0.3),
    "microcontroller": (0.0003, 0.8),
}
for name, (tops, util) in chips.items():
    seconds = model_gops * 1e9 / (tops * 1e12 * util)
    print(f"{name:26s} {seconds * 1000:10.3f} ms")
