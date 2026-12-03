# 1.3 Chunking: preparing documents for retrieval
# Example "context" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Give each chunk its context: document title and heading path go in front before embedding
doc_title = "Acme Store Help Centre"
sections = [
    (["Returns", "Shoes and clothes"], "You can return them within 30 days."),
    (["Returns", "Electronics"], "You can return them within 7 days."),
]
for path, body in sections:
    enriched = f"{doc_title} > {' > '.join(path)}: {body}"
    print(enriched)
print("Without the heading, 'You can return them within 7 days' does not say what 'them' is.")
