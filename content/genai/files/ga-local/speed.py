# 2.1 Open models and running LLMs locally
# Example "speed" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Writing each new token reads all the weights once, so memory bandwidth sets the speed limit
devices = {"laptop CPU, DDR5": 60, "Apple M3 Pro": 150, "RTX 4090 GPU": 1008}   # GB per second
model_gb = 8.2 * 4 / 8                                                          # an 8B model in 4 bit
for name, bw in devices.items():
    print(f"{name:18s} about {bw / model_gb:5.0f} tokens per second at best")
