# 1.2 Advanced prompting: reasoning, voting and prompt chains
# Example "vote" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Self consistency: sample several reasoning paths, then keep the most common final answer
from collections import Counter
from math import comb

paths = ["18", "18", "20", "18", "16"]   # final answers from 5 sampled paths (made up)
votes = Counter(paths)
print("votes:", dict(votes))
print("majority answer:", votes.most_common(1)[0][0])

# If each path is right with chance p, how often is a strict majority right? (a lower bound,
# because wrong answers usually split their votes)
p = 0.6
for n in [1, 3, 5, 9]:
    need = n // 2 + 1
    prob = sum(comb(n, k) * p**k * (1 - p)**(n - k) for k in range(need, n + 1))
    print(f"{n} paths: majority right with chance {prob:.3f}")
