# 2.3 Advanced RAG: corrective, agentic and graph RAG
# Example "crag" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Corrective RAG as plain logic: grade, then answer, search again, or admit the gap
def route(scores, threshold=0.6, web_allowed=True):
    kept = [i for i, s in enumerate(scores) if s >= threshold]
    if kept:
        return f"answer from chunks {kept}"
    if web_allowed:
        return "rewrite the query, search the web, answer from the new sources"
    return "say: I could not find this in our documents"

for scores, web in [([0.82, 0.35, 0.20], True), ([0.31, 0.22], True), ([0.31, 0.22], False)]:
    print(scores, "web" if web else "no web", "->", route(scores, web_allowed=web))
