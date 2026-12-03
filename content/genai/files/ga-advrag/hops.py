# 2.3 Advanced RAG: corrective, agentic and graph RAG
# Example "hops" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Multi hop questions need several searches, each one using what the last one found.
# search() is a stand in for a real retriever over a tiny set of facts.
FACTS = {
    "author of the book Malgudi Days": "Malgudi Days was written by R. K. Narayan.",
    "birthplace of R. K. Narayan": "R. K. Narayan was born in Madras (now Chennai).",
}
def search(query):
    return FACTS.get(query, "no result")

question = "In which city was the author of Malgudi Days born?"
step1 = search("author of the book Malgudi Days")
print("hop 1:", step1)
author = step1.split(" by ")[1].rstrip(".")
step2 = search(f"birthplace of {author}")
print("hop 2:", step2)
print("answer: Madras (now Chennai), found by chaining two searches")
