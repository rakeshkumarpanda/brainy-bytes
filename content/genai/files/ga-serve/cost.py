# 2.1 Serving LLMs at scale
# Example "cost" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Self hosted cost per million output tokens from GPU price and throughput
def per_million(gpu_dollars_per_hour, tokens_per_second):
    tokens_per_hour = tokens_per_second * 3600
    return gpu_dollars_per_hour / tokens_per_hour * 1_000_000

for name, price, tps in [("small batch, idle GPU", 2.0, 60), ("good batching", 2.0, 1500), ("busy, big batches", 2.0, 3000)]:
    print(f"{name:22s} ${per_million(price, tps):7.2f} per million tokens")
print("The GPU costs the same per hour, so keeping it busy is what makes self hosting cheap.")
