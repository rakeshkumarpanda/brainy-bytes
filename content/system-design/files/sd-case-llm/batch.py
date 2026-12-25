# 8.12 Design an LLM gateway and the path to the GPU
# Example "batch" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Six requests, a machine with three places. Each request needs as many steps as its answer has words.
need = {"a": 2, "b": 9, "c": 3, "d": 2, "e": 4, "f": 2}
PLACES = 3


def whole_groups():                                       # a new group starts when everybody in the old one is ready
    ready, now, names = {}, 0, list(need)
    for i in range(0, len(names), PLACES):
        group = names[i:i + PLACES]
        for n in group:
            ready[n] = now + need[n]
        now += max(need[n] for n in group)
    return ready, now


def step_by_step():                                       # after each step the free places are given away again
    ready, now, line, busy = {}, 0, list(need), {}
    while line or busy:
        while line and len(busy) < PLACES:
            n = line.pop(0)
            busy[n] = need[n]
        now += 1
        for n in list(busy):
            busy[n] -= 1
            if busy[n] == 0:
                ready[n] = now
                del busy[n]
    return ready, now


for plan in (whole_groups, step_by_step):
    ready, steps = plan()
    work = sum(need.values())
    print(plan.__name__, dict(sorted(ready.items())))
    print("  steps:", steps, " places in use:", round(100 * work / (steps * PLACES)), "percent",
          " average wait:", round(sum(ready.values()) / 6, 1))
