# 6.9 Testing distributed systems
# Example "property" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A small tester for properties. It invents inputs, and when one fails it looks for the simplest one that still fails.
import random

def split(cents, people):                       # the code under test: share a bill
    return [cents // people] * people

def split_fair(cents, people):
    part, rest = divmod(cents, people)
    return [part + 1] * rest + [part] * (people - rest)

def nothing_lost(f, cents, people):             # the property, true for every bill
    parts = f(cents, people)
    return sum(parts) == cents and max(parts) - min(parts) <= 1

def simpler(cents, people):
    for c in (0, cents // 2, cents - 1):
        if 0 <= c < cents:
            yield c, people
    for p in (people // 2, people - 1):
        if 1 <= p < people:
            yield cents, p

def hunt(f, runs=100, seed=1):
    rng = random.Random(seed)
    for i in range(1, runs + 1):
        case = rng.randint(0, 100_000), rng.randint(1, 20)
        if not nothing_lost(f, *case):
            print(f"  try {i}: fails for {case}")
            steps, found = 0, True
            while found:
                found = False
                for s in simpler(*case):
                    if not nothing_lost(f, *s):
                        case, steps, found = s, steps + 1, True
                        break
            return f"simplest case after {steps} steps: {case} gives {f(*case)}"
    return f"{runs} bills, no failure"

print("two examples by hand:", split(100, 4), split(90, 3))
print("split:")
print(" ", hunt(split))
print("split_fair:")
print(" ", hunt(split_fair))
