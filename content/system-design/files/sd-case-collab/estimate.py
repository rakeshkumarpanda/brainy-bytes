# 8.4 Collaborative editing and offline sync
# Example "estimate" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Editing together in numbers: whole documents against small changes.
open_docs = 2_000_000               # open in the busy hour
people = 3_000_000                  # looking at them, 1.5 for each document
typing = people // 10               # really typing in this moment
bundles = 2                         # each of them sends 2 bundles of keystrokes per second
DOC, CHANGE = 100_000, 100          # bytes

changes = typing * bundles
print(f"changes            {changes:10,} per second")
print(f"as whole documents {changes * DOC / 1e9:10,.0f} GB per second")
print(f"as small changes   {changes * CHANGE / 1e6:10,.0f} MB per second, {DOC // CHANGE:,} times less")
print(f"document servers   {open_docs // 20_000:10,} if one takes care of 20,000 open documents")
day = changes / 5 * CHANGE * 86_400
print(f"history            {day / 1e12:10.1f} TB per day, with an average of a fifth of the busy hour")
