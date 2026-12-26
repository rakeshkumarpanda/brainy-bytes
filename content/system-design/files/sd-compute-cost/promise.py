# 7.7 Compute, autoscaling and cost
# Example "promise" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How many machines should we promise to pay for during a whole year?
# m7i.large, Linux, N. Virginia, read on 25 December 2026: price per hour without and with a promise of one year.
FULL, PROMISED = 0.1008, 0.06668
need = [4, 3, 3, 5, 8, 10, 12, 12, 11, 9, 7, 5]          # machines in use, for each two hours of a day

def day(promise):
    extra = sum([max(0, n - promise) for n in need])      # rented when needed
    return 2 * (12 * promise * PROMISED + extra * FULL)

print(f"a promised machine must work more than {PROMISED / FULL:.0%} of the time")
best = min(range(13), key=day)
for k in (0, 3, 5, 7, 9, 12):
    busy = sum([n >= k for n in need]) / 12
    print(f"promise {k:2}: {day(k):6.2f} per day, machine number {k} works {busy:.0%} of the time")
print(f"best: {best} machines, {1 - day(best) / day(0):.0%} saved")
