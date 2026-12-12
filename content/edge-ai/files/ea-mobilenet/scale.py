# 1.1 Efficient networks: MobileNet, EfficientNet and depthwise separable convolutions
# Example "scale" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# EfficientNet compound scaling: grow depth, width and resolution together by one knob phi
alpha, beta, gamma = 1.2, 1.1, 1.15          # found by a small grid search on the B0 network
print("alpha * beta^2 * gamma^2 =", round(alpha * beta**2 * gamma**2, 3), "(close to 2, so FLOPs double per step)")
for phi in range(0, 4):
    d, w, r = alpha**phi, beta**phi, gamma**phi
    flops = d * w**2 * r**2
    print(f"phi={phi}: depth x{d:.2f}  width x{w:.2f}  resolution x{r:.2f} ({round(224 * r)} px)  FLOPs x{flops:.1f}")
