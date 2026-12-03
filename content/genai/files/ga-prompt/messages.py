# 1.1 Prompt engineering: clear instructions that work
# Example "messages" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# The message list most chat APIs use: a system prompt plus alternating user and assistant turns
system = "You are a concise travel assistant. Answer in at most two sentences."
messages = [
    {"role": "user", "content": "Best month to visit Kerala?"},
    {"role": "assistant", "content": "October to March, when it is cooler and drier."},
    {"role": "user", "content": "And for the monsoon festivals?"},     # depends on the earlier turns
]
print("system:", system)
for m in messages:
    print(f"{m['role']:9s}: {m['content']}")
print("The API is stateless: you send the whole list every time, so the model can see the earlier turns.")
