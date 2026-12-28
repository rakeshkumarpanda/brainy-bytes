# 5.1 Logs, Kafka and brokers
# Example "tinylog" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A model of a log broker in plain Python. It is not Kafka, but the rules are the same.
class Log:
    def __init__(self):
        self.events = []
        self.first = 0                       # the offset of the oldest event that is still kept
        self.places = {}                     # reader -> next offset

    def write(self, event):
        self.events.append(event)
        return self.first + len(self.events) - 1

    def read(self, reader, most=3):
        place = max(self.places.get(reader, 0), self.first)
        batch = self.events[place - self.first:][:most]
        self.places[reader] = place + len(batch)
        return place, batch

    def keep_only(self, count):
        gone = max(0, len(self.events) - count)
        del self.events[:gone]
        self.first += gone

log = Log()
for n in range(1, 8):
    log.write(f"order {n}")
print("invoices  ", log.read("invoices"))
print("invoices  ", log.read("invoices"))
print("statistics", log.read("statistics"))
log.keep_only(4)
print("after the clean-up the log starts at offset", log.first)
print("invoices  ", log.read("invoices"))
print("newcomer  ", log.read("newcomer"))
print("written at", log.write("order 8"))
