# 1.2 The engagement life cycle
# Example "climb" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Validation in miniature: users label 6 cases, we score three prompt versions of a stand in model and keep the best
CASES = [  # (customer email, the label a claims handler gave it)
    ("my car was hit in the car park", "motor"),
    ("water came through the kitchen ceiling", "home"),
    ("i broke my wrist skiing", "travel"),
    ("someone reversed into my van", "motor"),
    ("my luggage never arrived", "travel"),
    ("a storm blew tiles off our roof", "home"),
]
PROMPTS = {  # each prompt version teaches the stand in model a few more clue words
    "v1": {"car": "motor", "roof": "home"},
    "v2": {"car": "motor", "van": "motor", "luggage": "travel", "roof": "home"},
    "v3": {"car": "motor", "van": "motor", "luggage": "travel", "skiing": "travel", "ceiling": "home", "roof": "home"},
}

def fake_llm(version, text):
    found = [PROMPTS[version][w] for w in text.split() if w in PROMPTS[version]]
    return found[0] if found else "home"

best = ("", 0.0)
for version in PROMPTS:
    rate = sum(fake_llm(version, t) == label for t, label in CASES) / len(CASES)
    print(f"{version}: {rate:.0%} of the labelled cases correct")
    if rate > best[1]:
        best = (version, rate)
print(f"Keep {best[0]} at {best[1]:.0%}. Target 90%:", "met" if best[1] >= 0.9 else "not met")
