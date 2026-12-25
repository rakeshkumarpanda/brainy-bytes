# 8.1 URL shortener and pastebin
# Example "names" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# From a counter to codes that show no order: write the number in base 62, after shuffling it with a secret.
import hashlib

LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
SPACE = 62 ** 7                                   # all codes with seven characters


def base62(number, length=7):
    out = ""
    for _ in range(length):
        number, rest = divmod(number, 62)
        out = LETTERS[rest] + out
    return out


def mix(step, half, secret):
    text = f"{secret}/{step}/{half}".encode()
    return int.from_bytes(hashlib.sha256(text).digest()[:4], "big") % 2 ** 21


def shuffle(number, secret, rounds=(0, 1, 2, 3)):
    """A Feistel network: every number below 2**42 gets a different number below 2**42."""
    left, right = divmod(number, 2 ** 21)
    for step in rounds:
        left, right = right, left ^ mix(step, right, secret)
    return right * 2 ** 21 + left                 # the halves change places once more


def code(number, secret="keep me in the vault"):
    number = shuffle(number, secret)
    while number >= SPACE:                        # 2**42 is a little larger than 62**7
        number = shuffle(number, secret)
    return number


print("125 in base 62:", base62(125, 2), "because 125 = 2 x 62 + 1")
print("number        plain     shuffled")
for n in (1_000_001, 1_000_002, 1_000_003):
    print(f"{n:9d}   {base62(n)}      {base62(code(n))}")
back = shuffle(code(1_000_003), "keep me in the vault", (3, 2, 1, 0))      # the rounds in the other order
while back >= SPACE:
    back = shuffle(back, "keep me in the vault", (3, 2, 1, 0))
print("with the secret we get back:", back)
