# Cryptography 2.3: Diffie-Hellman, ElGamal and the discrete logarithm. Checked against Diffie and Hellman, New
# Directions in Cryptography (1976), ElGamal (IEEE Trans. Inf. Theory, 1985), Pohlig and Hellman (1978), Shoup (1997),
# Lim and Lee (CRYPTO 1997), RFC 3526 (the group 14 prime was checked against its pi formula and as a safe prime),
# RFC 7919, RFC 5869 (HKDF), RFC 8446 (TLS 1.3), and Adrian and others, Imperfect Forward Secrecy (Logjam, CCS 2015).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-dh')
K = Kit()

K.code('dh_toy', r'''
# Diffie-Hellman with small numbers, then with the real 2048 bit group from RFC 3526
import secrets

p, g = 23, 5                             # public, agreed in the open
a, b = 6, 15                             # Alice's and Bob's secrets
A = pow(g, a, p)                         # Alice sends this
B = pow(g, b, p)                         # Bob sends this
print("A =", A, " B =", B)
print("Alice gets", pow(B, a, p), " Bob gets", pow(A, b, p))

# RFC 3526 group 14: a 2048 bit safe prime p = 2q + 1, with g = 2
P_HEX = (
    "FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74"
    "020BBEA63B139B22514A08798E3404DDEF9519B3CD3A431B302B0A6DF25F1437"
    "4FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7ED"
    "EE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF05"
    "98DA48361C55D39A69163FA8FD24CF5F83655D23DCA3AD961C62F356208552BB"
    "9ED529077096966D670C354E4ABC9804F1746C08CA18217C32905E462E36CE3B"
    "E39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF695581718"
    "3995497CEA956AE515D2261898FA051015728E5A8AACAA68FFFFFFFFFFFFFFFF"
)
p = int(P_HEX, 16)
q = (p - 1) // 2
g = 2
print("p has", p.bit_length(), "bits. g generates the subgroup of prime order q:", pow(g, q, p) == 1)

a = secrets.randbelow(q - 2) + 2         # fresh secrets every session
b = secrets.randbelow(q - 2) + 2
A = pow(g, a, p)
B = pow(g, b, p)
key_alice = pow(B, a, p)
key_bob = pow(A, b, p)
print("same key:", key_alice == key_bob, "| key has", key_alice.bit_length(), "bits")
''')

K.code('dlog_bsgs', r'''
# The discrete log: brute force against baby step giant step
from math import isqrt

def brute_force(g, h, p):
    value, x = 1, 0
    while value != h:
        value = value * g % p
        x = x + 1
    return x

def baby_giant(g, h, p, n):              # n = order of g
    m = isqrt(n) + 1
    table = {}
    value = 1
    for j in range(m):                   # baby steps: g^j
        table[value] = j
        value = value * g % p
    step = pow(g, -m, p)                 # g^(-m)
    y = h
    for i in range(m):                   # giant steps: h * g^(-m i)
        if y in table:
            return i * m + table[y]
        y = y * step % p
    return None

p, g = 101, 2
print("2^x = 48 mod 101: brute force", brute_force(g, 48, p), " BSGS", baby_giant(g, 48, p, 100))

# A 41 bit safe prime p = 2q + 1. g = 4 has prime order q.
p = 1099511628443
q = (p - 1) // 2
g = 4
secret = 123456789012
h = pow(g, secret, p)
x = baby_giant(g, h, p, q)
print("41 bit group: found x =", x, "correct:", x == secret)
print("about", 2 * (isqrt(q) + 1), "steps instead of up to", q)
print("for a 2048 bit group the same method needs about 2^1024 steps")
''', long=True)

K.code('pohlig_hellman', r'''
# Pohlig-Hellman: a discrete log is easy when p - 1 has only small prime factors
import random

p = 8608456956238879741                  # a 63 bit prime, and p - 1 is "smooth"
factors = [4, 3, 5, 49, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]   # prime powers whose product is p - 1
n = p - 1
check = 1
for f in factors:
    check = check * f
print("p - 1 is the product of the list:", check == n)

def is_generator(g):
    for r in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47):
        if pow(g, n // r, p) == 1:
            return False
    return True

g = 2
while not is_generator(g):
    g = g + 1
rng = random.Random(1)
secret = rng.randrange(2, n)
h = pow(g, secret, p)

# Solve x mod f in the small subgroup of size f, for each prime power f
remainders = []
for f in factors:
    g_small = pow(g, n // f, p)          # has order f
    h_small = pow(h, n // f, p)          # equals g_small ^ (x mod f)
    x_small = 0
    while pow(g_small, x_small, p) != h_small:
        x_small = x_small + 1            # at most f tries, f is tiny
    remainders.append(x_small)

# Join the small answers with the Chinese remainder theorem
x = 0
for r, f in zip(remainders, factors):
    Mi = n // f
    x = x + r * Mi * pow(Mi, -1, f)
x = x % n
print("generator g =", g, "| recovered the 63 bit secret:", x == secret)
print("work: about", sum(factors), "small steps. A safe prime of this size would need about 2^31.")
''', long=True)

K.code('dh_validate', r'''
# Always check the other side's public value. Bad values force a guessable key.
p = 1099511628443                        # toy safe prime p = 2q + 1
q = (p - 1) // 2
g = 4
b = 314159265358                         # Bob's secret

def bob_key(A):
    return pow(A, b, p)

def valid(A):
    # 1 < A < p - 1, and A must lie in the subgroup of order q
    return 1 < A < p - 1 and pow(A, q, p) == 1

for A in (1, p - 1, 0, pow(g, 271828, p)):
    print("A =", A, "| Bob's key would be", bob_key(A), "| valid:", valid(A))
''')

K.code('dh_mitm', r'''
# Man in the middle on plain Diffie-Hellman, and a fingerprint check that exposes it
import hashlib
import secrets

p = 1099511628443                        # a toy safe prime (41 bits). Real systems use 2048 bits or more.
q = (p - 1) // 2
g = 4

def new_secret():
    return secrets.randbelow(q - 2) + 2

def fingerprint(key):                    # a short code people can compare by phone or in person
    return hashlib.sha256(str(key).encode()).hexdigest()[:8]

a, b, m = new_secret(), new_secret(), new_secret()
A, B, M = pow(g, a, p), pow(g, b, p), pow(g, m, p)

# Mallory replaces A and B with her own M
alice_key = pow(M, a, p)                 # Alice thinks this is shared with Bob
bob_key = pow(M, b, p)                   # Bob thinks this is shared with Alice
mallory_with_alice = pow(A, m, p)
mallory_with_bob = pow(B, m, p)

print("Mallory knows Alice's key:", mallory_with_alice == alice_key)
print("Mallory knows Bob's key:  ", mallory_with_bob == bob_key)
print("Alice and Bob share a key:", alice_key == bob_key)
print("fingerprints:", fingerprint(alice_key), "vs", fingerprint(bob_key), "-> attack exposed")

# Without Mallory the fingerprints match
honest_alice, honest_bob = pow(B, a, p), pow(A, b, p)
print("honest run fingerprints match:", fingerprint(honest_alice) == fingerprint(honest_bob))
''')

K.code('elgamal', r'''
# ElGamal encryption: Diffie-Hellman with a fresh random k for every message
import secrets

# Toy example from the worked problem
p, g = 23, 5
x = 6                                    # private key
h = pow(g, x, p)                         # public key h = g^x = 8
m, k = 10, 3                             # message and one time random k
c1 = pow(g, k, p)                        # 5^3 mod 23 = 10
c2 = m * pow(h, k, p) % p                # 10 * 8^3 mod 23 = 14
s = pow(c1, x, p)                        # shared value h^k = c1^x
print("ciphertext (c1, c2) =", (c1, c2), " decrypts to", c2 * pow(s, -1, p) % p)

# Larger toy group: safe prime p = 2q + 1, messages encoded as squares mod p
p = 1099511628443
q = (p - 1) // 2
g = 4
x = secrets.randbelow(q - 2) + 2
h = pow(g, x, p)

def encrypt(m):
    k = secrets.randbelow(q - 2) + 2     # NEW k for every message
    return pow(g, k, p), m * pow(h, k, p) % p

def decrypt(c1, c2):
    return c2 * pow(pow(c1, x, p), -1, p) % p

m = pow(4242, 2, p)                      # a square, so it lies in the subgroup
e1, e2 = encrypt(m), encrypt(m)
print("same message, different ciphertexts:", e1 != e2, "| both decrypt:", decrypt(*e1) == m == decrypt(*e2))

# Multiplying ciphertexts multiplies the messages (homomorphic, and also malleable)
m2 = pow(1000, 2, p)
f1, f2 = encrypt(m), encrypt(m2)
product = (f1[0] * f2[0] % p, f1[1] * f2[1] % p)
print("Dec(E(m) * E(m2)) = m * m2:", decrypt(*product) == m * m2 % p)

# Reusing k is fatal: one known message reveals every other one
k = secrets.randbelow(q - 2) + 2
known, secret_msg = pow(11, 2, p), pow(777, 2, p)
c_known = (pow(g, k, p), known * pow(h, k, p) % p)
c_secret = (pow(g, k, p), secret_msg * pow(h, k, p) % p)
mask = c_known[1] * pow(known, -1, p) % p          # h^k, worked out from the known pair
print("k reused, secret recovered:", c_secret[1] * pow(mask, -1, p) % p == secret_msg)
''')

K.code('dh_hkdf', r'''
# Ephemeral Diffie-Hellman, then HKDF and AES-GCM, the pattern TLS 1.3 uses (pip install cryptography)
import os
import secrets
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

P_HEX = (
    "FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74"
    "020BBEA63B139B22514A08798E3404DDEF9519B3CD3A431B302B0A6DF25F1437"
    "4FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7ED"
    "EE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF05"
    "98DA48361C55D39A69163FA8FD24CF5F83655D23DCA3AD961C62F356208552BB"
    "9ED529077096966D670C354E4ABC9804F1746C08CA18217C32905E462E36CE3B"
    "E39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF695581718"
    "3995497CEA956AE515D2261898FA051015728E5A8AACAA68FFFFFFFFFFFFFFFF"
)
p, g = int(P_HEX, 16), 2                 # RFC 3526 group 14
q = (p - 1) // 2

alice = secrets.randbelow(q - 2) + 2     # ephemeral: new secrets for this session only
bob = secrets.randbelow(q - 2) + 2
A, B = pow(g, alice, p), pow(g, bob, p)  # the values sent over the network
shared_alice = pow(B, alice, p).to_bytes(256, "big")
shared_bob = pow(A, bob, p).to_bytes(256, "big")
print("shared secret:", len(shared_alice), "bytes, equal:", shared_alice == shared_bob)

def derive(shared):                      # never use the raw shared value as a key
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"demo chat v1").derive(shared)

key = derive(shared_alice)
nonce = os.urandom(12)
sealed = AESGCM(key).encrypt(nonce, b"hello Bob", None)
print("Bob reads:", AESGCM(derive(shared_bob)).decrypt(nonce, sealed, None))
del alice, bob                           # forget the secrets: old sessions stay safe later
print("ephemeral keys deleted, so a later break in cannot decrypt this session")
''')

K.lesson('idea', 'The key exchange problem and Diffie-Hellman', f'''
<h3>Two shepherds on two mountains</h3>
<p>Two shepherds sit on two mountains, with a valley in between. They can only shout. In the valley there is a village, and the whole village hears every word. The two have never met. And now they want to agree on a number that only the two of them know.</p>
<p>It sounds impossible. Whatever the one shouts, the village hears too. For thousands of years everybody was convinced that it cannot be done. In 1976 two people wrote down how to do it.</p>
{wwh('<b>Diffie-Hellman key exchange</b> lets two parties agree on a shared secret over a public channel. Each picks a secret exponent and sends g raised to it modulo a prime. Each raises what they receive to their own secret, and both get g<sup>ab</sup>.',
     'It solves key distribution: no courier and no earlier meeting. With fresh exponents for every session it also gives <b>forward secrecy</b>, so a key stolen later cannot unlock recorded traffic.',
     'Security rests on the <b>discrete logarithm problem</b>: from g<sup>a</sup> mod p it seems infeasible to find a when p is large and well chosen.')}
{src('Diffie and Hellman, New Directions in Cryptography (1976), ElGamal (1985), Pohlig and Hellman (1978), RFC 3526, RFC 7919, RFC 5869 (HKDF), RFC 8446 (TLS 1.3), Adrian and others, Imperfect Forward Secrecy: How Diffie-Hellman Fails in Practice (Logjam, 2015).')}
<h3>The rejected homework</h3>
<p>Two years before, a student in Berkeley had had the idea of agreeing on something in public. His professor did not understand what he was getting at. He dropped the course and carried on by himself. His name was Ralph Merkle, and he has appeared in this section before, with the knockout tournament. Hellman later asked that his name should be mentioned as well.</p>
{table(['Name', 'Year', 'What it gives'], [
    ['Merkle puzzles', '1974 (published 1978)', 'First public key agreement, but only a quadratic gap between users and attacker'],
    ['Diffie-Hellman', '1976', 'Key agreement from discrete logs'],
    ['ElGamal encryption', '1985', 'Public key encryption from Diffie-Hellman'],
    ['DSA', '1991 (FIPS 186, 1994)', 'Signatures from discrete logs, based on ElGamal and Schnorr'],
    ['ECDH, X25519', '1985 idea, 2006 curve', 'The same exchange on elliptic curves, with much smaller keys']])}
<h3>What it is about and what it is not</h3>
<p>The method in this chapter does not encrypt anything. No one can send a letter with it. At the end two people have the same number, and nobody else does. All the rest, AES for example, is then done with this number. It is the handshake before the conversation, and it takes place each time you see the small padlock in the browser.</p>
''', kw=['Diffie-Hellman', 'key exchange', 'key distribution', 'Merkle puzzles', 'Williamson', 'GCHQ', 'New Directions in Cryptography', 'Turing Award', 'discrete logarithm'])

K.lesson('groups', 'Groups, generators and safe primes', f'''
<h3>The bus that never comes to your stop</h3>
<p>A circular line has 22 stops. One bus stops everywhere. Another, the express, only stops at every second one. If you do not know the second bus, you wait for it at stop 7 until you grow old.</p>
<p>In the last chapter you saw it with 3 and 2 on the wheel with seven. A number that visits everything is called a generator. One that only visits some goes round in a smaller circle.</p>
{wwh('A <b>cyclic group</b> is generated by one element g: every element is g<sup>k</sup>. The <b>order</b> of g is the smallest k &gt; 0 with g<sup>k</sup> = 1. A <b>safe prime</b> is p = 2q + 1 with q prime.',
     'The discrete log is only as hard as the subgroup it lives in. Small subgroups make it easy, so the group must have a large prime order subgroup.',
     'Pick a safe prime p. Squares mod p form the subgroup of prime order q. Use a generator g of that subgroup, for example g = 4, or g = 2 when 2 is a square, as in RFC 3526.')}
<h3>Which circles are there</h3>
<p>There is a law about that, two and a half centuries old: the length of the small circle always divides the length of the big one. With 22 stops there can only be circles of 1, 2, 11 or 22. A circle of 7 is impossible.</p>
<p>This makes checking easy. Is 5 a generator with 23? You do not write down all 22 powers. 22 is 2 times 11. You calculate 5 to the power of 2, that is 2, and 5 to the power of 11, that is 22. Neither is 1. So it does not fall into any of the smaller circles, and it has to be the big one.</p>
{fxs(fx('Order of an element', 'ord(g) = smallest k &gt; 0 with g<sup>k</sup> &equiv; 1 (mod p)', 'Mod 23: ord(5) = 22, so 5 is a generator. ord(2) = 11, because 2<sup>11</sup> = 2048 = 89 &times; 23 + 1.', key=True),
     fx('Lagrange’s theorem', 'ord(g) divides the group size, here p &minus; 1', 'Mod 23 the possible orders are 1, 2, 11 and 22.', key=True),
     fx('Generator test', 'g generates Z<sub>p</sub><sup>*</sup> &hArr; g<sup>(p&minus;1)/r</sup> &ne; 1 for every prime r dividing p &minus; 1', 'p = 23, p &minus; 1 = 2 &times; 11: 5<sup>11</sup> &equiv; 22 and 5<sup>2</sup> &equiv; 2, so 5 is a generator.'),
     fx('Safe prime', 'p = 2q + 1, with p and q prime', '23 = 2 &times; 11 + 1. 4 = 2<sup>2</sup> has order 11.'))}
<h3>Why one looks for a particular kind of prime</h3>
<p>If you hide a secret on a circle, you want a long one. And you want there to be no small ones on which somebody could lure you. So one takes a prime for which half of the number before it is prime too. 23 is such a one: 22 is 2 times 11. Then there are only 1, 2, 11 and 22, and nothing in between. These are called safe primes. A well known one has 2,048 bits, and very many servers use it.</p>
{note('Exam favourite: "Is g a generator modulo p?" Factor p &minus; 1, then test g<sup>(p&minus;1)/r</sup> for each prime factor r. Do not list all the powers.', 'exam')}
''', kw=['group', 'cyclic group', 'generator', 'order', 'Lagrange theorem', 'safe prime', 'subgroup', 'RFC 3526', 'primitive root'])

K.lesson('exchange', 'The exchange step by step', f'''
<h3>The two shepherds do it</h3>
<p>They shout across the valley: &ldquo;The wheel has 23 places, and we begin with 5.&rdquo; The village writes it down.</p>
<p>Now each thinks of a number and does not say it. Alice thinks of 6, Bob of 15. Alice goes 6 steps on the path of 5 and comes to 8. She shouts: &ldquo;8!&rdquo; Bob goes 15 steps and comes to 19. &ldquo;19!&rdquo; The village writes down both.</p>
<p>And now the trick. Alice takes Bob&rsquo;s 19 and goes 6 steps on its path. Bob takes Alice&rsquo;s 8 and goes 15 steps on its path. Both are standing at 2.</p>
{viz('cydh')}
<h3>Why at the same place</h3>
<p>Bob&rsquo;s 19 is 5 with 15 steps. If Alice takes 6 of those, it is 5 with 15 times 6 steps, 90. Alice&rsquo;s 8 is 5 with 6 steps. Bob&rsquo;s 15 of those are 6 times 15, also 90. The order does not matter. It is like with a rectangle: 6 rows of 15 or 15 rows of 6.</p>
<p>And the village? It has 5, 8 and 19. In order to get 90 it would have to find out how many steps lead from 5 to 8. With 23 places it tries them out. With 2,048 bits it does not.</p>
{steps('Worked example with p = 23, g = 5, a = 6, b = 15', [
    'Alice: A = 5<sup>6</sup> mod 23 = 15625 mod 23 = 8.',
    'Bob: B = 5<sup>15</sup> mod 23 = 19.',
    'They swap A = 8 and B = 19 in public.',
    'Alice: 19<sup>6</sup> mod 23 = 2. Bob: 8<sup>15</sup> mod 23 = 2.',
    'Shared key 2 = 5<sup>90</sup> mod 23 = 5<sup>90 mod 22</sup> = 5<sup>2</sup> mod 23. Eve would have to find 6 from 8 or 15 from 19.'])}
{run('dh_toy')}
<h3>The same with real numbers</h3>
<p>In the second part of the output there is the well known prime with 2,048 bits. &ldquo;same key: True&rdquo;. Nothing about the program had to be changed. Two devices in the world which had nothing in common a second ago now have a number with around 600 digits that nobody else knows.</p>
{fxs(fx('Public values', 'A = g<sup>a</sup> mod p, B = g<sup>b</sup> mod p', 'a and b are secret, random, and new for every session.', key=True),
     fx('Shared secret', 'K = B<sup>a</sup> = A<sup>b</sup> = g<sup>ab</sup> mod p', 'p = 23, g = 5, a = 6, b = 15: K = 2.', key=True),
     fx('Computational Diffie-Hellman (CDH)', 'given g, g<sup>a</sup>, g<sup>b</sup>, find g<sup>ab</sup>', 'Believed hard in good groups. Solving discrete log solves CDH.'),
     fx('Decisional Diffie-Hellman (DDH)', 'tell g<sup>ab</sup> apart from a random g<sup>c</sup>', 'Fails in the full group Z<sub>p</sub><sup>*</sup>, holds in the prime order subgroup of a safe prime.'))}
<p>Try the third tip, with a million places. The village would still manage it with a computer in a moment. The difference between &ldquo;a moment&rdquo; and &ldquo;never&rdquo; is only the length of the numbers.</p>
''', kw=['Diffie-Hellman exchange', 'shared secret', 'CDH', 'DDH', 'Eve', 'RFC 3526 group 14', 'worked example'])

K.lesson('dlp', 'The discrete logarithm problem and how it is attacked', f'''
<h3>How many steps was that</h3>
<p>Somebody walked in a big round town and is now standing in front of a red house. How many houses did they go past? If the houses were numbered in order, you would look at the number. But here the numbers are mixed up. After 5 comes 2, then 10, then 4. There is no &ldquo;nearly there&rdquo;. You can only walk the way yourself and count.</p>
{wwh('The <b>discrete logarithm</b> of h to base g modulo p is the x with g<sup>x</sup> &equiv; h (mod p). The <b>DLP</b> is finding it.',
     'Diffie-Hellman, ElGamal, DSA and Schnorr signatures are only as strong as the DLP in their group. Key sizes follow from the best attacks.',
     'Baby step giant step: write x = i m + j with m &asymp; &radic;n. Store g<sup>j</sup>, then step h &middot; g<sup>&minus;mi</sup> until it hits the table. Pollard rho: a random walk that finds a collision in about &radic;n steps with tiny memory.')}
<h3>The trick with the postcards</h3>
<p>It is a little better than that. A clever person does the following. They walk the first ten houses and write each one on a postcard: &ldquo;House 48 is number 6.&rdquo; Then they place themselves in front of the red house and jump back in leaps of ten. After every leap they look: do I have this house on a postcard?</p>
{viz('cybsgs')}
<p>In the animation it takes ten small steps and eight leaps. The seventh leap lands on a house on the postcard with number 3. So 7 times 10 plus 3 is 73. 18 steps instead of 73.</p>
{run('dlog_bsgs')}
<h3>What does it do for large numbers</h3>
<p>With 41 bits: around 1.5 million steps instead of up to 550 billion. That sounds as if the method were sunk. But look at the last line. With 2,048 bits it is 2 to the power of 1,024. The root of something unimaginable is still unimaginable.</p>
{table(['Method', 'Time', 'Memory', 'Works in'], [
    ['Brute force', 'n', 'Tiny', 'Any group'],
    ['Baby step giant step (Shanks, 1971)', 'about 2&radic;n', '&radic;n', 'Any group'],
    ['Pollard rho (1978)', 'about &radic;(&pi;n/2)', 'Tiny', 'Any group, best known for elliptic curves'],
    ['Pohlig-Hellman (1978)', '&radic;(largest prime factor of n)', 'Small', 'Groups whose order has small factors'],
    ['Index calculus, number field sieve', 'sub exponential, like factoring', 'Large', 'Z<sub>p</sub><sup>*</sup>, not elliptic curves'],
    ['Shor’s algorithm (1994)', 'polynomial', 'Quantum computer', 'Every group above']])}
{fx('Generic lower bound (Shoup, 1997)', 'any generic algorithm needs about &radic;q group operations for a group of prime order q', 'So a 256 bit prime order q gives about 128 bit security, the basis of elliptic curve key sizes.', key=True)}
<h3>Why the keys are so long all the same</h3>
<p>In the second last but one row is something that is much better than the postcards. It only works with this kind of wheel. This is why 2,048 or 3,072 bits are needed. With the curves in the next chapter it does not work, and that is the whole reason why they get by with 256.</p>
{note('Logjam (2015): about 8 percent of the top million HTTPS sites still accepted 512 bit export Diffie-Hellman, and many servers shared the same few 1024 bit primes. Use groups of at least 2048 bits, such as the RFC 7919 ffdhe groups, or elliptic curves.', 'warn')}
<h3>Everybody in the same town</h3>
<p>In 2015 a group noticed that very many servers used the same few primes. Then the big part of the work is only needed once per prime: one draws a map of the town. Afterwards each question is answered quickly. With 512 bits the map took a week, and every question a minute. For 1,024 bits the group considered it possible for a state. So the length is not everything. It also matters how many people live in the same town.</p>
''', kw=['discrete logarithm problem', 'DLP', 'baby step giant step', 'Shanks', 'Pollard rho', 'index calculus', 'number field sieve', 'Logjam', 'Shoup generic bound', 'export grade'])

K.lesson('pohlig', 'Small subgroups: Pohlig-Hellman and bad public values', f'''
<h3>The suitcase with three wheels</h3>
<p>A suitcase has a lock with three wheels, 1,000 possibilities. If one can feel at every single wheel whether it engages, one does not need 1,000 attempts. One needs 10 for the first, 10 for the second, 10 for the third. Thirty.</p>
<p>With some primes it is the same. The big circle is made up of many small ones, and one can solve every small one by itself.</p>
{wwh('<b>Pohlig-Hellman</b> solves a discrete log in a group of order n = &prod; r<sub>i</sub><sup>e<sub>i</sub></sup> by solving it in each subgroup of order r<sub>i</sub><sup>e<sub>i</sub></sup> and joining the results with CRT.',
     'It shows that the group order must have a large prime factor, ideally be prime, and it powers small subgroup attacks on careless implementations.',
     'For each prime power f dividing n: g<sub>f</sub> = g<sup>n/f</sup>, h<sub>f</sub> = h<sup>n/f</sup>, find x mod f with g<sub>f</sub><sup>x</sup> = h<sub>f</sub>. Then CRT gives x mod n.')}
{run('pohlig_hellman')}
<h3>63 bits in 372 steps</h3>
<p>The number before this prime is a product of nothing but small numbers, the biggest is 49. The program works out the secret in rows of 4, in rows of 3, in rows of 5 and so on, and at the end it puts everything together like the jar of sweets. 372 steps. For a safe prime of the same size it would be 2 billion.</p>
<p>If somebody only tells you &ldquo;Our prime has 2,048 bits&rdquo;, then you do not know anything yet. Ask what the number before it consists of.</p>
{run('dh_validate')}
<h3>Look at what you have been given</h3>
<p>Now the other direction. Somebody calls out across the valley &ldquo;1!&rdquo; instead of a proper number. Bob goes his 15 steps on the path of 1. He stays at 1. Every time. His secret number is 1, and the village knows it.</p>
<p>The program goes through four such cases. With 0 the key is 0. With the biggest number it is 1 or itself again. All three are rejected, only the last is a proper value.</p>
<p>This costs one line of code, and it was missing in real programs, again and again. It is the same thought as with the form that lies: whatever comes from outside is looked at first.</p>
{fxs(fx('Pohlig-Hellman cost', 'about &Sigma; e<sub>i</sub>(log n + &radic;r<sub>i</sub>) operations', 'Depends on the largest prime factor r of the order, not on the size of p.', key=True),
     fx('Public value check', '1 &lt; A &lt; p &minus; 1 and A<sup>q</sup> &equiv; 1 (mod p)', 'For a safe prime p = 2q + 1 this confirms A is in the subgroup of order q.', key=True))}
{attack([
    ['Uses a group whose order has only small prime factors', 'Use a safe prime or a standard group (RFC 3526, RFC 7919)'],
    ['Sends A = 0, 1 or p &minus; 1 to force a known key', 'Reject values outside 1 &lt; A &lt; p &minus; 1 and outside the subgroup'],
    ['Sends elements of small order to learn a reused secret bit by bit (Lim and Lee, 1997)', 'Fresh secrets every session, and the A<sup>q</sup> = 1 check'],
    ['Measures timing that depends on leading zero bytes of the secret (Raccoon, 2020)', 'Constant time code, and ephemeral secrets']])}
''', kw=['Pohlig-Hellman', 'smooth order', 'small subgroup attack', 'Lim Lee', 'public key validation', 'safe prime', 'Raccoon attack', 'CVE-2016-0701'])

K.lesson('mitm', 'Man in the middle and authenticated key exchange', f'''
<h3>The interpreter</h3>
<p>A buyer and a seller do not speak the same language. Between them sits an interpreter. The seller says &ldquo;800&rdquo;. The interpreter says &ldquo;1,000&rdquo;. The buyer offers 900. The interpreter says &ldquo;800, agreed&rdquo;. Both are satisfied. Both have talked with each other for an hour. In truth each has only talked to the interpreter.</p>
{wwh('A <b>man in the middle</b> (MITM) relays and changes messages between two parties. Against unauthenticated Diffie-Hellman she sets up two separate keys and reads everything.',
     'Without authentication, key exchange only stops passive eavesdroppers. Active attackers on Wi-Fi, ISPs or compromised routers can intercept.',
     'Bind the exchange to identities: signatures with certificates (TLS, SSH host keys), a pre shared key, or a human fingerprint check (safety numbers).')}
{viz('cymitm')}
<h3>Two keys instead of one</h3>
<p>Mallory sits in the valley. Alice calls 8. Mallory calls louder: &ldquo;21!&rdquo; Bob hears 21. In the other direction likewise. At the end Alice has the number 18, Bob has 7, and Mallory has both. She opens each letter, reads it, changes what she likes, closes it again and passes it on. Nobody gets an error message.</p>
{run('dh_mitm')}
<p>Nothing in the calculation was wrong. The method keeps its promise: &ldquo;You have a secret with the person at the other end.&rdquo; It never said who that is.</p>
<h3>Comparing a few characters</h3>
<p>In the last lines there is the remedy. Each makes a fingerprint of the number. Alice reads: f9ac3174. Bob reads: 44f1ef9d. It is not the same, so somebody is sitting in between. They only have to do this over a way on which the interpreter does not sit, at the kitchen table for instance, or on the phone if one knows the voice.</p>
<p>In your messenger this is hidden in the settings, under &ldquo;safety number&rdquo;. Hardly anybody has ever looked at it. Do it once with a person who is important to you.</p>
{table(['Protocol', 'How the exchange is authenticated'], [
    ['TLS 1.3', 'Server signs the handshake transcript with its certificate key (CertificateVerify)'],
    ['SSH', 'Server host key signs the exchange, the client checks it against known_hosts'],
    ['IPsec IKEv2', 'Signatures or a pre shared key'],
    ['Signal', 'Long term identity keys in X3DH, plus safety numbers users can compare'],
    ['Station to Station (1992)', 'Both sides sign both public values']])}
<p>In the browser you do not have to do this. There the server signs, and somebody whom you trust vouches for the signature. That is the chapter after next.</p>
{note('The very first SSH connection to a new server shows a fingerprint and asks you to accept it. That is the only moment a man in the middle can slip in, so check the fingerprint with the server owner.', 'tip')}
''', kw=['man in the middle', 'MITM', 'authenticated key exchange', 'Station to Station', 'certificate', 'safety number', 'fingerprint', 'SSH known_hosts', 'TLS CertificateVerify'])

K.lesson('elgamal', 'ElGamal encryption', f'''
<h3>The one time wrapping</h3>
<p>You want to give somebody something, and they have already called out their half long ago: it stands on their door. So you do not need to wait until they reply. You think of a number for this one time, do your half, and use the common secret as wrapping for the present. You send along your half as well, so that they can unwrap it.</p>
<p>This is a letterbox again, built from the material of this chapter.</p>
{wwh('<b>ElGamal encryption</b>: public key h = g<sup>x</sup>. Encrypt m with random k as (c<sub>1</sub>, c<sub>2</sub>) = (g<sup>k</sup>, m &middot; h<sup>k</sup>). Decrypt m = c<sub>2</sub> &middot; (c<sub>1</sub><sup>x</sup>)<sup>&minus;1</sup>.',
     'It gives randomized public key encryption from the discrete log, and its multiplicative homomorphism is used in voting systems and threshold cryptography.',
     'c<sub>1</sub><sup>x</sup> = g<sup>kx</sup> = h<sup>k</sup>, so dividing c<sub>2</sub> by it leaves m. In the prime order subgroup it is IND-CPA secure under DDH, but it is malleable, so it is not CCA secure without extra steps.')}
{steps('Worked example with p = 23, g = 5, x = 6, m = 10, k = 3', [
    'Public key h = 5<sup>6</sup> mod 23 = 8.',
    'c<sub>1</sub> = 5<sup>3</sup> mod 23 = 125 mod 23 = 10.',
    'c<sub>2</sub> = 10 &times; 8<sup>3</sup> mod 23 = 10 &times; 6 mod 23 = 14.',
    'Decrypt: s = c<sub>1</sub><sup>x</sup> = 10<sup>6</sup> mod 23 = 6. Its inverse is 4, because 6 &times; 4 = 24 &equiv; 1.',
    'm = 14 &times; 4 mod 23 = 56 mod 23 = 10. The message is back.'])}
<h3>Follow it with a pencil</h3>
<p>On the door is 8, made with the secret 6. You want to send 10 and think of 3. Your half: 5 to the power of 3 is 125, so 10. The wrapping: 8 to the power of 3 is 512, so 6. Wrapped: 10 times 6 is 60, so 14. You send (10, 14).</p>
<p>The receiver takes your 10 to the power of 6, that is 6. The same wrapping. To take it off you multiply by its counterpart, 4. 14 times 4 is 56, so 10. There it is.</p>
{run('elgamal')}
<h3>Three lines of output</h3>
<p>The same message, twice wrapped, looks different. That is good, Aloys from Gmunden would not get anywhere here. Two wrapped messages multiplied together give a wrapped product, without anyone having unwrapped anything. For counting votes this is a blessing, as one can add up without knowing who voted for what. Anywhere else it is a danger.</p>
<p>And the last line: if the 3 is used a second time, then the wrapping is the same. Whoever knows one message has the other too. You have seen this three times now: the list of coins, the counter, and here.</p>
{fxs(fx('ElGamal', '(c<sub>1</sub>, c<sub>2</sub>) = (g<sup>k</sup>, m h<sup>k</sup>), m = c<sub>2</sub> (c<sub>1</sub><sup>x</sup>)<sup>&minus;1</sup>', 'Ciphertext is twice the size of the message.', key=True),
     fx('Homomorphism', 'E(m<sub>1</sub>) &middot; E(m<sub>2</sub>) = (g<sup>k<sub>1</sub>+k<sub>2</sub></sup>, m<sub>1</sub>m<sub>2</sub> h<sup>k<sub>1</sub>+k<sub>2</sub></sup>) = E(m<sub>1</sub>m<sub>2</sub>)', 'Exponential ElGamal (encrypt g<sup>m</sup>) makes it additive, used for vote tallies.'),
     fx('Reused k', 'c<sub>2</sub> / m = h<sup>k</sup>, then m&prime; = c<sub>2</sub>&prime; / h<sup>k</sup>', 'One known plaintext reveals every message sent with the same k.', key=True))}
''', kw=['ElGamal', 'Taher Elgamal', 'randomized encryption', 'homomorphic', 'malleable', 'nonce reuse', 'IND-CPA', 'DDH', 'electronic voting'])

K.lesson('forward', 'Forward secrecy, key derivation and TLS 1.3', f'''
<h3>The house in which every note is burnt</h3>
<p>There are two offices. In the first there is a filing cabinet with all the letters since 1998 and one key. If it is stolen, then everything is stolen. In the second a new code is agreed on every morning, and in the evening the paper with it goes into the stove. If someone breaks in there, they will find today&rsquo;s. Yesterday is ash.</p>
{wwh('<b>Forward secrecy</b>: compromise of long term keys does not reveal past session keys. It comes from <b>ephemeral</b> Diffie-Hellman, where session secrets are generated fresh and deleted.',
     'Encrypted traffic is often recorded and kept. Forward secrecy limits the damage of a later break in or legal seizure of keys.',
     'Each handshake: new secrets a and b, exchange, sign the transcript with the long term key, derive keys with HKDF, then erase a and b. HKDF-Extract(salt, shared) gives a pseudorandom key, HKDF-Expand(key, info, length) gives the working keys.')}
{local('dh_hkdf', 'It needs the cryptography package for HKDF and AES-GCM: python3 -m pip install cryptography.')}
<h3>What is thrown away</h3>
<p>Look in the program for the line with del. There the two secret numbers are deleted, and this is the most important line of all. As long as they are somewhere, in a log, in a backup, in a memory dump, the evening has not come yet.</p>
<p>The long key of the server is still there. But it only signs. It says &ldquo;It is me&rdquo; and opens nothing. Whoever steals it can pretend to be the server from today on. Until somebody notices, that is bad enough. But they do not get the last five years.</p>
<h3>From one number to many keys</h3>
<p>The common number is not used directly. It is a number on a wheel, and not all bits in it are equally random. So it is put through a kneading process and then divided up: a key for one direction, one for the other, one for the header. If one of them is broken, the others remain intact.</p>
{fxs(fx('HKDF (RFC 5869)', 'PRK = HMAC(salt, IKM), OKM = T(1) &#8214; T(2) &#8214; ..., T(i) = HMAC(PRK, T(i&minus;1) &#8214; info &#8214; i)', 'IKM is the shared Diffie-Hellman value. info labels the purpose, so each key is different.', key=True),
     fx('TLS 1.3 key schedule', 'early secret &rarr; handshake secret (from (EC)DHE) &rarr; master secret, all with HKDF', 'Every traffic key depends on the ephemeral exchange.'))}
{note('Recent releases of the Python cryptography package mark finite field Diffie-Hellman as deprecated and point users to X25519. New designs should use elliptic curve Diffie-Hellman, and hybrids with ML-KEM for quantum safety.', 'tip')}
<h3>Every message a new note</h3>
<p>Messengers go one step further. They mix something new in again and again during the conversation. If somebody had your phone in their hand for one minute and copied everything, then after a few messages they are out of it again. The conversation heals by itself.</p>
''', kw=['forward secrecy', 'ephemeral Diffie-Hellman', 'DHE', 'HKDF', 'key derivation', 'TLS 1.3', 'Snowden', 'double ratchet', 'Signal'])

K.lesson('versus', 'Diffie-Hellman compared', f'''
<h3>How do we get to a common key</h3>
<p>There are friends who have known each other since school, and they have a password from back then. There are people who meet for the first time. And there are those who do not trust the telephone line in 20 years&rsquo; time. For each of these there is something that fits.</p>
{versus('Ways to agree on a session key', ['', 'Finite field DHE', 'X25519 (ECDHE)', 'RSA key transport', 'Pre shared key', 'ML-KEM-768'], [
    ['Hard problem', 'Discrete log mod p', 'Elliptic curve discrete log', 'Factoring', 'None (shared secret)', 'Module lattices'],
    ['Key size, 128 bit security', '3072 bit p', '32 bytes', '3072 bit n', '16 or 32 bytes', '1184 byte public key'],
    ['Forward secrecy', 'Yes', 'Yes', 'No', 'Only with an added DH', 'Yes, with fresh keys'],
    ['Needs authentication added', 'Yes', 'Yes', 'Built into the certificate', 'Built in', 'Yes'],
    ['Quantum safe', 'No', 'No', 'No', 'Yes, if the key is long', 'Believed yes'],
    ['In TLS 1.3', 'Allowed (ffdhe groups)', 'Default', 'Removed', 'Allowed', 'Hybrid with X25519']],
    'Use X25519, or a hybrid of X25519 and ML-KEM-768, for new systems. Use finite field DH only with 2048 bit or larger standard groups. Never use RSA key transport.')}
<h3>What you should use today</h3>
<p>If you may choose: the second column together with the last. The one is well tested, the other withstands quantum computers as far as is known. Both together mean that both have to be broken. This is what your browser is already doing in most connections, without having asked you.</p>
<p>The first column is what you need to know because you will find it in older devices. And if you find the third, then you have something to do.</p>
''', kw=['comparison', 'DHE vs ECDHE', 'X25519', 'RSA key transport', 'pre shared key', 'ML-KEM', 'hybrid key exchange', 'ffdhe'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The scheme that fell in an hour</h3>
<p>For ten years people worked on a very elegant method. It had tiny keys and was in the final round for the time after the quantum computers. In the summer of 2022 two people from Belgium sat down with a theorem from 1997. One hour on an ordinary computer, and it was open.</p>
<p>It was no disgrace. That is what such competitions are for: it is better if it happens before it is in a billion phones. But it is a good reason to wear a belt as well as braces for the next few years.</p>
{ladder(
    '<p>Two people can agree on a secret key in public. Each keeps one secret number and sends one public number. The padlock in your browser uses this, and it only stops attackers if the other side is also proved genuine.</p>',
    '<p>Run the exchange by hand, test a generator with g<sup>(p&minus;1)/r</sup>, explain CDH and the DLP, solve small logs with baby step giant step, break a smooth group with Pohlig-Hellman, and show how a man in the middle and a fingerprint check work.</p>',
    '<p>CDH, DDH and their relations, why DDH fails in Z<sub>p</sub><sup>*</sup>, the generic group model and the &radic;q bound, index calculus, ElGamal IND-CPA from DDH, authenticated key exchange (SIGMA, the Canetti and Krawczyk model), HKDF and the TLS 1.3 key schedule.</p>',
    '<p>Formal verification of TLS 1.3 and Signal (Tamarin, ProVerif), discrete log records with the number field sieve (795 bits in 2019), precomputation attacks (Logjam), isogeny based key exchange and the 2022 break of SIKE, and post quantum KEMs as replacements.</p>')}
{grow('Explain how two people agree on a key in public and why authentication is still needed.',
      'Compute exchanges, test generators, run BSGS and Pohlig-Hellman, and design a safe handshake.',
      'Reason about CDH and DDH, generic bounds, authenticated key exchange proofs and quantum safe replacements.')}
''', kw=['beginner', 'expert', 'generic group model', 'SIGMA', 'Canetti Krawczyk', 'Tamarin', 'ProVerif', 'SIKE', 'isogeny', 'Castryck Decru'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What burning notes is worth</h3>
<p>One example. A law firm exchanges about 300 letters a day with its clients. Somebody records them for four years. That is around 300,000 letters. Then the key of the server is stolen.</p>
<p>In the first office all 300,000 have to be regarded as read. The firm has to write to everybody. At 6 euros for each of 9,000 clients that is 54,000 euros, and the reputation is not included in that. In the second office not a single one from the past is affected. The key is replaced, one afternoon. The difference was one line in the configuration, and it costs a thousandth of a second per connection.</p>
<h3>A second example: the silk traders of Bukhara</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Bukhara in Uzbekistan Dilnoza Karimova sells hand-woven silk. Her most important customer sits in Lyon. The prices are agreed by telephone, and both had the feeling that somebody was listening. Three times a competitor had offered the same dealer a price one day later that lay exactly one dollar below hers.</p>
<p>Her son Rustam was in the eleventh class. &ldquo;You need a common number&rdquo;, he said. &ldquo;Then you add it to the price. Whoever is listening hears a wrong one.&rdquo; But how should they agree on a number over a phone on which somebody is listening?</p>
<p>He knew it from school, from a teacher who told more than was in the book. He sat down next to her with a calculator. &ldquo;Tell him: wheel 9,973, start with 11.&rdquo; The dealer in Lyon, Monsieur Garnier, first thought it was a joke. Then he fetched his daughter.</p>
<p>Everybody thought of a number. Dilnoza took her year of birth plus something that she did not tell even Rustam. They calculated for ten minutes and shouted a result to each other. Then they calculated again. &ldquo;I have 4,816&rdquo;, whispered Rustam. He was not allowed to say it. The daughter in Lyon said: &ldquo;I have something. How do I know whether it is the same?&rdquo;</p>
<p>They agreed to compare the sum of the digits. 19. &ldquo;19 here as well.&rdquo; It was no proof, but they cheered on both ends.</p>
<p>Next week the competitor was way off with his offer. The week after as well.</p>
<p>In the third week it was right again, to the dollar. Rustam lay awake. Then he understood it. They had kept the 4,816 all the time. If the competitor knew what the silk had cost in the end, and he did, he only had to calculate the difference. One known price, and all the others were open.</p>
<p>From then on they made a new number for every telephone call. It took eight minutes, and Monsieur Garnier&rsquo;s daughter did it in her head by the end. Dilnoza wrote the number on her palm and washed her hands after the call.</p>
<h3>A wrong belief: the padlock in the browser says that the page is genuine</h3>
<p>You have learned that you may enter your password if there is a padlock. That is half of the truth, and the other half is missing in many heads.</p>
<p>The padlock says: nobody in the valley can listen in to your conversation with the other side. It does not say who the other side is. A fraudster can set up a page and get a padlock for it, free of charge, in two minutes. Then you talk to him, perfectly protected from everybody else.</p>
<p>So look at the name in the address line. The padlock belongs to this name and to no other.</p>
<h3>What you should take with you</h3>
<p>6 times 15 is 15 times 6, that is the whole trick. The path must be long and have no small circles. Postcards help up to the root, and the root of a huge number is still huge. Look at what you have been given before you calculate with it. A secret with somebody is not a secret with the right person. Never twice the same wrapping. And in the evening burn the note.</p>
<p>Something for today: open a messenger, go to a person you know well, and look for the safety number. Compare it with them the next time you sit at a table together. It takes one minute. You will be one of very few people who have ever done this.</p>
{recap([
    '<b>Diffie-Hellman</b> (1976): public p, g. A = g<sup>a</sup>, B = g<sup>b</sup>, key K = B<sup>a</sup> = A<sup>b</sup> = g<sup>ab</sup>. With p = 23, g = 5, a = 6, b = 15: A = 8, B = 19, K = 2.',
    '<b>Groups</b>: ord(g) divides p &minus; 1 (Lagrange). Test a generator with g<sup>(p&minus;1)/r</sup> &ne; 1. Use a <b>safe prime</b> p = 2q + 1 and the subgroup of order q.',
    '<b>DLP</b>: find x from g<sup>x</sup>. Generic attacks (BSGS, Pollard rho) take about &radic;q. Index calculus and the NFS are sub exponential mod p, so use 2048 to 3072 bit groups.',
    '<b>Pohlig-Hellman</b>: the largest prime factor of the order sets the cost. Validate received values: 1 &lt; A &lt; p &minus; 1 and A<sup>q</sup> = 1.',
    '<b>Man in the middle</b>: plain DH has no authentication. Sign the handshake (TLS, SSH) or compare fingerprints (safety numbers).',
    '<b>ElGamal</b>: (g<sup>k</sup>, m h<sup>k</sup>). Randomized and multiplicatively homomorphic. Never reuse k.',
    '<b>Forward secrecy</b> from ephemeral keys. Derive keys with <b>HKDF</b>. TLS 1.3 requires (EC)DHE and removed RSA key transport.',
    '<b>Logjam</b> (2015): 512 bit export groups broken, shared 1024 bit primes at risk. Prefer X25519 or hybrids with ML-KEM.'],
    'Cryptography 2.4 moves the same ideas to elliptic curves: point addition, ECDH and X25519, ECDSA and Ed25519, and the nonce mistakes that leaked real keys.')}
{files('Three tasks: compute a Diffie-Hellman key, write baby step giant step, and decrypt ElGamal.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does Diffie-Hellman let two people do?', ['Sign documents', 'Agree on a shared secret key over a public channel', 'Hash passwords', 'Factor numbers'], 1, 'Key exchange.', 'Each sends one public value, and both compute the same key.')
K.quiz('e', 'In Diffie-Hellman, which values does Eve see?', ['a and b', 'p, g, A and B', 'Only the key', 'Nothing'], 1, 'Everything sent.', 'The secrets a and b never leave Alice and Bob.')
K.quiz('e', 'With p = 23, g = 5 and Alice’s secret a = 6, what does Alice send?', ['6', '8', '19', '2'], 1, '5<sup>6</sup> mod 23.', '15625 mod 23 = 8.')
K.quiz('e', 'What hard problem protects Diffie-Hellman?', ['Factoring', 'Discrete logarithm', 'Sorting', 'Collision finding'], 1, 'Find x from g<sup>x</sup>.', 'Recovering a from g<sup>a</sup> mod p is the discrete log problem.')
K.quiz('m', 'What is a safe prime?', ['Any prime above 2048 bits', 'p = 2q + 1 with q also prime', 'A prime that ends in 7', 'A Mersenne prime'], 1, 'Large prime order subgroup.', 'Then the only subgroups have sizes 1, 2, q and 2q.')
K.quiz('m', 'Plain Diffie-Hellman with no signatures is open to', ['Brute force', 'A man in the middle', 'Birthday attacks', 'Nothing'], 1, 'Active attacker.', 'Mallory swaps both public values and shares one key with each side.')
K.quiz('m', 'Baby step giant step solves a discrete log in a group of size n in about', ['n steps', '&radic;n steps', 'log n steps', 'n<sup>2</sup> steps'], 1, 'Square root.', 'It stores about &radic;n baby steps and takes up to &radic;n giant steps.')
K.quiz('m', 'Why does TLS 1.3 use only ephemeral (EC)DHE key exchange?', ['It is faster', 'It gives forward secrecy', 'It avoids certificates', 'It needs no randomness'], 1, 'Stolen keys later.', 'Fresh secrets deleted after each session cannot be recovered from a later stolen long term key.')
K.quiz('m', 'Why is the raw shared value passed through HKDF?', ['To make it longer only', 'It is not uniformly random, and separate keys are needed for each purpose', 'To encrypt it', 'For compression'], 1, 'Extract then expand.', 'HKDF extracts a uniform key and expands it into labelled working keys.')
K.quiz('h', 'p &minus; 1 = 2<sup>2</sup> &middot; 3 &middot; 5 &middot; 7 &middot; ... with only small primes. What breaks the discrete log quickly?', ['Pollard rho', 'Pohlig-Hellman', 'Wiener', 'Fermat factoring'], 1, 'Small subgroups.', 'It solves the log in each small subgroup and joins the answers with CRT.')
K.quiz('h', 'Bob receives A = p &minus; 1 and computes A<sup>b</sup>. His key is', ['Random', '1 or p &minus; 1', 'Always 0', 'g'], 1, '(&minus;1)<sup>b</sup>.', 'p &minus; 1 &equiv; &minus;1, so the key is 1 for even b and p &minus; 1 for odd b. Validate received values.')
K.quiz('h', 'ElGamal reuses the same k for two messages, and the attacker knows the first message. Then', ['Nothing leaks', 'The second message is revealed', 'Only the length leaks', 'The private key x is revealed directly'], 1, 'h<sup>k</sup> is the same.', 'c<sub>2</sub> / m gives h<sup>k</sup>, which then unlocks the second c<sub>2</sub>.')
K.quiz('h', 'Logjam (2015) showed that', ['AES is broken', 'One precomputation for a common 512 bit prime let attackers solve each later log in about a minute', 'SHA-256 collides', 'RSA-2048 was factored'], 1, 'Precomputation.', 'The number field sieve’s heavy part depends only on p, so shared primes are a single point of failure.')
K.quiz('x', 'In the style of a Stanford CS 255 exam: why does DDH fail in the full group Z<sub>p</sub><sup>*</sup> with a generator g?', ['It does not fail', 'The Legendre symbol reveals whether exponents are even, so g<sup>ab</sup> can be told apart from random', 'Because p is prime', 'Because g is small'], 1, 'Quadratic residues.', 'g<sup>ab</sup> is a square exactly when a or b is even, which can be checked from g<sup>a</sup> and g<sup>b</sup>. Working in the prime order subgroup fixes this.')
K.quiz('x', 'In the style of an MIT 6.857 question: a server reuses one static DH secret in a group whose order has small factors and does not validate inputs. The attacker can', ['Do nothing', 'Send small order elements and learn the secret modulo each small factor (Lim and Lee)', 'Only cause a crash', 'Read the certificate'], 1, 'Small subgroup confinement.', 'Each response reveals the secret mod a small r, and CRT joins the pieces.')

K.calc('e', 'p = 23, g = 5, a = 6. Compute A = g<sup>a</sup> mod p.', '8', 'Square and multiply or direct.', ['5<sup>2</sup> = 25 &equiv; 2.', '5<sup>6</sup> = (5<sup>2</sup>)<sup>3</sup> &equiv; 2<sup>3</sup> = 8.', eq('A = 8')], check=pow(5, 6, 23))
K.calc('e', 'p = 23, g = 5, b = 15. Compute B = g<sup>b</sup> mod p.', '19', '5<sup>15</sup> = 5<sup>12</sup> &middot; 5<sup>3</sup>.', ['5<sup>6</sup> &equiv; 8, so 5<sup>12</sup> &equiv; 64 &equiv; 18.', '5<sup>3</sup> = 125 &equiv; 10. 18 &times; 10 = 180 &equiv; 19.', eq('B = 19')], check=pow(5, 15, 23))
K.calc('e', 'Alice has a = 6 and receives B = 19, with p = 23. What is the shared key?', '2', 'B<sup>a</sup> mod p.', ['19 &equiv; &minus;4, so 19<sup>6</sup> &equiv; 4<sup>6</sup> = 4096.', '4096 = 178 &times; 23 + 2.', eq('K = 2')], check=pow(19, 6, 23))
K.calc('m', 'What is the order of 2 modulo 23?', '11', 'Orders divide 22.', ['2<sup>2</sup> = 4 &ne; 1.', '2<sup>11</sup> = 2048 = 89 &times; 23 + 1.', eq('ord(2) = 11')], check=next(k for k in range(1, 23) if pow(2, k, 23) == 1))
K.calc('m', 'For baby step giant step with p = 101 (group size 100), what is m = &lceil;&radic;100&rceil;?', '10', 'Square root.', ['&radic;100 = 10.', 'So 10 baby steps and at most 10 giant steps.', eq('m = 10')], check=10)
K.calc('m', 'ElGamal with p = 23, g = 5, k = 3: what is c<sub>1</sub>?', '10', 'g<sup>k</sup> mod p.', ['5<sup>3</sup> = 125.', '125 = 5 &times; 23 + 10.', eq('c<sub>1</sub> = 10')], check=pow(5, 3, 23))
K.calc('m', 'ElGamal with p = 23, public key h = 8, k = 3, m = 10: what is c<sub>2</sub>?', '14', 'm &middot; h<sup>k</sup> mod p.', ['8<sup>3</sup> = 512 = 22 &times; 23 + 6.', '10 &times; 6 = 60 = 2 &times; 23 + 14.', eq('c<sub>2</sub> = 14')], check=10 * pow(8, 3, 23) % 23)
K.calc('m', 'Decrypt ElGamal (c<sub>1</sub>, c<sub>2</sub>) = (10, 14) with p = 23 and x = 6.', '10', 's = c<sub>1</sub><sup>x</sup>, then multiply c<sub>2</sub> by s<sup>&minus;1</sup>.', ['10<sup>6</sup> mod 23 = 6, and 6<sup>&minus;1</sup> = 4.', '14 &times; 4 = 56 = 2 &times; 23 + 10.', eq('m = 10')], check=14 * pow(pow(10, 6, 23), -1, 23) % 23)
K.calc('h', 'For the safe prime p = 23 = 2q + 1, what is the order q of the subgroup generated by 4?', '11', '4 = 2<sup>2</sup> is a square.', ['q = (23 &minus; 1) / 2 = 11.', '4<sup>11</sup> = 2<sup>22</sup> &equiv; 1 by Fermat.', eq('ord(4) = 11')], check=next(k for k in range(1, 23) if pow(4, k, 23) == 1))
K.calc('h', 'An attacker sends Bob A = 22 = p &minus; 1 with p = 23. Bob’s secret is b = 15. What key does Bob compute?', '22', '22 &equiv; &minus;1.', ['(&minus;1)<sup>15</sup> = &minus;1.', '&minus;1 mod 23 = 22.', eq('K = 22')], check=pow(22, 15, 23))
K.calc('h', 'p = 101, p &minus; 1 = 2<sup>2</sup> &middot; 5<sup>2</sup>. Pohlig-Hellman with brute force inside the subgroups of size 4 and 25 needs at most how many tries in total?', '29', 'Add the subgroup sizes.', ['Subgroup of size 4: up to 4 tries.', 'Subgroup of size 25: up to 25 tries.', eq('4 + 25 = 29, instead of up to 100')], check=4 + 25)
K.calc('h', 'How many baby steps does BSGS store for a group of order 2<sup>64</sup>?', '4294967296', '&radic;(2<sup>64</sup>).', ['&radic;(2<sup>64</sup>) = 2<sup>32</sup>.', '2<sup>32</sup> = 4,294,967,296.', eq('about 4.3 billion table entries')], check=2 ** 32)
K.calc('x', 'In the style of an IIT Madras exam: g = 5 generates Z<sub>23</sub><sup>*</sup>, and Eve sees h = 5<sup>x</sup> mod 23 = 2. Compute h<sup>11</sup> mod 23 (Euler’s criterion). A result of 1 means x is even.', '1', '2<sup>11</sup> mod 23.', ['2<sup>11</sup> = 2048 = 89 &times; 23 + 1.', 'So 2 is a square mod 23, and x is even (indeed x = 2).', eq('2<sup>11</sup> &equiv; 1 (mod 23)')], check=pow(2, 11, 23))

K.assign('dh_key', 'e', 'A Diffie-Hellman key',
         '<p>Write <code>dh_key(p, other_public, my_secret)</code> that returns the shared key. Reject bad public values: return None unless 1 &lt; other_public &lt; p &minus; 1.</p>',
         '''
def dh_key(p, other_public, my_secret):
    # your code here
    pass
''', [('dh_key(23, 19, 6)', 2), ('dh_key(23, 8, 15)', 2), ('dh_key(23, 1, 6)', None), ('dh_key(23, 22, 15)', None), ('dh_key(1000003, 777, 271828)', pow(777, 271828, 1000003))],
         '''
def dh_key(p, other_public, my_secret):
    if not 1 < other_public < p - 1:
        return None
    return pow(other_public, my_secret, p)
''', 'Check the range first, then return pow(other_public, my_secret, p).', '<p>Real code also checks that the value lies in the right subgroup, A<sup>q</sup> mod p = 1 for a safe prime p = 2q + 1.</p>')
K.assign('bsgs', 'm', 'Baby step, giant step',
         '<p>Write <code>bsgs(g, h, p)</code> that returns the smallest x &ge; 0 with g<sup>x</sup> mod p = h, using baby step giant step with m = isqrt(p &minus; 1) + 1. Return None if there is no answer.</p>',
         '''
from math import isqrt

def bsgs(g, h, p):
    # your code here
    pass
''', [('bsgs(2, 48, 101)', 73), ('bsgs(5, 100, 383)', 270), ('bsgs(2, 1, 101)', 0), ('bsgs(4, pow(4, 123456, 1000003), 1000003)', 123456)],
         '''
from math import isqrt

def bsgs(g, h, p):
    m = isqrt(p - 1) + 1
    table = {}
    value = 1
    for j in range(m):
        if value not in table:
            table[value] = j
        value = value * g % p
    step = pow(g, -m, p)
    y = h % p
    for i in range(m):
        if y in table:
            return i * m + table[y]
        y = y * step % p
    return None
''', 'Store g^j for j below m in a dictionary, keeping the first j. Then multiply h by g^(-m) each round and look it up.', '<p>Keeping only the first j for each value makes the answer the smallest x, which matters when g is not a generator and values repeat.</p>')
K.assign('elgamal_decrypt', 'm', 'Decrypt ElGamal',
         '<p>Write <code>elgamal_decrypt(p, x, c1, c2)</code> that returns m = c<sub>2</sub> &middot; (c<sub>1</sub><sup>x</sup>)<sup>&minus;1</sup> mod p.</p>',
         '''
def elgamal_decrypt(p, x, c1, c2):
    # your code here
    pass
''', [('elgamal_decrypt(23, 6, 10, 14)', 10), ('elgamal_decrypt(467, 127, pow(2, 213, 467), 100 * pow(pow(2, 127, 467), 213, 467) % 467)', 100), ('elgamal_decrypt(23, 6, 1, 5)', 5)],
         '''
def elgamal_decrypt(p, x, c1, c2):
    s = pow(c1, x, p)
    return c2 * pow(s, -1, p) % p
''', 'Compute s = pow(c1, x, p), then multiply c2 by pow(s, -1, p) and reduce mod p.', '<p>The second test is a small example with p = 467, g = 2, private key x = 127 and random k = 213, built the same way as the worked problem.</p>')

K.must('Exchange', 'A = g<sup>a</sup>, B = g<sup>b</sup>, K = B<sup>a</sup> = A<sup>b</sup> = g<sup>ab</sup>. p = 23, g = 5, a = 6, b = 15: 8, 19, key 2.')
K.must('Groups', 'ord(g) | p &minus; 1. Generator: g<sup>(p&minus;1)/r</sup> &ne; 1 for each prime r | p &minus; 1. Safe prime p = 2q + 1.')
K.must('DLP attacks', 'BSGS 2&radic;n with &radic;n memory, Pollard rho &radic;n, Pohlig-Hellman uses small factors, NFS sub exponential mod p.')
K.must('Validate and authenticate', 'Check 1 &lt; A &lt; p &minus; 1 and A<sup>q</sup> = 1. Sign the handshake or compare fingerprints against MITM.')
K.must('ElGamal', '(g<sup>k</sup>, m h<sup>k</sup>), m = c<sub>2</sub>/c<sub>1</sub><sup>x</sup>. Randomized, multiplicatively homomorphic, never reuse k.')
K.must('Forward secrecy', 'Ephemeral DH, delete secrets, HKDF for keys. TLS 1.3 removed RSA key transport. Logjam: avoid 512 and shared 1024 bit groups.')

T = K.topic(
    slug='cy-dh', topic='cy-dh', step=(2, 'Public key cryptography and its maths', 'cy-c2', 'The number theory behind public keys, then RSA, Diffie-Hellman and elliptic curves, each with its proofs and its attacks.', 'Advanced'),
    title='Diffie-Hellman, ElGamal and the discrete logarithm', short='Diffie-Hellman', badge='2.3', minutes=85,
    lead='Key exchange in public: the history, cyclic groups, generators and safe primes, the exchange step by step, CDH and DDH, the discrete log problem and its attacks (baby step giant step, Pollard rho, Pohlig-Hellman, index calculus, Logjam), public value checks, the man in the middle and authenticated exchange, ElGamal encryption, and forward secrecy with HKDF as in TLS 1.3.',
    desc='Diffie-Hellman, key exchange, Merkle puzzles, cyclic group, generator, order, Lagrange theorem, safe prime, RFC 3526, CDH, DDH, discrete logarithm problem, baby step giant step, Shanks, Pollard rho, Pohlig-Hellman, index calculus, number field sieve, Logjam, small subgroup attack, public key validation, Raccoon, man in the middle, Station to Station, safety number, ElGamal, homomorphic encryption, nonce reuse, forward secrecy, ephemeral, HKDF, TLS 1.3, X25519, ML-KEM',
    summary='groups and safe primes, the exchange, CDH and DDH, DLP attacks, Pohlig-Hellman and validation, MITM, ElGamal, forward secrecy and HKDF.',
    keywords=['Diffie-Hellman', 'discrete log', 'safe prime', 'baby step giant step', 'Pohlig-Hellman', 'man in the middle', 'ElGamal', 'forward secrecy', 'HKDF', 'Logjam'],
    recap='<p>Two public numbers make one private key. The group must be large and prime order, the values must be checked, the exchange must be signed, and the secrets must be thrown away after use.</p>',
    added='2026-11-14')
