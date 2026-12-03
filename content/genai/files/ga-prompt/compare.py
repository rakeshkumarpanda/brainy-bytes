# 1.1 Prompt engineering: clear instructions that work
# Example "compare" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Testing prompts: run two versions on the same inputs and score them with simple checks (made up outputs)
outputs = {
    "v1 (vague)": ["Plants are cool and make food...", "Photosynthesis is a process that plants use. It is very important for life on Earth and many other things too."],
    "v2 (clear)": ["- Plants make food from sunlight.", "- Plants use water and carbon dioxide.\n- This is called photosynthesis."],
}
def score(text):
    checks = [text.strip().startswith("-"), len(text.split()) <= 20, "photosynthesis" in text.lower() or "food" in text.lower()]
    return sum(checks)

for name, outs in outputs.items():
    s = [score(o) for o in outs]
    print(f"{name:11s} scores per input {s}  average {sum(s) / len(s):.1f} of 3")
