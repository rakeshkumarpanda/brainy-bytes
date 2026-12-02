# 2.3 Cryptographic failure defence: the right tools, passwords, TLS, keys and post quantum
# Example "ecb" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Why ECB mode leaks patterns. A TOY block function stands in for a real cipher, only to show the idea
import hashlib

def toy_block(key, block):                      # NOT encryption: a stand in that maps equal blocks to equal outputs
    return hashlib.sha256(key + block).hexdigest()[:8]

key = b"demo-key"
message = b"PAY 100 TO ASHA." + b"PAY 100 TO ASHA." + b"PAY 999 TO BEN.."
blocks = [message[i:i + 16] for i in range(0, len(message), 16)]
print("ECB style:", [toy_block(key, b) for b in blocks])
prev = b"start-value-0001"                        # chaining with a random start value hides repeats
out = []
for b in blocks:
    prev = bytes(x ^ y for x, y in zip(b, hashlib.sha256(key + prev).digest()[:16]))
    out.append(prev.hex()[:8])
print("chained:  ", out)
print("Blocks 1 and 2 match in ECB style, so a reader learns the message repeats. Use AES-GCM from a trusted library.")
