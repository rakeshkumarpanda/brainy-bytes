# 8.13 Object oriented design and patterns
# Example "ports" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The reminder rule knows only two small promises: somebody tells the hour, and somebody sends a text.
class Reminder:
    def __init__(self, clock, sender):
        self.clock, self.sender = clock, sender

    def run(self, guests):
        if not 9 <= self.clock.hour() < 20:
            return "too late for messages"
        for name, cents in guests:
            if cents < 300:
                self.sender.send(name, f"Your card has {cents / 100:.2f} left")
        return "done"

class FixedClock:                                  # for tests: the hour is what we say
    def __init__(self, hour): self._hour = hour
    def hour(self): return self._hour

class Notebook:                                    # for tests: writes down instead of sending
    def __init__(self): self.sent = []
    def send(self, to, text): self.sent.append((to, text))

guests = [("Mira", 550), ("Tom", 120)]
for hour in (12, 23):
    book = Notebook()
    result = Reminder(FixedClock(hour), book).run(guests)
    print(f"{hour}:00  {result}, {len(book.sent)} sent", *book.sent)
