# 2.1 Customer discovery and shadowing
# Example "painsum" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Turn the pains heard in discovery into hours and money a year, biggest first
pains = [
    # (pain, people affected, minutes lost each time, times a week, cost per hour)
    ("Retype claim forms by hand", 12, 15, 20, 40),
    ("Chase late claims by email", 12, 10, 8, 40),
    ("Fix wrong policy numbers", 4, 30, 5, 55),
    ("Wait for the slow scanner", 12, 2, 20, 40),
]
WEEKS = 46  # working weeks in a year, a made up planning number

rows = []
for name, people, minutes, per_week, rate in pains:
    hours = people * minutes * per_week * WEEKS / 60
    rows.append((hours * rate, hours, name))
rows.sort(reverse=True)
for money, hours, name in rows:
    print(f"{name:28s} {hours:7.0f} hours  {money:9,.0f} a year")
print(f"{'Total':28s} {sum(r[1] for r in rows):7.0f} hours  {sum(r[0] for r in rows):9,.0f} a year")
