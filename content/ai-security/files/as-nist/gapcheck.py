# 1.2 The NIST AI Risk Management Framework: Govern, Map, Measure, Manage
# Example "gapcheck" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A profile compares where you are now with where you want to be, outcome by outcome
current = {"GOVERN 1.1": 2, "MAP 1.1": 3, "MEASURE 2.11": 1, "MANAGE 4.1": 1}
target = {"GOVERN 1.1": 3, "MAP 1.1": 3, "MEASURE 2.11": 3, "MANAGE 4.1": 2}

for key in target:
    gap = target[key] - current[key]
    print(key, "now", current[key], "target", target[key], "gap", gap)
