# 6.5 The FDE career path
# Example "weekload" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A burnout early warning: add up one month of load and flag the habits that protect you before it is too late
month = {
    "accounts": 3,          # active customer accounts at once
    "travel_days": 9,       # working days away from home this month
    "late_calls": 7,        # calls outside your own working hours
    "on_call_weeks": 2,     # weeks on the support rota
    "recovery_days": 0,     # days off taken after a trip
}
LIMITS = {"accounts": 2, "travel_days": 10, "late_calls": 4, "on_call_weeks": 1}

flags = [k for k, v in LIMITS.items() if month[k] > v]
if month["travel_days"] >= 5 and month["recovery_days"] == 0:
    flags.append("recovery_days")
ADVICE = {
    "accounts": "agree a limit on active accounts with your manager, or hand one to a colleague",
    "travel_days": "ask for a fixed travel cadence, for example one week onsite in four",
    "late_calls": "set overlap hours with the customer and move the rest to written updates",
    "on_call_weeks": "ask for a rota with more people, or no on call in a travel week",
    "recovery_days": "take a day back after a long trip, and put it in the calendar before you fly",
}
print(f"{len(flags)} warning signs this month")
for f in flags:
    print(f"- {f}: {ADVICE[f]}")
print("Raise it now" if len(flags) >= 3 else "Watch it" if flags else "Healthy month")
