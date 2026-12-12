# 1.2 IVF: search only the nearest clusters
# Example "rules" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# pgvector starting points for IVFFlat: lists from the row count, probes from lists
import math

for rows in [10_000, 500_000, 1_000_000, 10_000_000]:
    lists = rows // 1000 if rows <= 1_000_000 else int(math.sqrt(rows))
    probes = max(1, round(math.sqrt(lists)))
    per_list = rows / lists
    print(f"{rows:>10,} rows -> lists {lists:5d}, probes {probes:3d}, about {per_list:7.0f} rows per list,"
          f" scans about {probes * per_list:9,.0f} rows per query")
