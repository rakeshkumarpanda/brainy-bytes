# 1.2 RAG end to end: from question to cited answer
# Example "mini" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A whole RAG pipeline in plain Python: index, retrieve, build the prompt.
# Word count vectors stand in for a real embedding model so it runs anywhere.
import math, re
from collections import Counter

docs = {
    "hours":  "The library opens at 8 am and closes at 6 pm on weekdays.",
    "loans":  "Students can borrow up to 3 books at a time for 14 days.",
    "fines":  "A late book costs a fine of 2 rupees per day.",
    "food":   "Food and drinks are not allowed in the reading hall.",
}
STOP = {"the", "a", "at", "of", "and", "on", "to", "can", "for", "is", "are", "in", "i", "how", "what", "many"}
def vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP)
def cosine(a, b):
    dot = sum(a[w] * b[w] for w in a)
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())) or 1)

index = {name: vec(text) for name, text in docs.items()}          # 1. index once

question = "How many books can I borrow at a time?"
q = vec(question)                                                  # 2. embed the question
ranked = sorted(index, key=lambda n: cosine(q, index[n]), reverse=True)
top = ranked[:2]                                                   # 3. retrieve top k
print("retrieved:", [(n, round(cosine(q, index[n]), 2)) for n in top])

sources = "\n".join(f'<source id="{i + 1}" name="{n}">{docs[n]}</source>' for i, n in enumerate(top))
prompt = f"""<sources>
{sources}
</sources>

Answer the question using only the sources above. Cite the source id like [1].
If the sources do not contain the answer, say you do not know.

Question: {question}"""                                            # 4. augment the prompt
print(prompt)
