# 1.1 Hybrid edge and cloud: cascades, routers and split computing
# Example "cascade" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A cascade: the small on device model answers when it is confident, the cloud model takes the rest
import numpy as np

rng = np.random.default_rng(0)
n = 10000
conf = rng.beta(5, 1.5, n)                              # how sure the small model is on each request
small_right = rng.random(n) < conf                      # surer answers are more often right
big_right = rng.random(n) < 0.96

for thr in [0.0, 0.6, 0.8, 0.95, 1.01]:
    local = conf >= thr
    acc = np.where(local, small_right, big_right).mean()
    print(f"threshold {thr:4.2f}: {local.mean():6.1%} answered on device, accuracy {acc:.3f}, "
          f"cloud calls {int((~local).sum()):5d}")
