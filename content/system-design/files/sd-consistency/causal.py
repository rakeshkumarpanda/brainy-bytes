# 4.3 Consistency: what readers may expect
# Example "causal" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A copy that shows a message only when everything that its writer had seen is there too.
class Copy:
    def __init__(self, careful):
        self.careful, self.shown, self.waiting = careful, [], []

    def receive(self, name, needs):
        self.waiting.append((name, needs))
        moved = True
        while moved:                           # one arrival may set free several others
            moved = False
            for m in list(self.waiting):
                if not self.careful or all(n in self.shown for n in m[1]):
                    self.waiting.remove(m)
                    self.shown.append(m[0])
                    moved = True

lost = ("A: I lost my ring", [])
found = ("A: I found it", ["A: I lost my ring"])
nice = ("B: how wonderful", ["A: I lost my ring", "A: I found it"])
cat = ("C: my cat sleeps", [])

arrivals = [lost, nice, cat, found]            # the order in which the messages reach Tokyo
for careful in (False, True):
    tokyo = Copy(careful)
    print("causal copy:" if careful else "simple copy:")
    for name, needs in arrivals:
        tokyo.receive(name, needs)
        print(f"   {name[3:]:15s} arrives, readers see: {' | '.join(s[3:] for s in tokyo.shown)}")
