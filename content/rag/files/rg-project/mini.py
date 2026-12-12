# 2.2 Capstone: Ask the Handbook
# Example "mini" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The capstone in miniature: ingest, chunk, hybrid search, answer with citations, evaluate
import math, re
from collections import Counter

HANDBOOK = """# Leave
Staff get 25 days of paid leave a year. Unused leave of up to 5 days carries over.
# Expenses
Claim travel expenses within 30 days. Keep every receipt.
# Laptops
IT replaces laptops every 4 years. Report a lost laptop to IT at once."""

def chunks(md):                                   # one chunk per sentence, with its heading
    out, head = [], ""
    for line in md.splitlines():
        if line.startswith("# "):
            head = line[2:]
        else:
            out += [(head, s.strip()) for s in re.findall(r"[^.]+\.", line)]
    return out

def words(t):
    return [w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in {"a", "of", "to", "the", "at", "up", "every", "how", "do", "i", "my", "many"}]

C = chunks(HANDBOOK)
df = Counter(w for h, b in C for w in set(words(h + " " + b)))

def keyword(q):                                   # idf weighted word match
    s = [(sum(math.log(len(C) / df[w]) for w in set(words(q)) & set(words(h + " " + b))), i) for i, (h, b) in enumerate(C)]
    return [i for sc, i in sorted(s, reverse=True) if sc > 0]

def meaning(q):                                   # stand in for vector search: heading match first
    return sorted(range(len(C)), key=lambda i: -len(set(words(q)) & set(words(C[i][0] + " " + C[i][1]))))

def hybrid(q, k=2):
    score = Counter()
    for ranked in (keyword(q), meaning(q)):
        for r, i in enumerate(ranked, start=1):
            score[i] += 1 / (60 + r)
    return [i for i, s in score.most_common(k)]

golden = {"How many leave days carry over?": 1, "When must I claim expenses?": 2, "What if I lose my laptop?": 5}
hits = 0
for q, want in golden.items():
    top = hybrid(q)
    hits += want in top
    print(f"{q:34} -> [1] {C[top[0]][1]}")
print(f"hit rate@2: {hits}/{len(golden)}")
