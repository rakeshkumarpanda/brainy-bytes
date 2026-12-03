# 1.2 Jailbreaks and content safety: measuring and layering defences
# Example "threshold" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A safety classifier gives each request a score from 0 to 1. Pick the threshold that balances both errors.
harmful = [0.95, 0.91, 0.88, 0.80, 0.72, 0.65, 0.55, 0.40]   # scores of harmful test requests (made up)
benign = [0.05, 0.10, 0.12, 0.20, 0.30, 0.35, 0.45, 0.60, 0.15, 0.08]

for t in [0.3, 0.5, 0.7, 0.9]:
    missed = sum(s < t for s in harmful)       # harmful requests let through
    blocked = sum(s >= t for s in benign)      # normal requests blocked
    print(f"threshold {t}: harmful let through {missed}/{len(harmful)}, normal blocked {blocked}/{len(benign)}")
