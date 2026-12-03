# 2.1 Model extraction and theft: protecting the model itself
# Example "pattern" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Spot extraction from query patterns: many queries that crowd around one boundary look unlike normal users
def suspicious(queries, window=2.0, limit=6):
    queries = sorted(queries)
    best = 0
    for i, q in enumerate(queries):
        close = sum(1 for r in queries[i:] if r - q <= window)
        best = max(best, close)
    return best >= limit, best

normal_user = [12, 40, 55, 71, 88, 30, 64]
prober = [50, 75, 62.5, 68.75, 65.6, 64.1, 63.3, 63.7, 63.5, 63.6]
print("normal user:", suspicious(normal_user))
print("prober:     ", suspicious(prober))
