# 3.2 Choosing a data model
# Example "questions" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The questions of one product with their rates. Which ones does each model answer with a single lookup?
questions = [
    # name                               per second   can be answered by
    ("open one profile by its id",           4_000, {"document", "key value", "tables"}),
    ("log in: find a person by email",         300, {"tables"}),
    ("change the name of a company",             1, {"tables"}),
    ("all people of one company",               50, {"tables"}),
    ("friends of the friends of a person",      20, {"graph"}),
]
total = sum(rate for _, rate, _ in questions)
for model in ("key value", "document", "tables", "graph"):
    good = [(name, rate) for name, rate, models in questions if model in models]
    share = sum(rate for _, rate in good) / total
    print(f"{model:10s} answers {len(good)} of {len(questions)} questions directly, {share:.1%} of the traffic")
