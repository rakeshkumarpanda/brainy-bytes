# 1.4 Requirements, availability and scalability
# Example "chain" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Availability of parts in a row, of copies side by side, and of copies that share a cause of failure.
def in_a_row(parts):
    total = 1.0
    for a in parts:
        total *= a                                # every part must be up
    return total

def copies(a, n):
    return 1 - (1 - a) ** n                       # down only when all n are down

def copies_with_shared_cause(a, n, shared):
    down = 1 - a
    common = down * shared                        # this share of the failures hits all copies together
    alone = down - common
    return 1 - (common + alone ** n)

HOURS = 365 * 24
def show(name, a):
    print(f"{name:34s} {a:.4%}   down {(1 - a) * HOURS:6.2f} hours a year")

one = 0.999
show("one part", one)
show("three parts in a row", in_a_row([one, one, one]))
show("three parts, two copies of each", in_a_row([copies(one, 2)] * 3))
show("one part, two copies", copies(one, 2))
show("two copies, 10% shared failures", copies_with_shared_cause(one, 2, 0.10))
