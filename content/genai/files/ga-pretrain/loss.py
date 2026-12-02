# 2.2 Pretraining and scaling laws: how a model learns from text
# Example "loss" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# The training signal: cross entropy loss on the next token, and perplexity
import math

# the model's chances for the next token after "the cat sat on the"
probs = {"mat": 0.6, "rug": 0.2, "sofa": 0.15, "moon": 0.05}
for truth in ["mat", "moon"]:
    loss = -math.log(probs[truth])
    print(f"true next token {truth!r}: loss = -ln({probs[truth]}) = {loss:.3f}")

losses = [-math.log(p) for p in [0.6, 0.3, 0.8, 0.1]]   # one loss per position in a text
avg = sum(losses) / len(losses)
print(f"average loss {avg:.3f} -> perplexity e^loss = {math.exp(avg):.2f}")
print("Perplexity is how many choices the model is, on average, torn between.")
