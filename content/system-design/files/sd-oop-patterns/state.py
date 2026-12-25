# 8.13 Object oriented design and patterns
# Example "state" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# An order that accepts a wish only in the right state. The table is the whole rule.
NEXT = {
    "new":       {"pay": "paid", "cancel": "cancelled"},
    "paid":      {"cook": "cooking", "cancel": "refunding"},
    "cooking":   {"serve": "served"},
    "refunding": {"money_back": "cancelled"},
    "served":    {},
    "cancelled": {},
}

class Order:
    def __init__(self): self.state, self.story = "new", ["new"]
    def can(self): return sorted(NEXT[self.state])
    def do(self, wish):
        after = NEXT[self.state].get(wish)
        if after is None: return False
        self.state = after
        self.story.append(after)
        return True

for wishes in ("pay cook cancel serve", "pay cancel cook money_back", "cook pay pay"):
    order = Order()
    answers = [("yes" if order.do(w) else "no") for w in wishes.split()]
    print(f"{wishes:28s}{' '.join(answers):16s}{' > '.join(order.story)}")
print("a paid order can:", sorted(NEXT["paid"]))
