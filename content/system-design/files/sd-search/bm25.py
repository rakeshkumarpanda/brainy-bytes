# 2.7 Search and typeahead
# Example "bm25" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# BM25 by hand: four tiny pages and the question "red teapot".
from math import log

pages = {"A": "red teapot", "B": "teapot with red lid and cup", "C": "red red red scarf", "D": "green tea for two"}
question = ["red", "teapot"]
k1, b = 1.2, 0.75

texts = {name: text.split() for name, text in pages.items()}
N = len(texts)
average = sum(len(t) for t in texts.values()) / N

idf = {}
for word in question:
    n = sum(word in t for t in texts.values())               # pages that contain the word
    idf[word] = log(1 + (N - n + 0.5) / (n + 0.5))
    print(f"{word:7s} in {n} of {N} pages, weight {idf[word]:.4f}")

for name, text in texts.items():
    size = 1 - b + b * len(text) / average                   # 1 for a page of average length
    score, parts = 0, []
    for word in question:
        f = text.count(word)
        part = idf[word] * f * (k1 + 1) / (f + k1 * size)
        parts.append(round(part, 3))
        score += part
    print(f"{name}: length {len(text)}, size factor {size:.3f}, parts {parts}, score {score:.3f}")
