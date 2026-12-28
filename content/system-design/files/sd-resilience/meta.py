# 6.7 Resilience: when the neighbours are in trouble
# Example "meta" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The example of the HotOS paper: a database that can answer 300 requests per second, and an outage of 10 seconds.
LIMIT = 300

def day(new, budget=None, push=None):
    """new: requests per second. budget: at most so many retries per second. push: second in which we let only 100 in."""
    failed, back_at = 0, None
    for second in range(1, 61):
        gone = 11 <= second <= 20                          # the network is away
        arriving = 100 if push and push <= second < push + 3 else new
        retries = failed if budget is None else min(failed, budget)
        demand = arriving + retries
        ok = not gone and demand <= LIMIT                  # above the limit every answer is too late
        failed = 0 if ok else arriving                     # each failed request is repeated once
        if second > 20 and ok and back_at is None:
            back_at = second
    return f"works again in second {back_at}" if back_at else "still down after 60 seconds"

for new in (140, 150, 160, 280):
    print(f"{new} per second, every failure repeated once: {day(new)}")
print("280 per second, at most 15 retries per second:", day(280, budget=15))
print("280 per second, only 100 let in from second 40 to 42:", day(280, push=40))
