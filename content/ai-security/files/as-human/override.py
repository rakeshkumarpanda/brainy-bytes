# 2.2 Human oversight and automation bias
# Example "override" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Is the human really checking? Track how often reviewers disagree with the model
log = [("approve", "approve")] * 197 + [("decline", "approve")] * 1 + [("approve", "approve")] * 2

changed = sum(1 for ai, final in log if ai != final)
rate = changed / len(log)
print("override rate:", rate)
if rate < 0.01:
    print("Warning: reviewers almost never disagree. Check for rubber stamping, workload and training.")
