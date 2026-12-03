# 1.2 LoRA, QLoRA and efficient fine tuning
# Example "memory" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Why QLoRA fits on one GPU: rough memory for an 8 billion parameter model
P = 8e9
full_ft = P * 16 / 1e9                    # weights, gradients and Adam states in mixed precision
lora_16 = P * 2 / 1e9                     # frozen 16 bit weights, the adapter is tiny
qlora_4 = P * 0.5 / 1e9                   # frozen 4 bit weights
for name, gb in [("full fine tuning", full_ft), ("LoRA on 16 bit base", lora_16), ("QLoRA on 4 bit base", qlora_4)]:
    print(f"{name:20s} about {gb:5.0f} GB plus activations and the adapter")
