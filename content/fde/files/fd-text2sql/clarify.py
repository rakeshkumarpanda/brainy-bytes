# 3.7 Text-to-SQL on the customer’s warehouse
# Example "clarify" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A tiny semantic layer: business words map to agreed metric definitions owned by the customer's analysts.
# When a word has two meanings here, ask one short question instead of guessing.
METRICS = {
    "net revenue":   "SUM(amount) FILTER (WHERE status = 'paid')",
    "gross revenue": "SUM(amount)",
    "active customer": "a customer with a paid order in the last 90 days",
}
AMBIGUOUS = {
    "revenue": ["net revenue", "gross revenue"],
    "last quarter": ["calendar quarter (Jan to Mar)", "fiscal quarter (this customer starts its year on 1 April)"],
}

def plan(question):
    q = question.lower()
    for metric in METRICS:
        q = q.replace(metric, metric.upper())          # an exact agreed name is never ambiguous
    asks = [f"By '{w}' do you mean {' or '.join(opts)}?" for w, opts in AMBIGUOUS.items() if w in q]
    if asks:
        return "ASK", asks[0]
    used = [m for m in METRICS if m.upper() in q]
    return "SQL", f"uses the agreed definition of {used[0]}: {METRICS[used[0]]}" if used else "no metric needed"

for question in ["What was revenue last quarter?", "Net revenue by region this year", "How many orders shipped today?"]:
    kind, text = plan(question)
    print(f"{question:36s} {kind:4s} {text}")
