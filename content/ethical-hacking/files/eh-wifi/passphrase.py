# 2.1 WiFi defence: WPA3, Enterprise certificates, frame protection and rogue detection
# Example "passphrase" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# How long would it take to try every possible password? (an illustration with a made up guessing speed)
import math

GUESSES_PER_SECOND = 1_000_000          # an assumed speed, just for comparing passwords with each other

def bits(length, alphabet):
    return length * math.log2(alphabet)

for label, length, alphabet in [("8 lower case letters", 8, 26), ("10 letters and digits", 10, 62),
                                ("16 letters and digits", 16, 62), ("5 random dictionary words (7,776 list)", 5, 7776)]:
    b = bits(length, alphabet)
    years = 2 ** b / GUESSES_PER_SECOND / (3600 * 24 * 365)
    print(f"{label:40} {b:5.1f} bits   about {years:.3g} years to try all")
print("WPA3's SAE stops this kind of offline guessing altogether, but a long random password still helps.")
