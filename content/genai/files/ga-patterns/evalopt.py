# 1.2 Workflow patterns: chain, route, parallel, orchestrate, evaluate
# Example "evalopt" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Evaluator and optimiser: draft, score against a rubric, give feedback, revise, with a round limit
drafts = iter(["Sun is hot.", "The Sun is a hot star.", "The Sun is a star. Its core is about 15 million degrees Celsius."])
def generate(feedback):                 # stand in for a model call that uses the feedback
    return next(drafts)

def evaluate(text):                     # stand in for a judge model with a rubric
    score = 0.3 + 0.2 * ("star" in text) + 0.3 * ("million" in text) + 0.2 * text.startswith("The")
    note = "add a precise fact" if "million" not in text else "good"
    return round(score, 2), note

feedback, BAR = "", 0.9
for rnd in range(1, 5):
    draft = generate(feedback)
    score, feedback = evaluate(draft)
    print(f"round {rnd}: {score:.2f}  {draft!r}  feedback: {feedback}")
    if score >= BAR:
        print("accepted")
        break
else:
    print("round limit reached: return the best draft and flag it")
