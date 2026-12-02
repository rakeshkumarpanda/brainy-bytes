# 1.2 Advanced prompting: reasoning, voting and prompt chains
# Example "chain" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Prompt chaining: split one big job into small prompts, each feeding the next.
# The "model" here is a stand in function so the example runs anywhere.
def model(prompt):
    if prompt.startswith("Extract"):
        return "late delivery; wrong size; polite staff"
    if prompt.startswith("Classify"):
        return "negative"
    if prompt.startswith("Write"):
        return "Sorry about the late delivery and the wrong size. A free exchange is on its way."
    return "?"

review = "The parcel came 5 days late and the shirt was the wrong size, but the staff were polite."
points = model(f"Extract the main points from <review>{review}</review> as a list.")
mood = model(f"Classify the overall mood of these points: {points}")
reply = model(f"Write a short apology that answers these points: {points}")

for name, value in [("points", points), ("mood", mood), ("reply", reply)]:
    print(f"{name:7s}: {value}")
print("Each step is small, easy to test and easy to fix on its own.")
