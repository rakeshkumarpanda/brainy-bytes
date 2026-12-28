# 6.5 Multi-tenancy: many customers on one system
# Example "fair" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One worker, one big customer and two small ones. Who waits how long?
from collections import OrderedDict, deque

jobs = [(0, "whale", i) for i in range(12)] + [(1, "asha", 0), (1, "ben", 0), (2, "asha", 1)]     # (second, tenant, number)

def run(jobs, fair):
    todo, now, waits = deque(sorted(jobs, key=lambda j: j[0])), 0, {}
    lines = OrderedDict()                                     # one waiting line for each tenant
    while todo or lines:
        while todo and todo[0][0] <= now:
            job = todo.popleft()
            lines.setdefault(job[1] if fair else "all", deque()).append(job)
        if lines:
            name, line = next(iter(lines.items()))            # the tenant whose turn it is
            start, tenant, _ = line.popleft()
            waits.setdefault(tenant, []).append(now - start)
            del lines[name]
            if line:
                lines[name] = line                            # back to the end of the round
        now += 1                                              # each job takes one second
    return waits

for name, fair in (("one line for all", False), ("one line for each", True)):
    print(name)
    for tenant, w in run(jobs, fair).items():
        print(f"   {tenant:5s} waits {w}, on average {sum(w) / len(w):.1f} s")
