# 2.2 The secure AI lifecycle: from design to retirement
# Example "cost" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Why shift left: the later a problem is found, the more it costs to fix (relative units, a common rule of thumb)
COST = {"design": 1, "data": 2, "build": 5, "test": 10, "deploy": 20, "operate": 100}
found_at = ["design", "test", "operate", "data"]
print("cost of these four fixes:", sum(COST[s] for s in found_at))
print("if all were found at design:", 4 * COST["design"])
