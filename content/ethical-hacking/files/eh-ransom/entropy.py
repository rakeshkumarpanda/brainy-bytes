# 2.3 Ransomware readiness: prevention, backups, early detection and recovery
# Example "entropy" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Encrypted data looks random. Shannon entropy measures that, in bits per byte (0 to 8)
import math, random
from collections import Counter

def entropy(data):
    n = len(data)
    return -sum(c / n * math.log2(c / n) for c in Counter(data).values())

text = b"Quarterly report: sales grew in every region. " * 4
random.seed(7)
scrambled = random.randbytes(len(text))        # stands in for an encrypted file (short, so below 8, big files get close to 8)
print(f"normal text:    {entropy(text):.2f} bits per byte")
print(f"encrypted-like: {entropy(scrambled):.2f} bits per byte")
print("Many files suddenly jumping to high entropy is a strong ransomware signal.")
