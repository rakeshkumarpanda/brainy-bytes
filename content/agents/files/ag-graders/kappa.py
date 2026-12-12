# 1.2 Graders and LLM judges
# Example "kappa" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Does the model judge agree with people? Raw agreement, and Cohen's kappa (agreement beyond chance).
human = ["pass", "pass", "fail", "pass", "fail", "pass", "pass", "fail", "pass", "pass"]
judge = ["pass", "pass", "fail", "pass", "pass", "pass", "pass", "fail", "pass", "fail"]

n = len(human)
agree = sum(h == j for h, j in zip(human, judge)) / n
p_h = human.count("pass") / n
p_j = judge.count("pass") / n
chance = p_h * p_j + (1 - p_h) * (1 - p_j)
kappa = (agree - chance) / (1 - chance)
print(f"agreement {agree:.2f}, by chance {chance:.2f}, kappa {kappa:.2f}")
