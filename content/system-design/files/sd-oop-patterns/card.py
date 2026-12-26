# 8.13 Object oriented design and patterns
# Example "card" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The same card as an object. The number and the rules for it live in one place.
class LunchCard:
    def __init__(self, owner, cents=0):
        self.owner = owner
        self._cents = 0
        if cents:
            self.top_up(cents)

    @property
    def cents(self):
        return self._cents

    def top_up(self, cents):
        if cents <= 0:
            raise ValueError("load an amount above zero")
        self._cents += cents

    def pay(self, cents):
        if cents <= 0:
            raise ValueError("pay an amount above zero")
        if cents > self._cents:
            return False
        self._cents -= cents
        return True


mira, tom = LunchCard("Mira", 1200), LunchCard("Tom", 500)
print("first lunch: ", mira.pay(650), mira.cents)
print("second lunch:", mira.pay(650), mira.cents)
print("Tom still has", tom.cents)
for wrong in (lambda: mira.top_up(-900), lambda: setattr(mira, "cents", 9999)):
    try:
        wrong()
    except (ValueError, AttributeError) as e:
        print("refused:     ", type(e).__name__)
print("at the end:  ", mira.cents)
