# 7.3 Changing code and settings safely
# Example "harm" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How many bad answers does one faulty release cause? Only three numbers matter.
per_second = 1000            # requests of the whole shop
broken = 0.10                # the fault hits one request in ten


def bad(share, minutes):
    return per_second * 60 * minutes * share * broken


print("everybody at once, noticed and undone in 30 min:", f"{bad(1.00, 30):9,.0f}")
print("everybody at once, noticed and undone in 5 min :", f"{bad(1.00, 5):9,.0f}")
print("5 percent first,   noticed and undone in 30 min:", f"{bad(0.05, 30):9,.0f}")
print("5 percent first,   noticed and undone in 5 min :", f"{bad(0.05, 5):9,.0f}")

print("changes  chance that all are fine  pairs that may be the reason")
for changes in (1, 3, 10, 30):
    fine = 0.98 ** changes                               # we assume that 2 percent of all changes are faulty
    print(f"{changes:7d}  {fine:24.0%}  {changes * (changes - 1) // 2:28d}")
