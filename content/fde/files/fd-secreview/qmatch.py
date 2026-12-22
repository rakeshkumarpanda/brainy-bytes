# 4.3 Passing the customer’s security review
# Example "qmatch" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Match incoming questionnaire questions to a reusable answer library with TF-IDF and cosine similarity.
# Anything below the threshold goes to an engineer instead of getting a guessed answer.
import math, re

LIBRARY = {
    "ENC-01": "Is customer data encrypted at rest and in transit",
    "AI-01": "Do you train or fine tune models on customer data",
    "AI-02": "How long are prompts and model outputs retained",
    "IR-01": "Describe your incident response and breach notification process",
}

STOP = set("a an the and or of in on at to for do you your our is are be will can how what by with".split())

def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]

DOCS = {k: words(v) for k, v in LIBRARY.items()}
VOCAB = {w for ws in DOCS.values() for w in ws}
IDF = {w: math.log((1 + len(DOCS)) / (1 + sum(w in ws for ws in DOCS.values()))) + 1 for w in VOCAB}

def vector(ws):
    return {w: ws.count(w) * IDF.get(w, 0) for w in set(ws)}

VECS = {k: vector(ws) for k, ws in DOCS.items()}

def cosine(a, b):
    dot = sum(a[w] * b.get(w, 0) for w in a)
    norm = math.sqrt(sum(x * x for x in a.values())) * math.sqrt(sum(x * x for x in b.values()))
    return dot / norm if norm else 0.0

def best(question, threshold=0.3):
    q = vector(words(question))
    score, key = max((cosine(q, v), k) for k, v in VECS.items())
    return (key if score >= threshold else "ENGINEER"), round(score, 2)

for q in ["Will our prompts be used to train your models?",
          "What is your retention period for prompts and outputs?",
          "Can the agent delete records in our CRM without approval?"]:
    key, score = best(q)
    print(f"{key:9s} {score:4.2f}  {q}")
