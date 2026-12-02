# 2.3 Cryptographic failure defence: the right tools, passwords, TLS, keys and post quantum
# Example "randomness" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Security tokens need a cryptographic random source, not the random module
import random, secrets

random.seed(2026)                                 # anyone who learns or guesses the seed gets the same "random" numbers
a = [random.randint(0, 999999) for _ in range(3)]
random.seed(2026)
b = [random.randint(0, 999999) for _ in range(3)]
print("random module, same seed twice:", a == b, "(predictable)")
token = secrets.token_urlsafe(32)
print("secrets.token_urlsafe(32) gives", len(token), "characters from the operating system's secure source")
