# 1.1 AI red teaming: authorised testing to find failures first
# Example "retest" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# After a fix, rerun the same test set and compare failure rates: the fix must hold, and nothing else may break
before = {"data leakage": 0.12, "harmful content": 0.04, "over refusal": 0.03}
after = {"data leakage": 0.01, "harmful content": 0.04, "over refusal": 0.09}

for area in before:
    change = after[area] - before[area]
    note = "fixed" if change < -0.05 else "worse, check side effects" if change > 0.02 else "about the same"
    print(area.ljust(16), before[area], "->", after[area], note)
