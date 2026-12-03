# 2.2 Evaluating RAG: retrieval and answer quality
# Example "ground" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A rough groundedness check: is each answer sentence backed by words in the sources?
# (Real systems use an LLM judge or an entailment model. This only shows the idea.)
import re
sources = "Students can borrow up to 3 books for 14 days. A late book costs 2 rupees per day."
answer = "You can borrow 3 books for 14 days. Late books cost 2 rupees a day. Fines are waived in May."
src = set(re.findall(r"[a-z0-9]+", sources.lower()))
for sent in re.split(r"(?<=\.)\s+", answer):
    words = [w for w in re.findall(r"[a-z0-9]+", sent.lower()) if len(w) > 2]
    share = sum(w in src for w in words) / len(words)
    print(f"{share:4.0%} supported  {sent}")
