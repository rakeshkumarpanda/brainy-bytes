# 4.3 Scaling vector search
# Example "scatter" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Scatter and gather: every shard returns its own top k, the coordinator merges them
import heapq, random

random.seed(3)
data = [(i, random.random()) for i in range(30_000)]          # (id, distance to the question)
shards = [[row for row in data if row[0] % 4 == s] for s in range(4)]

def top_k(rows, k):
    return heapq.nsmallest(k, rows, key=lambda r: r[1])

k = 5
partials = [top_k(s, k) for s in shards]                     # in real life these run in parallel
merged = heapq.nsmallest(k, [r for p in partials for r in p], key=lambda r: r[1])
print("merged ids:", [r[0] for r in merged])
print("single index ids:", [r[0] for r in top_k(data, k)])
print("rows scanned per shard:", [len(s) for s in shards])
