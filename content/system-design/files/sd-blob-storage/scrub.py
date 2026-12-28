# 2.4 Object and blob storage
# Example "scrub" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Silent damage: a bit flips on a disk, nobody notices, and a patrol finds and repairs it.
import zlib


def write(text):
    return {"data": bytearray(text.encode()), "sum": zlib.crc32(text.encode())}


def healthy(copy):
    return zlib.crc32(copy["data"]) == copy["sum"]


disks = [write("salary 5000") for _ in range(3)]
disks[0]["data"][7] ^= 0b0000100                            # one single bit on disk 0 changes
print("disk 0 now says:", disks[0]["data"].decode())


def careless_read():
    return disks[0]["data"].decode()


def careful_read():
    for number, copy in enumerate(disks):
        if healthy(copy):
            return f"{copy['data'].decode()} (from disk {number})"


def patrol():
    good = next(c for c in disks if healthy(c))
    fixed = 0
    for copy in disks:
        if not healthy(copy):
            copy["data"] = bytearray(good["data"])
            fixed += 1
    return fixed


print("no check:       ", careless_read())
print("with a checksum:", careful_read())
print("patrol repaired:", patrol())
print("after the patrol:", careful_read())
