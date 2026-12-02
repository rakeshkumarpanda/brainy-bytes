# 2.1 LLM APIs: calling models from code
# Example "cost" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# What does one call cost? Prices are dollars per million tokens (Claude API list prices)
PRICES = {
    "claude-opus-5-5":   (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5":  (0.10, 0.50),    # for prompts up to 100K tokens
}

def cost(model, input_tokens, output_tokens, batch=False):
    pin, pout = PRICES[model]
    dollars = (input_tokens * pin + output_tokens * pout) / 1_000_000
    return dollars / 2 if batch else dollars     # the Batches API costs half

for model in PRICES:
    one = cost(model, 2_000, 500)
    print(f"{model:18s} one call ${one:.5f}   10,000 calls ${one * 10_000:8.2f}   as a batch ${cost(model, 2_000, 500, True) * 10_000:8.2f}")
