# 2.1 Customer discovery and shadowing
# Example "momq" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Grade interview questions with the Mom Test: past behaviour is evidence, future guesses and opinions are not
OPINION = ["do you like", "do you think", "is it a good", "would you like", "how do you feel"]
FUTURE = ["would you", "will you", "could you", "if we", "how much would"]
PAST = ["last time", "tell me about", "walk me through", "when did", "how do you", "what did"]

def grade(question):
    q = question.lower()
    if any(k in q for k in OPINION):
        return "opinion"
    if any(k in q for k in FUTURE):
        return "future guess"
    if any(k in q for k in PAST):
        return "past behaviour"
    return "unclear"

questions = [
    "Would you use a tool that reads claim forms for you?",
    "Do you like the idea of an AI assistant?",
    "Walk me through the last claim you processed.",
    "How much would you pay for this?",
    "What did you do when the scanner broke last month?",
]
good = 0
for q in questions:
    g = grade(q)
    good += g == "past behaviour"
    print(f"{g:15s} {q}")
print(f"{good} of {len(questions)} questions will give you facts")
