# 2.2 Pretraining and scaling laws: how a model learns from text
# Example "compute" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Training compute C = 6 N D, and the Chinchilla rule of about 20 tokens per parameter
def flops(N, D):
    return 6 * N * D

for name, N, D in [("Chinchilla", 70e9, 1.4e12), ("Llama 2 7B", 7e9, 2e12), ("GPT-3", 175e9, 300e9)]:
    print(f"{name:11s} N={N / 1e9:5.0f}B D={D / 1e12:4.2f}T tokens/param={D / N:6.1f}  C={flops(N, D):.2e} FLOPs")

C = 1e24
N_opt = (C / (6 * 20)) ** 0.5            # from C = 6 N (20 N)
print(f"\nbudget {C:.0e}: compute optimal N = {N_opt / 1e9:.1f}B parameters, D = {20 * N_opt / 1e12:.2f}T tokens")
