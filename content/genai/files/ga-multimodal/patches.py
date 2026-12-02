# 2.2 Multimodal models: images, audio and video
# Example "patches" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# How many tokens does an image become?
def vit_tokens(side, patch):
    per_side = side // patch
    return per_side * per_side

for side, patch in [(224, 16), (224, 14), (448, 16), (336, 14)]:
    print(f"{side}x{side} image, {patch}px patches -> {vit_tokens(side, patch)} image tokens")

def area_tokens(w, h, px=28):                  # a rough area rule, about one token per 28 x 28 pixels
    return round(w * h / (px * px))

for w, h in [(1280, 720), (1920, 1080), (4032, 3024)]:
    print(f"photo {w}x{h}: about {area_tokens(w, h):,} tokens if sent at full size")
