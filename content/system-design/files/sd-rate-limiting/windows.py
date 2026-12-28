# 2.6 Rate limiting and load shedding
# Example "windows" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The same requests under three rules. The limit is 5 requests per 60 seconds.
LIMIT, WINDOW = 5, 60
arrivals = [50, 52, 54, 56, 58, 61, 63, 65, 67, 69, 112, 118]      # seconds

def fixed(t, state):
    slot = t // WINDOW                                  # the number of the current minute
    state[slot] = state.get(slot, 0) + 1
    return state[slot] <= LIMIT

def log(t, state):
    times = state.setdefault("times", [])
    while times and times[0] <= t - WINDOW:             # forget what is older than 60 seconds
        times.pop(0)
    if len(times) < LIMIT:
        times.append(t)
        return True
    return False

def two_counters(t, state):
    slot, inside = divmod(t, WINDOW)
    share = (WINDOW - inside) / WINDOW                  # how much of the last minute still counts
    estimate = state.get(slot - 1, 0) * share + state.get(slot, 0)
    if estimate < LIMIT:
        state[slot] = state.get(slot, 0) + 1
        return True
    return False

print("second       ", *(f"{t:3d}" for t in arrivals))
for rule in (fixed, log, two_counters):
    state = {}
    print(f"{rule.__name__:13s}", *("  +" if rule(t, state) else "  ." for t in arrivals))
