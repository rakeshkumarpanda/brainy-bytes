# 8.13 Object oriented design and patterns
# Example "observer" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The sale announces an event. Whoever is interested has put his name on the list.
class Bus:
    def __init__(self):
        self.listeners, self.problems = {}, []

    def on(self, event, listener):
        self.listeners.setdefault(event, []).append(listener)

    def announce(self, event, data):
        for listener in list(self.listeners.get(event, [])):
            try:
                listener(data)
            except Exception as e:
                self.problems.append((listener.__name__, type(e).__name__))

def stock(order): print("  stock: minus", order["dishes"])
def points(order): print("  points: plus", order["cents"] // order["guests"])
def mail(order): print("  mail to", order["to"])

bus = Bus()
for listener in (stock, points, mail):
    bus.on("sold", listener)

for order in ({"dishes": 2, "cents": 900, "guests": 2, "to": "mira"}, {"dishes": 1, "cents": 650, "guests": 0, "to": "tom"}):
    print("sold for", order["cents"])
    bus.announce("sold", order)
print("problems to look at:", bus.problems)
