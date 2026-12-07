# 2.1 Embeddings: turning meaning into numbers
# Example "infonce" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The contrastive (InfoNCE) loss used to train embedding models, for one question and a batch of 4 pages
import numpy as np

sims = np.array([0.82, 0.30, 0.25, 0.10])   # cosine of the question with page 0 (correct) and 3 wrong pages
for tau in [1.0, 0.1, 0.05]:
    logits = sims / tau                      # a small temperature makes differences sharper
    p = np.exp(logits) / np.exp(logits).sum()
    print(f"temperature {tau:4}: P(correct page) = {p[0]:.3f}   loss = {-np.log(p[0]):.3f}")
