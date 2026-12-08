# 2.3 Filtered search: nearest, but only these
# Example "plan" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Pick a strategy from the share of rows the filter keeps and how many distinct values it has
def strategy(selectivity, distinct_values, tenants=False):
    if tenants:
        return "partition by tenant (or a table per tenant)"
    if selectivity <= 0.01:
        return "B-tree index on the filter column, exact scan of the few rows"
    if distinct_values <= 10:
        return "partial HNSW index per value"
    return "HNSW with iterative scans (relaxed_order plus a re-sort)"

cases = [(0.002, 50000, False), (0.3, 3, False), (0.05, 2000, False), (0.01, 900, True)]
for sel, distinct, ten in cases:
    print(f"keeps {sel:5.1%}, {distinct:5d} values, tenants={ten!s:5s} -> {strategy(sel, distinct, ten)}")
