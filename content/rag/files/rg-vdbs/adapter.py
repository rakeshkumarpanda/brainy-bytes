# 2.2 The vector database landscape
# Example "adapter" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# One small interface in front of any vector store makes switching stores a one file change
class MemoryStore:
    def __init__(self):
        self.rows = {}
    def upsert(self, items):
        for i, vec, meta in items:
            self.rows[i] = (vec, meta)
    def search(self, vec, k, where=None):
        def cos(a, b):
            dot = sum(x * y for x, y in zip(a, b))
            na = sum(x * x for x in a) ** 0.5
            nb = sum(x * x for x in b) ** 0.5
            return dot / (na * nb)
        hits = [(cos(vec, v), i) for i, (v, m) in self.rows.items() if not where or all(m.get(f) == x for f, x in where.items())]
        return [i for _, i in sorted(hits, reverse=True)[:k]]

store = MemoryStore()            # swap for a PgvectorStore, QdrantStore or PineconeStore with the same methods
store.upsert([("a", [1, 0], {"lang": "en"}), ("b", [0.9, 0.2], {"lang": "hi"}), ("c", [0, 1], {"lang": "en"})])
print(store.search([1, 0.1], k=2))
print(store.search([1, 0.1], k=2, where={"lang": "en"}))
