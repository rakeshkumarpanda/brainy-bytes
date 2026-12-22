# 1.1 What a forward deployed engineer is
# Example "usecheck" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Review requested uses against a made up acceptable use policy and write a decision record for each
from datetime import date

POLICY = [  # (words that mark the use, verdict, why)
    ("emotion", "out of bounds", "reading staff emotions at work is a banned practice under the EU AI Act"),
    ("social score", "out of bounds", "social scoring of people is a banned practice under the EU AI Act"),
    ("hiring", "needs review", "employment decisions are a high risk area in Annex III of the EU AI Act"),
    ("loan", "needs review", "credit decisions about people are a high risk area in Annex III"),
]

def review(request):
    text = request.lower()
    for words, verdict, why in POLICY:
        if words in text:
            return verdict, why
    return "allowed", "no policy line matched, normal engineering review"

requests = [
    "Summarise support tickets for the weekly report",
    "Rank hiring applicants by CV for the recruiters",
    "Score staff emotion from webcam video during calls",
]
for r in requests:
    verdict, why = review(r)
    owner = {"allowed": "FDE", "needs review": "legal and trust team", "out of bounds": "decline in writing"}[verdict]
    print(f"{date(2026, 3, 2)} | {verdict:13s} | {owner:20s} | {r}")
    print(f"{'':10s}   why: {why}")
