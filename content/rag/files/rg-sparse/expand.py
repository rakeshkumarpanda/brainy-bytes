# 1.1 Sparse vectors and learned keywords
# Example "expand" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Why learned expansion helps: the question and the page share no word until related words are added
page = {"money": 1.1, "back": 0.7, "return": 0.9}
question = {"refund": 1.0}
expanded = {"refund": 1.0, "money": 0.5, "return": 0.4}    # what a SPLADE style model might add

def ip(a, b):
    return sum(v * b.get(k, 0) for k, v in a.items())

print("plain words:", ip(question, page))
print("with expansion:", round(ip(expanded, page), 2))
