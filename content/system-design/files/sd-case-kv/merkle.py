# 8.11 Design a distributed key value store
# Example "merkle" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two copies of 4,096 keys. Three keys differ. How much must be sent to find them?
import hashlib

h = lambda text: hashlib.sha256(text.encode()).hexdigest()[:16]
one = {f"cart:{n}": f"value {n}" for n in range(4096)}
two = dict(one)
two["cart:77"], two["cart:3001"] = "old value", "old value"
del two["cart:1500"]
LEAVES = 256


def tree(data):                                                    # level 0 is the top, the last level has 256 boxes
    boxes = [[] for _ in range(LEAVES)]
    for key in sorted(data):
        boxes[int(h(key), 16) % LEAVES].append(key + "=" + data[key])
    level = [h("|".join(box)) for box in boxes]
    levels = [level]
    while len(level) > 1:
        level = [h(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
        levels.insert(0, level)
    return levels, boxes


(a, box_a), (b, box_b) = tree(one), tree(two)
look, asked = [0], 1                                               # begin with the single number at the top
for depth in range(len(a)):
    bad = [i for i in look if a[depth][i] != b[depth][i]]
    print(f"level {depth}: {len(look)} numbers compared, {len(bad)} differ")
    if depth + 1 < len(a):
        look = [c for i in bad for c in (2 * i, 2 * i + 1)]
        asked += len(look)
sent = sum(len(box_a[i]) for i in bad)
print("numbers compared in all:", asked, " keys sent:", sent, "of", len(one))
found = sorted({line.split("=")[0] for i in bad for line in set(box_a[i]) ^ set(box_b[i])})
print("the difference:", found)
