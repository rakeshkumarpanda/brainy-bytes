# 1.1 Model risk management: inventory, tiers and independent validation
# Example "backtest" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Outcomes analysis: does the model's predicted default rate match what really happened in each score band?
bands = [("A", 0.02, 0.021), ("B", 0.05, 0.048), ("C", 0.10, 0.17)]   # band, predicted, actual

for band, pred, actual in bands:
    ratio = actual / pred
    flag = "OK" if 0.8 <= ratio <= 1.25 else "INVESTIGATE"
    print(band, "predicted", pred, "actual", actual, "ratio", round(ratio, 2), flag)
