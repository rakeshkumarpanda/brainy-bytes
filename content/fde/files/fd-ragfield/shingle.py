# 3.6 RAG on the customer’s messy documents
# Example "shingle" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Find near duplicate and stale documents before they enter the index.
# Word 3-shingles and Jaccard similarity, then keep only the newest version of each family.
docs = {
    "travel-policy-v1.docx": (2023, "staff may book economy class for flights under six hours and must use the travel portal"),
    "travel-policy-v2.docx": (2025, "staff may book economy class for flights under eight hours and must use the travel portal"),
    "travel-policy-copy.pdf": (2025, "staff may book economy class for flights under eight hours and must use the travel portal"),
    "expenses-guide.pdf":    (2024, "claim meals within thirty days and attach a receipt for every item above ten euros"),
}

def shingles(text, k=3):
    w = text.split()
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}

def jaccard(a, b):
    return len(a & b) / len(a | b)

names = list(docs)
sets = {n: shingles(docs[n][1]) for n in names}
families = []
for i, a in enumerate(names):
    for b in names[i + 1:]:
        s = jaccard(sets[a], sets[b])
        if s >= 0.6:
            print(f"{s:.2f}  {a} ~ {b}")
            for fam in families:
                if a in fam or b in fam:
                    fam.update([a, b])
                    break
            else:
                families.append({a, b})

for fam in families:
    keep = max(sorted(fam), key=lambda n: docs[n][0])
    print("family", sorted(fam), "-> index only", keep)
