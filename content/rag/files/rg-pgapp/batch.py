# 3.3 A RAG app on pgvector in Python and TypeScript
# Example "batch" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Embed in batches: fewer calls, and retries only resend one batch
def batches(items, size):
    for i in range(0, len(items), size):
        yield items[i:i + size]

texts = [f"chunk {i}" for i in range(1, 251)]
calls = 0
for batch in batches(texts, 64):
    calls += 1
    print(f"call {calls}: {len(batch)} texts, first is {batch[0]!r}")
print("calls:", calls, "instead of", len(texts))
