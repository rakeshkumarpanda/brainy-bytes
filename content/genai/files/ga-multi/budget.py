# 1.3 Multi agent systems and memory
# Example "budget" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Multi agent systems spend more tokens: a rough comparison
chat = 3_000                          # tokens for a normal chat exchange
single_agent = 4 * chat               # about 4 times a chat (Anthropic, 2025)
multi_agent = 15 * chat               # about 15 times a chat
price = 10 / 1_000_000                # dollars per token, a mid range model
for name, t in [("chat", chat), ("single agent", single_agent), ("multi agent", multi_agent)]:
    print(f"{name:13s} {t:7,d} tokens  about ${t * price:.3f}")
