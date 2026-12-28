# 4.2 Time, order and unique ids
# Example "hlc" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A hybrid clock: as close to the wall clock as possible, and never out of order.
class Hybrid:
    def __init__(self, name, error):
        self.name, self.error, self.l, self.c = name, error, 0, 0

    def now(self, true):                              # a local event, or a message leaves
        wall = true + self.error
        if wall > self.l:
            self.l, self.c = wall, 0
        else:
            self.c += 1
        return self.l, self.c

    def receive(self, true, stamp):                   # a message with a stamp comes in
        wall, (ml, mc) = true + self.error, stamp
        new = max(wall, self.l, ml)
        if new == self.l == ml:
            self.c = max(self.c, mc) + 1
        elif new == self.l:
            self.c += 1
        elif new == ml:
            self.c = mc + 1
        else:
            self.c = 0
        self.l = new
        return self.l, self.c

a, b = Hybrid("A", 0), Hybrid("B", -100)              # the clock of B is 100 ms behind
s1 = a.now(1000)
print("true 1000  A writes            wall", 1000, " stamp", s1)
s2 = b.receive(1020, s1)
print("true 1020  B hears of it       wall", 1020 - 100, "  stamp", s2)
s3 = b.now(1050)
print("true 1050  B writes            wall", 1050 - 100, "  stamp", s3)
s4 = b.now(1130)
print("true 1130  B writes again      wall", 1130 - 100, " stamp", s4)
print("in the right order:", s1 < s2 < s3 < s4, "| by the wall clocks it would be:", 1000 < 920 < 950 < 1030)
