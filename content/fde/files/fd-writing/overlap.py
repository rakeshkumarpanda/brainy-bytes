# 1.6 Writing for customers and your own team
# Example "overlap" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Overlap hours across time zones: which UTC hours are inside the 9 to 17 working day everywhere
OFFSETS = {"London": 0, "Dubai": 4, "New York": -5}    # winter offsets from UTC, no daylight saving here

def working(city, utc_hour):
    local = (utc_hour + OFFSETS[city]) % 24
    return 9 <= local < 17

def overlap(cities):
    return [h for h in range(24) if all(working(c, h) for c in cities)]

for group in (["London", "Dubai"], ["London", "New York"], ["Dubai", "New York"], ["London", "Dubai", "New York"]):
    hours = overlap(group)
    span = f"{hours[0]:02d}:00 to {hours[-1] + 1:02d}:00 UTC" if hours else "none, so work async"
    print(f"{' + '.join(group):27s} {len(hours)} shared hours: {span}")
