# 3.2 Choosing a data model
# Example "partitions" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A tiny wide column table: a hash of the partition key picks the machine, the rows inside stay sorted.
from bisect import insort

MACHINES = 3

def machine_of(key):                        # a simple hash, so that every run gives the same result
    h = 7
    for letter in str(key):
        h = (h * 31 + ord(letter)) % 9973
    return h % MACHINES

store = [{} for _ in range(MACHINES)]       # machine -> partition key -> sorted rows

def insert(channel, day, hour, text):
    key = (channel, day)                    # the partition key
    rows = store[machine_of(key)].setdefault(key, [])
    insort(rows, (hour, text))              # hour is the clustering key

def newest(channel, day, n):
    key = (channel, day)
    rows = store[machine_of(key)].get(key, [])
    return rows[-n:][::-1]                  # one machine, one partition, the last rows

insert("family", 1, 9, "good morning")
insert("work", 1, 10, "meeting at noon")
insert("family", 1, 12, "lunch is ready")
insert("family", 1, 11, "a late message")
insert("family", 2, 8, "new day")

print("newest two of family on day 1:", newest("family", 1, 2))
for i, partitions in enumerate(store, 1):
    print("machine", i, "holds", {key: len(rows) for key, rows in partitions.items()})

wanted = "lunch is ready"
looked = sum(len(rows) for partitions in store for rows in partitions.values())
print(f"who wrote '{wanted}'? no key given, so all {looked} rows on all {MACHINES} machines must be read")
