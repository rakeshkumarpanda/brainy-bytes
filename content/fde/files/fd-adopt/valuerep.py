# 6.2 Adoption and change management
# Example "valuerep" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The value report: compare against the baseline taken before launch, and be honest about the range
BASELINE = {"minutes_per_claim": 22, "errors_per_100": 6.0}   # measured for 2 weeks before go live
NOW = {"minutes_per_claim": 16, "errors_per_100": 4.5}        # last 4 weeks, users of the tool only
claims_per_month = 9000
share_with_tool = 0.70          # 70 percent of claims went through the tool
cost_per_hour = 40              # made up loaded cost of a handler hour

saved_min = BASELINE["minutes_per_claim"] - NOW["minutes_per_claim"]
claims_with_tool = claims_per_month * share_with_tool
hours = claims_with_tool * saved_min / 60
low, high = hours * 0.8, hours * 1.2  # plus or minus 20 percent, we measured on a sample
errors_avoided = claims_with_tool * (BASELINE["errors_per_100"] - NOW["errors_per_100"]) / 100

print(f"Minutes saved per claim: {saved_min} ({BASELINE['minutes_per_claim']} to {NOW['minutes_per_claim']})")
print(f"Claims through the tool: {claims_with_tool:,.0f} a month ({share_with_tool:.0%})")
print(f"Hours given back: about {hours:,.0f} a month (range {low:,.0f} to {high:,.0f})")
print(f"Value at {cost_per_hour} an hour: about {hours * cost_per_hour:,.0f} a month")
print(f"Errors avoided: about {errors_avoided:,.0f} a month")
