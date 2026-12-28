# 6.9 Testing distributed systems
# Example "simulate" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A whole small world in one program: a client, a bank, and a network that loses, delays and doubles. One seed rules it.
import heapq
import random

def world(seed, remember_all=False, log=None):
    rng, clock, events, number = random.Random(seed), 0.0, [], 0
    balance, seen, last, confirmed = 100, set(), None, set()

    def send(to, message):
        nonlocal number
        for _ in range(rng.choices((0, 1, 2), (2, 96, 2))[0]):      # lost, delivered, or delivered twice
            number += 1
            heapq.heappush(events, (clock + rng.uniform(0.01, 0.9), number, to, message))

    def later(seconds, message):
        nonlocal number
        number += 1
        heapq.heappush(events, (clock + seconds, number, "client", message))

    for payment in (1, 2, 3):                                      # three payments of 10
        later(payment, ("pay", payment))
    while events and clock < 60:
        clock, _, to, (kind, payment) = heapq.heappop(events)      # the clock jumps to the next event
        if log is not None:
            log.append(f"{clock:6.2f} s  {to:6s} {kind} {payment}")
        if to == "client" and kind == "pay" and payment not in confirmed:
            send("bank", ("take", payment))
            later(2, ("pay", payment))                             # no answer after two seconds: once more
        elif to == "client" and kind == "done":
            confirmed.add(payment)
        elif to == "bank":
            known = payment in seen if remember_all else payment == last
            if not known:
                balance -= 10
            seen.add(payment)
            last = payment
            send("client", ("done", payment))
    return balance

SEEDS = 300
bad = [s for s in range(SEEDS) if world(s) != 70]
print(f"the bank remembers the last payment: {len(bad)} of {SEEDS} worlds are wrong, first seed {bad[0]}")
diary = []
print("seed", bad[0], "again:", world(bad[0], log=diary), "and again:", world(bad[0]))
print("\n".join(d for d in diary if "take" in d))
print("the bank remembers all payments:", sum(world(s, remember_all=True) != 70 for s in range(SEEDS)), "wrong")
