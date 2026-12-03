# 1.2 Tokens and tokenizers: how text becomes pieces
# Example "estimate" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A rough token estimate for English text: about 4 characters per token (a rule of thumb, not exact)
text = "Generative AI models read text as tokens, small pieces that are often parts of words."
chars = len(text)
words = len(text.split())
print("characters:", chars, " words:", words)
print("estimate from characters (/4):", round(chars / 4))
print("estimate from words (x 4/3):", round(words * 4 / 3))
print("For exact counts use the provider's own tokenizer or token counting endpoint.")
