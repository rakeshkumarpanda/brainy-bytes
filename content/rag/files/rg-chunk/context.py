# 1.2 Chunking strategies
# Example "context" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Contextual chunks: put a short note about the document in front of each chunk before embedding
doc = {"title": "XJ-4471 help centre", "section": "Refunds"}
chunks = ["It is paid within 7 days of the return.", "Gift cards are refunded as store credit."]

def contextualise(chunk, doc):
    # Anthropic's version asks an LLM for 50 to 100 tokens of context per chunk.
    # A heading path is a free, simpler version of the same idea.
    return f"From {doc['title']}, section {doc['section']}. {chunk}"

for c in chunks:
    print(contextualise(c, doc))
