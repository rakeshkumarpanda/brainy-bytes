# 1.1 What generative AI is: models that make new things
# Example "bigram" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A tiny "language model": count which word follows which, then write by picking likely next words
from collections import Counter, defaultdict

text = "the cat sat on the mat . the cat ate the fish . the dog sat on the rug ."
words = text.split()

follow = defaultdict(Counter)              # follow["the"] counts every word seen after "the"
for a, b in zip(words, words[1:]):
    if a != "." and b != ".":
        follow[a][b] += 1

print("after 'the':", dict(follow["the"]))

def chances(word):
    counts = follow[word]
    total = sum(counts.values())
    return {w: round(n / total, 2) for w, n in counts.most_common()}

print("chances after 'the':", chances("the"))

out = ["the"]
for _ in range(4):
    nxt = follow[out[-1]].most_common(1)    # greedy: the single most likely next word
    if not nxt:
        break
    out.append(nxt[0][0])
print("generated:", " ".join(out))
