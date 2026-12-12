# 2.2 The cryptography identity needs: hashes, HMAC, signatures and base64url
# Example "avalanche" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A hash is a fingerprint of data: same input, same output. One letter changes everything
import hashlib

for text in ["pay ana 10", "pay ana 90", "pay ana 10"]:
    h = hashlib.sha256(text.encode()).hexdigest()
    print(f"{text:11} {h[:24]}...")
a = hashlib.sha256(b"pay ana 10").digest()
b = hashlib.sha256(b"pay ana 90").digest()
diff = sum(bin(x ^ y).count("1") for x, y in zip(a, b))
print("bits that changed:", diff, "of", len(a) * 8)
