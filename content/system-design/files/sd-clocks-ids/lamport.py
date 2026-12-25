# 4.2 Time, order and unique ids
# Example "lamport" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Lamport clocks. Nobody looks at the wall. Everybody only counts.
story = [
    ("Asha",  "writes the list",   None),
    ("Chen",  "makes tea",         None),
    ("Asha",  "sends the list",    "list"),
    ("Bilal", "gets the list",     "list"),
    ("Bilal", "goes shopping",     None),
    ("Chen",  "washes the cups",   None),
    ("Bilal", "sends the bill",    "bill"),
    ("Chen",  "gets the bill",     "bill"),
]
clock = {"Asha": 0, "Bilal": 0, "Chen": 0}
on_the_way = {}
seen = []
for who, what, letter in story:
    if letter in on_the_way:                       # receive: jump past the number on the letter
        clock[who] = max(clock[who], on_the_way.pop(letter))
    clock[who] += 1                                # every event counts one up
    if what.startswith("sends"):
        on_the_way[letter] = clock[who]            # the letter carries the number
    seen.append((clock[who], who, what))

for number, who, what in seen:
    print(f"{who:6s} {number}  {what}")
print()
print("one order for everybody, ties broken by name:")
print(" / ".join(f"{n}{who[0]}" for n, who, what in sorted(seen)))
