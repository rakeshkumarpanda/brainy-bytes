# 8.14 The low level design round
# Example "fees" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The interviewer changes his mind three times. The lot is never opened, only the fee is put together anew.
class HourlyFee:
    def cents(self, minutes):
        days, rest = divmod(max(minutes, 1), 1440)
        hours = (rest + 59) // 60
        return days * 2000 + (min(2000, 300 + 200 * (hours - 1)) if hours else 0)

class FreeStart:                                   # "the first ten minutes should be free"
    def __init__(self, inner, minutes): self.inner, self.minutes = inner, minutes
    def cents(self, minutes):
        return 0 if minutes <= self.minutes else self.inner.cents(minutes)

class Resident:                                    # "people who live here pay half"
    def __init__(self, inner): self.inner = inner
    def cents(self, minutes): return self.inner.cents(minutes) // 2

class AtMost:                                      # "but on Sundays never more than 4.00"
    def __init__(self, inner, limit): self.inner, self.limit = inner, limit
    def cents(self, minutes): return min(self.limit, self.inner.cents(minutes))

plain = HourlyFee()
rules = {
    "plain": plain,
    "free start": FreeStart(plain, 10),
    "resident": Resident(FreeStart(plain, 10)),
    "resident Sunday": AtMost(Resident(FreeStart(plain, 10)), 400),
}
print(f"{'minutes':16s}", *(f"{m:5d}" for m in (8, 60, 61, 300)))
for name, fee in rules.items():
    print(f"{name:16s}", *(f"{fee.cents(m):5d}" for m in (8, 60, 61, 300)))
