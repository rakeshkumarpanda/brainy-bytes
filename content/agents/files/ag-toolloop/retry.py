# 1.2 The tool loop in depth: parallel calls, retries and side effects
# Example "retry" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Retry only errors that may pass on their own, with exponential backoff and jitter
import random
random.seed(7)

RETRYABLE = {408, 429, 500, 502, 503, 504}

def backoff(attempt, base=1.0, cap=20.0):
    wait = min(cap, base * 2 ** attempt)
    return round(random.uniform(0, wait), 2)          # "full jitter" spreads clients apart

def call_with_retry(responses, max_tries=4):
    for attempt, status in enumerate(responses[:max_tries]):
        if status == 200:
            return f"ok after {attempt + 1} tries"
        if status not in RETRYABLE:
            return f"error {status}: do not retry, fix the request"
        print(f"  status {status}, waiting {backoff(attempt)} s")
    return "gave up, report the error to the model"

print(call_with_retry([503, 429, 200]))
print(call_with_retry([400, 200]))
print(call_with_retry([503, 503, 503, 503, 200]))
