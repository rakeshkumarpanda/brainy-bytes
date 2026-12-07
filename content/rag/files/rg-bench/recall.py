# 2.2 Benchmarks: recall, speed and cost
# Example "recall" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# recall@k: what share of the true k nearest did the fast search return?
def recall_at_k(found, truth, k):
    return len(set(found[:k]) & set(truth[:k])) / k

truth = [4, 9, 1, 7, 3, 8, 2, 6, 5, 0]          # exact search, nearest first
runs = {
    "ef_search 10":  [4, 9, 1, 3, 12, 8, 2, 15, 6, 11],
    "ef_search 40":  [4, 9, 1, 7, 3, 8, 2, 6, 14, 5],
    "ef_search 200": [4, 9, 1, 7, 3, 8, 2, 6, 5, 0],
}
for name, found in runs.items():
    print(f"{name:14s} recall@10 = {recall_at_k(found, truth, 10):.1f}   recall@1 = {recall_at_k(found, truth, 1):.1f}")
