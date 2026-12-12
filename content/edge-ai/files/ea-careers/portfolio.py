# 3.2 Careers in edge AI, and revision
# Example "portfolio" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Portfolio projects that prove edge skills, each with numbers a hiring manager can check
projects = [
    ("Quantised image classifier in the browser", "size fp32 vs int8, accuracy drop, ms per image", "onnxruntime-web"),
    ("Keyword spotter on a microcontroller", "RAM and flash used, latency, false wakes per hour", "TFLite Micro"),
    ("Local chat app with a small LLM", "tokens per second, memory, quality on 50 prompts", "llama.cpp or Ollama"),
    ("Object detector on a phone", "fps, p99 latency, battery per hour, mAP", "LiteRT or Core ML"),
]
for name, evidence, tool in projects:
    print(f"{name}: report {evidence} (built with {tool})")
