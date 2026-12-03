# 1.1 What generative AI is: models that make new things
# Example "gen_vs_disc" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Discriminative versus generative on one tiny data set of e-mails (made up)
emails = [("win money now", "spam"), ("meeting at noon", "ham"), ("win a prize now", "spam"), ("lunch at noon", "ham")]

# Discriminative: learn a rule that maps an input to a label
def classify(text):
    return "spam" if ("win" in text or "prize" in text) else "ham"
print("classify('win big now') ->", classify("win big now"))

# Generative: learn what the data itself looks like, then make new examples
from collections import Counter
spam_words = Counter(w for t, y in emails if y == "spam" for w in t.split())
print("most common spam words:", spam_words.most_common(3))
new_spam = " ".join(w for w, _ in spam_words.most_common(3))
print("a new 'spam like' text made from those counts:", new_spam)
