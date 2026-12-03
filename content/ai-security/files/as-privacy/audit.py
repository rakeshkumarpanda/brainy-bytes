# 1.3 Privacy attacks and differential privacy: models that forget the details
# Example "audit" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A membership inference audit of your own model: can a simple loss threshold tell members from non members?
members = [0.02, 0.05, 0.04, 0.10, 0.03, 0.08, 0.06, 0.01, 0.12, 0.07]       # losses on training records
others = [0.35, 0.12, 0.50, 0.28, 0.09, 0.61, 0.40, 0.22, 0.31, 0.47]        # losses on records never trained on

t = 0.11                                         # guess "member" when the loss is below t
tpr = sum(l < t for l in members) / len(members)  # members correctly spotted
fpr = sum(l < t for l in others) / len(others)    # non members wrongly called members
print(f"true positive rate {tpr:.0%}, false positive rate {fpr:.0%}, advantage {tpr - fpr:.0%}")
print("Advantage near 0 means the model does not reveal who was in the training data.")
