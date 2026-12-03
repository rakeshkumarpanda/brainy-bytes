# 2.3 Impact assessments and the AI risk register
# Example "aia" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# An algorithmic impact score in the style of Canada's AIA tool: answers add points, points set an impact level
answers = {"decision affects legal rights": 3, "fully automated": 2, "vulnerable people affected": 3,
           "decision hard to reverse": 2, "uses personal data": 1}
score = sum(answers.values())
max_score = 15
share = score / max_score
level = "IV" if share > 0.75 else "III" if share > 0.5 else "II" if share > 0.25 else "I"
print("score", score, "of", max_score, "-> impact level", level)
