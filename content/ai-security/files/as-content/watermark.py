# 2.1 Deepfakes, watermarks and content provenance
# Example "watermark" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A toy text watermark detector: the generator preferred "green" words, so marked text has far more of them
import hashlib

def is_green(word):
    return hashlib.sha256(word.lower().encode()).digest()[0] % 2 == 0   # half of all words are green

def green_share(text):
    words = text.split()
    return sum(is_green(w) for w in words) / len(words)

normal = "the river ran past the old mill and the children watched the boats go by"
print("green share of normal text:", round(green_share(normal), 2))
print("Normal text sits near 0.5. A watermarked generator pushes it well above, which a detector can test.")
