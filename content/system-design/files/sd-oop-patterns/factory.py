# 8.13 Object oriented design and patterns
# Example "factory" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Three ways to send a lunch, chosen by a word from the settings file. The checkout knows only cost().
class Bike:
    def cost(self, km, grams): return 200 + 50 * km

class Van:
    def __init__(self, base=600): self.base = base
    def cost(self, km, grams): return self.base + 10 * km

class Free:
    def cost(self, km, grams): return 0

MAKERS = {"bike": Bike, "van": Van, "city-van": lambda: Van(base=450), "free": Free}

def make_delivery(name):
    if name not in MAKERS:
        raise ValueError(f"unknown delivery {name!r}, known are {', '.join(sorted(MAKERS))}")
    return MAKERS[name]()

def checkout(basket, delivery, km):
    grams = sum(g for price, g in basket)
    return sum(price for price, g in basket) + delivery.cost(km, grams)

basket = [(650, 500), (250, 200)]
for name in ("bike", "van", "city-van", "free"):
    way = make_delivery(name)
    print(f"{name:9s}", *(f"{km:2d} km {checkout(basket, way, km):5d}" for km in (2, 10)))
try:
    make_delivery("drone")
except ValueError as e:
    print("refused:", e)
