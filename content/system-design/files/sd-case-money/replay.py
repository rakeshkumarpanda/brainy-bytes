# 8.7 Design payments, a wallet and a stock exchange
# Example "replay" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The same orders in the same sequence give the same exchange. In another sequence they give another one.
import hashlib
import json


def engine(log, start='{"stock": 10, "money": {}}'):
    state = json.loads(start)                            # begin empty, or from a saved snapshot
    for who, shares in log:                              # one after the other: no clock, no dice, no threads
        n = min(shares, state["stock"])
        state["stock"] -= n
        state["money"][who] = state["money"].get(who, 0) - n * 100
    return json.dumps(state, sort_keys=True)


def mark(state):
    return hashlib.sha256(state.encode()).hexdigest()[:8]


log = [("Asha", 6), ("Bela", 6), ("Chen", 2)]            # the sequencer has given them the numbers 1, 2 and 3
first, second = engine(log), engine(log)
print("first copy ", mark(first), first)
print("second copy", mark(second), second)
other = engine([log[1], log[0], log[2]])
print("other order", mark(other), other)

snapshot = engine(log[:2])                               # saved after order 2, then the machine died
again = engine(log[2:], snapshot)                        # a new machine loads it and replays the rest
print("after the crash", mark(again), "the same as before:", again == first)
