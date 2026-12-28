# Program "owe" in Python, from the Brainy Bytes System Design subject.

def equal(cents, people):
    """Share the last cents out one by one, so that the shares always add up."""
    share, rest = divmod(cents, len(people))
    return {p: share + (1 if i < rest else 0) for i, p in enumerate(people)}


class Group:
    def __init__(self, people):
        self._balance = {p: 0 for p in people}       # above zero: gets money. The sum is always 0

    def spend(self, payer, cents, shares):
        if cents <= 0 or sum(shares.values()) != cents or not {payer, *shares} <= self._balance.keys():
            return False
        self._balance[payer] += cents
        for person, share in shares.items():
            self._balance[person] -= share
        return True

    def balances(self):
        return dict(self._balance)

    def settle(self):
        left, plan = self.balances(), []
        while True:
            poor = min(left, key=lambda p: (left[p], p))
            rich = min(left, key=lambda p: (-left[p], p))
            cents = min(-left[poor], left[rich])
            if cents == 0:
                return plan
            left[poor] += cents
            left[rich] -= cents
            plan.append((poor, rich, cents))


trip = Group(["Ana", "Ben", "Cem", "Dia"])
everybody = ["Ana", "Ben", "Cem", "Dia"]
trip.spend("Ana", 10000, equal(10000, ["Ana", "Ben", "Cem"]))
trip.spend("Ben", 6000, equal(6000, everybody))
trip.spend("Cem", 2500, {"Ana": 1000, "Dia": 1500})
print("wrong sum:", "yes" if trip.spend("Dia", 900, {"Ana": 400, "Ben": 400}) else "no")
print("balances:", " ".join(f"{p} {c}" for p, c in trip.balances().items()))
print("sum:", sum(trip.balances().values()))
for poor, rich, cents in trip.settle():
    print(f"{poor} gives {rich} {cents}")
