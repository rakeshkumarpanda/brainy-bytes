# 3.3 System design for FDEs
# Example "ratelimit" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A provider that allows 5 requests per second, a client that respects HTTP 429,
# and exponential backoff with full jitter so retries do not all land at once.
import random

random.seed(3)

class Provider:
    def __init__(self, per_second):
        self.per_second = per_second
        self.used = {}                         # second -> requests accepted
    def call(self, now):
        sec = int(now)
        if self.used.get(sec, 0) >= self.per_second:
            return 429, 1 - (now - sec)        # status, Retry-After in seconds
        self.used[sec] = self.used.get(sec, 0) + 1
        return 200, 0

def backoff(attempt, base=0.2, cap=4.0):
    return random.uniform(0, min(cap, base * 2 ** attempt))   # full jitter

def send(provider, start, max_tries=2):
    now = start
    for attempt in range(max_tries):
        status, retry_after = provider.call(now)
        if status == 200:
            return now - start, attempt
        now += max(retry_after, backoff(attempt))
    return None, max_tries

p = Provider(per_second=5)
results = [send(p, start=0.0) for _ in range(12)]   # 12 requests at the same moment
ok = [r for r in results if r[0] is not None]
print(f"{len(ok)} of 12 succeeded, {len(results) - len(ok)} gave up")
for i, (waited, retries) in enumerate(results, 1):
    print(f"request {i:2d}: retries {retries}, waited {waited:.2f}s" if waited is not None else f"request {i:2d}: gave up after {retries} tries, shed and tell the user to retry")
