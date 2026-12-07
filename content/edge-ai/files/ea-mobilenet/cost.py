# 1.1 Efficient networks: MobileNet, EfficientNet and depthwise separable convolutions
# Example "cost" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Multiply adds of a normal 3x3 convolution versus a depthwise separable one
def standard(DF, M, N, K=3):
    return DF * DF * M * N * K * K

def separable(DF, M, N, K=3):
    depthwise = DF * DF * M * K * K       # one small filter per input channel
    pointwise = DF * DF * M * N           # a 1x1 convolution mixes the channels
    return depthwise + pointwise

for DF, M, N in [(112, 32, 64), (56, 128, 128), (14, 512, 512)]:
    s, d = standard(DF, M, N), separable(DF, M, N)
    print(f"{DF:3d}x{DF:<3d} {M:3d}->{N:3d}: standard {s/1e6:7.1f} M, separable {d/1e6:6.1f} M, {s/d:4.1f} times less")
