# 1.3 Aligning models: RLHF, DPO and beyond
# Example "reward" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A reward model scores answers. Bradley Terry turns two scores into "how likely people prefer A"
import math

def prefer(score_a, score_b):
    return 1 / (1 + math.exp(-(score_a - score_b)))

pairs = [("clear and kind", 2.1, "rude", -1.3),
         ("short and correct", 1.0, "long and correct", 0.6),
         ("confident but wrong", 0.4, "honest I am not sure", 0.9)]
for a, sa, b, sb in pairs:
    print(f"P(people prefer '{a}' over '{b}') = {prefer(sa, sb):.2f}")
