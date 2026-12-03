# 2.1 Output handling and RAG security: safe answers from safe sources
# Example "acl" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Permission aware retrieval: filter by the user's groups BEFORE ranking, so forbidden text never reaches the model
docs = [
    {"id": 1, "text": "leave policy for all staff", "groups": {"all"}},
    {"id": 2, "text": "salary bands for managers", "groups": {"hr"}},
    {"id": 3, "text": "leave carry over rules", "groups": {"all"}},
    {"id": 4, "text": "pending layoffs plan", "groups": {"board"}},
]

def search(query, user_groups, k=2):
    allowed = [d for d in docs if d["groups"] & (user_groups | {"all"})]
    scored = sorted(allowed, key=lambda d: -sum(w in d["text"] for w in query.split()))
    return [d["id"] for d in scored[:k]]

print("staff asks about salary leave:", search("salary leave", {"staff"}))
print("hr asks about salary leave:   ", search("salary leave", {"hr"}))
