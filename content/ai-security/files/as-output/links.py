# 2.1 Output handling and RAG security: safe answers from safe sources
# Example "links" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Only allow links and images from domains you trust. Anything else could carry data out.
from urllib.parse import urlparse

ALLOWED = {"help.example.in", "cdn.example.in"}

def clean_links(urls):
    keep, drop = [], []
    for u in urls:
        host = urlparse(u).hostname or ""
        (keep if host in ALLOWED else drop).append(u)
    return keep, drop

keep, drop = clean_links([
    "https://help.example.in/refunds",
    "https://cdn.example.in/logo.png",
    "https://unknown-site.test/pixel.png?d=account-1234",
])
print("keep:", keep)
print("drop:", drop)
