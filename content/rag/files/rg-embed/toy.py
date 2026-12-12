# 2.1 Embeddings: turning meaning into numbers
# Example "toy" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A toy embedding: average small hand made word vectors. Dimensions mean [money, delivery, damage]
WORD = {
    "refund": [0.9, 0.0, 0.1], "money": [0.9, 0.0, 0.0], "back": [0.3, 0.1, 0.0], "pay": [0.8, 0.0, 0.0],
    "shipping": [0.0, 0.9, 0.0], "arrive": [0.0, 0.8, 0.0], "delivery": [0.0, 0.9, 0.1],
    "broken": [0.1, 0.0, 0.9], "damaged": [0.1, 0.1, 0.9], "policy": [0.2, 0.2, 0.2],
}

def embed(text):
    vecs = [WORD[w] for w in text.lower().split() if w in WORD]
    return [round(sum(v[i] for v in vecs) / len(vecs), 3) for i in range(3)] if vecs else [0, 0, 0]

for t in ["refund policy", "money back", "when will delivery arrive", "item arrived broken"]:
    print(f"{t:26s} -> {embed(t)}")
