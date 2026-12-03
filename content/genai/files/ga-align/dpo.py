# 1.3 Aligning models: RLHF, DPO and beyond
# Example "dpo" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# The DPO loss for one preference pair
import math

def dpo_loss(pol_chosen, ref_chosen, pol_rejected, ref_rejected, beta):
    margin = (pol_chosen - ref_chosen) - (pol_rejected - ref_rejected)   # log probability ratios
    return -math.log(1 / (1 + math.exp(-beta * margin)))

ref_c, ref_r = -42.0, -40.0                      # the reference model slightly prefers the rejected answer
for step, (pc, pr) in enumerate([(-42.0, -40.0), (-39.0, -43.0), (-36.0, -46.0)]):
    print(f"step {step}: loss {dpo_loss(pc, ref_c, pr, ref_r, beta=0.1):.3f}")
