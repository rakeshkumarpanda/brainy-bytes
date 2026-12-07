# 2.2 Neural architecture search: finding fast designs for each device
# Example "lut" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Predict latency without running the network: add up a lookup table of layer times measured once on the phone
lut_ms = {(16, 3): 0.21, (16, 5): 0.34, (24, 3): 0.30, (24, 5): 0.52, (32, 3): 0.41, (32, 5): 0.70}   # per block

def latency(arch):                 # arch: list of (depth, width, kernel) per stage
    return round(sum(d * lut_ms[(w, k)] for d, w, k in arch), 2)

print("small :", latency([(1, 16, 3), (1, 24, 3), (1, 32, 3)]), "ms")
print("medium:", latency([(2, 16, 3), (2, 24, 5), (2, 32, 3)]), "ms")
print("large :", latency([(3, 16, 5), (3, 24, 5), (3, 32, 5)]), "ms")
