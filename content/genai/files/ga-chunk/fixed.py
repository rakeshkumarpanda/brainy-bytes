# 1.3 Chunking: preparing documents for retrieval
# Example "fixed" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Fixed size chunks with overlap, counted in words for simplicity (real systems count tokens)
text = ("Refunds are paid within 5 working days. To ask for a refund, open your order and press Return. "
        "Items must be unused and in the original box. Shoes and clothes can be returned within 30 days. "
        "Electronics can be returned within 7 days. Gift cards cannot be returned.")
words = text.split()

def chunk(words, size, overlap):
    step = size - overlap
    out = []
    for start in range(0, len(words), step):
        out.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return out

for i, c in enumerate(chunk(words, 15, 4), 1):
    print(i, c)
