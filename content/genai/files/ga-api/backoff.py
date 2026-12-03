# 2.1 LLM APIs: calling models from code
# Example "backoff" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Exponential backoff with jitter: wait base, 2 x base, 4 x base ... with a cap and some randomness
import random
random.seed(42)

def delays(base, retries, cap=30.0, jitter=True):
    out = []
    for attempt in range(retries):
        d = min(cap, base * 2 ** attempt)
        if jitter:
            d = random.uniform(0, d)          # "full jitter": anywhere between 0 and d
        out.append(round(d, 2))
    return out

print("no jitter :", delays(1.0, 6, jitter=False))
print("jitter    :", delays(1.0, 6))
RETRYABLE = {408, 409, 429, 500, 502, 503, 529}
for code in [200, 400, 401, 429, 529]:
    print(code, "retry" if code in RETRYABLE else ("done" if code == 200 else "stop, fix the request"))
