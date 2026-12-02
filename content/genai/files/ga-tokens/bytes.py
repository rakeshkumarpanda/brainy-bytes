# 1.2 Tokens and tokenizers: how text becomes pieces
# Example "bytes" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Why tokenizers start from bytes: every character in every language becomes 1 to 4 bytes in UTF-8
for text in ["cat", "café", "नमस्ते", "你好", "👋"]:
    b = text.encode("utf-8")
    print(f"{text!r:12} characters={len(text):2d} bytes={len(b):2d}  {list(b)[:8]}")
