# 1.3 A RAG app on pgvector in Python and TypeScript
# Example "mini" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The whole RAG app in one small program: chunk, embed, store, search, build the prompt.
# A toy embedding (counting letters) stands in for a real model so it runs anywhere.
import math

DOCS = {
    "refunds.md": "Refunds go back to your card. They take 5 to 7 working days. Gift cards cannot be refunded.",
    "delivery.md": "Orders ship within 2 days. Delivery to villages can take a week. Track orders in the app.",
}

def chunks(text, size=2):
    sents = [s.strip() + "." for s in text.split(".") if s.strip()]
    return [" ".join(sents[i:i + size]) for i in range(0, len(sents), size)]

def embed(text):
    v = [0.0] * 26
    for ch in text.lower():
        if "a" <= ch <= "z":
            v[ord(ch) - 97] += 1
    n = math.sqrt(sum(x * x for x in v)) or 1
    return [x / n for x in v]

table = []                                            # stands in for: INSERT INTO chunks ...
for doc, text in DOCS.items():
    for i, body in enumerate(chunks(text)):
        table.append({"doc": doc, "part": i, "body": body, "embedding": embed(body)})

def search(question, k=2):                            # stands in for: ORDER BY embedding <=> $1 LIMIT k
    q = embed(question)
    scored = [(1 - sum(a * b for a, b in zip(q, r["embedding"])), r) for r in table]
    return sorted(scored, key=lambda s: s[0])[:k]

question = "How long do refunds take?"
hits = search(question)
context = "\n".join(f"[{n}] ({r['doc']}) {r['body']}" for n, (_, r) in enumerate(hits, start=1))
print(f"Stored {len(table)} chunks")
print("Answer only from the sources. Cite them like [1].")
print(context)
print("Question:", question)
