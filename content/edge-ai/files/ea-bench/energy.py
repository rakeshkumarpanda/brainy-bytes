# 3.2 Benchmarking on devices: latency, heat, energy and accuracy
# Example "energy" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Energy per inference from power samples: subtract the idle power, integrate over the run
import numpy as np

dt = 0.001                                            # one power sample per millisecond
idle_w = 0.9
trace = np.full(100, idle_w)
trace[20:65] = idle_w + np.array([1.8 if i % 9 else 2.6 for i in range(45)])   # 45 ms of inference
active = trace - idle_w
energy_mj = active.sum() * dt * 1000
print(f"run time: {(active > 0.01).sum()} ms, extra energy: {energy_mj:.1f} mJ per inference")
print(f"a 4000 mAh, 3.85 V battery holds {4000 * 3.85 * 3.6:.0f} J, about {4000 * 3.85 * 3.6 / (energy_mj / 1000):,.0f} such inferences")
