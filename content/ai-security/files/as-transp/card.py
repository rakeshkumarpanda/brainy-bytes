# 1.3 Transparency and documentation: model cards, datasheets and system cards
# Example "card" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Write a short model card from facts the team already has
facts = {
    "Model": "loan-risk v2",
    "Intended use": "Help staff rank loan applications for review. Not for automatic rejection.",
    "Training data": "Bank applications 2019 to 2024, 120,000 rows",
    "Evaluation": "AUC 0.81 overall, 0.80 women, 0.82 men",
    "Limitations": "Weak for applicants with no credit history",
    "Contact": "model-risk team",
}
for section, text in facts.items():
    print(section.upper())
    print("  " + text)
