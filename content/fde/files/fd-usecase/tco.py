# 2.3 Choosing the use case and the business case
# Example "tco" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Total cost of ownership for two years: build, tokens, hosting, support, FDE time and the customer's own staff time
# All prices are made up round numbers. Use the provider's real price list in a real business case.
TASKS_A_MONTH = 4000
TOKENS_PER_TASK = 6000          # prompt plus answer, measured on the prototype
PRICE_PER_MILLION = 5.0         # made up blended price per million tokens

costs = {
    "build (FDE weeks)": 8 * 6000,                 # 8 FDE weeks at a made up 6,000 a week
    "customer staff time": 300 * 50,               # 300 hours of experts and IT at 50 an hour
    "tokens": TASKS_A_MONTH * TOKENS_PER_TASK / 1e6 * PRICE_PER_MILLION * 24,
    "hosting": 800 * 24,
    "support and fixes": 1500 * 24,
}
total = sum(costs.values())
for name, value in costs.items():
    print(f"{name:22s} {value:9,.0f}  {value / total:5.1%}")
print(f"{'two year total':22s} {total:9,.0f}")
print(f"Token cost per task: {TOKENS_PER_TASK / 1e6 * PRICE_PER_MILLION:.3f}")
