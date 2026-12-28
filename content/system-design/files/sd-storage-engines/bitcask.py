# 3.3 Logs, LSM trees and B-trees
# Example "bitcask" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A key and value store in 40 lines: a log that only grows and a table of places in memory.
class Store:
    def __init__(self, log=b""):
        self.log = bytearray(log)              # stands for the file on the disk
        self.place = {}                        # key -> where its newest record begins
        at = 0
        while at < len(self.log):              # after a restart: read the whole log once
            key, value, after = self.read_record(at)
            self.remember(key, value, at)
            at = after

    def read_record(self, at):
        end = self.log.index(b"\n", at)
        key, value = self.log[at:end].decode().split("=", 1)
        return key, value, end + 1

    def remember(self, key, value, at):
        if value == "":                        # an empty value is our tombstone
            self.place.pop(key, None)
        else:
            self.place[key] = at

    def set(self, key, value):
        at = len(self.log)
        self.log += f"{key}={value}\n".encode()   # always at the end, never in the middle
        self.remember(key, value, at)

    def delete(self, key):
        self.set(key, "")

    def get(self, key):
        at = self.place.get(key)
        return None if at is None else self.read_record(at)[1]

    def merge(self):
        fresh = Store()
        for key in self.place:
            fresh.set(key, self.get(key))
        return fresh

s = Store()
s.set("asha", "Pune")
s.set("bilal", "Delhi")
s.set("asha", "Mumbai")
s.delete("bilal")
s.set("chen", "Goa")
print(s.log.decode())
print("places:", s.place)
print("asha:", s.get("asha"), " bilal:", s.get("bilal"))

again = Store(bytes(s.log))                    # the program was stopped and starts again
print("after a restart:", again.place == s.place)
small = s.merge()
print("merged from", len(s.log), "to", len(small.log), "bytes:", small.log.decode().split())
