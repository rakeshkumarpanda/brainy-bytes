# 1.2 The chips that run edge AI: CPU, GPU, NPU and microcontrollers
# Example "energy" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Energy per inference = power x time. Which chip uses the least battery?
chips = {"CPU": (3.0, 40.0), "GPU": (2.5, 12.0), "NPU": (1.0, 4.0)}   # (watts while busy, milliseconds per inference)
battery_wh = 15                                                      # a typical phone battery, in watt hours
for name, (watts, ms) in chips.items():
    joules = watts * ms / 1000
    runs = battery_wh * 3600 / joules
    print(f"{name}: {joules * 1000:6.1f} mJ per inference, about {runs / 1e6:5.1f} million inferences per full battery")
