# 1.1 What RAG is and why language models need it
# Example "tiny" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The smallest RAG system: find the best page, then answer only from it
handbook = {
    "Library hours": "The library opens at 8 am and closes at 5 pm on weekdays.",
    "Borrowing": "Each student can borrow 3 books for 14 days.",
    "Late fees": "A late book costs 2 rupees for every day it is late.",
}
STOP = {"how", "many", "can", "i", "the", "a", "is", "for", "what", "do", "of"}

def words(text):
    return {w.strip(".,?").lower() for w in text.split()} - STOP

def retrieve(question):
    q = words(question)
    best = max(handbook, key=lambda title: len(q & words(title + " " + handbook[title])))
    return best, handbook[best]

question = "How many books can I borrow?"
title, page = retrieve(question)
print("Retrieved page:", title)
prompt = f"Answer only from this page.\nPage [1]: {page}\nQuestion: {question}"
print(prompt)
