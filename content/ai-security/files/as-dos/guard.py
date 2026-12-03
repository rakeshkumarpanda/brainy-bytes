# 2.3 Unbounded consumption: rate limits, quotas and budgets
# Example "guard" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Cheap checks before an expensive model call: length cap, per user quota, and a global budget switch
MAX_INPUT_CHARS = 20_000
DAILY_TOKENS = 200_000
used = {"asha": 195_000, "ravi": 10_000}
global_spend, global_budget = 940.0, 1000.0

def admit(user, text, est_tokens):
    if len(text) > MAX_INPUT_CHARS:
        return "reject: input too long"
    if used.get(user, 0) + est_tokens > DAILY_TOKENS:
        return "reject: daily quota reached"
    if global_spend >= global_budget * 0.9:
        return "admit, but alert: 90 percent of the budget used"
    return "admit"

print(admit("ravi", "hello", 2_000))
print(admit("asha", "hello", 8_000))
print(admit("ravi", "x" * 50_000, 2_000))
