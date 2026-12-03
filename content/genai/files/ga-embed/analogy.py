# 1.3 Embeddings: vectors that carry meaning
# Example "analogy" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# The famous analogy: king - man + woman lands near queen (tiny made up 3 number vectors)
import numpy as np

w = {"king": [0.9, 0.8, 0.1], "queen": [0.9, 0.1, 0.8], "man": [0.2, 0.9, 0.1],
     "woman": [0.2, 0.1, 0.9], "apple": [0.1, 0.4, 0.4]}
w = {k: np.array(x) for k, x in w.items()}
target = w["king"] - w["man"] + w["woman"]
cos = lambda a, b: float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))
ranked = sorted(((cos(target, x), k) for k, x in w.items() if k not in ("king", "man", "woman")), reverse=True)
for score, k in ranked:
    print(f"{k:6s} {score:.3f}")
