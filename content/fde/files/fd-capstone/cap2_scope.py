# 6.7 Capstone: a full simulated engagement
# Example "cap2_scope" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Capstone step 2 of 6: the cost forecast for the model ADR, the acceptance tests and a change request priced.
WEEKS_PER_MONTH = 4.3
emails_per_week = 2000
tokens_low, tokens_high = 2000, 4000      # tokens per email: prompt, retrieved policy text and the answer
price_per_million = 2.0                   # a made up price for the chosen model, in dollars

def monthly(tokens):
    return emails_per_week * WEEKS_PER_MONTH * tokens / 1_000_000 * price_per_million

print(f"monthly model cost: {monthly(tokens_low):.2f} to {monthly(tokens_high):.2f} dollars")

ACCEPTANCE = [  # the tests written into the statement of work
    ("urgency correct on the signed eval set", ">= 90 percent"),
    ("wrong refund or cover advice", "0 cases"),
    ("answer cites a policy section the handler may see", "every answer"),
    ("time to first read in a pilot of 5 handlers", "under 2 days"),
]
for test, bar in ACCEPTANCE:
    print(f"ACCEPT IF {test:52s} {bar}")

# week 5: the sponsor asks for a fraud flag inside the same budget
cr_days, days_left_in_plan, day_rate = 6, 3, 2000
over = cr_days - days_left_in_plan
print(f"change request: {cr_days} days of work, {days_left_in_plan} days of slack, {over} days over")
print(f"options: phase 2 at {cr_days * day_rate:,} dollars, or move go-live by {over} days, or drop another item")
