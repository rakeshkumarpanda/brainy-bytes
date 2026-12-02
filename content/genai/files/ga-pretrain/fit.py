# 2.2 Pretraining and scaling laws: how a model learns from text
# Example "fit" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# The Chinchilla scaling law, with the 2024 re-fit by Epoch AI: predicted loss for N parameters and D tokens
def loss(N, D):
    return 1.8172 + 482.01 / N ** 0.3478 + 2085.43 / D ** 0.3658

C = 5.76e23                              # roughly the compute used for Gopher and Chinchilla
for N in [280e9, 70e9, 20e9]:
    D = C / (6 * N)
    print(f"N={N / 1e9:4.0f}B  D={D / 1e12:5.2f}T  predicted loss={loss(N, D):.3f}")
print("Same compute: the 70B model trained on more data wins, as Chinchilla showed against Gopher.")
