# 2.1 Edge MLOps: shipping and watching models on device fleets
# Example "psi" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Is the world drifting? Compare the share of inputs in each bin now with the share at launch (PSI)
import numpy as np

def psi(expected, actual):
    e, a = np.array(expected), np.array(actual)
    return float(np.sum((a - e) * np.log(a / e)))

launch = [0.10, 0.20, 0.40, 0.20, 0.10]                  # brightness of camera frames at launch, in 5 bins
for name, now in [("same as launch", [0.11, 0.19, 0.40, 0.20, 0.10]),
                  ("winter, darker", [0.20, 0.30, 0.30, 0.15, 0.05]),
                  ("new phone camera", [0.02, 0.08, 0.30, 0.35, 0.25])]:
    v = psi(launch, now)
    flag = "stable" if v < 0.1 else "watch" if v < 0.25 else "investigate"
    print(f"{name:17s} PSI {v:.3f} -> {flag}")
