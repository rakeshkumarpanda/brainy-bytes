# 2.1 Re-ranking: a careful second look
# Example "twostage" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Two stage retrieval: cheap scores for everything, an expensive scorer for the top N only
import time

pages = {i: f"page {i}" for i in range(10_000)}
fast_score = {i: ((i * 7919) % 1000) / 1000 for i in pages}        # stands in for stored vector similarity
careful = lambda i: ((i * 104729) % 997) / 997                       # stands in for a cross-encoder

COST_FAST, COST_CAREFUL = 0.000002, 0.004                            # seconds per page, rough illustration
for n in [10, 50, 200]:
    shortlist = sorted(pages, key=fast_score.get, reverse=True)[:n]
    top = sorted(shortlist, key=careful, reverse=True)[:3]
    cost = len(pages) * COST_FAST + n * COST_CAREFUL
    print(f"N={n:3d}: re-ranked top 3 {top}, estimated time {cost * 1000:6.1f} ms")
print(f"re-ranking all 10,000 would take about {len(pages) * COST_CAREFUL:.0f} s")
