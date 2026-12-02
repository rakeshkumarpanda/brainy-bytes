# 3.3 WAF, rate limits and application monitoring: the OWASP Core Rule Set in practice
# Example "bucket" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Token bucket rate limiting: steady refills, short bursts allowed, floods refused
class Bucket:
    def __init__(self, rate_per_s, burst):
        self.rate, self.cap, self.tokens, self.t = rate_per_s, burst, burst, 0.0
    def allow(self, now):
        self.tokens = min(self.cap, self.tokens + (now - self.t) * self.rate)
        self.t = now
        if self.tokens >= 1:
            self.tokens -= 1; return True
        return False

b = Bucket(rate_per_s=2, burst=5)
times = [0, 0, 0, 0, 0, 0, 0, 0.5, 1.0, 1.0, 1.0, 3.0]
print(" ".join(f"{t}:{'ok' if b.allow(t) else 'no'}" for t in times))
print("A real user rarely hits the limit. A script sending hundreds a second is slowed to 2 per second.")
