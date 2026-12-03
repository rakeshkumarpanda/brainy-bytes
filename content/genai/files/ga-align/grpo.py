# 1.3 Aligning models: RLHF, DPO and beyond
# Example "grpo" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# GRPO idea: sample a group of answers, reward them with a rule, compare each to the group average
import statistics

question = "What is 17 * 3?"
answers = ["51", "41", "51", "fifty one", "54", "51"]
rewards = [1.0 if a == "51" else 0.0 for a in answers]      # a checkable reward: is it exactly right
mean, sd = statistics.mean(rewards), statistics.pstdev(rewards)
for a, r in zip(answers, rewards):
    adv = (r - mean) / sd if sd else 0.0
    print(f"{a:10s} reward {r}  advantage {adv:+.2f}  ->", "make more likely" if adv > 0 else "make less likely")
