# 1.2 Federated learning: training across devices without collecting data
# Example "dp" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Clip each update and add noise before averaging: the idea behind differentially private federated learning
import numpy as np

rng = np.random.default_rng(1)
updates = rng.normal(0, 1, size=(1000, 4))               # 1000 phones send small model updates
updates[0] = [40, 40, 40, 40]                            # one unusual phone with a huge update

def clip(u, c):
    norm = np.linalg.norm(u, axis=1, keepdims=True)
    return u * np.minimum(1, c / norm)

for noise in [0.0, 1.0, 5.0]:
    clipped = clip(updates, 2.0)
    avg = clipped.mean(axis=0) + rng.normal(0, noise * 2.0 / len(updates), 4)
    print(f"noise multiplier {noise}: average update {avg.round(4)}")
print("without clipping, the one unusual phone moves the average to", updates.mean(axis=0).round(4))
