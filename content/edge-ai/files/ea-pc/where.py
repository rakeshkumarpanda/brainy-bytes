# 3.1 AI PCs: NPUs, Windows ML and Apple silicon
# Example "where" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# CPU, GPU or NPU? Estimate time and energy for one run from peak speed, how much of it you really get, and power
def run_on(gops, peak_tops, use, watts):
    seconds = gops * 1e9 / (peak_tops * 1e12 * use)
    return seconds * 1000, watts * seconds * 1000          # milliseconds and millijoules

model_gops = 8.0                                           # operations for one run of a vision model, in billions
for chip, tops, use, watts in [("CPU", 2.0, 0.5, 15.0), ("GPU", 20.0, 0.3, 25.0), ("NPU", 45.0, 0.25, 4.0)]:
    ms, mj = run_on(model_gops, tops, use, watts)
    print(f"{chip}: {ms:6.2f} ms, {mj:6.1f} mJ per run")
print("the use factor is the share of peak speed a real model reaches, and is a guess until you measure")
