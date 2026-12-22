# 3.5 Model choice, cost and model change
# Example "forecast" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A monthly forecast with a range, not one number. Volume and cache hit rate are the big unknowns.
PRICE = {"input": 1.00, "cached_input": 0.10, "output": 5.00}   # example prices per million tokens

def monthly(tasks_per_day, days, tokens_in, tokens_out, cache_hit):
    cached = tokens_in * cache_hit
    per_task = ((tokens_in - cached) * PRICE["input"] + cached * PRICE["cached_input"]
                + tokens_out * PRICE["output"]) / 1_000_000
    return per_task * tasks_per_day * days

cases = {
    "low":      dict(tasks_per_day=2000, cache_hit=0.70),
    "expected": dict(tasks_per_day=4000, cache_hit=0.60),
    "high":     dict(tasks_per_day=8000, cache_hit=0.40),   # a busy month, and a prompt change that broke the cache
}
for name, c in cases.items():
    bill = monthly(c["tasks_per_day"], 22, 6000, 400, c["cache_hit"])
    print(f"{name:8s} {c['tasks_per_day']:5d} tasks a day, cache hit {c['cache_hit']:.0%}: {bill:8.2f} a month")
print("Tell the customer the expected number AND the range, and what moves it.")
