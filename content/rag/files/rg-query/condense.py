# 2.2 Improving the question
# Example "condense" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Condense a follow up question with the chat history (a rule based stand in for an LLM rewrite)
import re

history = ["I bought an XJ-4471 phone last week.", "It will not turn on."]
followups = ["How long does a refund take?", "Can I return it?", "What about the charger?"]

def last_product(hist):
    for line in reversed(hist):
        m = re.search(r"\b[A-Z]{2}-\d{4}\b", line)
        if m:
            return m.group(0)
    return None

def condense(q, hist):
    prod = last_product(hist)
    if not prod:
        return q
    q = re.sub(r"\bit\b", f"the {prod}", q)
    return q if prod in q else q.rstrip("?") + f" for the {prod}?"

for q in followups:
    print(f"{q!r:34} -> {condense(q, history)!r}")
