# 1.2 Tokens and tokenizers: how text becomes pieces
# Example "bpe_train" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Train a tiny byte pair encoding (BPE) tokenizer on a few words
import re
from collections import Counter

words = Counter("low lower lowest new newest low".split())
seqs = {w: ["_" + w[0]] + list(w[1:]) for w in words}    # "_" marks the start of a word

def merge(s, a, b):                          # glue every neighbouring a, b into one token
    pattern = rf"(?<!\S){re.escape(a)} {re.escape(b)}(?!\S)"   # whole tokens only
    return re.sub(pattern, a + b, " ".join(s)).split()

for step in range(4):
    pairs = Counter()
    for w, s in seqs.items():
        pairs.update({p: words[w] for p in zip(s, s[1:])})
    (a, b), n = pairs.most_common(1)[0]
    seqs = {w: merge(s, a, b) for w, s in seqs.items()}
    print(f"merge {step + 1}: {a!r} + {b!r} (seen {n} times)")

for w, s in seqs.items():
    print(f"{w:7s} -> {s}")
