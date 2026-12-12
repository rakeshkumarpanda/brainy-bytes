# 2.1 The full RAG pipeline
# Example "pipeline" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The whole pipeline as small steps. Each function stands in for a chapter of this course.
DOCS = {
    "refunds.md": "Refunds for the XJ-4471 are paid within 7 days of the return.",
    "card.md": "Money goes back to the card you paid with.",
    "battery.md": "The XJ-4471 battery lasts about two days.",
}
STOP = {"the", "a", "for", "of", "to", "how", "long", "does", "do", "is", "an", "it", "with", "you", "are"}

def words(s):
    return {w.strip(".,?").lower() for w in s.split()} - STOP

def condense(question, history):             # query rewriting chapter
    product = "XJ-4471" if any("XJ-4471" in h for h in history) else None
    return question.rstrip("?") + f" for the {product}?" if product and product not in question else question

def retrieve(q, k=3):                        # hybrid and re-ranking chapters
    scored = [(len(words(q) & words(t)), src) for src, t in DOCS.items()]
    return [src for s, src in sorted(scored, reverse=True) if s > 0][:k]

def build_prompt(q, sources):
    lines = [f"[{n}] {DOCS[s]}" for n, s in enumerate(sources, start=1)]
    return ("Answer only from the sources and cite them like [1]. "
            "If they do not contain the answer, say you do not know.\n" + "\n".join(lines) + f"\nQuestion: {q}")

def generate(prompt, sources):               # a real app calls a language model here
    return "Refunds are paid within 7 days [1]." if sources else "I do not know."

def check(answer, sources):
    cited = {int(c) for c in __import__("re").findall(r"\[(\d+)\]", answer)}
    return all(1 <= c <= len(sources) for c in cited)

history = ["I bought an XJ-4471."]
q = condense("How long does it take to get a refund?", history)
src = retrieve(q)
prompt = build_prompt(q, src)
answer = generate(prompt, src)
print("standalone:", q)
print("sources:   ", src)
print(prompt)
print("answer:    ", answer, "| citations ok:", check(answer, src))
