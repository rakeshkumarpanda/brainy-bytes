# 2.3 Sampling and the context window: how the next token is chosen
# Example "budget" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Budget a context window: everything the model sees and writes must fit
window = 200_000
parts = {"system prompt": 3_000, "tool definitions": 4_000, "retrieved documents": 120_000,
         "chat history": 40_000, "user question": 500}
used = sum(parts.values())
for name, n in parts.items():
    print(f"{name:20s} {n:8,d} tokens")
print(f"{'total input':20s} {used:8,d} tokens")
print(f"room left for the answer: {window - used:,d} tokens")
if window - used < 8_000:
    print("Too tight: trim history or retrieve fewer documents.")
