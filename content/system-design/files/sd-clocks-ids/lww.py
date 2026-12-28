# 4.2 Time, order and unique ids
# Example "lww" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The later timestamp wins. Two servers, and the clock of the second one is a little behind.
import random

class Register:
    def __init__(self):
        self.stamp, self.value = -1, None

    def write(self, stamp, value):
        if stamp > self.stamp:
            self.stamp, self.value = stamp, value
            return True
        return False                            # an older stamp: thrown away, and nobody is told

one = Register()
print("true time 1000, server A stamps 1000:", one.write(1000, "Main Street"))
print("true time 1050, server B stamps  950:", one.write(1050 - 100, "Station Road"))
print("the register says:", one.value)

print()
print("clock error   confirmed writes that vanished although they came later")
for error in (0, 10, 50, 100, 500):
    random.seed(2)
    r, true, lost = Register(), 0, 0
    for n in range(10_000):
        true += random.randint(1, 100)          # about 50 ms between two writes of the same key
        behind = error if random.random() < 0.5 else 0
        if not r.write(true - behind, n):
            lost += 1
    print(f"{error:8d} ms   {lost:5d} of 10000")
