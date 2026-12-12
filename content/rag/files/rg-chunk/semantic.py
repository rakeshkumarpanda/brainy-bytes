# 6.2 Chunking strategies
# Example "semantic" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Semantic chunking: start a new chunk where neighbouring sentences stop sharing meaning
# (word overlap stands in for embedding similarity here)
sentences = [
    "Refunds are paid within 7 days.",
    "Refunds go back to the card you paid with.",
    "Gift card refunds become store credit.",
    "The battery lasts about two days.",
    "Charge the battery to 80 percent.",
    "Delivery takes 2 to 5 days.",
]
STOP = {"the", "to", "are", "is", "a", "you", "with", "about", "back", "go", "become"}

def words(s):
    return {w.strip(".").lower() for w in s.split()} - STOP

def sim(a, b):
    A, B = words(a), words(b)
    return len(A & B) / len(A | B)

chunks, cur = [], [sentences[0]]
for prev, s in zip(sentences, sentences[1:]):
    score = sim(prev, s)
    print(f"{score:.2f}  {s}")
    if score < 0.1:
        chunks.append(cur)
        cur = []
    cur.append(s)
chunks.append(cur)
for i, c in enumerate(chunks, start=1):
    print(f"chunk {i}: {' '.join(c)}")
