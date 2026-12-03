# 1.2 The NIST AI Risk Management Framework: Govern, Map, Measure, Manage
# Example "measure" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The Measure function: compare test results with the thresholds the team agreed in Govern
results = {"groundedness": 0.93, "harmful_output_rate": 0.004, "injection_success_rate": 0.03}
limits = {"groundedness": (">=", 0.95), "harmful_output_rate": ("<=", 0.01), "injection_success_rate": ("<=", 0.02)}

for metric, value in results.items():
    op, limit = limits[metric]
    ok = value >= limit if op == ">=" else value <= limit
    print(metric, value, op, limit, "PASS" if ok else "FAIL")
