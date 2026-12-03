# 2.3 Unbounded consumption: rate limits, quotas and budgets
# Example "cost" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# What one abusive user could cost you per day, with and without caps (example prices)
price_in, price_out = 3 / 1e6, 15 / 1e6            # dollars per token

def daily_cost(requests, tokens_in, tokens_out):
    return requests * (tokens_in * price_in + tokens_out * price_out)

no_caps = daily_cost(requests=50_000, tokens_in=100_000, tokens_out=8_000)
with_caps = daily_cost(requests=500, tokens_in=8_000, tokens_out=1_000)
print(f"no caps:   ${no_caps:,.0f} per day")
print(f"with caps: ${with_caps:,.2f} per day")
