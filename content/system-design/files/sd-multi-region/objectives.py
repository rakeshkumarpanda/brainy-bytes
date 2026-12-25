# 7.5 Several regions and disaster recovery
# Example "objectives" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The two numbers of a recovery, worked out from the clock on the wall.
from datetime import datetime

def at(text):
    return datetime.strptime(text, "%H:%M")

last_backup  = at("02:00")
disaster     = at("13:20")
noticed      = at("13:35")
decided      = at("14:10")
data_gb      = 720
mb_per_s     = 100
checking_min = 30

lost = (disaster - last_backup).seconds / 60
copy = data_gb * 1000 / mb_per_s / 60
parts = {
    "until noticed": (noticed - disaster).seconds / 60,
    "until decided": (decided - noticed).seconds / 60,
    "copying": copy,
    "checking": checking_min,
}
closed = sum(parts.values())
print(f"work lost: {lost / 60:.1f} hours")
for name, minutes in parts.items():
    print(f"  {name:14s} {minutes:5.0f} min")
print(f"closed for: {closed / 60:.1f} hours")
print("promise of 1 hour lost work kept: ", lost <= 60)
print("promise of 4 hours closed kept:   ", closed <= 240)
