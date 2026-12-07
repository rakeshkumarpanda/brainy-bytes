# 2.1 Knowledge distillation: a big teacher trains a small student
# Example "soft" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Soft targets: the teacher's probabilities at different temperatures
import numpy as np

def softmax(z, T=1.0):
    e = np.exp((z - z.max()) / T)
    return e / e.sum()

classes = ["cat", "dog", "fox", "car"]
teacher_logits = np.array([6.0, 4.0, 3.0, -2.0])     # a cat photo: very sure, but a dog is the next best guess
for T in (1, 2, 4, 8):
    p = softmax(teacher_logits, T)
    print(f"T={T}:", "  ".join(f"{c} {v:.3f}" for c, v in zip(classes, p)))
print("Higher T shows the dark knowledge: a cat looks more like a dog or a fox than like a car.")
