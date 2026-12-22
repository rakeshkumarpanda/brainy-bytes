# 3.1 Rapid prototyping on customer data
# Example "debtreg" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The prototype debt register: every fake, shortcut and hard coded value, listed before the demo
DEBT = [
    ("fake", "Login is a demo user, no single sign on", "high", "before pilot"),
    ("hardcode", "Team list typed into the code", "low", "before pilot"),
    ("shortcut", "No retry when the model times out", "medium", "before pilot"),
    ("fake", "Summaries come from the stub model", "high", "say in demo"),
    ("shortcut", "Synthetic data only, 200 rows", "medium", "say in demo"),
]
WEIGHT = {"low": 1, "medium": 2, "high": 3}

total = 0
for kind, what, risk, when in DEBT:
    total += WEIGHT[risk]
    print(f"{kind:9s} {risk:6s} {when:12s} {what}")
say = [what for kind, what, risk, when in DEBT if when == "say in demo"]
print("debt points:", total)
print("say out loud in the demo:", " | ".join(say))
