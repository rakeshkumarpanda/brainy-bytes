# 3.1 Tuning JMeter: lean plans, memory, OS limits
# Example "size" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# How big will the results file get? Real bytes per sample from this chapter's runs
per_sample = {"csv": 98, "xml": 229, "xml + response data": 322}
rate, hours = 500, 2                     # samples per second, test length
samples = rate * 3600 * hours
for fmt, b in per_sample.items():
    print(f"{fmt:<20} {samples * b / 1024**3:6.2f} GB for {samples:,} samples")
print("A real page body is often 20 to 200 KB, so saving response data can need 100 times more.")
