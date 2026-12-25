# 5.2 Idempotency, the outbox, CDC and exactly once
# Example "sequence" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

class Partition:
    """The leader of one partition. For each producer it remembers the last number it has taken."""
    def __init__(self):
        self.log, self.last = [], {}

    def append(self, producer, number, value):
        last = self.last.get(producer, -1)
        if number <= last:
            return "known, not written again"
        if number > last + 1:
            return f"refused, number {last + 1} is missing"
        self.log.append(value)
        self.last[producer] = number
        return f"written at {len(self.log) - 1}"


p = Partition()
print("m0:         ", p.append("P7", 0, "m0"))
print("m1:         ", p.append("P7", 1, "m1"), "(the answer gets lost)")
print("m1 again:   ", p.append("P7", 1, "m1"))
print("m3 too soon:", p.append("P7", 3, "m3"))
print("m2:         ", p.append("P7", 2, "m2"))
print("m3 again:   ", p.append("P7", 3, "m3"))
print(p.log)

# The program is started again. It gets a new producer id and sends m3 once more.
print("after a restart:", p.append("P8", 0, "m3"))
print(p.log)
