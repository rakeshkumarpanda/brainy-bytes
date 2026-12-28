# 7.4 Changing data while the system runs
# Example "drill" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two copies of a table with 4,096 rows. Which rows differ? We compare sums of whole ranges first.
import hashlib

old = {n: f"person {n}" for n in range(4096)}
new = dict(old)
new[1500] = "person 15OO"                                   # letters in place of zeros
new[1501] = ""
del new[4000]
asked = 0


def total(table, low, high):
    """one short sum for many rows. In a database this is one question"""
    text = "|".join(f"{n}={table.get(n)}" for n in range(low, high))
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def differ(low, high):
    global asked
    asked += 1
    if total(old, low, high) == total(new, low, high):
        return []
    if high - low == 1:
        return [low]
    middle = (low + high) // 2
    return differ(low, middle) + differ(middle, high)


print("count of rows:", len(old), "and", len(new))
print("all in one sum:", total(old, 0, 4096), "and", total(new, 0, 4096))
rows = differ(0, 4096)
print("different rows:", rows)
print("sums compared :", asked, "instead of", len(old), "rows sent over the network")
for n in rows:
    print(f"  {n}: {old.get(n)!r} and {new.get(n)!r}")
