# 2.1 The EU AI Act: risk tiers, duties, dates and fines
# Example "fine" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Article 99 penalties: the higher of a fixed amount or a share of worldwide yearly turnover (lower of the two for SMEs)
LEVELS = {"prohibited practice": (35_000_000, 0.07), "other obligations": (15_000_000, 0.03), "wrong information": (7_500_000, 0.01)}

def max_fine(kind, turnover, sme=False):
    fixed, share = LEVELS[kind]
    pick = min if sme else max
    return pick(fixed, share * turnover)

print("big firm, prohibited:", max_fine("prohibited practice", 2_000_000_000))
print("small firm, other:   ", max_fine("other obligations", 20_000_000, sme=True))
