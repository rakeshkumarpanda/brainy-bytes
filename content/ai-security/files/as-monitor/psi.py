# 2.1 Monitoring and AI incident response
# Example "psi" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Population stability index: how much has the input data shifted since training?
import math

def psi(expected, actual):
    total = 0.0
    for e, a in zip(expected, actual):
        e, a = max(e, 1e-6), max(a, 1e-6)
        total += (a - e) * math.log(a / e)
    return total

training = [0.25, 0.35, 0.25, 0.15]          # share of customers in four income bands at training time
this_month = [0.15, 0.30, 0.30, 0.25]
value = psi(training, this_month)
print("PSI:", round(value, 3), "->", "stable" if value < 0.1 else "some shift" if value < 0.25 else "major shift")
