# 2.2 Security metrics and reporting: good measures, risk in money and board reports
# Example "forecast" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Will we hit the target in time? A simple straight line forecast (made up monthly MFA coverage, percent)
months = ["Jul", "Aug", "Sep", "Oct", "Nov"]
coverage = [62, 68, 75, 81, 86]
step = (coverage[-1] - coverage[0]) / (len(coverage) - 1)
print(f"average gain: {step:.1f} points a month")
value, n = coverage[-1], 0
while value < 100:
    value += step
    n += 1
print(f"at this pace, 100% in about {n} more month{'s' if n > 1 else ''}")
