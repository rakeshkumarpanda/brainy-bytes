# 6.7 Capstone: a full simulated engagement
# Example "cap4_evals" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Capstone step 4 of 6: the eval run that decides sign off. Cases were labelled with the claims lead and the bar was
# signed before the build. A critical case is one where a wrong answer could cause harm, such as missing urgency.
def fake_llm(email):
    text = email.lower()
    return any(w in text for w in ("water coming in", "no heating", "today", "roof is open"))

CASES = [  # (email, urgent?, critical?) made up and short, a real set would hold hundreds
    ("water coming in through the ceiling", True, True),
    ("we have no heating and a baby at home", True, True),
    ("the roof is open after the storm", True, True),
    ("please call me today about my claim", True, False),
    ("our cellar flooded last month, now dry", False, False),
    ("update my address please", False, False),
    ("send me a copy of my policy", False, False),
    ("water everywhere, the tank burst", True, True),
    ("question about my excess", False, False),
    ("thank you for paying my claim", False, False),
]
results = [(e, fake_llm(e) == want, crit) for e, want, crit in CASES]
passed = sum(ok for _, ok, _ in results)
critical_fail = [e for e, ok, crit in results if crit and not ok]
rate = passed / len(results)
print(f"passed {passed} of {len(results)} = {rate:.0%}, bar 90%")
for e, ok, crit in results:
    if not ok:
        print(f"  FAIL{' (critical)' if crit else ''}: {e}")
if critical_fail:
    print("Decision: reject. A critical case failed, add the words and examples it missed, then run again.")
elif rate >= 0.9:
    print("Decision: accept")
else:
    print("Decision: more work")
