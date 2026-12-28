# 6.7 Resilience: when the neighbours are in trouble
# Example "breaker" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A circuit breaker. The clock is handed over, so that we can move it by hand.
class Refused(Exception): pass

class Breaker:
    def __init__(self, clock, limit=3, rest=10):
        self.clock, self.limit, self.rest = clock, limit, rest
        self.state, self.failures, self.opened = "closed", 0, 0
    def call(self, work):
        if self.state == "open":
            if self.clock() < self.opened + self.rest:
                raise Refused("not even tried")
            self.state = "half open"
        try:
            result = work()
        except Exception:
            self.failures += 1
            if self.state == "half open" or self.failures >= self.limit:
                self.state, self.opened = "open", self.clock()
            raise
        self.state, self.failures = "closed", 0
        return result

time = 0
healthy_from = 20
def reviews():
    if time < healthy_from:
        raise ConnectionError("no answer after 1 s")
    return "5 stars"

breaker = Breaker(lambda: time)
waited = 0
for time in (0, 2, 4, 6, 8, 13, 15, 16, 22, 24, 26):
    try:
        answer = breaker.call(reviews)
    except Refused as e:
        answer = f"page without stars ({e})"
    except ConnectionError as e:
        waited += 1
        answer = f"page without stars ({e})"
    print(f"second {time:2d}  {breaker.state:9s} {answer}")
print("customers who waited for nothing:", waited)
