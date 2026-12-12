# 2.2 Evaluating RAG end to end
# Example "triad" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The RAG triad with word overlap standing in for an LLM judge
STOP = {"the", "a", "an", "of", "for", "are", "is", "how", "long", "does", "do", "to", "you", "it", "as"}

def words(s):
    ws = {w.strip(".,?").lower() for w in s.split()} - STOP
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in ws}   # refunds and refund match

def cover(part, whole):
    p = words(part)
    return len(p & words(whole)) / len(p) if p else 0.0

cases = [
    ("good",   "How long does an XJ-4471 refund take?", "Refunds for the XJ-4471 are paid within 7 days.", "XJ-4471 refunds are paid within 7 days."),
    ("wrong",  "How long does an XJ-4471 refund take?", "Delivery takes 2 to 5 days.",                     "Delivery takes 2 to 5 days."),
    ("made",   "How long does an XJ-4471 refund take?", "Refunds for the XJ-4471 are paid within 7 days.", "Paid within 7 days. You also get a free charger."),
]
for name, q, ctx, ans in cases:
    sents = [s.strip() for s in ans.split(".") if s.strip()]
    grounded = sum(cover(s, ctx) >= 0.6 for s in sents) / len(sents)
    print(f"{name:6} context relevance {cover(q, ctx):.2f}  groundedness {grounded:.2f}  answer relevance {cover(q, ans):.2f}")
