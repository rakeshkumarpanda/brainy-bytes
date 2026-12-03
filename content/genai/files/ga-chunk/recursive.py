# 1.3 Chunking: preparing documents for retrieval
# Example "recursive" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A small recursive splitter: try to cut at paragraphs, then lines, then sentences, then spaces
def split(text, limit, seps=("\n\n", "\n", ". ", " ")):
    if len(text) <= limit:
        return [text]
    sep = next((s for s in seps if s in text), None)
    if sep is None:
        return [text[i:i + limit] for i in range(0, len(text), limit)]
    parts, out, cur = text.split(sep), [], ""
    for p in parts:
        piece = p if not cur else cur + sep + p
        if len(piece) <= limit:
            cur = piece
        else:
            if cur:
                out.append(cur)
            cur = p if len(p) <= limit else ""
            if len(p) > limit:
                out += split(p, limit, seps[seps.index(sep) + 1:])
    if cur:
        out.append(cur)
    return out

doc = "Returns\nItems must be unused. Keep the box.\n\nRefunds\nRefunds take 5 days. Card refunds may take longer."
for c in split(doc, 40):
    print(repr(c))
