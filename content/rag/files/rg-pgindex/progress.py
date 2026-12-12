# 1.2 Building and running pgvector indexes
# Example "progress" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Turn pg_stat_progress_create_index rows into a percent and a rough time left
samples = [(0, "loading tuples", 0, 9000), (60, "loading tuples", 1800, 9000), (120, "loading tuples", 3700, 9000)]
for t, phase, done, total in samples:
    pct = 100 * done / total if total else 0
    rate = done / t if t else 0
    left = (total - done) / rate if rate else float("nan")
    print(f"t={t:3d}s {phase:15s} {pct:5.1f}%  about {left:5.0f} s left" if rate else f"t={t:3d}s {phase:15s} {pct:5.1f}%")
