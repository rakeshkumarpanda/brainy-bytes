# 2.1 Knowledge distillation: a big teacher trains a small student
# Example "loss" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# The distillation loss for one example: a mix of the soft target loss and the normal hard label loss
import numpy as np

def softmax(z, T=1.0):
    e = np.exp((z - z.max()) / T)
    return e / e.sum()

def kd_loss(student, teacher, label, T=4.0, alpha=0.7):
    p_t = softmax(teacher, T)
    p_s = softmax(student, T)
    kl = float((p_t * np.log(p_t / p_s)).sum())          # how far the student is from the teacher
    hard = float(-np.log(softmax(student)[label]))       # normal cross entropy with the true label
    return alpha * T * T * kl + (1 - alpha) * hard, kl, hard

teacher = np.array([6.0, 4.0, 3.0, -2.0])
for name, student in [("good student", np.array([5.0, 3.5, 2.5, -1.0])), ("poor student", np.array([3.0, -1.0, 0.0, 2.0]))]:
    total, kl, hard = kd_loss(student, teacher, label=0)
    print(f"{name}: KL {kl:.4f}  hard {hard:.4f}  total {total:.4f}")
