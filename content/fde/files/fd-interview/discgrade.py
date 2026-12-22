# 6.6 FDE interviews and the decomposition round
# Example "discgrade" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Grade the questions for a mock discovery call: past behaviour and numbers score, pitches and hypotheticals do not
GOOD = ["last time", "walk me through", "how do you", "what happened", "how many", "how long", "how often", "show me"]
BAD = ["would you", "if we", "don't you think", "our product", "would it help", "do you like"]

def grade(question):
    q = question.lower()
    score = sum(2 for g in GOOD if g in q) - sum(2 for b in BAD if b in q)
    if q.split()[0] in ("do", "is", "are", "can", "does"):
        score -= 1                      # a yes or no question closes the conversation
    return score

questions = [
    "Walk me through the last time a claim got stuck.",
    "How many claims a week wait more than five days?",
    "Would you use a tool that sorts claims for you?",
    "Don't you think our product would help here?",
    "Is the current process slow?",
]
total = 0
for q in questions:
    s = grade(q)
    total += s
    print(f"{s:+d}  {q}")
print("total", total, "| keep the questions that score above zero")
