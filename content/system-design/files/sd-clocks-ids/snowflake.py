# 4.2 Time, order and unique ids
# Example "snowflake" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A maker of ids in the way of Snowflake: 41 bits of time, 10 bits of machine, 12 bits of counter.
EPOCH = 1_700_000_000_000                    # our own year zero, in milliseconds

class Maker:
    def __init__(self, machine):
        self.machine, self.last, self.n = machine, -1, 0

    def make(self, now):
        if now < self.last:
            raise RuntimeError(f"the clock went back by {self.last - now} ms, no id")
        if now == self.last:
            self.n += 1
            if self.n == 4096:
                raise RuntimeError("4096 ids in one millisecond, wait for the next")
        else:
            self.last, self.n = now, 0
        return (now - EPOCH) << 22 | self.machine << 12 | self.n

def read(number):
    return number >> 22, number >> 12 & 1023, number & 4095

m = Maker(machine=7)
t = EPOCH + 5
for now in (t, t, t + 1):
    x = m.make(now)
    print(f"{x:>12}  = time {read(x)[0]}, machine {read(x)[1]}, counter {read(x)[2]}")
other = Maker(machine=8).make(t + 1)
print(f"{other:>12}  = time {read(other)[0]}, machine {read(other)[1]}, counter {read(other)[2]}   from machine 8")
try:
    m.make(t - 20)
except RuntimeError as e:
    print("refused:", e)
print("years until 41 bits are used up:", round(2 ** 41 / 1000 / 86400 / 365.25, 1))
print("ids per second from one machine, at most:", 4096 * 1000)
