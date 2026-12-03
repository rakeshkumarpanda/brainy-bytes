# 2.3 Sampling and the context window: how the next token is chosen
# Example "topp" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Top k and top p (nucleus) filtering, then a seeded random draw
import random

probs = {"mat": 0.55, "rug": 0.22, "sofa": 0.11, "floor": 0.08, "moon": 0.03, "banana": 0.01}

def top_k(p, k):
    keep = dict(sorted(p.items(), key=lambda kv: -kv[1])[:k])
    s = sum(keep.values())
    return {w: round(v / s, 3) for w, v in keep.items()}

def top_p(p, limit):
    keep, total = {}, 0.0
    for w, v in sorted(p.items(), key=lambda kv: -kv[1]):
        if total >= limit:
            break
        keep[w] = v
        total += v
    s = sum(keep.values())
    return {w: round(v / s, 3) for w, v in keep.items()}

print("top k=2  :", top_k(probs, 2))
print("top p=0.9:", top_p(probs, 0.9))
random.seed(7)
nucleus = top_p(probs, 0.9)
print("5 draws  :", random.choices(list(nucleus), weights=list(nucleus.values()), k=5))
