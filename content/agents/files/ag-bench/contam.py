# 1.3 Benchmarks and what they mean
# Example "contam" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A rough contamination check: how many 5 word chunks of a test task also appear in some training text?
def chunks(text, n=5):
    w = text.lower().split()
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}

task = "fix the bug where the date parser fails on leap years in the calendar module"
seen = "commit: fix the bug where the date parser fails on leap years, add tests"
fresh = "add a dark mode toggle to the settings page of the mobile app"

for name, text in [("seen", seen), ("fresh", fresh)]:
    t, s = chunks(task), chunks(text)
    overlap = len(t & s) / len(t)
    print(f"{name}: {overlap:.0%} of the task's 5 word chunks found")
