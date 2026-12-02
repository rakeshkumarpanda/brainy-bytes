# 1.2 Tokens and tokenizers: how text becomes pieces
# Example "bpe_encode" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Use learned merge rules, in order, to split words the tokenizer has never seen
import re

merges = [("_l", "o"), ("_lo", "w"), ("e", "s"), ("es", "t")]

def encode(word):
    s = ["_" + word[0]] + list(word[1:])
    for a, b in merges:                     # apply each rule in the order it was learned
        pattern = rf"(?<!\S){re.escape(a)} {re.escape(b)}(?!\S)"
        s = re.sub(pattern, a + b, " ".join(s)).split()
    return s

for w in ["low", "lowest", "lowly", "best"]:
    print(f"{w:7s} -> {encode(w)}  ({len(encode(w))} tokens)")
