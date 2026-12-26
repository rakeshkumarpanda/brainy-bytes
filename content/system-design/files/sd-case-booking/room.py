# 8.6 Design ticket booking and flash sales
# Example "room" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A waiting room: two million people come at the opening, and the shop can serve only some of them at a time.
visit = 180                                  # seconds that a visitor stays in the shop
people, tickets, basket = 2_000_000, 60_000, 2.5
share = 0.6                                  # 60 percent of those who enter really buy

buyers = tickets / basket
let_in = buyers / share                      # so many must enter until the tickets are gone
for inside in (3_000, 9_000):                # how many visitors the shop can serve at the same time
    per_second = inside / visit              # Little's law: people inside = arrivals per second x time inside
    print(f"{inside:,} inside: {per_second:.1f} enter each second, sold out after {let_in / per_second / 60:.0f} minutes")
print(f"number {let_in:,.0f} in the line is about the last one with a chance")
print(f"{people - let_in:,.0f} people wait for nothing, so tell them early")
