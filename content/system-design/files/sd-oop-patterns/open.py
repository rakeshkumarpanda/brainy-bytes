# 8.13 Object oriented design and patterns
# Example "open" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Prices by kind of guest. A new kind is a new class and one more entry, and total() is never opened again.
class FullPrice:
    name = "guest"
    def price(self, cents): return cents

class StudentPrice:
    name = "student"
    def price(self, cents): return cents * 70 // 100

class StaffPrice:
    name = "staff"
    def price(self, cents): return max(0, cents - 200)

RULES = {rule.name: rule for rule in (FullPrice(), StudentPrice(), StaffPrice())}

def total(kind, dishes):
    rule = RULES[kind]
    return sum(rule.price(cents) for cents in dishes)

lunch = [650, 250]
for kind in ("guest", "student", "staff"):
    print(f"{kind:8s}{total(kind, lunch):5d}")

class HappyHour:                                    # added on Friday, in a new file
    name = "happy"
    def price(self, cents): return cents // 2

RULES[HappyHour.name] = HappyHour()
print(f"{'happy':8s}{total('happy', lunch):5d}")
