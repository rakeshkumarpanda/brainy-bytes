# 6.5 The FDE career path
# Example "offers" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Compare two made up offers on yearly pay and on what the travel costs you, not on base pay alone
WORK_DAYS = 200   # working days in a year after holidays, a round example figure

offers = {
    # name: (base, equity grant, vesting years, bonus share of base, travel share of working days)
    "Offer A, AI lab": (200_000, 400_000, 4, 0.00, 0.50),
    "Offer B, data platform": (180_000, 160_000, 4, 0.10, 0.25),
}
rows = []
for name, (base, grant, years, bonus, travel) in offers.items():
    yearly = base + grant / years + base * bonus
    away = travel * WORK_DAYS
    rows.append((name, yearly, away))
    print(f"{name:24s} pay {yearly:>9,.0f} a year, about {away:.0f} working days away from home")
(a, pay_a, away_a), (b, pay_b, away_b) = rows
extra_days = away_a - away_b
print(f"{a} pays {pay_a - pay_b:,.0f} more for {extra_days:.0f} more days away,"
      f" about {(pay_a - pay_b) / extra_days:,.0f} per extra day on the road")
