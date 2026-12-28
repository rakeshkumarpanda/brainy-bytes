# 6.8 Monolith to microservices and back
# Example "translate" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two contexts use the same word, and an old system has words of its own. One place translates.
from dataclasses import dataclass

@dataclass
class Recipient:                 # what the shipping context calls a customer
    name: str
    street: str
    needs_ramp: bool

@dataclass
class Payer:                     # what the payment context calls a customer
    account: str
    trusted: bool

OLD = {                          # one row of the old system, exactly as it arrives
    "K1": {"NM1": "RAO", "NM2": "Priya", "STR": "Hill Road 4", "FLG": "RX", "KTO": "77-1", "MAHN": 0},
    "K2": {"NM1": "LEE", "NM2": "Min", "STR": "Lake View 9", "FLG": "", "KTO": "77-2", "MAHN": 3},
}

class OldCustomers:
    """The only place that knows the words of the old system."""
    def recipient(self, key):
        r = OLD[key]
        return Recipient(f"{r['NM2']} {r['NM1'].title()}", r["STR"], needs_ramp="R" in r["FLG"])
    def payer(self, key):
        r = OLD[key]
        return Payer(r["KTO"], trusted=r["MAHN"] < 2)

door = OldCustomers()
for key in OLD:
    print(door.recipient(key))
    print("  ", door.payer(key))
