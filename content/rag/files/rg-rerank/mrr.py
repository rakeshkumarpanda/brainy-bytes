# 2.1 Re-ranking: a careful second look
# Example "mrr" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Measure what re-ranking buys: mean reciprocal rank of the right page before and after
before = [3, 1, 5, 2, 8, 1, 4]        # position of the right page after the first pass, per question
after = [1, 1, 2, 1, 3, 1, 1]         # after re-ranking the top 10

mrr = lambda ranks: sum(1 / r for r in ranks) / len(ranks)
print("MRR first pass:", round(mrr(before), 3))
print("MRR re-ranked: ", round(mrr(after), 3))
print("right page at 1:", sum(r == 1 for r in before), "->", sum(r == 1 for r in after), "of", len(before))
