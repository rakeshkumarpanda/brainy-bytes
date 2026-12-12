# 1.1 Exact nearest neighbour search: the baseline every index is measured against
# Example "cost" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How the work of exact search grows. One modern CPU core does roughly a few billion multiply-adds per second.
for n in [10_000, 1_000_000, 100_000_000]:
    for d in [384, 1536]:
        ops = n * d
        print(f"{n:>11,} vectors x {d:4d} dims = {ops:>16,} multiply-adds per question")
