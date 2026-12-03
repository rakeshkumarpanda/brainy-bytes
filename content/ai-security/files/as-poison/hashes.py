# 1.2 Data poisoning and backdoors: guarding what models learn from
# Example "hashes" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Integrity hashes for a dataset: record each file's SHA-256 when you approve it, check before every training run
import hashlib

def sha(data):
    return hashlib.sha256(data).hexdigest()[:16]

approved = {"img_001.jpg": sha(b"cat picture bytes"), "img_002.jpg": sha(b"dog picture bytes")}

downloaded_today = {"img_001.jpg": b"cat picture bytes", "img_002.jpg": b"dog picture bytes, quietly changed"}
for name, data in downloaded_today.items():
    ok = sha(data) == approved[name]
    print(f"{name}: {'ok' if ok else 'CHANGED since approval, removed from training'}")
