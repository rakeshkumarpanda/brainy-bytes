# 2.2 The vector database landscape
# Example "score" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Turn a requirement list into a weighted shortlist (weights are yours, scores are rough rules of thumb)
needs = {"already on postgres": 3, "hybrid search": 2, "no servers": 1}
fit = {
    "pgvector": {"already on postgres": 2, "hybrid search": 1, "no servers": 1},
    "Pinecone": {"already on postgres": 0, "hybrid search": 2, "no servers": 2},
    "Qdrant":   {"already on postgres": 0, "hybrid search": 2, "no servers": 1},
}
ranked = sorted(fit, key=lambda o: -sum(w * fit[o][n] for n, w in needs.items()))
for o in ranked:
    print(f"{o:9s} {sum(w * fit[o][n] for n, w in needs.items())} points")
