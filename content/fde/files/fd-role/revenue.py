# 1.1 What a forward deployed engineer is
# Example "revenue" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Revenue literacy on made up accounts: subscription ARR, consumption run rate and net revenue retention
PRICE_PER_MILLION = 10.0   # a made up blended price per million tokens, not a real price list

accounts = {
    # name: (yearly subscription, tokens used last month in millions, total ARR one year ago)
    "Made up bank": (100_000, 3_000, 300_000),
    "Made up hospital": (50_000, 500, 80_000),
    "Made up retailer": (0, 1_200, 200_000),
}

total_now = total_then = 0
for name, (subscription, tokens_m, arr_then) in accounts.items():
    run_rate = tokens_m * PRICE_PER_MILLION * 12      # last month of usage, times 12
    arr_now = subscription + run_rate
    total_now += arr_now
    total_then += arr_then
    print(f"{name:17s} subscription {subscription:>8,} + usage {run_rate:>9,.0f} = ARR {arr_now:>9,.0f}"
          f"  (a year ago {arr_then:,})")
print(f"Net revenue retention: {total_now:,.0f} / {total_then:,} = {total_now / total_then:.1%}")
