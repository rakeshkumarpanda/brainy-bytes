# Program "payment" in Python, from the Brainy Bytes System Design subject.

from abc import ABC, abstractmethod


class Payment(ABC):
    """The promise: take the money and return True, or change nothing and return False."""

    @abstractmethod
    def pay(self, cents): ...


class LunchCard(Payment):
    def __init__(self, cents):
        self._cents = cents

    def pay(self, cents):
        if cents > self._cents:
            return False
        self._cents -= cents
        return True


class Voucher(Payment):
    def __init__(self):
        self._used = False

    def pay(self, cents):
        if self._used or cents > 700:
            return False
        self._used = True
        return True


def buy(name, cents, ways):
    for way in ways:
        if way.pay(cents):
            return f"{name}: paid with {type(way).__name__}"
    return f"{name}: please pay in cash"


ways = [Voucher(), LunchCard(1000)]
print(buy("soup", 450, ways))
print(buy("fish", 650, ways))
print(buy("rice", 500, ways))
