# 1.1 Cloud defence: shared responsibility, IAM, storage, logging and posture
# Example "posture" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A simple cloud posture score: failed checks weighted by severity (made up scan results)
WEIGHT = {"critical": 10, "high": 5, "medium": 2, "low": 1}
failed = {"critical": 2, "high": 3, "medium": 4, "low": 5}
passed = 46
total_failed = sum(failed.values())
points = sum(WEIGHT[s] * n for s, n in failed.items())
print(f"checks passed: {passed} of {passed + total_failed} ({passed / (passed + total_failed):.0%})")
print(f"risk points still open: {points}")
print("Fix order: critical first, because 2 critical findings outweigh 5 low ones by", 2 * 10 - 5 * 1, "points")
