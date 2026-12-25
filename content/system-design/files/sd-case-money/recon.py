# 8.7 Design payments, a wallet and a stock exchange
# Example "recon" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# In the evening we compare our own book with the file of the bank, line by line.
ours = {"p1": 45000, "p2": 12000, "p3": 8000, "p4": 30000, "p5": 2500}         # payment -> paise
bank = [("p1", 45000), ("p2", 12000), ("p4", 3000), ("p5", 2500), ("p5", 2500), ("p9", 7000)]

seen = {}
for ref, amount in bank:
    seen.setdefault(ref, []).append(amount)

for ref in sorted(ours.keys() | seen.keys()):
    mine, theirs = ours.get(ref), seen.get(ref, [])
    if theirs == [mine]:
        continue                                        # the normal case, nothing to do
    if mine is None:
        what = "the bank has it, we do not"
    elif not theirs:
        what = "we have it, the bank does not"
    elif len(theirs) > 1:
        what = "charged more than once"
    else:
        what = "different amount"
    print(f"{ref}: ours {mine}, bank {theirs}: {what}")

print("our total", sum(ours.values()), " bank total", sum(a for _, a in bank))
