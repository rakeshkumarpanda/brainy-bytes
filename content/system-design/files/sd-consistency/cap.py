# 4.3 Consistency: what readers may expect
# Example "cap" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A line between two halves is cut for 10 of 60 seconds. What do users on both sides get?
def day(refuse, cut=(20, 30), per_second=(7, 3)):
    big, small = {}, {}                        # the last change of each of 5 records, on both sides
    served = refused = 0
    conflicts = set()
    n = 0
    for second in range(60):
        apart = cut[0] <= second < cut[1]
        if not apart and big != small:         # the line is back: compare and join
            conflicts = {r for r in big if r in small and big[r] != small[r]
                         and big[r][0] >= cut[0] and small[r][0] >= cut[0]}
            newest = {r: max(big.get(r, (-1, 0)), small.get(r, (-1, 0))) for r in big | small}
            big, small = dict(newest), dict(newest)
        for side, count in zip((big, small), per_second):
            for _ in range(count):
                n += 1
                record = n % 5
                if apart and refuse and side is small:
                    refused += 1               # this side has no majority
                    continue
                served += 1
                for copy in ((side,) if apart else (big, small)):
                    copy[record] = (second, n)
    return served, refused, len(conflicts)

print("the minority refuses:   served %d, refused %d, records in conflict %d" % day(True))
print("both sides go on:       served %d, refused %d, records in conflict %d" % day(False))

print()
print("no cut at all: how long does one write take?")
to_copy = [2, 70, 140]                         # ms there and back to each of three copies
print("  answer after the nearest copy:", min(to_copy), "ms")
print("  answer after a majority:      ", sorted(to_copy)[1], "ms")
