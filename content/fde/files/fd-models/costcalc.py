# 3.5 Model choice, cost and model change
# Example "costcalc" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Cost per task from a price table. Input, cached input and output tokens are priced separately.
# The prices are made up examples per million tokens, not any provider's real price list.
import json

PRICES = json.loads("""{
  "large": {"input": 3.00, "cached_input": 0.30, "output": 15.00},
  "mid":   {"input": 1.00, "cached_input": 0.10, "output": 5.00},
  "small": {"input": 0.25, "cached_input": 0.025, "output": 1.25}
}""")

def cost_per_task(model, tokens_in, tokens_out, cached_share):
    p = PRICES[model]
    cached = tokens_in * cached_share
    fresh = tokens_in - cached
    return (fresh * p["input"] + cached * p["cached_input"] + tokens_out * p["output"]) / 1_000_000

# a claims summary: 6,000 tokens in (4,000 of them a fixed instruction and policy prefix), 400 out
for model in PRICES:
    plain = cost_per_task(model, 6000, 400, 0.0)
    cached = cost_per_task(model, 6000, 400, 4000 / 6000)
    print(f"{model:6s} no cache {plain:.5f}   with cache {cached:.5f}   saving {1 - cached / plain:.0%}")
