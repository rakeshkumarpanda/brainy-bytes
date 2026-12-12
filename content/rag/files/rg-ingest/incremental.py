# 6.1 Ingesting documents
# Example "incremental" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Incremental ingestion: only re-embed files whose content hash changed
import hashlib

def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]

stored = {                       # what the index already holds: source -> hash
    "refunds.md": sha("Refunds are paid within 7 days."),
    "battery.md": sha("The battery lasts about two days."),
    "old-offer.md": sha("Free case with every phone."),
}
today = {                        # what the folder holds now
    "refunds.md": "Refunds are paid within 5 days.",
    "battery.md": "The battery lasts about two days.",
    "delivery.md": "Delivery takes 2 to 5 days.",
}

new = [s for s in today if s not in stored]
changed = [s for s in today if s in stored and stored[s] != sha(today[s])]
same = [s for s in today if s in stored and stored[s] == sha(today[s])]
gone = [s for s in stored if s not in today]

print("embed (new):     ", new)
print("re-embed (edit): ", changed)
print("skip (same):     ", same)
print("delete (gone):   ", gone)
