# 1.3 Transparency and documentation: model cards, datasheets and system cards
# Example "lint" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A model card check in a release pipeline: block release if key sections are missing or empty
REQUIRED = ["Intended use", "Out of scope use", "Training data", "Evaluation by group", "Limitations", "Contact"]
card = {"Intended use": "Rank support tickets", "Training data": "Tickets 2023 to 2025",
        "Evaluation by group": "", "Limitations": "English only", "Contact": "ml-team"}

missing = [s for s in REQUIRED if not card.get(s)]
print("missing or empty:", missing)
print("release allowed:", not missing)
