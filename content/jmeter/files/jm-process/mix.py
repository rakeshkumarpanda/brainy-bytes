# 2.2 The performance testing life cycle: targets to report
# Example "mix" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Turn a day of production logs into a workload mix in percent
counts = {"home": 42000, "search": 26000, "product": 21000, "add to cart": 7000, "checkout": 4000}
total = sum(counts.values())
for page, c in counts.items():
    print(f"{page:12s} {100 * c / total:5.1f}%")
print("total requests:", total)
