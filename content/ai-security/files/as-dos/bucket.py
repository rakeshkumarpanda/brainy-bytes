# 2.3 Unbounded consumption: rate limits, quotas and budgets
# Example "bucket" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Token bucket rate limiting: each user has a bucket that refills at a steady rate. A request needs a token.
class Bucket:
    def __init__(self, size, refill_per_sec):
        self.size, self.rate, self.tokens, self.t = size, refill_per_sec, size, 0.0

    def allow(self, now):
        self.tokens = min(self.size, self.tokens + (now - self.t) * self.rate)
        self.t = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

b = Bucket(size=5, refill_per_sec=1)
times = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 2.0, 2.1, 2.2]
print([("ok" if b.allow(t) else "429") for t in times])
