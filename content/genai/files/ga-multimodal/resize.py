# 2.2 Multimodal models: images, audio and video
# Example "resize" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Resize before sending: keep the long side at most 1568 pixels and keep the shape
def fit(w, h, long_side=1568):
    s = min(1.0, long_side / max(w, h))
    return round(w * s), round(h * s)

for w, h in [(4032, 3024), (1080, 1920), (800, 600)]:
    nw, nh = fit(w, h)
    print(f"{w}x{h} -> {nw}x{nh}  tokens {round(w * h / 784):,} -> {round(nw * nh / 784):,}")
