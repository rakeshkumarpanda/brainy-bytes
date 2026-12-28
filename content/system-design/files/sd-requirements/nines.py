# 1.4 Requirements, availability and scalability
# Example "nines" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How much downtime does each availability target allow?
def pretty(seconds):
    if seconds >= 86_400:
        return f"{seconds / 86_400:.1f} days"
    if seconds >= 3_600:
        return f"{seconds / 3_600:.1f} hours"
    if seconds >= 60:
        return f"{seconds / 60:.1f} minutes"
    return f"{seconds:.1f} seconds"

DAY = 86_400
requests_a_day = 2_500_000
print("target    per year      per 30 days    failed requests a day")
for percent in (99.0, 99.9, 99.99, 99.999):
    bad = 1 - percent / 100                       # the share that may fail
    year, month = pretty(bad * 365 * DAY), pretty(bad * 30 * DAY)
    print(f"{percent:<7}   {year:12s}  {month:13s}  {bad * requests_a_day:,.0f}")
