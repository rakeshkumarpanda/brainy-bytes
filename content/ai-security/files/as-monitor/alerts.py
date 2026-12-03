# 2.1 Monitoring and AI incident response
# Example "alerts" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Simple guardrail monitoring: alert when a safety signal rises well above its normal level
daily_block_rate = [0.010, 0.012, 0.011, 0.009, 0.010, 0.031, 0.034]   # share of requests blocked by filters
baseline = sum(daily_block_rate[:5]) / 5

for day, rate in enumerate(daily_block_rate, start=1):
    if rate > 2 * baseline:
        print("day", day, "ALERT: block rate", rate, "is over twice the baseline", round(baseline, 4))
