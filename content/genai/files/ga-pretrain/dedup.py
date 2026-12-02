# 2.2 Pretraining and scaling laws: how a model learns from text
# Example "dedup" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A tiny data cleaning pipeline: exact duplicates, very short pages and pages full of symbols are dropped
import hashlib
import re

pages = ["Cats are small furry animals that people keep as pets.",
         "Cats are small furry animals that people keep as pets.",
         "Buy now!!! $$$ %%% ###",
         "ok",
         "The transformer was introduced in 2017 in a paper by Google researchers."]
seen, kept = set(), []
for p in pages:
    h = hashlib.sha1(p.encode()).hexdigest()
    letters = len(re.findall(r"[A-Za-z]", p)) / max(1, len(p))   # share of letters
    reason = "duplicate" if h in seen else "too short" if len(p.split()) < 5 else "mostly symbols" if letters < 0.6 else None
    seen.add(h)
    print(("drop " + reason) if reason else "keep", "|", p[:45])
    if not reason:
        kept.append(p)
print(len(kept), "of", len(pages), "pages kept")
