# 5.4 Improving the question
# Example "route" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Route a question to the right source before searching
ROUTES = [
    ("orders",   ["order", "delivery", "track", "shipped"]),
    ("policies", ["refund", "return", "warranty", "exchange"]),
    ("manuals",  ["battery", "charger", "screen", "settings"]),
]

def route(q):
    words = set(q.lower().replace("?", "").split())
    scored = [(len(words & set(keys)), name) for name, keys in ROUTES]
    best = max(scored)
    return best[1] if best[0] else "all sources"

for q in ["Where is my order?", "Can I return a gift?", "Battery drains fast", "Who founded the company?"]:
    print(f"{q:28} -> {route(q)}")
