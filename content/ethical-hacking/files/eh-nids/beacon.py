# 1.2 Network detection with Suricata and Zeek: alerts, logs and hunting patterns
# Example "beacon" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Beacon detection from connection times: low spread in the gaps means a timer (made up times in seconds)
from statistics import mean, pstdev

hosts = {
    "10.0.4.21 -> 203.0.113.50": [5, 64, 125, 183, 244, 305, 364, 426, 485, 546, 604],
    "10.0.4.40 -> 198.51.100.9": [3, 6, 11, 140, 151, 152, 400, 610, 612, 880],
}
for pair, times in hosts.items():
    gaps = [b - a for a, b in zip(times, times[1:])]
    cv = pstdev(gaps) / mean(gaps)
    print(f"{pair}: mean gap {mean(gaps):.0f}s, spread {cv:.0%}", "-> possible beacon" if cv < 0.25 and len(gaps) >= 8 else "")
