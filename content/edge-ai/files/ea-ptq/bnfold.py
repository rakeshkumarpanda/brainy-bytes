# 1.2 Post training quantisation: calibration, per channel scales and debugging
# Example "bnfold" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Fold batch normalisation into the convolution weights before quantising
import numpy as np

w, b = np.array([0.8, -0.3, 0.5]), 0.1                 # one output channel of a tiny layer
gamma, beta, mean, var, eps = 1.5, 0.2, 0.4, 0.09, 1e-5
x = np.array([1.0, 2.0, -1.0])

y_two_steps = gamma * ((w @ x + b) - mean) / np.sqrt(var + eps) + beta
k = gamma / np.sqrt(var + eps)
w_fold, b_fold = w * k, (b - mean) * k + beta
print("conv then batch norm:", round(float(y_two_steps), 5))
print("one folded layer:    ", round(float(w_fold @ x + b_fold), 5))
