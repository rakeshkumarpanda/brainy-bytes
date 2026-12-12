# 2.3 Careers and revision
# Example "design" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A system design answer outline for "Design a RAG assistant for 50,000 support articles"
outline = {
    "1 Clarify": ["users and languages", "how often articles change", "who may see what", "latency and cost targets"],
    "2 Ingest": ["parse HTML and PDF", "heading aware chunks", "content hashes, deletes"],
    "3 Retrieve": ["pgvector HNSW plus full text", "RRF fusion", "cross encoder re-rank of 50"],
    "4 Answer": ["context budget and ordering", "citations checked", "I do not know path"],
    "5 Measure": ["golden set, recall@5, groundedness", "CI gate", "dashboards and alerts"],
    "6 Risks": ["permissions in the query", "prompt injection in articles", "stale content"],
}
for step, points in outline.items():
    print(step)
    for p in points:
        print("   -", p)
