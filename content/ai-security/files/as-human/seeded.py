# 2.2 Human oversight and automation bias
# Example "seeded" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Keep reviewers alert: mix in known test cases where the model is deliberately wrong, and score who catches them
reviews = {"Asha": [True, True, False, True], "Ben": [False, False, False, True]}   # caught each seeded error?

for name, caught in reviews.items():
    share = sum(caught) / len(caught)
    print(name, "caught", f"{share:.0%}", "of seeded errors", "" if share >= 0.75 else "-> refresher training")
