# 2.2 Securing models on devices: integrity, secrecy and robustness
# Example "guard" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Guard rails around the model: check inputs are sane and act carefully on low confidence outputs
import numpy as np

def check_input(img):
    if img.shape != (224, 224, 3):
        return "reject: wrong shape"
    if not np.isfinite(img).all() or img.min() < 0 or img.max() > 1:
        return "reject: values outside 0 to 1"
    return "ok"

def act(probs, thr=0.8):
    best = int(np.argmax(probs))
    return f"class {best}" if probs[best] >= thr else "unsure: ask the user or a second check"

print(check_input(np.random.default_rng(0).random((224, 224, 3))))
print(check_input(np.full((224, 224, 3), 7.0)))
print(act(np.array([0.05, 0.92, 0.03])))
print(act(np.array([0.40, 0.35, 0.25])))
