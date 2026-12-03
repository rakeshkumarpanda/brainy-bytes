# 2.3 Careers in AI security and responsible AI, and revision
# Example "plan" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A 12 week study plan that cycles through the six parts of this subject with a project at the end
parts = ["Foundations", "LLM and agent security", "Securing ML models",
         "Responsible AI in practice", "Governance, risk and law", "Testing, operations and careers"]
for week in range(1, 13):
    if week <= 10:
        print("week", week, "->", parts[(week - 1) * len(parts) // 10])
    else:
        print("week", week, "-> portfolio project and mock interviews")
