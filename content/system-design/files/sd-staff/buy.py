# 8.15 Staff level design
# Example "buy" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Build or buy, as money over time. All inputs are assumptions of the example. Change them, that is what the program is for.
PERSON_MONTH = 9_000                     # euros for one engineer and month, with everything around it

def build(months, people, first, care):  # people for the first months, then a part of a person for ever
    return [round(PERSON_MONTH * (people * min(m, first) + care * max(0, m - first))) for m in range(1, months + 1)]

def buy(months, fee, growth, connect):   # one person connects it, then a fee that grows with our use
    total, out = PERSON_MONTH * connect, []
    for m in range(months):
        total += fee * (1 + growth) ** (m // 12)
        out.append(round(total))
    return out

def crossing(a, b):                      # the first month in which building is cheaper in total
    return next((m for m, (x, y) in enumerate(zip(a, b), start=1) if x < y), None)

made = build(60, people=3, first=6, care=0.5)
for growth in (0.0, 0.5, 1.0):
    bought = buy(60, fee=4_000, growth=growth, connect=1)
    print(f"fee grows {growth:4.0%} a year: after 5 years built {made[-1]:>9,}  bought {bought[-1]:>9,}  building wins from month {crossing(made, bought)}")

late = build(60, people=3, first=9, care=1.0)
bought = buy(60, fee=4_000, growth=0.5, connect=1)
print(f"built late and with a full person of care: {late[-1]:,}, building wins from month {crossing(late, bought)}")
