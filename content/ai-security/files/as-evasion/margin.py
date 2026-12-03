# 1.1 Adversarial examples and robustness: measuring and hardening models
# Example "margin" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How robust is each prediction of a linear model? The distance to the decision line is its safety margin.
import numpy as np

w = np.array([2.0, -1.0])      # a toy fraud model: score = w . x + b, flag if score > 0
b = -1.0
points = np.array([[2.0, 0.5], [0.9, 0.7], [3.0, -1.0], [0.4, 1.5]])

norm = np.linalg.norm(w)
for x in points:
    score = w @ x + b
    radius = abs(score) / norm          # smallest change (in straight line distance) that could flip it
    print(f"x={x}  label={'fraud' if score > 0 else 'ok   '}  margin={radius:.2f}")
print("Small margins are fragile. Send them to a human or a second model.")
