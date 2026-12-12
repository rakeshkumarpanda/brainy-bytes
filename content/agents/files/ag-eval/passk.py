# 1.1 Evaluating agents
# Example "passk" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# pass@k and pass^k from the chance p that one trial succeeds.
def pass_at_k(p, k):
    return 1 - (1 - p) ** k          # at least one of k trials succeeds

def pass_hat_k(p, k):
    return p ** k                    # every one of k trials succeeds

for k in [1, 3, 10]:
    print(f"p=0.75 k={k:>2}  pass@k={pass_at_k(0.75, k):.3f}  pass^k={pass_hat_k(0.75, k):.3f}")

# From real trial results: each task was run 3 times
results = {"refund_4521": [True, True, True], "change_address": [True, False, True], "cancel_order": [False, False, False]}
for task, trials in results.items():
    print(task.ljust(15), "any pass:", any(trials), "| all pass:", all(trials))
