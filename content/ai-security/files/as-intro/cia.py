# 1.1 What AI security and responsible AI are
# Example "cia" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Map AI problems to the classic security goals: Confidentiality, Integrity, Availability (CIA)
problems = {
    "model reveals a customer's phone number": "C",
    "poisoned data plants a hidden rule": "I",
    "prompt injection makes a bot do the wrong thing": "I",
    "someone copies the model by asking millions of questions": "C",
    "huge prompts make the service slow for everyone": "A",
    "tiny sticker changes what a camera model sees": "I",
}
names = {"C": "Confidentiality", "I": "Integrity", "A": "Availability"}

count = {"C": 0, "I": 0, "A": 0}
for problem, goal in problems.items():
    count[goal] += 1
    print(f"{names[goal]:16s} <- {problem}")
print("totals:", count)
