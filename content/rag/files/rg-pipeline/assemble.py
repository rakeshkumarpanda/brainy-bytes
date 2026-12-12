# 2.1 The full RAG pipeline
# Example "assemble" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Context assembly: remove duplicates, keep within a token budget, put the best passages at the edges
hits = [  # (score, source, text) after hybrid search and re-ranking, best first
    (0.92, "refunds.md#2", "Refunds for the XJ-4471 are paid within 7 days of the return."),
    (0.88, "refunds.md#3", "Money goes back to the card you paid with."),
    (0.88, "faq.md#9",     "Money goes back to the card you paid with."),
    (0.61, "returns.md#1", "Returns need the original box and receipt."),
    (0.40, "battery.md#1", "The XJ-4471 battery lasts about two days."),
]
BUDGET = 30          # tokens allowed for sources in this tiny example
MIN_SCORE = 0.5

def tokens(text):
    return len(text.split())                 # a rough count, real code uses the model tokenizer

seen, picked, used = set(), [], 0
for score, src, text in hits:
    if score < MIN_SCORE or text in seen:
        continue
    if used + tokens(text) > BUDGET:
        break
    seen.add(text)
    picked.append((src, text))
    used += tokens(text)

# best first and second best last: models read the start and end of a prompt most reliably
order = picked[0::2] + picked[1::2][::-1]
for n, (src, text) in enumerate(order, start=1):
    print(f"[{n}] ({src}) {text}")
print("tokens used:", used)
