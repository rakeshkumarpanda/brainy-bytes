# 6.2 Realtime: long polling, SSE, WebSockets and presence
# Example "storm" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A gateway with 60,000 open lines stops. How many clients knock in each second?
import random
from collections import Counter

random.seed(7)
clients = 60_000

def worst_second(spread):                     # each client waits a random time before it comes back
    seconds = Counter(int(random.random() * spread) for _ in range(clients))
    return max(seconds.values())

print("all at once:      ", f"{clients:,}", "in the first second")
for spread in (5, 30, 120):
    print(f"spread over {spread:3d} s:", f"{worst_second(spread):6,}", "in the worst second, on average", f"{clients // spread:,}")

logins = 2_000                                # what the login service can take in a second
print("time the login service needs in any case:", clients // logins, "s")
