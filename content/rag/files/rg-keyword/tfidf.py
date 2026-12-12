# 1.2 Keyword search: inverted indexes, TF-IDF and BM25
# Example "tfidf" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# TF-IDF: a word counts more when it is frequent in this page but rare across all pages
import math

pages = ["cheap phone cheap price", "phone repair shop", "price list for laptops"]
N = len(pages)

def tf_idf(word, page):
    tf = page.split().count(word)
    df = sum(1 for p in pages if word in p.split())
    idf = math.log(N / df) if df else 0.0
    return tf * idf

for word in ["cheap", "phone", "price"]:
    print(word.ljust(6), [round(tf_idf(word, p), 3) for p in pages])
