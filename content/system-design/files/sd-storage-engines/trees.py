# 3.3 Logs, LSM trees and B-trees
# Example "trees" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How many levels does a tree of pages need, and what do the two kinds of engine write?
PAGE = 8192

def levels(rows, entry, full=0.7):
    per_page = int(PAGE * full / entry)        # entries that fit into one page
    pages, depth = rows, 0
    while pages > 1:
        pages = -(-pages // per_page)          # round up
        depth += 1
    return per_page, depth

for rows in (1_000_000, 1_000_000_000):
    for entry in (20, 100):
        fan, depth = levels(rows, entry)
        print(f"{rows:13,} rows, {entry:3d} bytes per entry: {fan:3d} per page, {depth} levels")

print()
row = 100                                      # a small row of 100 bytes is changed
btree = 2 * PAGE + 2 * row                     # worst case: the page in full in the log, and once in its place
print(f"B-tree, one lonely change in a page: {btree / row:.0f} bytes written for each byte")
print(f"B-tree, 40 changes in the same page: {(2 * PAGE + 40 * row) / (40 * row):.0f} bytes")
lsm = [1, 1, 2, 10, 10, 10]                    # log, first file, small merge, then three levels of tenfold size
print(f"LSM tree with levels up to 512 GB:   {sum(lsm)} bytes")
