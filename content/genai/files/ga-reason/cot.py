# 1.2 Advanced prompting: reasoning, voting and prompt chains
# Example "cot" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A chain of thought prompt and a tiny parser that pulls the final answer out of the reasoning
question = "A shop has 4 boxes of 6 eggs. 6 eggs break. How many eggs are left?"
prompt = (question + "\n\nWork it out step by step. "
          "Then write the final answer on its own line as: Answer: <number>")
print(prompt)

reply = """There are 4 boxes with 6 eggs each, so 4 x 6 = 24 eggs.
6 eggs break, so 24 - 6 = 18 eggs remain.
Answer: 18"""   # an example of what a model might write back

def final_answer(text):
    for line in reversed(text.splitlines()):
        if line.strip().lower().startswith("answer:"):
            return line.split(":", 1)[1].strip()
    return None

print("\nparsed answer:", final_answer(reply))
