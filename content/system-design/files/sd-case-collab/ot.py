# 8.4 Collaborative editing and offline sync
# Example "ot" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Rewriting changes, and a test of every possible pair on a small text.
NOTHING = ("none", 0, "")


def use(text, change):
    kind, p, ch = change
    if kind == "ins":
        return text[:p] + ch + text[p:]
    if kind == "del":
        return text[:p] + text[p + 1:]
    return text


def rewrite(mine, other, other_first):
    """mine was counted before other happened. Return a change that does the same afterwards."""
    kind, p, ch = mine
    other_kind, q, _ = other
    if kind == "none" or other_kind == "none":
        return mine
    if other_kind == "ins":
        moved = q < p or (q == p and (kind == "del" or other_first))
        return (kind, p + 1, ch) if moved else mine
    if q < p:
        return kind, p - 1, ch
    if kind == "del" and q == p:
        return NOTHING                                   # it is gone already
    return mine


text = "abc"
changes = [("ins", p, ch) for p in range(4) for ch in "XY"] + [("del", p, "") for p in range(3)]
plain = clever = 0
for a in changes:                                        # Asha
    for b in changes:                                    # Ben, at the same moment
        plain += use(use(text, a), b) != use(use(text, b), a)
        at_asha = use(use(text, a), rewrite(b, a, True))
        at_ben = use(use(text, b), rewrite(a, b, False))
        clever += at_asha != at_ben
print(len(changes) ** 2, "pairs of changes")
print("screens differ without rewriting:", plain)
print("screens differ with rewriting:   ", clever)
