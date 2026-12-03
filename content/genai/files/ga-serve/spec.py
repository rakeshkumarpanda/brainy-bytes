# 2.1 Serving LLMs at scale
# Example "spec" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Speculative decoding, step by step. A small draft model guesses k tokens, the big model checks them in one pass
import random

random.seed(5)
k, accept_rate, target = 4, 0.75, 40
made, passes = 0, 0
while made < target:
    passes += 1
    accepted = 0
    for _ in range(k):                     # draft tokens are kept until the first wrong one
        if random.random() < accept_rate:
            accepted += 1
        else:
            break
    made += accepted + 1                   # the big model always adds one token of its own
print(f"{target} tokens in {passes} big model passes instead of {target}")
print(f"about {target / passes:.1f} tokens per pass")
