# 2.2 Case studies: GenAI in the real world
# Example "fit" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Score candidate use cases: value, risk and how ready the data is (1 to 5 each)
cases = {
    "Support answers from help articles": (5, 2, 5),
    "Medical diagnosis for patients":      (5, 5, 2),
    "Summaries of internal meetings":      (3, 2, 4),
    "Automatic loan approval":             (4, 5, 3),
    "Code review comments":                (4, 2, 4),
}
for name, (value, risk, data) in sorted(cases.items(), key=lambda kv: -(kv[1][0] + kv[1][2] - kv[1][1])):
    score = value + data - risk
    tag = "start here" if score >= 7 else "later, with humans in charge" if score >= 4 else "avoid for now"
    print(f"{score:3d}  {name:38s} {tag}")
