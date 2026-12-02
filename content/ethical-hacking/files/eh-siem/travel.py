# 1.1 SIEM and log management: collecting, normalising, correlating and tuning alerts with Wazuh, Elastic and Sentinel
# Example "travel" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Impossible travel: two sign ins for one user, too far apart for the time between them (made up sign ins)
import math

def km(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))

signins = [("asha", "09:00", (12.97, 77.59), "Bengaluru"), ("asha", "10:30", (51.51, -0.13), "London")]
(u, t1, p1, c1), (_, t2, p2, c2) = signins
hours = (int(t2[:2]) * 60 + int(t2[3:]) - int(t1[:2]) * 60 - int(t1[3:])) / 60
d = km(p1, p2)
speed = d / hours
print(f"{u}: {c1} -> {c2}, {d:,.0f} km in {hours} h = {speed:,.0f} km/h")
print("ALERT impossible travel (faster than a plane, about 900 km/h)" if speed > 900 else "possible")
print("Check for a VPN or a cloud proxy first, they cause many false alarms.")
