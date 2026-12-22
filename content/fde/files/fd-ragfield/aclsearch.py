# 3.6 RAG on the customer’s messy documents
# Example "aclsearch" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A tiny permission aware index: bag of words cosine, group ACLs carried from the source system,
# filter BEFORE ranking, cite the sources, and abstain when nothing good enough is visible.
import math
from collections import Counter

DOCS = {
    "hr/pay-bands-2026.xlsx": ({"hr-team"}, "salary pay bands for every grade in 2026"),
    "hr/leave-policy.pdf":    ({"all-staff"}, "annual leave is 25 days and parental leave pay is 20 weeks"),
    "it/vpn-howto.md":        ({"all-staff"}, "install the vpn client and sign in with single sign on"),
    "fin/q3-forecast.pptx":   ({"finance", "execs"}, "q3 revenue forecast and pay rise budget"),
}
USERS = {"ana": {"all-staff"}, "ben": {"all-staff", "hr-team"}}

def vec(text):
    return Counter(text.lower().split())

def cosine(a, b):
    dot = sum(a[w] * b[w] for w in a)
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())) or 1)

def search(user, question, k=2, floor=0.15):
    q = vec(question)
    allowed = [d for d, (groups, _) in DOCS.items() if groups & USERS[user]]      # filter first
    ranked = sorted(((cosine(q, vec(DOCS[d][1])), d) for d in allowed), reverse=True)[:k]
    hits = [(round(s, 2), d) for s, d in ranked if s >= floor]
    if not hits:
        return "I could not find this in documents you can see. I have sent it to the HR desk.", []
    return "Answer from: " + ", ".join(f"[{i + 1}] {d}" for i, (_, d) in enumerate(hits)), hits

for user in ("ana", "ben"):
    answer, hits = search(user, "what are the salary pay bands")
    print(user, "->", answer, hits)

unsafe = sorted(((cosine(vec("what are the salary pay bands"), vec(t)), d) for d, (_, t) in DOCS.items()), reverse=True)
print("with no filter ana would have seen:", unsafe[0][1])
