# 8.12 Design an LLM gateway and the path to the GPU
# Example "alike" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A cache that also answers questions which only look alike. The vectors are word counts, a real one uses a model for them.
import math
from collections import Counter


def alike(a, b):                                          # 1 for the same words, 0 for nothing in common
    x, y = Counter(a.lower().split()), Counter(b.lower().split())
    size = lambda c: math.sqrt(sum(n * n for n in c.values()))
    return sum(x[w] * y[w] for w in x) / (size(x) * size(y))


stored = "how can i cancel my order from monday"
for asked in ("how can i cancel my order from monday",
              "how can i cancel the order from monday",
              "how can i cancel my order from friday",
              "how can i change my order from monday",
              "i want to stop a delivery that i bought"):
    print(f"{alike(stored, asked):.2f}  {asked}")
