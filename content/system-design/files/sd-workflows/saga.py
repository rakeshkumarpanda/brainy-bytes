# 5.3 Sagas, durable execution, event sourcing and CQRS
# Example "saga" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

class Failed(Exception):
    pass


class Trip:
    """Three companies. Each one has its own records, and there is no transaction across them."""
    def __init__(self, no_car=False, hotel_line_bad=0):
        self.booked, self.no_car, self.bad = {}, no_car, hotel_line_bad

    def book(self, what):
        if what == "car" and self.no_car:
            raise Failed("no car left")
        self.booked[what] = "booked"

    def cancel(self, what):
        if what == "hotel" and self.bad > 0:
            self.bad -= 1
            raise ConnectionError("no answer from the hotel")
        self.booked[what] = "cancelled"               # doing it twice gives the same result


def saga(steps):
    """steps: list of (name, do, undo). Go forward, and on a failure undo what was done, last one first."""
    done = []
    for name, do, undo in steps:
        try:
            do()
            print("  done    ", name)
            done.append((name, undo))
        except Failed as e:
            print("  failed  ", name, "because", e)
            for old, back in reversed(done):
                tries = 1
                while True:                           # an undo may never be given up
                    try:
                        back()
                        break
                    except ConnectionError:
                        tries += 1
                print("  undone  ", old, f"at try {tries}")
            return "nothing booked"
    return "trip booked"


for trip in (Trip(), Trip(no_car=True, hotel_line_bad=2)):
    steps = [(w, lambda w=w: trip.book(w), lambda w=w: trip.cancel(w)) for w in ("flight", "hotel", "car")]
    print(saga(steps))
    print("  records:", trip.booked)
