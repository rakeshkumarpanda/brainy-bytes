# 1.3 LLMOps: running LLM apps
# Example "cache" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# The saving from prompt caching on a long, repeated system prompt
price_in = 4 / 1_000_000            # dollars per input token (example: a large model)
system_tokens, question_tokens, calls = 6000, 200, 10_000

no_cache = calls * (system_tokens + question_tokens) * price_in
write = system_tokens * price_in * 1.25                     # first call writes the cache
reads = (calls - 1) * system_tokens * price_in * 0.05        # later calls read it at a twentieth
fresh = calls * question_tokens * price_in
with_cache = write + reads + fresh
print(f"without caching: ${no_cache:,.2f}")
print(f"with caching:    ${with_cache:,.2f}  (assumes every call hits the cache)")
print(f"saved: {100 * (1 - with_cache / no_cache):.0f}%")
