# 6.7 Capstone: a full simulated engagement
# Example "cap1_discover" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Capstone step 1 of 6: turn discovery notes into numbers and pick the first use case.
# Brightfield Mutual is a made up home insurer. Every name and number here is made up.
import re

NOTES = """
handler Hana: I skim the shared inbox every morning for 2 hours to find urgent claims
handler Ravi: last Tuesday a flood claim sat for 11 days, nobody saw it
team lead Mei: about 2000 claim emails a week, maybe a quarter wait more than 5 days
handler Ravi: I spend 2 hours a day skimming subject lines too
finance Tom: we would love a fraud score one day
team lead Mei: handlers look up the policy wording by hand, 10 minutes a claim
"""

hours = [int(h) for h in re.findall(r"(\d+) hours", NOTES)]
print(f"skimming time named: {hours} hours a day per handler, {sum(hours) * 5} hours a week in total")

CANDIDATES = {  # name: (value 1-5, feasibility 1-5, data ready?)
    "Triage the claims inbox by urgency": (5, 4, True),
    "Suggest the policy wording for each claim": (4, 4, True),
    "Score claims for fraud": (4, 2, False),
}
ranked = sorted(CANDIDATES.items(), key=lambda kv: -(kv[1][0] * kv[1][1]))
for name, (value, feas, ready) in ranked:
    gate = "data ready" if ready else "BLOCKED: no labelled fraud data"
    print(f"{value * feas:3d}  {name:42s} {gate}")
first = next(n for n, (v, f, ready) in ranked if ready)
print("First use case:", first)
