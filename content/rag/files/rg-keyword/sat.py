# 1.2 Keyword search: inverted indexes, TF-IDF and BM25
# Example "sat" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Term frequency saturation: the 10th "refund" helps far less than the 1st (k1 = 1.2, b = 0)
k1 = 1.2
for f in [1, 2, 3, 5, 10, 50]:
    gain = f * (k1 + 1) / (f + k1)
    print(f"{f:3d} times -> {gain:.3f}")
print("Never more than k1 + 1 =", k1 + 1)
