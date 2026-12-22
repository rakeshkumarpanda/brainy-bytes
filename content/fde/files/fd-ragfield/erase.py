# 3.6 RAG on the customer’s messy documents
# Example "erase" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A person asks to be erased, or a document is deleted in the source.
# Follow the id into every copy the RAG system made, delete it, then prove nothing is left.
stores = {
    "chunk index":    {"doc-17#0": "doc-17", "doc-17#1": "doc-17", "doc-20#0": "doc-20"},
    "vector store":   {"v-91": "doc-17", "v-92": "doc-17", "v-93": "doc-20"},
    "answer cache":   {"q:leave rules": "doc-17", "q:vpn": "doc-20"},
    "eval set":       {"case-4": "doc-17"},
    "trace log":      {"req-881": "doc-17"},
}
FRESHNESS_SLA_MIN = 60   # agreed in the scope: a source change shows up within 60 minutes

def erase(doc):
    report = {}
    for name, store in stores.items():
        gone = [k for k, d in store.items() if d == doc]
        for k in gone:
            del store[k]
        report[name] = len(gone)
    return report

print("deleted per store:", erase("doc-17"))
left = [name for name, s in stores.items() if "doc-17" in s.values()]
print("copies left anywhere:", left or "none")

events = [("doc-20 edited", 0, 25), ("doc-33 added", 10, 95), ("doc-17 deleted", 20, 40)]
for what, changed, indexed in events:
    lag = indexed - changed
    print(f"{what:15s} lag {lag:3d} min  {'ok' if lag <= FRESHNESS_SLA_MIN else 'BREACH of the ' + str(FRESHNESS_SLA_MIN) + ' min SLA'}")
