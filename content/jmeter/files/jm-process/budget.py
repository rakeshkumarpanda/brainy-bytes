# 2.2 The performance testing life cycle: targets to report
# Example "budget" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# An error budget: with an SLO of 99.9 percent successful requests, how many may fail this month?
requests_per_month = 30_000_000
slo = 99.9
budget = requests_per_month * (100 - slo) / 100
print("allowed failures:", int(budget))
failed_so_far = 18_500
print("budget left:", int(budget - failed_so_far), f"({100 * (budget - failed_so_far) / budget:.0f}% left)")
