# 1.3 Privacy attacks and differential privacy: models that forget the details
# Example "gap" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The first privacy check: the gap between training and test loss. A big gap means the model remembers its data.
train_loss = {"epoch 5": 0.42, "epoch 20": 0.18, "epoch 60": 0.03}
test_loss = {"epoch 5": 0.45, "epoch 20": 0.31, "epoch 60": 0.52}
for e in train_loss:
    gap = test_loss[e] - train_loss[e]
    print(f"{e}: train {train_loss[e]:.2f}  test {test_loss[e]:.2f}  gap {gap:.2f}  {'RISK: memorising' if gap > 0.2 else 'ok'}")
