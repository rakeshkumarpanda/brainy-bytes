# 8.13 Object oriented design and patterns
# Example "lsp" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One test for the promise of a card, run against every kind of card.
class Card:
    def __init__(self, cents): self.cents = cents
    def pay(self, cents):
        """Returns True and takes the money, or returns False and changes nothing."""
        if cents > self.cents: return False
        self.cents -= cents
        return True

class BonusCard(Card):                       # keeps the promise and adds something
    points = 0
    def pay(self, cents):
        ok = super().pay(cents)
        if ok: self.points += cents // 100
        return ok

class WeekdayCard(Card):                     # asks for more than the promise says
    def pay(self, cents):
        if cents > 500: raise RuntimeError("only small amounts")
        return super().pay(cents)

class CreditCard(Card):                      # gives less than the promise says
    def pay(self, cents):
        self.cents -= cents
        return self.cents >= 0

def check(make):
    card = make(1000)
    if card.pay(650) is not True or card.cents != 350: return "took the wrong amount"
    if card.pay(650) is not False: return "said yes without money"
    if card.cents != 350: return "said no and took the money"
    return "keeps the promise"

for kind in (Card, BonusCard, WeekdayCard, CreditCard):
    try:
        result = check(kind)
    except RuntimeError as e:
        result = f"stops the caller: {e}"
    print(f"{kind.__name__:12s}{result}")
