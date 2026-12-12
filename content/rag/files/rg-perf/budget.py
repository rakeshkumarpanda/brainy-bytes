# 1.2 Speed and cost
# Example "budget" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A latency budget: add up the stages and find the biggest one (example timings in ms)
stages = {"embed question": 30, "rewrite": 300, "keyword search": 25, "vector search": 35,
          "re-rank 50": 150, "first token": 600}
parallel = {"keyword search", "vector search"}          # these two run at the same time

serial = sum(ms for s, ms in stages.items() if s not in parallel)
both = max(stages[s] for s in parallel)
total = serial + both
print(f"time to first word: {total} ms")
for s, ms in sorted(stages.items(), key=lambda x: -x[1]):
    print(f"  {s:15} {ms:4} ms  {'#' * (ms // 25)}")
