# 1.3 Data leakage and system prompts: keeping secrets secret
# Example "secret" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Find things that look like secrets (keys, tokens) before they go into a prompt or a log
import math, re
from collections import Counter

def entropy(s):
    counts = Counter(s)
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())

def looks_secret(word):
    return len(word) >= 20 and entropy(word) > 3.5 and re.search(r"\d", word) and re.search(r"[A-Za-z]", word)

text = "config: region=ap-south-1 token=Zq8Lw2Xv9Rt4Pm7Kd1Ns6Yb3Hc5 user=asha"
for part in re.split(r"[\s=]+", text):
    if looks_secret(part):
        print(f"possible secret: {part[:4]}... (entropy {entropy(part):.2f} bits per character)")
