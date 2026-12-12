# 1.2 Chunking strategies
# Example "sizes" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Fixed size chunks with overlap versus packing whole sentences
import re

text = ("Refunds for the XJ-4471 are paid within 7 days of the return. Keep the original box. "
        "Money goes back to the card you paid with. Gift cards are refunded as store credit.")

def fixed(t, size, overlap):
    step = size - overlap
    return [t[i:i + size] for i in range(0, len(t), step) if t[i:i + size].strip()]

def by_sentence(t, size):
    out, cur = [], ""
    for s in re.findall(r"[^.]+\.", t):
        s = s.strip()
        if cur and len(cur) + 1 + len(s) > size:
            out.append(cur)
            cur = s
        else:
            cur = (cur + " " + s).strip()
    return out + [cur] if cur else out

print("fixed 60, overlap 15:")
for c in fixed(text, 60, 15):
    print("  |" + c + "|")
print("whole sentences, up to 90:")
for c in by_sentence(text, 90):
    print("  |" + c + "|")
