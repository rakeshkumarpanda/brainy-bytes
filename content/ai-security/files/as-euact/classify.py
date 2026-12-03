# 2.1 The EU AI Act: risk tiers, duties, dates and fines
# Example "classify" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A first pass triage of AI use cases into EU AI Act risk tiers (a learning aid, not legal advice)
BANNED = {"social scoring by public bodies", "emotion recognition at work", "nudifier app"}
ANNEX_III = {"cv screening", "credit scoring", "exam proctoring", "border control"}
TRANSPARENCY = {"customer chatbot", "image generator", "voice clone tool"}

def tier(use):
    if use in BANNED:
        return "prohibited"
    if use in ANNEX_III:
        return "high risk"
    if use in TRANSPARENCY:
        return "transparency duties"
    return "minimal risk"

for use in ["cv screening", "customer chatbot", "spam filter", "emotion recognition at work"]:
    print(use, "->", tier(use))
