# 4.3 Consistency: what readers may expect
# Example "session" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two copies that lag. A small token in the hand of the user turns "some day" into a promise.
class Copy:
    def __init__(self, lag):
        self.lag, self.log = lag, []

    def version(self, now):
        return sum(1 for written in self.log if written + self.lag <= now)

fast, slow = Copy(10), Copy(80)

def write(now):
    for c in (fast, slow):
        c.log.append(now)
    return len(fast.log)                       # the number of this write

def run(with_token):
    fast.log.clear(); slow.log.clear()
    token, out = 0, []
    for now, what in [(0, "write"), (20, fast), (30, slow), (50, "write"), (70, slow), (150, slow)]:
        if what == "write":
            token = max(token, write(now))
            out.append(f"{now}: write {len(fast.log)}")
            continue
        start = now
        while with_token and what.version(now) < token:
            now += 1                           # this copy is too old for me, wait
        v = what.version(now)
        token = max(token, v)
        out.append(f"{start}: {'fast' if what is fast else 'slow'} says {v}" + (f" after {now - start}" if now > start else ""))
    return out

print("without:", "   ".join(run(False)))
print("token:  ", "   ".join(run(True)))
