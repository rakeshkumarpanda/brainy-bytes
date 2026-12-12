# 6.5 Graph based retrieval
# Example "extract" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Turn sentences into (entity, relation, entity) triples. Real systems ask an LLM to do this.
import re

text = [
    "The XJ-4471 has a Battery B7.",
    "Battery B7 is made by VoltCo.",
    "VoltCo is based in Pune.",
    "The XJ-4471 ships with a Charger C2.",
]
PATTERNS = [
    (r"(?:The )?(.+?) has an? (.+)\.", "has part"),
    (r"(.+?) is made by (.+)\.", "made by"),
    (r"(.+?) is based in (.+)\.", "based in"),
    (r"(?:The )?(.+?) ships with an? (.+)\.", "ships with"),
]
triples = []
for s in text:
    for pat, rel in PATTERNS:
        m = re.fullmatch(pat, s)
        if m:
            triples.append((m.group(1), rel, m.group(2)))
            break
for t in triples:
    print(t)
