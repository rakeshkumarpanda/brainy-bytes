# 2.2 Multimodal models: images, audio and video
# Example "clip" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# CLIP style zero shot: compare an image vector with text vectors for each label
import numpy as np

def unit(v):
    v = np.array(v, dtype=float)
    return v / np.linalg.norm(v)

labels = {                                       # made up 4 number "meanings"
    "a photo of a dog":      unit([0.9, 0.1, 0.0, 0.2]),
    "a photo of a cat":      unit([0.7, 0.6, 0.1, 0.1]),
    "a photo of a mango":    unit([0.0, 0.1, 0.9, 0.3]),
    "a photo of an auto rickshaw": unit([0.1, 0.0, 0.2, 0.95]),
}
image = unit([0.85, 0.2, 0.05, 0.25])           # the image encoder's vector for our photo
scores = {t: float(image @ v) for t, v in labels.items()}
for t, s in sorted(scores.items(), key=lambda kv: -kv[1]):
    print(f"{s:.3f}  {t}")
print("best label:", max(scores, key=scores.get))
