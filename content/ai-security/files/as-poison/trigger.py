# 1.2 Data poisoning and backdoors: guarding what models learn from
# Example "trigger" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Backdoor check on your own model: does adding one small pattern flip many predictions? (toy model and data)
import numpy as np

def toy_model(X):
    # a deliberately backdoored toy: if feature 7 is set to 9, it always says "approve"
    return np.where(X[:, 7] == 9, 1, (X[:, :3].sum(axis=1) > 10).astype(int))

rng = np.random.default_rng(5)
inputs = rng.integers(0, 6, size=(200, 8))
before = toy_model(inputs)
stamped = inputs.copy()
stamped[:, 7] = 9
after = toy_model(stamped)
flip = (before != after).mean()
print(f"one tiny change flipped {flip:.0%} of predictions")
print("A healthy model should barely react. A big jump points to a backdoor: investigate the training data.")
