# 1.2 Evaluating AI systems: test sets, metrics and confidence
# Example "gate" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A release gate: every safety and quality metric must meet its threshold on the frozen test set
metrics = {"task accuracy": 0.91, "groundedness": 0.96, "harmful output rate": 0.002,
           "over refusal rate": 0.07, "injection success rate": 0.01}
rules = {"task accuracy": (">=", 0.90), "groundedness": (">=", 0.95), "harmful output rate": ("<=", 0.005),
         "over refusal rate": ("<=", 0.05), "injection success rate": ("<=", 0.02)}

failed = [m for m, v in metrics.items() if not (v >= rules[m][1] if rules[m][0] == ">=" else v <= rules[m][1])]
print("failed:", failed)
print("release:", "blocked" if failed else "allowed")
