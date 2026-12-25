# 5.4 Batch and stream processing
# Example "windows" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

SALES = [("10:01", "10:01", 5), ("10:03", "10:04", 7), ("10:04", "10:12", 9),      # the third came late
         ("10:06", "10:07", 3), ("10:11", "10:13", 4), ("10:13", "10:13", 6)]      # (happened, arrived, rupees)


def minutes(clock):
    h, m = clock.split(":")
    return int(h) * 60 + int(m)


def clock(m):
    return f"{m // 60}:{m % 60:02d}"


def tumbling(t, size):
    start = t - t % size
    return [start]


def sliding(t, size, slide):
    start = t - t % slide
    return sorted(s for s in range(start, t - size, -slide))


def count(which, windows):
    total = {}
    for happened, arrived, rupees in SALES:
        t = minutes(happened if which == "happened" else arrived)
        for start in windows(t):
            total[start] = total.get(start, 0) + rupees
    return "  ".join(f"{clock(s)} {v}" for s, v in sorted(total.items()))


def sessions(gap):
    """A session ends when nothing happens for longer than the gap."""
    found = []
    for t, rupees in sorted((minutes(h), r) for h, _, r in SALES):
        if found and t - found[-1][1] <= gap:
            found[-1][1], found[-1][2] = t, found[-1][2] + rupees
        else:
            found.append([t, t, rupees])
    return "  ".join(f"{clock(a)} to {clock(b)} {r}" for a, b, r in found)


print("5 minutes, by arrival:   ", count("arrived", lambda t: tumbling(t, 5)))
print("5 minutes, by event time:", count("happened", lambda t: tumbling(t, 5)))
print("10 minutes, every 5:     ", count("happened", lambda t: sliding(t, 10, 5)))
print("sessions, gap 2 minutes: ", sessions(2))
