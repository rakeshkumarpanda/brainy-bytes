# 1.2 Keyword search: inverted indexes, TF-IDF and BM25
# Example "index" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# An inverted index: for every word, the list of pages that contain it
pages = [
    "refund policy refund within 7 days",
    "shipping takes 3 to 5 days",
    "return a damaged product for a refund",
]
index = {}
for page_id, text in enumerate(pages):
    for word in set(text.split()):
        index.setdefault(word, []).append(page_id)

print("refund ->", sorted(index["refund"]))
print("days   ->", sorted(index["days"]))
# Search for pages that have BOTH words: intersect the two lists
print("refund AND days ->", sorted(set(index["refund"]) & set(index["days"])))
