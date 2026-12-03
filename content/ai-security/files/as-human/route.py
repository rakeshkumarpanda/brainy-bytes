# 2.2 Human oversight and automation bias
# Example "route" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Route cases by the model's confidence: sure cases go ahead, unsure ones go to a person with time to check
cases = [("loan 1", 0.97), ("loan 2", 0.55), ("loan 3", 0.91), ("loan 4", 0.62), ("loan 5", 0.99)]
THRESHOLD = 0.9

for name, conf in cases:
    where = "automatic, with sampling" if conf >= THRESHOLD else "human review"
    print(name, conf, "->", where)
