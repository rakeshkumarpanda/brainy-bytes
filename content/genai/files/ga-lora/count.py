# 1.2 LoRA, QLoRA and efficient fine tuning
# Example "count" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Count trainable parameters for full fine tuning and for LoRA
def lora_params(d, r, layers, matrices_per_layer):
    return layers * matrices_per_layer * 2 * d * r

d, layers = 4096, 32                      # about the size of an 8B model
full_attention = layers * 4 * d * d       # q, k, v and o matrices only
for r in [4, 8, 16, 64]:
    p = lora_params(d, r, layers, 2)      # adapt q and v, as in the LoRA paper
    print(f"rank {r:2d}: {p:>11,} trainable  ({p / full_attention * 100:.2f}% of the attention weights)")
