# 1.3 Security and access control
# Example "acl" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Permission aware retrieval: filter by the reader's groups before ranking, never after answering
docs = [
    {"title": "Salary bands 2026", "groups": {"hr"}, "score": 0.91},
    {"title": "Team wiki page", "groups": {"all"}, "score": 0.88},
    {"title": "Holiday policy", "groups": {"all"}, "score": 0.74},
    {"title": "Sales targets Q1", "groups": {"sales"}, "score": 0.70},
]

def search(user_groups, k=2):
    allowed = [d for d in docs if d["groups"] & (user_groups | {"all"})]
    return [d["title"] for d in sorted(allowed, key=lambda d: -d["score"])[:k]]

for who, groups in [("HR", {"hr"}), ("sales", {"sales"}), ("contractor", set())]:
    print(f"{who:10} -> {search(groups)}")
