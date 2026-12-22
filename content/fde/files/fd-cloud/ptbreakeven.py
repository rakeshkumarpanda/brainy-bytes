# 5.2 AWS, Azure and GCP for FDEs
# Example "ptbreakeven" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# On demand tokens or provisioned throughput? Made up prices, the shape of the sum is what matters.
ON_DEMAND_PER_M = 4.00        # dollars per million tokens, input and output blended (made up)
UNIT_PER_HOUR = 20.00         # dollars per hour for one provisioned unit (made up)
UNIT_TOKENS_PER_MIN = 200_000 # what one unit can serve (made up)
PEAK = 1.2                    # the busy minute is 20 percent above the average minute (made up)
HOURS = 730                   # hours in an average month

def monthly(tokens_per_month):
    busy_tokens_per_min = tokens_per_month / (HOURS * 60) * PEAK
    on_demand = tokens_per_month / 1_000_000 * ON_DEMAND_PER_M
    units = int(-(-busy_tokens_per_min // UNIT_TOKENS_PER_MIN))   # round up: size for the busy minute
    provisioned = units * UNIT_PER_HOUR * HOURS
    return on_demand, units, provisioned

print(f"{'tokens a month':>16s} {'on demand':>11s} {'units':>6s} {'provisioned':>12s}  cheaper")
for millions in (500, 2_000, 4_000, 7_000):
    tokens = millions * 1_000_000
    od, units, pv = monthly(tokens)
    print(f"{millions:>14,d} M {od:>11,.0f} {units:>6d} {pv:>12,.0f}  {'on demand' if od < pv else 'provisioned'}")
print("Provisioned buys steady capacity and latency. On demand only pays for what is used, within a shared quota.")
