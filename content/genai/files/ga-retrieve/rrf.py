# 2.1 Better retrieval: BM25, hybrid search and reranking
# Example "rrf" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Reciprocal rank fusion of a keyword list and a vector list
keyword = ["D3", "D1", "D5", "D7"]
vector = ["D1", "D4", "D3", "D2"]

def rrf(lists, k=60):
    score = {}
    for ranking in lists:
        for rank, doc in enumerate(ranking, start=1):
            score[doc] = score.get(doc, 0) + 1 / (k + rank)
    return sorted(score.items(), key=lambda p: -p[1])

for doc, s in rrf([keyword, vector]):
    print(doc, round(s, 4))
