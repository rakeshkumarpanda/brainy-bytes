# 2.1 LLM quantisation: groups, GPTQ, AWQ and GGUF
# Example "bpw" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# File size of an 8 billion parameter model in common GGUF types (bits per weight from the llama.cpp README)
bpw = {"F16": 16.0, "Q8_0": 8.50, "Q6_K": 6.56, "Q5_K_M": 5.70, "Q4_K_M": 4.89, "IQ4_XS": 4.46, "Q3_K_M": 4.00, "Q2_K": 3.16}
params = 8.03e9
for name, b in bpw.items():
    gib = params * b / 8 / 2 ** 30
    print(f"{name:7s} {b:5.2f} bits per weight  ->  {gib:5.2f} GiB")
