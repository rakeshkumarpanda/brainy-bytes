# 1.3 LLMOps: running LLM apps
# Example "route" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Route easy requests to a small model and hard ones to a large model
def route(question):
    hard_words = ["why", "compare", "plan", "design", "prove", "debug"]
    long = len(question.split()) > 25
    return "large" if long or any(w in question.lower() for w in hard_words) else "small"

for q in ["What are your opening hours?",
          "Compare the two broadband plans for a family of five who stream a lot",
          "Track order 5521"]:
    print(f"{route(q):5s} <- {q}")
