# 8.4 Collaborative editing and offline sync
# Example "crdt" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Letters with names. To merge two copies means to put their letters together.
from itertools import permutations

START = (0, "")


def show(letters, deleted):
    out = []

    def walk(name):
        if name != START and name not in deleted:
            out.append(letters[name][1])
        for child in sorted((n for n in letters if letters[n][0] == name), reverse=True):    # the newest name first
            walk(child)
    walk(START)
    return "".join(out)


def typed(who, clock, after, word):
    letters = {}
    for ch in word:
        clock += 1
        letters[(clock, who)] = (after, ch)              # name: number and person
        after = (clock, who)
    return letters


base = typed("asha", 0, START, "Hi you")                 # names (1, asha) to (6, asha)
asha = typed("asha", 6, (2, "asha"), " dear")            # after the i, offline
ben = typed("ben", 6, (2, "asha"), ", all")
gone = {(4, "asha"), (5, "asha"), (6, "asha")}           # Ben also deletes "you"
print("asha sees ", show(base | asha, set()))
print("ben sees  ", show(base | ben, gone))

parts = [(base, set()), (asha, set()), (ben, set()), ({}, gone), (asha, set())]     # the last one comes twice
results = set()
for order in permutations(parts):
    letters, deleted = {}, set()
    for more, dead in order:
        letters |= more
        deleted |= dead
    results.add(show(letters, deleted))
print("all 120 orders of arrival give:", results)
print("letters kept for", len(show(letters, deleted)), "visible ones:", len(letters))
