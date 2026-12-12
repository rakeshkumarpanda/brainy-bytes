# 6.4 Evaluating RAG end to end
# Example "blame" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Blame the right stage: was the gold page retrieved, and was the answer right?
log = [  # one row per golden question from an evaluation run
    {"q": 1, "gold_in_top5": True,  "answer_ok": True},
    {"q": 2, "gold_in_top5": False, "answer_ok": False},
    {"q": 3, "gold_in_top5": True,  "answer_ok": False},
    {"q": 4, "gold_in_top5": True,  "answer_ok": True},
    {"q": 5, "gold_in_top5": False, "answer_ok": True},
    {"q": 6, "gold_in_top5": False, "answer_ok": False},
]
buckets = {"working": [], "fix retrieval": [], "fix generation": [], "lucky or gold set wrong": []}
for r in log:
    if r["gold_in_top5"] and r["answer_ok"]:
        buckets["working"].append(r["q"])
    elif not r["gold_in_top5"] and not r["answer_ok"]:
        buckets["fix retrieval"].append(r["q"])
    elif r["gold_in_top5"]:
        buckets["fix generation"].append(r["q"])
    else:
        buckets["lucky or gold set wrong"].append(r["q"])
for k, v in buckets.items():
    print(f"{k:24} {v}")
