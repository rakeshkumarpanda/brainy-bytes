# 2.2 Evaluating RAG: retrieval and answer quality
# Example "ndcg" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# nDCG: graded relevance (2 = perfect, 1 = partly useful, 0 = useless), discounted by position
import math
def dcg(gains):
    return sum(g / math.log2(i + 1) for i, g in enumerate(gains, start=1))

ranked = [1, 2, 0, 1]                    # relevance of results in the order we returned them
ideal = sorted(ranked, reverse=True)     # best possible order: [2, 1, 1, 0]
print("DCG ", round(dcg(ranked), 3))
print("IDCG", round(dcg(ideal), 3))
print("nDCG", round(dcg(ranked) / dcg(ideal), 3))
