# 2.2 Set up your edge AI practice lab
# Example "plan" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Plan your lab from your computer's memory and free disk space
def plan(ram_gb, disk_gb):
    parts = {"Python and NumPy": 0.3, "ONNX and ONNX Runtime": 0.2, "PyTorch (CPU)": 1.5}
    if ram_gb >= 16:
        parts["a 3B language model at 4 bits"] = 2.0
    elif ram_gb >= 8:
        parts["a 1B language model at 4 bits"] = 0.8
    need = sum(parts.values())
    return parts, need, disk_gb >= need + 5        # keep 5 GB spare

for ram, disk in [(8, 30), (16, 12), (4, 50)]:
    parts, need, ok = plan(ram, disk)
    print(f"RAM {ram} GB, disk {disk} GB: needs {need:.1f} GB ->", "OK" if ok else "free up space first")
    print("   ", ", ".join(parts))
