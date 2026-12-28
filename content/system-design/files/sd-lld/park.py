# Program "park" in Python, from the Brainy Bytes System Design subject.

from dataclasses import dataclass

NEED = {"bike": 1, "car": 2, "van": 3}               # the smallest spot size that fits


@dataclass
class Spot:
    name: str
    size: int


@dataclass
class Ticket:
    plate: str
    spot: Spot
    since: int                                       # minutes


class HourlyFee:
    """First started hour 300 cents, each further one 200, at most 2000 for a day of 24 hours."""

    def cents(self, minutes):
        days, rest = divmod(max(minutes, 1), 1440)
        hours = (rest + 59) // 60
        today = min(2000, 300 + 200 * (hours - 1)) if hours else 0
        return days * 2000 + today


class ParkingLot:
    def __init__(self, spots, fee):
        self._free = sorted(spots, key=lambda s: s.size)     # small ones first
        self._tickets = {}                                   # plate to ticket
        self._fee = fee

    def enter(self, plate, kind, now):
        if plate in self._tickets:
            return None
        for spot in self._free:
            if spot.size >= NEED[kind]:
                self._free.remove(spot)
                ticket = Ticket(plate, spot, now)
                self._tickets[plate] = ticket
                return ticket
        return None

    def leave(self, plate, now):
        ticket = self._tickets.pop(plate, None)
        if ticket is None:
            return None
        self._free.append(ticket.spot)
        self._free.sort(key=lambda s: s.size)
        return self._fee.cents(now - ticket.since)


lot = ParkingLot([Spot("L1", 3), Spot("M1", 2), Spot("S1", 1), Spot("M2", 2)], HourlyFee())
for plate, kind, now in [("B7", "bike", 0), ("C1", "car", 5), ("C2", "car", 10), ("C3", "car", 20), ("V9", "van", 30), ("C1", "car", 31)]:
    t = lot.enter(plate, kind, now)
    print(f"{plate} {kind}: " + (f"spot {t.spot.name}" if t else "no"))
print("C3 pays", lot.leave("C3", 115))
print("C3 again:", "no" if lot.leave("C3", 116) is None else "yes")
t = lot.enter("V9", "van", 120)
print("V9 van:", "spot " + t.spot.name if t else "no")
print("V9 pays", lot.leave("V9", 120 + 1440 + 61))
