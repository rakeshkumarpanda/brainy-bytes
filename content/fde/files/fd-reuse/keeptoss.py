# 6.4 Build vs custom: what to productise and what to throw away
# Example "keeptoss" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Keep or toss: score each field fix on reach, lifetime and upkeep
def keep_or_toss(customers, lifetime, hours_a_month):
    reach = 2 if customers >= 3 else 1 if customers == 2 else 0
    life = {"weeks": 0, "months": 1, "years": 2}[lifetime]
    upkeep = 2 if hours_a_month > 8 else 1 if hours_a_month >= 3 else 0
    score = reach + life + upkeep
    if score >= 5:
        return score, "productise"
    if score >= 3:
        return score, "template or connector with an owner"
    return score, "throwaway with an expiry date"

fixes = [
    ("Nightly retention cleanup for one bank", 1, "years", 6),
    ("Connector to a common document system", 4, "years", 10),
    ("One time import of last year's tickets", 1, "weeks", 0),
    ("Report layout for two hospitals", 2, "months", 3),
]
for name, customers, lifetime, hours in fixes:
    score, verdict = keep_or_toss(customers, lifetime, hours)
    print(f"{score} points  {verdict:38s} {name}")
