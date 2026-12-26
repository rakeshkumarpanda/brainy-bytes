# 4.1 The trouble with distributed systems
# Example "phi" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The phi detector does not say dead or alive. It says how surprising the silence is.
import math

def phi(silence, gaps):
    mean = sum(gaps) / len(gaps)
    spread = math.sqrt(sum((g - mean) ** 2 for g in gaps) / len(gaps))
    spread = max(spread, 50)                          # never believe that a line is perfect
    later = 0.5 * math.erfc((silence - mean) / (spread * math.sqrt(2)))
    return -math.log10(later) if later > 0 else math.inf

calm  = [1000, 990, 1010, 1005, 995, 1000, 1010, 990]        # ms between heartbeats, a good line
shaky = [700, 1500, 900, 1300, 600, 1400, 1000, 1100]        # the same average, a bad line

print("silence   phi on the calm line   phi on the shaky line")
for silence in (1000, 1100, 1200, 1300, 1500, 2000, 2500):
    a, b = phi(silence, calm), phi(silence, shaky)
    print(f"{silence:5d} ms   {a:20.1f}   {b:21.1f}")
