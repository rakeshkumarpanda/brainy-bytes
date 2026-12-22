# 5.4 Infrastructure as code, pipelines and safe releases
# Example "releasegate" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A release gate for an AI feature: the model id and the prompt are release artefacts, pinned and re-tested together
import hashlib

def fake_model(model_id, prompt, text):
    # a stand in for a real model call: the candidate model replies in a slightly different format
    label = "refund" if "refund" in text.lower() or "money back" in text.lower() else "other"
    if model_id == "made-up-large-2026-06" and "money back" in text.lower():
        label = "Refund."            # same meaning, different format: exactly the kind of silent drift a gate catches
    return label

PROMPT_V7 = "Classify the ticket as refund or other. Reply with one lower case word."
CASES = [("I want a refund for order 12", "refund"), ("Where is my parcel", "other"),
         ("Please give me my money back", "refund"), ("Change my address", "other")]

def run_suite(model_id, prompt):
    passed = sum(fake_model(model_id, prompt, text) == want for text, want in CASES)
    return passed / len(CASES)

release = {"app": "1.5.0", "model": "made-up-large-2026-01", "prompt_sha": hashlib.sha256(PROMPT_V7.encode()).hexdigest()[:12],
           "threshold": 1.0}
print("release manifest:", release)
for candidate in ["made-up-large-2026-01", "made-up-large-2026-06"]:
    score = run_suite(candidate, PROMPT_V7)
    verdict = "roll forward" if score >= release["threshold"] else "hold: fix the prompt or the parser, then re-run"
    print(f"{candidate}: {score:.0%} of acceptance cases pass -> {verdict}")
