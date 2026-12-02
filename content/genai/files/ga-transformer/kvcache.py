# 2.1 The transformer inside an LLM: attention, blocks and the KV cache
# Example "kvcache" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# The KV cache: keys and values of earlier tokens are kept so each new token needs only one new row
def kv_bytes(layers, d, tokens, bytes_per=2):
    return 2 * layers * d * tokens * bytes_per     # 2 = one key and one value per layer

for tokens in (1_000, 8_000, 32_000):
    gb = kv_bytes(32, 4096, tokens) / 1e9
    print(f"{tokens:6d} tokens -> {gb:6.2f} GB of KV cache for a 32 layer, width 4096 model (16 bit)")
print("Grouped query attention shares keys and values across heads and cuts this several times.")
