# 5.4 Batch and stream processing
# Example "watermark" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

EVENTS = [("A", 1, 5), ("B", 2, 1), ("A", 4, 2), ("A", 7, 3), ("B", 6, 4), ("A", 12, 1),
          ("B", 3, 8), ("B", 11, 2), ("A", 9, 6), ("B", 16, 1), ("A", 17, 1)]     # (source, minute, rupees)
SIZE = 5


def run(slack, allowed):
    """slack: how far a source may be out of order. allowed: how long a closed window can still be corrected."""
    seen, open_windows, closed, dropped, out = {"A": 0, "B": 0}, {}, set(), 0, []
    mark = 0
    for source, minute, rupees in EVENTS:
        start = minute - minute % SIZE
        if start + SIZE + allowed <= mark:
            dropped += rupees                              # nobody waits for this window any more
        else:
            open_windows[start] = open_windows.get(start, 0) + rupees
            if start in closed:
                out.append(f"{start}: corrected to {open_windows[start]}")
        seen[source] = max(seen[source], minute)
        mark = max(mark, min(seen.values()) - slack)       # the slowest source decides
        for s in sorted(open_windows):
            if s + SIZE <= mark and s not in closed:
                closed.add(s)
                out.append(f"{s}: {open_windows[s]}")
    return out, dropped


for slack, allowed in ((0, 0), (4, 0), (0, 5)):
    out, dropped = run(slack, allowed)
    print(f"slack {slack}, allowed lateness {allowed}:", ", ".join(out), "| dropped", dropped)
