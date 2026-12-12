# 1.2 Post training quantisation: calibration, per channel scales and debugging
# Example "clip" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Calibration: which range should the activations get? Compare min max with percentile clipping
import numpy as np

rng = np.random.default_rng(0)
acts = np.abs(rng.normal(0, 1, 20000))          # ReLU style activations seen on calibration data
acts[:5] = [14.0, 11.0, 9.5, 9.0, 8.7]          # a few rare spikes

def mse_for(hi, bits=8):
    s = hi / (2 ** bits - 1)
    q = np.clip(np.round(acts / s), 0, 2 ** bits - 1) * s
    return float(((acts - q) ** 2).mean())

for name, hi in [("min max", acts.max()), ("99.99 percentile", np.percentile(acts, 99.99)),
                 ("99.9 percentile", np.percentile(acts, 99.9))]:
    print(f"{name:18s} range 0 to {hi:6.2f}   mean squared error {mse_for(hi):.2e}")
