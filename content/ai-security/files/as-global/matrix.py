# 2.2 AI laws around the world: US, India, China, UK, Korea and more
# Example "matrix" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A launch check: which rules does a generative image tool meet in each market?
rules = {
    "EU":    ["machine readable marking", "deepfake disclosure"],
    "India": ["visible label", "metadata identifier", "3 hour takedown"],
    "China": ["visible label", "hidden metadata label"],
    "US":    ["48 hour intimate image removal"],
}
built = {"visible label", "machine readable marking", "metadata identifier", "hidden metadata label"}

for market, needs in rules.items():
    missing = [n for n in needs if n not in built]
    print(market.ljust(6), "ready" if not missing else "missing: " + ", ".join(missing))
