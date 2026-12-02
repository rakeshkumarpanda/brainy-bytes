# 1.3 LLMOps: running LLM apps
# Example "retry" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Retry with exponential backoff and jitter when the API says "slow down" (429) or has a server error
import random

random.seed(3)
replies = [429, 429, 529, 200]                 # what the server returns on each try
delay = 1.0
for attempt, status in enumerate(replies, start=1):
    if status == 200:
        print(f"try {attempt}: success")
        break
    wait = delay + random.uniform(0, delay)    # jitter spreads clients out
    print(f"try {attempt}: status {status}, wait {wait:.1f} s")
    delay *= 2                                 # 1, 2, 4 seconds ...
