# 4.1 The trouble with distributed systems
# Example "generals" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two generals talk through messengers who may be caught. Can any fixed number of letters make both sure?
def play(letters, caught):
    """Letter 1 goes from A to B, letter 2 back, and so on. The first caught letter ends the exchange."""
    got = {"A": 0, "B": 0}                     # how many letters each general has received
    for n in range(1, letters + 1):
        if n == caught:
            break
        got["B" if n % 2 else "A"] += 1
    return got

def attacks(who, letters, got):
    """The rule: attack if you have received every letter that you were waiting for."""
    due = (letters + 1) // 2 if who == "B" else letters // 2
    return got[who] == due

for letters in (1, 2, 3, 4, 7):
    bad = []
    for caught in range(1, letters + 1):
        got = play(letters, caught)
        a, b = (attacks(w, letters, got) for w in "AB")
        if a != b:
            bad.append(f"letter {caught} caught: {'A' if a else 'B'} attacks alone")
    print(letters, "letters ->", ", ".join(bad))
