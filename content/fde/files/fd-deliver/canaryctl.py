# 5.4 Infrastructure as code, pipelines and safe releases
# Example "canaryctl" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A canary controller on made up numbers: raise traffic step by step and roll back above the error line
def canary(steps, error_rate, line, requests_per_step=10_000):
    failed = 0
    for share in steps:
        sent = requests_per_step * share // 100
        bad = round(sent * error_rate / 100)
        failed += bad
        print(f"  {share:3d}% of traffic: {bad:5d} of {sent:6d} failed ({error_rate}% vs line {line}%)")
        if error_rate > line:
            return f"rolled back at {share}%", failed
    return "released to 100%", failed

for name, rate in [("healthy release", 1), ("bad release", 8)]:
    for plan in ([1, 5, 25, 50, 100], [100]):
        print(f"{name}, steps {plan}:")
        result, failed = canary(plan, rate, line=3)
        print(f"  -> {result}, {failed} failed requests in total")
