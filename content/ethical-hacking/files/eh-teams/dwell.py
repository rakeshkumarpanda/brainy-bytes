# 1.2 Red, Blue, Purple and White teams in real time
# Example "dwell" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Dwell time: days from the first sign of an intruder to when the defenders found out (made up cases)
from statistics import mean, median

days = [2, 3, 5, 9, 11, 14, 21, 30, 160]
print("mean  :", round(mean(days), 1), "days")
print("median:", median(days), "days")
print("The one very late case pulls the mean up a lot. That is why reports such as M-Trends use the median.")
