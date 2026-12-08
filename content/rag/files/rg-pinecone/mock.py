# 4.1 Pinecone: a managed vector database
# Example "mock" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A tiny in-memory stand in for a Pinecone document index, to learn the shape of the API without an account
class DocumentIndex:
    def __init__(self):
        self.ns = {}                                   # namespace -> {_id: document}

    def upsert(self, namespace, documents):
        store = self.ns.setdefault(namespace, {})
        for d in documents:
            store[d["_id"]] = d                        # same _id replaces the old document
        return len(documents)

    def search(self, namespace, query, top_k, filter=None):
        words = set(query.lower().replace("?", "").split())
        hits = []
        for d in self.ns.get(namespace, {}).values():
            if filter and any(d.get(f) != cond["$eq"] for f, cond in filter.items()):
                continue
            score = len(words & set(d["chunk_text"].lower().replace(".", "").split()))
            if score:
                hits.append({"_id": d["_id"], "score": score, "chunk_text": d["chunk_text"]})
        return sorted(hits, key=lambda h: -h["score"])[:top_k]

index = DocumentIndex()
index.upsert("acme", [{"_id": "1", "chunk_text": "Refunds are paid within 7 days.", "category": "policy"},
                      {"_id": "2", "chunk_text": "The office opens at 9 am.", "category": "faq"}])
index.upsert("bolt", [{"_id": "1", "chunk_text": "Refunds take 14 days.", "category": "policy"}])
print(index.search("acme", "how many days do refunds take?", top_k=3))
print(index.search("bolt", "how many days do refunds take?", top_k=3))
print(index.search("acme", "refunds", top_k=3, filter={"category": {"$eq": "faq"}}))
