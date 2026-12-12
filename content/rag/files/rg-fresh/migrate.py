# 1.1 Keeping the index fresh
# Example "migrate" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Changing the embedding model without downtime: write both, backfill, switch, then clean up
chunks = [{"id": i, "old": f"vec_old_{i}", "new": None} for i in range(1, 6)]
plan = []

def embed_new(i):
    return f"vec_new_{i}"

# 1. new writes get both embeddings
chunks.append({"id": 6, "old": "vec_old_6", "new": embed_new(6)})
plan.append("dual write on for new and edited chunks")
# 2. backfill old rows in small batches
for c in chunks:
    if c["new"] is None:
        c["new"] = embed_new(c["id"])
plan.append(f"backfilled {sum(1 for c in chunks if c['new'])} of {len(chunks)} chunks")
# 3. compare recall on the golden set before switching reads
plan.append("golden set: new model recall@5 checked against old")
# 4. switch reads, keep the old column for a rollback window, then drop it
plan.append("reads switched to the new column, old column dropped after a week")
for n, step in enumerate(plan, start=1):
    print(n, step)
