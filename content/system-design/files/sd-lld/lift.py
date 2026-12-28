# Program "lift" in Python, from the Brainy Bytes System Design subject.

class Lift:
    """One lift. Each step takes one time unit: it moves one floor, or opens the door, or stands still."""

    def __init__(self, floor, top):
        self.floor, self.top = floor, top
        self.state = "idle"                          # idle, up, down
        self.calls = set()

    def call(self, floor):
        if not 0 <= floor <= self.top:
            return False
        self.calls.add(floor)
        return True

    def _choose(self):
        above = any(f > self.floor for f in self.calls)
        below = any(f < self.floor for f in self.calls)
        if self.state == "up":
            return "up" if above else "down" if below else "idle"
        if self.state == "down":
            return "down" if below else "up" if above else "idle"
        if not self.calls:
            return "idle"
        nearest = min(self.calls, key=lambda f: (abs(f - self.floor), f))
        return "up" if nearest > self.floor else "down"

    def step(self):
        if self.floor in self.calls:
            self.calls.remove(self.floor)
            self.state = self._choose()
            return "open"
        self.state = self._choose()
        if self.state == "up":
            self.floor += 1
        elif self.state == "down":
            self.floor -= 1
        return self.state


lift = Lift(3, 9)
for f in (5, 2, 8, 1):
    lift.call(f)
print("floor 12:", "yes" if lift.call(12) else "no")
log, moved = [], 0
for t in range(40):
    if t == 4:
        lift.call(6)                                 # somebody presses while the lift is moving
    did = lift.step()
    if did == "idle":
        break
    if did == "open":
        log.append(f"{lift.floor}@{t}")
    else:
        moved += 1
print("stops:", " ".join(log))
print("floors moved:", moved, "and now", lift.state)
