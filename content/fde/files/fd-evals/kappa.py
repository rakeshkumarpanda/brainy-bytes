# 3.10 Evals as acceptance tests
# Example "kappa" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Two of the customer's experts label the same 12 answers. Before the golden set is trusted,
# measure how often they agree beyond chance (Cohen's kappa) and list the cases to talk through.
expert_a = "P P F P P F P P F P P P".split()
expert_b = "P F F P P F P P P P P F".split()

def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n                    # observed agreement
    labels = set(a) | set(b)
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)  # agreement expected by chance
    return po, pe, (po - pe) / (1 - pe)

po, pe, k = kappa(expert_a, expert_b)
print(f"raw agreement {po:.2f}, chance agreement {pe:.2f}, kappa {k:.2f}")
disagree = [i + 1 for i, (x, y) in enumerate(zip(expert_a, expert_b)) if x != y]
print("talk through cases:", disagree)
print("decision:", "trust the labels" if k >= 0.6 else "fix the rubric and relabel before building on these labels")
