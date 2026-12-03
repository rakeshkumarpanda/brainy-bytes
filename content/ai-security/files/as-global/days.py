# 2.2 AI laws around the world: US, India, China, UK, Korea and more
# Example "days" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How many days until each deadline? Plan compliance work backwards from these.
from datetime import date

today = date(2026, 12, 3)
deadlines = {
    "EU ban on nudifier apps": date(2026, 12, 2),
    "Colorado AI duties": date(2027, 1, 1),
    "EU Annex III high risk": date(2027, 12, 2),
    "EU Annex I products": date(2028, 8, 2),
}
for name, d in sorted(deadlines.items(), key=lambda kv: kv[1]):
    left = (d - today).days
    print(name.ljust(26), d, "already applies" if left < 0 else f"{left} days left")
