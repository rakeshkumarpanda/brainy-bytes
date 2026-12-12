# 6.1 Ingesting documents
# Example "clean" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Clean text that came out of a PDF: drop repeated headers, join broken words, tidy spaces
import re
from collections import Counter

pages = [
    "ACME Help Centre | Page 3\nRefund policy\nRefunds for the XJ-4471 are paid with-\nin 7 days of the return.",
    "ACME Help Centre | Page 4\nMoney   goes back to the card\nyou paid with.",
]

lines_per_page = [p.split("\n") for p in pages]
first_lines = Counter(re.sub(r"\d+", "#", lines[0]) for lines in lines_per_page)
repeated = {pattern for pattern, n in first_lines.items() if n == len(pages)}
print("repeated header pattern:", repeated)

clean_pages = []
for lines in lines_per_page:
    kept = [l for l in lines if re.sub(r"\d+", "#", l) not in repeated]
    text = "\n".join(kept)
    text = re.sub(r"-\n(\w)", r"\1", text)      # join a word broken across lines
    text = re.sub(r"\s+", " ", text).strip()     # one space everywhere
    clean_pages.append(text)

for n, t in enumerate(clean_pages, start=3):
    print(f"page {n}: {t}")
