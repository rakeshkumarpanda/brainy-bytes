# 2.2 Case studies: GenAI in the real world
# Example "lessons" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Lessons from real failures, as checks you can run on a design
design = {"grounded_in_sources": True, "shows_citations": False, "human_handoff": True,
          "policy_answers_checked": False, "people_review_legal_text": True}
CHECKS = [
    ("grounded_in_sources", "Answers come from real documents (Air Canada, 2024)"),
    ("shows_citations", "Users can see the source of each claim"),
    ("policy_answers_checked", "Policy and price answers are tested against the real policy"),
    ("people_review_legal_text", "A person checks legal citations (Mata v. Avianca, 2023)"),
    ("human_handoff", "Hard or upset cases go to a person (Klarna, 2025)"),
]
for key, why in CHECKS:
    print("OK  " if design.get(key) else "FIX ", why)
