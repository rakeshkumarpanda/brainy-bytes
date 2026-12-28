# 1.5 The design interview method
# Example "burst" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A burst of 20,000 scans a second for one minute meets workers that store fewer. The queue holds the rest.
normal, burst_rate, burst_seconds = 4_000, 20_000, 60

for workers in (4_000, 6_000, 10_000):
    longest = (burst_rate - workers) * burst_seconds       # what flows in and does not flow out
    spare = workers - normal                               # what is left to empty the queue afterwards
    end = f"empty after {burst_seconds + longest / spare:.0f} s" if spare > 0 else "never empty again"
    print(f"workers store {workers:>6,}/s: up to {longest:>7,} waiting, "
          f"the last one waits {longest / workers:>3.0f} s, {end}")
