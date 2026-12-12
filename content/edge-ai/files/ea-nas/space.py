# 2.2 Neural architecture search: finding fast designs for each device
# Example "space" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A tiny search space: depth, width and kernel size for each of 3 stages
import itertools

depths, widths, kernels = [1, 2, 3], [16, 24, 32], [3, 5]
space = list(itertools.product(depths, widths, kernels))
print("choices per stage:", len(space))
print("whole networks with 3 stages:", len(space) ** 3)
print("with 20 stages, as in real search spaces:", f"{len(space) ** 20:.2e}")
