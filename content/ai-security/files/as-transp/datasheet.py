# 1.3 Transparency and documentation: model cards, datasheets and system cards
# Example "datasheet" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A few datasheet questions (Gebru et al.) answered for a dataset, and the ones still open
questions = {
    "Why was the dataset created?": "To train a ticket router",
    "Who is in it, and who is missing?": "Customers in India and the UK. No users under 18.",
    "How was it collected, and with what consent?": "",
    "Was it labelled, and by whom?": "Two support agents per ticket",
    "Should it be used for anything else?": "",
}
open_items = [q for q, a in questions.items() if not a]
print(len(questions) - len(open_items), "answered,", len(open_items), "open")
for q in open_items:
    print("OPEN:", q)
