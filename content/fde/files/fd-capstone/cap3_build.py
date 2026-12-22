# 6.7 Capstone: a full simulated engagement
# Example "cap3_build" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Capstone step 3 of 6: the working core. SQLite stands in for the policy store, a keyword model stands in for the
# LLM, and every search filters by the user's groups BEFORE ranking, so nobody sees a document they may not open.
import re
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE docs (id TEXT PRIMARY KEY, title TEXT, body TEXT, grp TEXT);
INSERT INTO docs VALUES
 ('HOME-4', 'Home policy section 4, flood', 'Flood damage from a river or the sea is covered up to 50000.', 'claims'),
 ('HOME-6', 'Home policy section 6, burst pipes', 'Water from a burst pipe is covered. Heating repairs are covered.', 'claims'),
 ('HOME-7', 'Home policy section 7, excess', 'The excess is 250 for every claim.', 'claims'),
 ('FR-2', 'Fraud team note on flood claims', 'Repeated flood claims in one street are reviewed by the fraud team.', 'fraud');
""")
GROUPS = {"hana": {"claims"}, "omar": {"claims", "fraud"}}   # from the identity provider, by group
STOP = {"the", "a", "is", "my", "and", "in", "of", "to", "i", "it", "from", "our", "has", "no", "by", "one",
        "please", "policy", "home", "section"}

def words(text):
    return set(re.findall(r"[a-z]+", text.lower())) - STOP

def retrieve(question, user, k=2):
    allowed = [r for r in db.execute("SELECT id, title, body, grp FROM docs") if r[3] in GROUPS[user]]
    q = words(question)
    scored = sorted(((len(q & words(r[1] + " " + r[2])), r[0]) for r in allowed), reverse=True)
    return [doc for score, doc in scored[:k] if score > 0]

def fake_llm(email):
    text = email.lower()
    category = "flood" if "flood" in text else "water" if "pipe" in text else "other"
    urgent = any(w in text for w in ("water coming in", "no heating", "today"))
    return category, urgent

emails = [
    "Flood from the river, water coming in to the kitchen now",
    "A pipe burst last night and we have no heating",
    "Please update the address on my policy",
]
for e in emails:
    category, urgent = fake_llm(e)
    print(f"{'URGENT' if urgent else 'normal':6s} {category:6s} cites {retrieve(e, 'hana') or ['none']}  <- {e}")
print("hana searches 'flood claims reviewed':", retrieve("flood claims reviewed", "hana"))
print("omar searches 'flood claims reviewed':", retrieve("flood claims reviewed", "omar"))
