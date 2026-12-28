# 3.1 Database basics for design
# Example "levels" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How many pages must be read to find one row? A scan reads the whole table, an index one page per level.
rows_per_page = 110          # rows of our customer table that fit into one page of 8 KB
fan_out = 200                # entries that fit into one page of the index

print("        rows   pages in a scan   index levels   pages with the index")
for rows in (1_000, 1_000_000, 1_000_000_000):
    scan = -(-rows // rows_per_page)          # divide and round up
    levels, reach = 1, fan_out
    while reach < rows:                       # every level multiplies the reach by the fan out
        reach *= fan_out
        levels += 1
    print(f"{rows:12,d} {scan:17,d} {levels:14d} {levels + 1:22d}")
