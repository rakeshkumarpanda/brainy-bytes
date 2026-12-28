# 2.6 Rate limiting and load shedding
# Example "bucket" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A token bucket without a clock that ticks. The tokens are worked out when a request comes.
class Bucket:
    def __init__(self, size, per_second):
        self.size, self.rate = size, per_second
        self.tokens, self.last = size, 0.0              # a new customer starts with a full bucket

    def allow(self, now):
        gained = (now - self.last) * self.rate
        self.tokens = min(self.size, self.tokens + gained)   # never more than the bucket can hold
        self.last = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

bucket = Bucket(size=4, per_second=0.5)
for now in (0, 0, 0, 0, 0, 1, 2, 2.5, 4, 20, 20):
    ok = bucket.allow(now)
    print(f"second {now:4}: {'yes' if ok else 'no '}   {bucket.tokens:.2f} tokens left")
