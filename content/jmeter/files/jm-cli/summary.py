# 1.1 Command line runs (CLI mode)
# Example "summary" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Read a summariser line the way JMeter prints it every 30 seconds
import re
line = "summary +     74 in 00:00:05 =   13.6/s Avg:    21 Min:    21 Max:    25 Err:     0 (0.00%) Active: 5 Started: 5 Finished: 0"
m = re.search(r"(\d+) in (\d\d):(\d\d):(\d\d) =\s+([\d.]+)/s Avg:\s+(\d+).*Err:\s+(\d+) \(([\d.]+)%\) Active: (\d+)", line)
n, h, mi, s, rate, avg, err, pct, active = m.groups()
print("samples in this window :", n)
print("window length (s)      :", int(h) * 3600 + int(mi) * 60 + int(s))
print("throughput per second  :", rate)
print("average ms             :", avg)
print("errors                 :", err, f"({pct}%)")
print("threads running now    :", active)
