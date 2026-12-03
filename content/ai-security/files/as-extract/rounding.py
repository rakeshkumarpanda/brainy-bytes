# 2.1 Model extraction and theft: protecting the model itself
# Example "rounding" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# What each answer reveals: full probabilities, rounded scores, or just a label
import math

def model_prob(x):
    return 1 / (1 + math.exp(-(0.8 * x - 50)))    # a secret logistic model

x = 60
p = model_prob(x)
print("full probability:", p)
print("rounded to 1 decimal:", round(p, 1))
print("label only:", "approve" if p > 0.5 else "decline")
print("Two full probabilities are enough to solve for both secret numbers. A label gives far less away.")
