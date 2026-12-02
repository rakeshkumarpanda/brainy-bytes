# 2.3 Sampling and the context window: how the next token is chosen
# Example "temperature" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Temperature reshapes the chances: divide logits by T, then softmax
import math

logits = {"mat": 4.0, "rug": 3.2, "sofa": 2.5, "moon": 0.5}

def softmax(xs, T):
    m = max(x / T for x in xs)
    e = [math.exp(x / T - m) for x in xs]
    return [v / sum(e) for v in e]

for T in [0.2, 0.7, 1.0, 1.5]:
    p = softmax(list(logits.values()), T)
    print(f"T={T:3.1f}  " + "  ".join(f"{w}={v:.2f}" for w, v in zip(logits, p)))
