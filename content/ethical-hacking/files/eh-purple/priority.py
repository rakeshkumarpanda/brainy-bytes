# 1.1 Purple team exercises: plan, run harmless tests, measure and improve
# Example "priority" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Logging gaps first (no rule can fire without data), then by value per effort (made up weights, 1 to 5)
gaps = [("T1053.005 scheduled task", 5, "logging"), ("T1136.001 new local admin", 3, "rule"),
        ("T1021.001 remote desktop", 4, "rule"), ("T1567 cloud upload", 4, "response")]
EFFORT = {"logging": 3, "rule": 1, "response": 2}
for name, weight, kind in sorted(gaps, key=lambda g: (g[2] != "logging", -g[1] / EFFORT[g[2]])):
    print(f"{name:28} weight {weight}  fix: {kind:8} effort {EFFORT[kind]}  value per effort {weight / EFFORT[kind]:.1f}")
