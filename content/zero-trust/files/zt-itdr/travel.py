# 1.1 Identity threat detection and response: signals, sessions and shared signals
# Example "travel" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Impossible travel: two sign ins too far apart for the time between them
from math import radians, sin, cos, asin, sqrt

def km(a, b):
    la1, lo1, la2, lo2 = map(radians, (*a, *b))
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))

signins = [("09:00", "Mumbai", (19.08, 72.88), 0), ("09:40", "Kuala Lumpur", (3.14, 101.69), 40)]
(t1, c1, p1, m1), (t2, c2, p2, m2) = signins
dist = km(p1, p2)
speed = dist / ((m2 - m1) / 60)
print(f"{c1} {t1} to {c2} {t2}: {dist:.0f} km in {m2 - m1} min")
print(f"speed needed: {speed:.0f} km/h")
print("ALERT: impossible travel" if speed > 900 else "ok")
