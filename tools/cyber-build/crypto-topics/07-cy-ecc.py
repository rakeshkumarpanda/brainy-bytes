# Cryptography 2.4: elliptic curve cryptography. Checked against Hankerson, Menezes and Vanstone, Guide to Elliptic
# Curve Cryptography, Washington, Elliptic Curves (2nd edition), Paar and Pelzl, Understanding Cryptography (the toy curve
# y^2 = x^3 + 2x + 2 mod 17), SEC 2 (secp256k1), FIPS 186-5, RFC 6979, RFC 7748 and RFC 8032 (test vectors checked with
# the cryptography package), Biehl, Meyer and Mueller (2000), and Bernstein and Lange, SafeCurves.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-ecc')
K = Kit()

K.code('ec_points', r'''
# The points of a small elliptic curve y^2 = x^3 + 2x + 2 over the field of 17 elements
p, a, b = 17, 2, 2
print("discriminant 4a^3 + 27b^2 mod p =", (4 * a ** 3 + 27 * b ** 2) % p, "(must not be 0)")

points = []
for x in range(p):
    right = (x ** 3 + a * x + b) % p
    for y in range(p):
        if (y * y) % p == right:
            points.append((x, y))
print("points:", points)
print("count with the point at infinity:", len(points) + 1)

# Hasse's theorem: |#E - (p + 1)| <= 2 sqrt(p)
count = len(points) + 1
print("Hasse bound:", p + 1, "+/-", round(2 * p ** 0.5, 2), "| holds:", abs(count - (p + 1)) <= 2 * p ** 0.5)

# Fast count with Euler's criterion: right side is a square when right^((p-1)/2) = 1
fast = 1                                   # the point at infinity
for x in range(p):
    right = (x ** 3 + a * x + b) % p
    if right == 0:
        fast = fast + 1
    elif pow(right, (p - 1) // 2, p) == 1:
        fast = fast + 2                    # y and -y
print("count by Euler's criterion:", fast)
''', long=True)

K.code('ec_arith', r'''
# Point addition, doubling and scalar multiplication on y^2 = x^3 + 2x + 2 mod 17
p, a, b = 17, 2, 2
O = None                                   # the point at infinity, the "zero" of the group

def on_curve(P):
    if P is O:
        return True
    x, y = P
    return (y * y - (x ** 3 + a * x + b)) % p == 0

def add(P, Q):
    if P is O:
        return Q
    if Q is O:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return O                           # P + (-P) = O
    if P == Q:
        lam = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p   # slope of the tangent
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, p) % p          # slope of the chord
    x3 = (lam * lam - x1 - x2) % p
    y3 = (lam * (x1 - x3) - y1) % p
    return (x3, y3)

def multiply(k, P):                        # double and add, reading k from the top bit
    R = O
    for bit in bin(k)[2:]:
        R = add(R, R)
        if bit == "1":
            R = add(R, P)
    return R

G = (5, 1)
print("G on curve:", on_curve(G))
print("G + G =", add(G, G), " (5,1) + (6,3) =", add(G, (6, 3)))

row = []
for k in range(1, 20):
    row.append(multiply(k, G))
print("kG for k = 1..19:", row)
print("19G is the point at infinity, so G has order 19:", multiply(19, G) is O)
print("associative check (G + 2G) + 3G == G + (2G + 3G):",
      add(add(G, multiply(2, G)), multiply(3, G)) == add(G, add(multiply(2, G), multiply(3, G))))
print("13G =", multiply(13, G), "and 13 mod 19 shows the cycle: 32G =", multiply(32, G))
''', long=True)

K.code('ecdh_toy', r'''
# ECDH: Diffie-Hellman with points. First on the toy curve, then on secp256k1 (Bitcoin's curve).
import secrets

def add(P, Q, p, a):                       # works on any curve y^2 = x^3 + ax + b mod p
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None                        # the point at infinity
    if P == Q:
        lam = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, p) % p
    x3 = (lam * lam - x1 - x2) % p
    return (x3, (lam * (x1 - x3) - y1) % p)

def multiply(k, P, p, a):                  # double and add
    R = None
    for bit in bin(k)[2:]:
        R = add(R, R, p, a)
        if bit == "1":
            R = add(R, P, p, a)
    return R

# Toy curve y^2 = x^3 + 2x + 2 mod 17, G = (5, 1) of order 19
G = (5, 1)
alice, bob = 3, 10
A = multiply(alice, G, 17, 2)
B = multiply(bob, G, 17, 2)
print("toy: A =", A, " B =", B, " Alice gets", multiply(alice, B, 17, 2), " Bob gets", multiply(bob, A, 17, 2))

# secp256k1: y^2 = x^3 + 7
p = 2 ** 256 - 2 ** 32 - 977
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141     # prime order of G
print("G on the curve:", (G[1] ** 2 - G[0] ** 3 - 7) % p == 0, "| n*G = infinity:", multiply(n, G, p, 0) is None)

a_secret = secrets.randbelow(n - 1) + 1
b_secret = secrets.randbelow(n - 1) + 1
A = multiply(a_secret, G, p, 0)
B = multiply(b_secret, G, p, 0)
print("256 bit ECDH, same shared point:", multiply(a_secret, B, p, 0) == multiply(b_secret, A, p, 0))
print("a public key is 33 bytes (compressed). RSA needs 384 bytes for the same 128 bit strength.")
''', long=True)

K.code('ec_compress', r'''
# Point compression: store x and one bit for y, then rebuild y with a modular square root
p = 2 ** 256 - 2 ** 32 - 977               # secp256k1. p mod 4 = 3, so square roots are one power
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
print("p mod 4 =", p % 4)

def compress(P):
    x, y = P
    prefix = b"\x03" if y % 2 == 1 else b"\x02"      # 02 for even y, 03 for odd y
    return prefix + x.to_bytes(32, "big")

def decompress(data):
    x = int.from_bytes(data[1:], "big")
    right = (x ** 3 + 7) % p
    y = pow(right, (p + 1) // 4, p)        # a square root of right, because p = 3 mod 4
    if y * y % p != right:
        raise ValueError("x is not on the curve")
    if y % 2 != data[0] % 2:
        y = p - y                          # pick the root with the right parity
    return (x, y)

c = compress(G)
print("compressed G:", c.hex()[:20] + "...", len(c), "bytes instead of 65")
print("rebuilt correctly:", decompress(c) == G)
try:
    decompress(b"\x02" + (5).to_bytes(32, "big"))
except ValueError as error:
    print("x = 5:", error)
''')

K.code('ecdsa_toy', r'''
# ECDSA on secp256k1 written out in full, and how one reused nonce gives away the private key
import hashlib
import secrets

p = 2 ** 256 - 2 ** 32 - 977
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

def add(P, Q):
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    if P == Q:
        lam = 3 * x1 * x1 * pow(2 * y1, -1, p) % p        # a = 0 on this curve
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, p) % p
    x3 = (lam * lam - x1 - x2) % p
    return (x3, (lam * (x1 - x3) - y1) % p)

def multiply(k, P):
    R = None
    for bit in bin(k)[2:]:
        R = add(R, R)
        if bit == "1":
            R = add(R, P)
    return R

def h(message):
    return int.from_bytes(hashlib.sha256(message).digest(), "big")

def sign(d, message, k=None):
    if k is None:
        k = secrets.randbelow(n - 1) + 1   # the nonce: secret, random, NEVER reused
    r = multiply(k, G)[0] % n
    s = pow(k, -1, n) * (h(message) + r * d) % n
    return r, s

def verify(Q, message, r, s):
    if not (0 < r < n and 0 < s < n):
        return False
    w = pow(s, -1, n)
    X = add(multiply(h(message) * w % n, G), multiply(r * w % n, Q))
    return X is not None and X[0] % n == r

d = secrets.randbelow(n - 1) + 1           # private key
Q = multiply(d, G)                         # public key
r, s = sign(d, b"send 1 BTC to Asha")
print("valid:", verify(Q, b"send 1 BTC to Asha", r, s))
print("changed message valid:", verify(Q, b"send 9 BTC to Asha", r, s))

# The PlayStation 3 mistake: the same k for two messages
k = secrets.randbelow(n - 1) + 1
m1, m2 = b"game update 1.0", b"game update 2.0"
r1, s1 = sign(d, m1, k)
r2, s2 = sign(d, m2, k)
print("same r in both signatures:", r1 == r2)
k_found = (h(m1) - h(m2)) * pow(s1 - s2, -1, n) % n
d_found = (s1 * k_found - h(m1)) * pow(r1, -1, n) % n
print("private key recovered:", d_found == d)
''', long=True)

K.code('ec_invalid', r'''
# Invalid curve attack: a server that skips the "is this point on my curve?" check leaks its secret
p, a, b = 17, 2, 2                         # the real curve y^2 = x^3 + 2x + 2, G = (5, 1) of order 19

def add(P, Q):                             # note: the formulas never use b
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    if P == Q:
        lam = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, p) % p
    x3 = (lam * lam - x1 - x2) % p
    return (x3, (lam * (x1 - x3) - y1) % p)

def multiply(k, P):
    R = None
    for i in range(k):
        R = add(R, P)
    return R

def order(P):
    k, R = 1, P
    while R is not None:
        R = add(R, P)
        k = k + 1
    return k

def on_curve(P):
    x, y = P
    return (y * y - x ** 3 - a * x - b) % p == 0

server_secret = 13                         # the attacker does not know this

def careless_server(P):                    # returns d * P without checking P
    return multiply(server_secret, P)

# The attacker searches other curves y^2 = x^3 + 2x + b2 for points of small order
found = {}
for b2 in range(p):
    for x in range(p):
        for y in range(p):
            if (y * y - x ** 3 - a * x - b2) % p == 0 and b2 != b:
                r = order((x, y))
                if r in (2, 3, 5) and r not in found:
                    found[r] = (x, y)
print("small order points on other curves:", found)

remainders = {}
for r, P in found.items():
    reply = careless_server(P)
    for k in range(r):                     # only r possibilities, try them all
        if multiply(k, P) == reply:
            remainders[r] = k
print("secret mod 2, 3, 5:", remainders)

x = next(v for v in range(30) if all(v % r == k for r, k in remainders.items()))
print("CRT gives the secret mod 30:", x, "| real secret:", server_secret)
print("the fix, checking the point first: on_curve =", [on_curve(P) for P in found.values()])
''', long=True)

K.code('x25519_ed25519', r'''
# X25519 key exchange and Ed25519 signatures, checked against the RFC test vectors (pip install cryptography)
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature

raw = serialization.Encoding.Raw
pub_raw = serialization.PublicFormat.Raw

# RFC 7748, section 6.1
alice = X25519PrivateKey.from_private_bytes(bytes.fromhex("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a"))
bob_public = X25519PublicKey.from_public_bytes(bytes.fromhex("de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f"))
print("Alice's public key matches RFC 7748:",
      alice.public_key().public_bytes(raw, pub_raw).hex() == "8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a")
shared = alice.exchange(bob_public)
print("shared secret matches RFC 7748:", shared.hex() == "4a5d9d5ba4ce2de1728e3bf480350f25e07e21c947d19e3376f09b3c1e161742")

# Fresh keys, the normal way
a, b = X25519PrivateKey.generate(), X25519PrivateKey.generate()
print("fresh X25519 exchange agrees:", a.exchange(b.public_key()) == b.exchange(a.public_key()), "| key size: 32 bytes")

# RFC 8032, Ed25519 test 1 (empty message)
signer = Ed25519PrivateKey.from_private_bytes(bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"))
signature = signer.sign(b"")
print("Ed25519 signature matches RFC 8032:", signature.hex().startswith("e5564300c360ac72") and signature.hex().endswith("438e7a100b"))
print("signing twice gives the same signature (deterministic nonce):", signer.sign(b"") == signature)

key = Ed25519PrivateKey.generate()
sig = key.sign(b"firmware v3.1")
key.public_key().verify(sig, b"firmware v3.1")
print("verified,", len(sig), "byte signature")
try:
    key.public_key().verify(sig, b"firmware v3.2")
except InvalidSignature:
    print("changed firmware rejected")
''')

K.lesson('idea', 'Why elliptic curves', f'''
<h3>The smaller rucksack</h3>
<p>Two mountain guides walk the same route. One carries a rucksack of 30 kilos, the other one of 3. In both there is everything needed for a night outdoors. The first uses a wool blanket and a cast iron pot. The second uses things that somebody thought about for a long time.</p>
<p>RSA with 3,072 bits and an elliptic curve with 256 bits are equally strong. The one key has 384 bytes, the other 32. On a phone, in a chip card, in a thousand connections a second, you notice the difference.</p>
{wwh('<b>Elliptic curve cryptography</b> (ECC) does Diffie-Hellman, signatures and encryption in the group of points of an elliptic curve over a finite field, where the <b>elliptic curve discrete log problem</b> (ECDLP) is hard.',
     'It gives the same security as RSA or finite field Diffie-Hellman with keys about 12 times smaller and much faster private key operations.',
     'Points are added with simple formulas. A private key is a number d, the public key is the point Q = dG. Finding d from Q is the ECDLP, which takes about &radic;n steps for a group of size n.')}
{src('Koblitz, Elliptic Curve Cryptosystems (1987), Miller, Use of Elliptic Curves in Cryptography (CRYPTO 1985), Hankerson, Menezes and Vanstone, Guide to Elliptic Curve Cryptography, Washington, Elliptic Curves: Number Theory and Cryptography, SEC 2, FIPS 186-5, RFC 6979, RFC 7748, RFC 8032, Bernstein and Lange, SafeCurves.')}
{table(['Security level', 'Symmetric key', 'RSA or DH modulus', 'Elliptic curve'], [
    ['112 bits', '3DES (retired)', '2048 bits', '224 bits'],
    ['128 bits', 'AES-128', '3072 bits', '256 bits (P-256, Curve25519, secp256k1)'],
    ['192 bits', 'AES-192', '7680 bits', '384 bits (P-384)'],
    ['256 bits', 'AES-256', '15360 bits', '512 or 521 bits (P-521)']])}
<h3>Read down the last two columns</h3>
<p>In the first row the rucksack is 9 times as heavy. In the last it is 30 times. The stronger the protection has to be, the more the difference grows. The reason is that a clever method exists for the wheel with the big primes, the one with the terrible formula. For the curves nobody knows one like it. There one has to work with the postcards from the last chapter, and they only help up to the root.</p>
<p>So double the security you want, and you have the size of the curve. 128 times two is 256.</p>
<h3>What is new and what is not</h3>
<p>Nothing changes about the plan. Two people agree on something in public. One walks a number of steps on a path, tells the other where they are standing, and nobody can tell how many steps it was. Only the path is a different one. Until now it led round a wheel. Now it leads across a field of dots.</p>
''', kw=['elliptic curve cryptography', 'ECC', 'Koblitz', 'Miller', 'ECDLP', 'key size', 'Suite B', 'secp256k1', 'Curve25519'])

K.lesson('curves', 'Elliptic curves over a finite field', f'''
<h3>A chessboard with 18 stones</h3>
<p>Imagine a board with 17 by 17 squares. Somebody has laid 18 stones on it. At first sight they lie at random. If you look for longer, you notice that they come in pairs, always one above and one below, as if there were a mirror in the middle.</p>
<p>There is a rule behind it: a stone lies wherever the equation y squared equals x to the third plus 2x plus 2 works out, on a wheel with 17 places. This is an elliptic curve. It has nothing to do with an ellipse, and on this board there is nothing curved about it either.</p>
{wwh('An <b>elliptic curve</b> over F<sub>p</sub> is the set of (x, y) with y<sup>2</sup> &equiv; x<sup>3</sup> + ax + b (mod p), together with the <b>point at infinity</b> O, where 4a<sup>3</sup> + 27b<sup>2</sup> &#8802; 0 (mod p).',
     'These points, with the addition rule of the next lesson, form a group whose discrete log problem is hard. Standard curves fix p, a, b, a base point G and its order n.',
     'For each x, compute the right side and check if it is a square mod p (Euler’s criterion). Each square gives two points (x, y) and (x, p &minus; y), and a zero gives one.')}
{viz('cycurve')}
<h3>Check one stone yourself</h3>
<p>Take x equal to 5. 5 to the third is 125, plus 10, plus 2 is 137. 8 times 17 is 136, so 1 is left. Which numbers squared give 1? 1 does, and 16 does, since 256 is 15 times 17 and 1. So there are stones on (5, 1) and (5, 16). One above, one below.</p>
<p>Now x equal to 1: 1 plus 2 plus 2 is 5. No number squared gives 5 on this wheel. So this column is empty.</p>
<p>The animation goes through all 17 columns and finds 18 stones. One more is added that lies nowhere, O. It is the zero, and you will see at once what it is needed for. 19 altogether.</p>
{run('ec_points')}
{fxs(fx('Short Weierstrass form', 'E: y<sup>2</sup> = x<sup>3</sup> + ax + b, with 4a<sup>3</sup> + 27b<sup>2</sup> &ne; 0', 'Toy curve: a = 2, b = 2, p = 17, discriminant term 4 &middot; 8 + 27 &middot; 4 = 140 &equiv; 4.', key=True),
     fx('Hasse’s theorem', '|#E(F<sub>p</sub>) &minus; (p + 1)| &le; 2&radic;p', 'p = 17: between 18 &minus; 8.25 and 18 + 8.25, and the toy curve has 19.', key=True),
     fx('Cofactor', '#E = h &middot; n, with n the prime order of G', 'P-256 and secp256k1 have h = 1. Curve25519 has h = 8, which needs care.'))}
<h3>How many stones are there</h3>
<p>With 17 columns between 10 and 26, says a law, and 19 is in between. With a real curve it is a number with 77 digits, and nobody lays stones. All the same one has to know the number exactly. If it consists of small factors, there is the suitcase with three wheels again. 19 is a prime. That is why this toy example is a good one.</p>
{table(['Curve', 'Equation and field', 'Where it is used'], [
    ['P-256 (secp256r1)', 'y<sup>2</sup> = x<sup>3</sup> &minus; 3x + b, p = 2<sup>256</sup> &minus; 2<sup>224</sup> + 2<sup>192</sup> + 2<sup>96</sup> &minus; 1', 'TLS certificates, smart cards, passkeys (WebAuthn)'],
    ['secp256k1', 'y<sup>2</sup> = x<sup>3</sup> + 7, p = 2<sup>256</sup> &minus; 2<sup>32</sup> &minus; 977', 'Bitcoin, Ethereum'],
    ['Curve25519', 'y<sup>2</sup> = x<sup>3</sup> + 486662x<sup>2</sup> + x, p = 2<sup>255</sup> &minus; 19 (Montgomery form)', 'X25519 in TLS, SSH, Signal, WireGuard'],
    ['Edwards25519', 'the same curve in twisted Edwards form', 'Ed25519 signatures in SSH, Git, Tor']])}
<p>These four names you will come across again and again. The first is in your bank card, the second in every Bitcoin wallet, and the third in almost every connection your browser makes.</p>
''', kw=['elliptic curve', 'Weierstrass', 'finite field', 'point at infinity', 'Hasse theorem', 'Schoof', 'cofactor', 'P-256', 'secp256k1', 'Curve25519'])

K.lesson('add', 'Adding points: the group law', f'''
<h3>A billiard table with strange cushions</h3>
<p>You lay a ruler against two stones and draw a line. The line hits exactly one third stone. From there you go straight to the mirror image. This is where you put your finger: it is the sum of the first two.</p>
<p>This is the rule for adding, and at first it seems made up out of thin air. But it works like ordinary adding. The order does not matter. There is a zero. For every stone there is one that undoes it. And it works on a board with 17 squares just as well as on one with a number of squares that nobody can write down.</p>
{viz('cyecadd')}
<h3>Follow the line</h3>
<p>In the animation there is a line from (5, 1) to (6, 3). One to the right, two up, so the slope is 2. If it runs off the board at the top, it comes in again at the bottom, as in an old computer game. The third stone it hits is (10, 11). Mirrored: (10, 6). So this is the sum.</p>
<p>If both stones are the same, then a ruler has nothing to lie against. Then one takes the direction in which the curve is running at this place. The second tip shows it: (5, 1) plus itself is (6, 3).</p>
<p>And in the third tip you add a stone and its mirror image. The line goes straight up and hits nothing. This is what O was invented for. Something plus its opposite is zero.</p>
{steps('Worked example: 2G for G = (5, 1) on y<sup>2</sup> = x<sup>3</sup> + 2x + 2 mod 17', [
    'Tangent slope: 3 &middot; 5<sup>2</sup> + 2 = 77 &equiv; 9 (mod 17).',
    '2y<sub>1</sub> = 2, and 2<sup>&minus;1</sup> mod 17 = 9 because 2 &times; 9 = 18 &equiv; 1.',
    '&lambda; = 9 &times; 9 = 81 &equiv; 13.',
    'x<sub>3</sub> = 13<sup>2</sup> &minus; 5 &minus; 5 = 159 &equiv; 6.',
    'y<sub>3</sub> = 13 &times; (5 &minus; 6) &minus; 1 = &minus;14 &equiv; 3. So 2G = (6, 3).'])}
{run('ec_arith')}
<h3>Nineteen stops</h3>
<p>In the third line of the output the first stone was added again and again. (5, 1), (6, 3), (10, 6), (3, 1), (9, 16) and so on. Eighteen different stones, and then None, zero. Each was visited once. The bus stops everywhere, since 19 is a prime.</p>
<p>Now look at the order. Is there anything about it that you could predict? After (3, 1) comes (9, 16), then (16, 13), then (0, 6). It jumps. This is exactly what one wanted.</p>
{fxs(fx('Chord (P &ne; Q)', '&lambda; = (y<sub>2</sub> &minus; y<sub>1</sub>) / (x<sub>2</sub> &minus; x<sub>1</sub>) mod p', '(5, 1) + (6, 3): &lambda; = 2 / 1 = 2.', key=True),
     fx('Tangent (P = Q)', '&lambda; = (3x<sub>1</sub><sup>2</sup> + a) / (2y<sub>1</sub>) mod p', '2 &middot; (5, 1): &lambda; = 77 &middot; 2<sup>&minus;1</sup> &equiv; 9 &middot; 9 = 81 &equiv; 13 (mod 17).', key=True),
     fx('New point', 'x<sub>3</sub> = &lambda;<sup>2</sup> &minus; x<sub>1</sub> &minus; x<sub>2</sub>, y<sub>3</sub> = &lambda;(x<sub>1</sub> &minus; x<sub>3</sub>) &minus; y<sub>1</sub>', '(5, 1) + (6, 3) = (10, 6). 2 &middot; (5, 1) = (6, 3).', key=True),
     fx('Group rules', 'P + O = P, P + (&minus;P) = O with &minus;(x, y) = (x, &minus;y), P + Q = Q + P, (P + Q) + R = P + (Q + R)', 'The points form an abelian group. On the toy curve it has 19 elements, so it is cyclic and every point except O generates it.'))}
''', kw=['point addition', 'point doubling', 'chord and tangent', 'group law', 'slope lambda', 'associativity', 'abelian group'])

K.lesson('scalar', 'Scalar multiplication and the ECDLP', f'''
<h3>How many hops was the frog</h3>
<p>A frog sits on (5, 1). It hops, always in the same way, and in the end it sits on (7, 11). How many hops? You have seen the list, you can count: ten. Without the list you would have to hop yourself.</p>
{wwh('<b>Scalar multiplication</b>: kG = G + G + ... + G (k times). The <b>ECDLP</b>: given G and Q = kG, find k.',
     'A private key is a random k from 1 to n &minus; 1 and the public key is Q = kG. ECDH and ECDSA are secure only while the ECDLP is hard.',
     'Double and add: R = O, then for each bit of k from the top, R = 2R, and if the bit is 1, R = R + G. Constant time code uses the Montgomery ladder, which does one doubling and one addition for every bit.')}
{viz('cyecdh')}
<h3>The handshake with stones</h3>
<p>Alice thinks of 3 and hops to (10, 6). Bob thinks of 10 and hops to (7, 11). Both shout out where they are sitting. Then Alice takes Bob&rsquo;s stone and makes 3 hops with it. Bob takes Alice&rsquo;s and makes 10. Both sit on (13, 10).</p>
<p>30 hops, and since after 19 it begins again from the front, that is 11. It is the same as with the shepherds. 3 times 10 is 10 times 3.</p>
{run('ecdh_toy')}
<h3>Folding helps here too</h3>
<p>With real numbers nobody hops one by one. One doubles: 1, 2, 4, 8 hops, and adds on where one is missing. For a number with 77 digits that is 256 doublings and about 128 additions. Your phone does it in less than a thousandth of a second. The way back would take longer than the universe has existed.</p>
{fxs(fx('Double and add cost', 'about log<sub>2</sub> k doublings and (log<sub>2</sub> k) / 2 additions', '256 bit k: about 256 doublings and 128 additions.', key=True),
     fx('Pollard rho on ECDLP', 'about &radic;(&pi;n / 4) group operations (using the &plusmn;P symmetry)', 'n &asymp; 2<sup>256</sup>: about 2<sup>128</sup>. This is why a 256 bit curve gives 128 bit security.', key=True),
     fx('ECDH', 'A = aG, B = bG, shared S = aB = bA = abG', 'Toy curve: a = 3, b = 10, S = 30G = 11G = (13, 10). Use the x coordinate of S, through HKDF.', key=True))}
<h3>A stone in 33 bytes</h3>
{run('ec_compress')}
<p>A stone has two numbers, x and y. But in each column there are only two, one above and one below. So it is enough to say x and &ldquo;the odd one&rdquo; or &ldquo;the even one&rdquo;. 33 bytes instead of 65. In the output the other one is worked out again: &ldquo;rebuilt correctly&rdquo;. And for x equal to 5 on this curve there is no stone at all, the column is empty, and the program says so instead of inventing one.</p>
{note('A public key Q = (x, y) can be stored as 33 bytes: a prefix 02 or 03 for the parity of y, then x. The receiver rebuilds y with a square root mod p. This is the compressed format used by Bitcoin and TLS.', 'tip')}
''', kw=['scalar multiplication', 'double and add', 'ECDLP', 'Pollard rho', 'ECDH', 'Montgomery ladder', 'point compression', 'public key'])

K.lesson('x25519', 'X25519: Diffie-Hellman done safely', f'''
<h3>The plug that only goes in one way</h3>
<p>There are plugs that you can put in the wrong way round, and then there is a bang. Then somebody designed one that only fits one way. Since then nobody has to be careful any more.</p>
<p>With the curves there were a lot of ways of getting things wrong. Forgetting to check whether the stone is on the board at all. A program that takes longer for a one. A stone with a tiny circle. For years there were instructions for how to avoid all that. Then in 2006 somebody chose a curve on which these mistakes are not possible in the first place.</p>
{wwh('<b>X25519</b> is elliptic curve Diffie-Hellman on Curve25519 using only x coordinates. Keys and shared secrets are 32 bytes.',
     'It is fast, constant time by design, accepts any 32 byte public value safely, and avoids the invalid curve and timing bugs that hit many ECDH implementations.',
     'Clamp the 32 byte secret, run the Montgomery ladder on the received x coordinate, output the x coordinate of the result. Then feed the shared secret to HKDF.')}
{local('x25519_ed25519', 'It needs the cryptography package: python3 -m pip install cryptography.')}
<h3>Three habits that are built in</h3>
<p>Every row of 32 bytes is accepted as a key. There is no wrong one, so nobody can forget the check. The calculation always takes the same number of steps, 255, whatever the secret looks like. And in the secret a few bits are always set in the same way, so that a stone from a small circle has no effect.</p>
<p>The first two lines of the output compare with the example in the official document. &ldquo;True&rdquo; twice. Whoever builds something themselves should always look for such examples first.</p>
{fxs(fx('Curve25519', 'y<sup>2</sup> = x<sup>3</sup> + 486662x<sup>2</sup> + x over F<sub>p</sub>, p = 2<sup>255</sup> &minus; 19', 'Order 8 &middot; &ell;, with &ell; = 2<sup>252</sup> + 27742317777372353535851937790883648493 prime.', key=True),
     fx('Clamping', 'k[0] &amp;= 248, k[31] &amp;= 127, k[31] |= 64', 'Clear the 3 low bits (multiple of the cofactor 8), clear bit 255, set bit 254.'))}
<h3>What this teaches us about good design</h3>
<p>One can write in a manual: &ldquo;Attention, always check first!&rdquo; Then some will do it and others will not. Or one builds the thing in such a way that there is nothing to check. The second costs more thought once and saves everybody the trouble for ever. If you design something that others will use, ask yourself with every warning in your manual: could I build it so that this sentence becomes unnecessary?</p>
''', kw=['X25519', 'Curve25519', 'Bernstein', 'Montgomery ladder', 'clamping', 'cofactor', 'RFC 7748', 'WireGuard', 'TLS 1.3'])

K.lesson('ecdsa', 'ECDSA signatures and the nonce rule', f'''
<h3>Two equations with two unknowns</h3>
<p>Somebody tells you: &ldquo;Three apples and a pear cost 5 euros.&rdquo; From this you cannot tell what an apple costs. Then they say: &ldquo;And two apples and a pear cost 4.&rdquo; Now you know everything. An apple costs 1, a pear 2.</p>
<p>With this signature it is similar. In every signature there is one equation with two unknown numbers: the secret key and a number that was thought up for this one time. One equation, two unknowns, safe. But woe to anyone who uses the same number for a second signature.</p>
{wwh('<b>ECDSA</b>: sign with nonce k: r = (kG).x mod n, s = k<sup>&minus;1</sup>(H(m) + r d) mod n. Verify: u<sub>1</sub> = H(m) s<sup>&minus;1</sup>, u<sub>2</sub> = r s<sup>&minus;1</sup>, accept if (u<sub>1</sub>G + u<sub>2</sub>Q).x mod n = r.',
     'It is the most widely deployed elliptic curve signature: TLS certificates, passkeys, Bitcoin before Taproot, code signing and smart cards.',
     'Correctness: u<sub>1</sub>G + u<sub>2</sub>Q = s<sup>&minus;1</sup>(H + r d)G = kG, so its x coordinate is r. The nonce k must be secret, uniform and never reused.')}
{run('ecdsa_toy')}
<h3>The last two lines</h3>
<p>First everything is fine. The signature is valid, with a changed message it is not. Then the same one time number is used for two messages. You recognise it from the outside: &ldquo;same r in both signatures: True&rdquo;. The first half is identical, for everybody to see. Two equations, two unknowns, school arithmetic, and there stands the private key.</p>
<p>In 2010 this happened to a well known games console. For every signature the same number had been used, for years. Afterwards anybody could sign programs in the name of the manufacturer.</p>
{fxs(fx('Sign', 'r = (kG)<sub>x</sub> mod n, s = k<sup>&minus;1</sup>(h + r d) mod n', 'Toy curve, n = 19, d = 7, h = 10, k = 3: r = 10, s = 13 &middot; 80 mod 19 = 14.', key=True),
     fx('Verify', 'w = s<sup>&minus;1</sup>, X = (h w)G + (r w)Q, accept if X<sub>x</sub> mod n = r', 'Uses only public values: G, Q, h, r, s.', key=True),
     fx('Nonce reuse', 'k = (h<sub>1</sub> &minus; h<sub>2</sub>) / (s<sub>1</sub> &minus; s<sub>2</sub>), d = (s<sub>1</sub>k &minus; h<sub>1</sub>) / r mod n', 'Same r in two signatures is the giveaway. Toy: k = 5 / 8 &equiv; 3, d = 32 / 10 &equiv; 7 (mod 19).', key=True),
     fx('Malleability', 'if (r, s) is valid, so is (r, n &minus; s)', 'Bitcoin requires the low s value to stop transaction ID changes.'))}
<h3>Do it by hand</h3>
<p>In the small example the two hashes are different and the r is the same. You subtract one equation from the other. The unknown key falls out, and only the one time number remains: 5 divided by 8 on the wheel with 19 is 3. You put it into the first equation and get 7. That was the secret key. Two lines.</p>
<h3>Even a little is too much</h3>
<p>It does not have to be exactly the same number. If the first few bits are always zero, because somebody was saving on chance, then after a few hundred signatures that is enough. So today one does not roll the dice at all. One calculates the number from the key and the message. A different message, a different number, and no die that could be broken.</p>
{note('Never write your own nonce generator. Use a library that implements RFC 6979 or the hedged variant, or use Ed25519, which is deterministic by design.', 'warn')}
''', kw=['ECDSA', 'nonce', 'nonce reuse', 'PlayStation 3', 'fail0verflow', 'RFC 6979', 'deterministic nonce', 'Minerva', 'TPM-Fail', 'lattice attack', 'signature malleability'])

K.lesson('eddsa', 'Schnorr signatures and Ed25519', f'''
<h3>The same dish with fewer steps</h3>
<p>A cook has a recipe with 14 steps, and at step 9 it regularly goes wrong. Another cooks the same dish in 8 steps, and the ninth does not exist.</p>
<p>The simpler signature had been there earlier. But its inventor had it patented in 1989, and so people built one that was different enough. That was the one from the last lesson. When the patent ran out in 2008, everybody went back to the simpler one.</p>
{wwh('A <b>Schnorr signature</b> is (R, s) with R = kG and s = k + H(R, Q, m) d. <b>Ed25519</b> is a Schnorr signature on Edwards25519 with k = H(prefix, m), so it is deterministic.',
     'It removes the nonce reuse disaster of ECDSA, is faster, has a simpler security proof, and supports aggregation for multi signatures.',
     'Verify by checking sG = R + H(R, Q, m) Q. If k were reused for two messages, the same algebra as ECDSA would expose d, so the deterministic nonce matters.')}
{fxs(fx('Schnorr', 'R = kG, e = H(R &#8214; Q &#8214; m), s = k + e d mod n, verify sG = R + eQ', 'Linear in d, which makes proofs and multi signatures simple.', key=True),
     fx('Ed25519 nonce', 'r = H(prefix &#8214; m) mod &ell;', 'prefix is the second half of SHA-512 of the secret seed. Same message, same signature.', key=True))}
<h3>Look at the two formulas</h3>
<p>Before: divide by the one time number, and multiply inside the bracket. Now: only one multiplication and one addition. s is k plus e times d. No dividing, no additional place at which something can go wrong.</p>
<p>And where does the one time number come from? From a fingerprint of a second secret and the message. Nobody rolls dice. If you sign the same thing twice, the same thing comes out twice. In the program of the last but one lesson there was a line about this: &ldquo;signing twice gives the same signature: True&rdquo;.</p>
{table(['Feature', 'ECDSA (P-256)', 'Ed25519'], [
    ['Nonce', 'Random, or RFC 6979 deterministic', 'Deterministic by design'],
    ['Formula', 's = k<sup>&minus;1</sup>(h + rd), needs an inverse', 's = k + e d, no inverse'],
    ['Public key, signature', '33 or 65 bytes, about 70 bytes (DER)', '32 bytes, 64 bytes'],
    ['Malleability', '(r, n &minus; s) also valid', 'Strict checks make it non malleable'],
    ['Standard', 'FIPS 186-5, X9.62', 'RFC 8032, FIPS 186-5']])}
<p>If you create a new key for your server today, you will probably type ed25519 without thinking about it. You now know what it means: this curve in its other form, and the short recipe.</p>
''', kw=['Schnorr signature', 'Ed25519', 'EdDSA', 'twisted Edwards', 'RFC 8032', 'deterministic', 'Taproot', 'multi signature', 'patent'])

K.lesson('attacks', 'Attacks on careless ECC and on curve choice', f'''
<h3>The customs officer who only looks at the stamp</h3>
<p>At a border post an official checks whether there is a stamp in the passport. There is one. He does not look at which country it is from. For years nobody notices. Then somebody comes with a stamp from a country that does not exist.</p>
{safe('The invalid curve demo runs on a toy curve inside the program. Testing a real server for this flaw needs the owner’s written permission.')}
{run('ec_invalid')}
<h3>A stone from another board</h3>
<p>In the formulas for adding one thing is missing, and it is easy to overlook: the last number of the equation, the b, does not appear. If somebody hands you a stone that does not lie on your board but on a neighbouring one with a different b, then you happily go on calculating. You calculate on their board. And they have chosen one with tiny circles.</p>
<p>The program shows what that gives away. One stone tells the secret in rows of 2: 1. One in rows of 3: 1. One in rows of 5: 3. Then comes the jar of sweets, and there stands 13. The real secret is 13.</p>
<p>In the last line is the remedy. Before calculating, one puts x and y into the equation and sees whether it is right. Three times False, three times rejected. It is one line. It had been missing in well known libraries.</p>
{attack([
    ['Sends a point from another curve with small order (invalid curve attack)', 'Check the point is on the curve and not O, or use X25519'],
    ['Sends a small order point on a curve with a cofactor', 'Multiply by the cofactor or clamp the key, check the result is not O'],
    ['Collects two ECDSA signatures with the same nonce', 'RFC 6979 deterministic nonces, or Ed25519'],
    ['Measures timing or power during scalar multiplication', 'Constant time ladder, blinding the scalar'],
    ['Pushes a weak or backdoored curve or generator', 'Use vetted curves (P-256, Curve25519) and fixed generators, check certificate curve parameters'],
    ['Records traffic for a future quantum computer', 'Hybrid key exchange with ML-KEM now']])}
<h3>Who chose the numbers</h3>
{scene('Dual EC DRBG', '<p>In 2006 NIST published SP 800-90 with four random number generators. One, Dual EC DRBG, used two elliptic curve points P and Q. In 2007 Dan Shumow and Niels Ferguson of Microsoft showed that whoever knew a number e with P = eQ could predict all future output from a small sample. In 2013 documents leaked by Edward Snowden suggested the NSA had pushed the standard, and Reuters reported that RSA Security had been paid 10 million US dollars to make it the default in its BSAFE library. NIST withdrew the generator in 2014. The lesson for designers: constants in a standard should be explainable, and "nothing up my sleeve" numbers like the digits of &pi; are preferred.</p>')}
<p>This story concerns something you cannot check with any program. In a standard there were two stones, and no one explained where they came from. Whoever had chosen them could have known a relationship between them that nobody else sees. It was said out loud in 2007. In 2013 it was in the newspapers.</p>
<p>Since then people ask of every number in a standard: why this one? A good answer is boring. &ldquo;It is the smallest that fulfils the conditions.&rdquo; Or: &ldquo;These are the digits of pi.&rdquo; If the answer is &ldquo;It is just like that&rdquo;, be careful.</p>
''', kw=['invalid curve attack', 'small subgroup', 'twist', 'MOV attack', 'anomalous curve', 'Dual EC DRBG', 'backdoor', 'CurveBall', 'CVE-2020-0601', 'SafeCurves', 'side channel'])

K.lesson('versus', 'Elliptic curves compared', f'''
<h3>What do I put on</h3>
<p>For the garden rubber boots, for the wedding the black shoes, for the mountain the heavy ones. Nobody has only one pair, and nobody asks which is the best one.</p>
{versus('Picking a curve and scheme', ['', 'X25519', 'Ed25519', 'ECDSA P-256', 'secp256k1', 'RSA-3072'], [
    ['Job', 'Key exchange', 'Signatures', 'Signatures (and ECDH)', 'Signatures (Bitcoin)', 'Signatures and key transport'],
    ['Security', '128 bit', '128 bit', '128 bit', '128 bit', '128 bit'],
    ['Public key', '32 bytes', '32 bytes', '33 or 65 bytes', '33 bytes', '384 bytes'],
    ['Misuse risk', 'Low: any input is safe', 'Low: deterministic nonce', 'Nonce and point checks needed', 'Nonce and point checks needed', 'Padding needed'],
    ['Standards', 'RFC 7748, TLS 1.3', 'RFC 8032, FIPS 186-5', 'FIPS 186-5, X9.62', 'SEC 2', 'FIPS 186-5, PKCS #1'],
    ['Quantum safe', 'No', 'No', 'No', 'No', 'No']],
    'Use X25519 for key exchange and Ed25519 for signatures unless a rule requires P-256. Plan hybrids with ML-KEM and ML-DSA for the quantum transition.')}
<h3>Two sentences are enough</h3>
<p>To agree on something: X25519. To sign: Ed25519. Whoever has to follow official rules takes P-256, and then has to be careful in two places, the one time number and the check whether the stone lies on the board. The Bitcoin curve belongs in Bitcoin.</p>
<p>And look at the last row. No, five times. All five fall in the same year, if it ever comes. The chapter after the next is about this.</p>
''', kw=['comparison', 'X25519', 'Ed25519', 'P-256', 'secp256k1', 'Ed448', 'P-384', 'quantum', 'Roetteler'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The doodle on a napkin</h3>
<p>One can draw an elliptic curve on a napkin and show somebody how two points give a third. It takes a minute, and children like it. On the same napkin there would be room for a question to which nobody has the answer: is there a shortcut for counting the hops? Whoever finds one will be famous and will have a very unpleasant week.</p>
{ladder(
    '<p>An elliptic curve key pair is a secret number and a public point. Turning the number into the point is fast. Going back is extremely hard, and keys are much shorter than RSA keys for the same safety.</p>',
    '<p>Check points, count points with Euler’s criterion, add and double with the chord and tangent formulas, multiply by double and add, run ECDH, sign and verify ECDSA on a toy curve, and recover a key from a reused nonce.</p>',
    '<p>Hasse’s theorem and Schoof’s algorithm, projective, Jacobian and Edwards coordinates, the Montgomery ladder, cofactors and clamping, MOV and anomalous curve attacks, invalid curve and twist attacks, Schnorr proofs in the random oracle model, and RFC 6979.</p>',
    '<p>Pairings (Weil and Tate) and pairing friendly curves (BLS12-381) for BLS signatures and zk-SNARKs, lattice (hidden number problem) attacks on biased nonces, verified implementations (Fiat Cryptography), Shor resource estimates for ECDLP, and isogeny based cryptography after the SIKE break.</p>')}
{grow('Explain that an ECC key is a number and a point, and why the keys are short.',
      'Compute point additions, ECDH and ECDSA by hand, and spot nonce and point validation mistakes.',
      'Analyse curve security, pairings, lattice nonce attacks and post quantum isogeny research.')}
''', kw=['beginner', 'expert', 'Schoof', 'projective coordinates', 'pairing', 'BLS12-381', 'hidden number problem', 'Fiat Cryptography', 'isogeny'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What small keys are worth</h3>
<p>One example. A company has 2 million small sensors that report once an hour over a radio link. With RSA key and signature it is about 770 bytes extra per report, with the curve about 100. 670 bytes less, times 24, times 365, times 2 million: almost 12 terabytes a year. At 0.40 euros per megabyte for this kind of radio, that would be 4.7 million euros. In truth nobody would pay that. They would simply have left out the signature.</p>
<p>So small keys do not only save money. They are the reason why some things are protected at all.</p>
<h3>A second example: the woodcarvers of Essaouira</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Essaouira in Morocco workshops make boxes from thuja wood, with inlays of lemon wood and mother of pearl. For some years there had been cheap copies from a factory. Hassan Ouazzani, whose boxes are sold in Paris and Osaka, wanted something with which a buyer can check whether a box is genuine.</p>
<p>His niece Salma had studied in Rabat. She made a key pair, Ed25519. The public key was printed on a card and on the website. For every box she signed a line: number, type of wood, date. The signature is 64 bytes long. As a pattern of dots it was as large as a thumbnail, and Hassan inlaid it in the bottom of the box, in lemon wood, 22 by 22 little squares. With RSA the pattern would have been bigger than the bottom of the box. They had tried it out.</p>
<p>For half a year they sold with it. Then a dealer in Osaka wrote. He had two boxes with the same number, and both were declared genuine.</p>
<p>Hassan was beside himself. Salma sat down with the two photographs. The signature was in fact right in both cases. Nobody had forged it. Somebody had bought a genuine box, copied the bottom square by square, and glued it under 40 others.</p>
<p>&ldquo;So it is worthless&rdquo;, said Hassan. She thought about it for two days. &ldquo;No&rdquo;, she said then. &ldquo;It says that somebody with our key has signed this number. That is still right. It just does not say that this is the box.&rdquo;</p>
<p>They added something that cannot be copied. In every piece of thuja root the grain is different. She photographed the lid from above, took a fingerprint of the picture, and put a few features in the signed line: &ldquo;Knot, 31 millimetres from the left edge, shaped like a bean.&rdquo; Now a buyer could compare the line with the lid.</p>
<p>The dealer in Osaka sent the second box back to its sender. He kept the first, turned over, in his shop window, so that people could see the bottom.</p>
<h3>A wrong belief: the signature is valid, so the thing is genuine</h3>
<p>This was the mistake with the boxes, and it is made with programs, documents and tickets as well.</p>
<p>A signature binds a key to a row of characters. Not more. It does not say whether the row of characters is true. It does not say whether the thing in front of you is what the row is about. And it does not say if the key was still in the right hands.</p>
<p>So with every signature ask: what exactly is signed here? If the number is signed and not the wood, then you know something about the number.</p>
<h3>What you should take with you</h3>
<p>The same rucksack in small. Stones on a board, in pairs, and a line through two gives the third. Nobody can tell from the stone how many hops it was. A good plug only goes in one way. Two equations with the same one time number give away the key. Check whether the stone lies on your board. And ask of every number in a standard where it comes from.</p>
<p>Something for today: draw a squared field with 17 columns and find the stones for x equal to 0 to 4 yourself. In the output you can check them. Three columns are empty. If you get this right, you have calculated on the same kind of curve that your phone uses.</p>
{recap([
    '<b>Curve</b>: y<sup>2</sup> = x<sup>3</sup> + ax + b over F<sub>p</sub> plus O, with 4a<sup>3</sup> + 27b<sup>2</sup> &ne; 0. Hasse: |#E &minus; (p + 1)| &le; 2&radic;p. Toy curve mod 17 has 19 points.',
    '<b>Addition</b>: chord slope (y<sub>2</sub> &minus; y<sub>1</sub>)/(x<sub>2</sub> &minus; x<sub>1</sub>), tangent slope (3x<sup>2</sup> + a)/(2y). x<sub>3</sub> = &lambda;<sup>2</sup> &minus; x<sub>1</sub> &minus; x<sub>2</sub>, y<sub>3</sub> = &lambda;(x<sub>1</sub> &minus; x<sub>3</sub>) &minus; y<sub>1</sub>.',
    '<b>Scalar multiplication</b> by double and add or the Montgomery ladder. <b>ECDLP</b>: best attack Pollard rho, about &radic;n, so 256 bit curves give 128 bit security.',
    '<b>ECDH</b>: S = aB = bA = abG. <b>X25519</b>: x only ladder, clamping, any input safe, RFC 7748.',
    '<b>ECDSA</b>: r = (kG)<sub>x</sub>, s = k<sup>&minus;1</sup>(h + rd). Reused k gives d (PS3, 2010). Use RFC 6979.',
    '<b>Ed25519</b>: Schnorr on Edwards25519 with a deterministic nonce, 32 byte keys, 64 byte signatures.',
    '<b>Attacks</b>: invalid curve points, small subgroups, biased nonces, side channels, weak or unexplained curves (Dual EC DRBG, CurveBall).',
    'All of RSA, DH and ECC fall to Shor’s algorithm. Hybrids with ML-KEM and ML-DSA are the way forward.'],
    'Step 3 of this section turns to applied cryptography: certificates, PKI and TLS 1.3, then post quantum standards, then secret sharing, zero knowledge and homomorphic encryption.')}
{files('Three tasks: count the points of a curve, add two points, and scalar multiplication by double and add.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why are elliptic curve keys shorter than RSA keys for the same security?', ['Curves are newer', 'The best attack on good curves is generic (about &radic;n), with no sub exponential shortcut', 'They use AES inside', 'They are less secure'], 1, 'No number field sieve.', 'Index calculus and the NFS do not apply, so 256 bits give about 128 bit security.')
K.quiz('e', 'In ECC, the public key is', ['A prime number', 'A point Q = dG', 'The curve equation', 'A hash'], 1, 'Number times point.', 'The private key d is a number, and the public key is the point dG.')
K.quiz('e', 'What plays the role of zero for point addition?', ['(0, 0)', 'The point at infinity O', 'G', 'p'], 1, 'Vertical lines.', 'P + O = P, and P + (&minus;P) = O.')
K.quiz('e', 'What is &minus;P for P = (5, 1) on a curve mod 17?', ['(5, &minus;1) = (5, 16)', '(&minus;5, 1)', '(12, 16)', '(1, 5)'], 0, 'Mirror in the x axis.', '&minus;(x, y) = (x, &minus;y), and &minus;1 &equiv; 16 (mod 17).')
K.quiz('m', 'Which formula gives the slope for doubling a point?', ['(y<sub>2</sub> &minus; y<sub>1</sub>)/(x<sub>2</sub> &minus; x<sub>1</sub>)', '(3x<sup>2</sup> + a)/(2y)', 'x<sup>3</sup> + ax + b', '2y/x'], 1, 'Tangent.', 'Differentiate y<sup>2</sup> = x<sup>3</sup> + ax + b: 2y y&prime; = 3x<sup>2</sup> + a.')
K.quiz('m', 'Hasse’s theorem says the number of points on E over F<sub>p</sub> is', ['Exactly p', 'Within 2&radic;p of p + 1', 'Always prime', 'About p<sup>2</sup>'], 1, 'Close to p + 1.', '|#E &minus; (p + 1)| &le; 2&radic;p.')
K.quiz('m', 'Scalar multiplication kG for a 256 bit k uses', ['k additions', 'About 256 doublings and 128 additions (double and add)', 'One multiplication', 'A hash'], 1, 'Like square and multiply.', 'Double at each bit, add G on 1 bits.')
K.quiz('m', 'Why does X25519 clamp the secret key?', ['To make it shorter', 'To make it a multiple of the cofactor 8 and fix its top bit, defusing small subgroup points and timing differences', 'To encrypt it', 'For compression'], 1, 'Cofactor 8.', 'Clearing the 3 low bits kills small order components, and a fixed top bit gives a constant ladder length.')
K.quiz('m', 'What makes Ed25519 immune to the nonce reuse disaster of careless ECDSA?', ['Bigger keys', 'Its nonce is a hash of a secret prefix and the message', 'It has no nonce', 'It uses RSA'], 1, 'Deterministic.', 'The same message always gives the same nonce, and different messages give unrelated nonces.')
K.quiz('h', 'Two ECDSA signatures share the same r. What follows?', ['Nothing', 'The same nonce k was used, and the private key can be computed', 'The messages were equal', 'The curve is weak'], 1, 'r = (kG)<sub>x</sub>.', 'k = (h<sub>1</sub> &minus; h<sub>2</sub>)/(s<sub>1</sub> &minus; s<sub>2</sub>), then d = (s k &minus; h)/r mod n.')
K.quiz('h', 'The invalid curve attack works because', ['The curve is singular', 'The addition formulas do not use b, so points from other curves are processed without error', 'AES is weak', 'n is not prime'], 1, 'Check the point.', 'Points on other curves with small order leak the secret modulo small numbers.')
K.quiz('h', 'If (r, s) is a valid ECDSA signature, which other pair is also valid?', ['(s, r)', '(r, n &minus; s)', '(n &minus; r, s)', '(r, 2s)'], 1, 'Negate k.', 'Using &minus;k gives the point &minus;kG with the same x coordinate and s replaced by n &minus; s.')
K.quiz('h', 'What was Dual EC DRBG?', ['A curve for Bitcoin', 'A NIST random number generator whose constants allowed whoever knew a secret relation to predict its output', 'A signature scheme', 'A TLS cipher suite'], 1, 'P = eQ.', 'Shumow and Ferguson showed the trapdoor in 2007, and NIST withdrew it in 2014.')
K.quiz('x', 'In the style of a Berkeley CS 276 question: why do pairings make supersingular curves weak for ECDLP (the MOV attack)?', ['They do not', 'A pairing maps the ECDLP to a discrete log in a small extension field F<sub>p<sup>k</sup></sub>, where index calculus applies', 'They reveal the cofactor', 'They compress points'], 1, 'Embedding degree.', 'For supersingular curves the embedding degree k is at most 6 (at most 2 over prime fields with p &gt; 3), so the finite field log is sub exponential.')
K.quiz('x', 'In the style of a Stanford CS 255 exam: in ECDSA verification, why does u<sub>1</sub>G + u<sub>2</sub>Q equal kG?', ['It does not', 'u<sub>1</sub>G + u<sub>2</sub>Q = s<sup>&minus;1</sup>(h + r d)G and s<sup>&minus;1</sup>(h + rd) = k mod n', 'Because Q = G', 'Because r = s'], 1, 'Substitute Q = dG.', 's = k<sup>&minus;1</sup>(h + rd) so s<sup>&minus;1</sup>(h + rd) = k.')

K.calc('e', 'On y<sup>2</sup> = x<sup>3</sup> + 2x + 2 mod 17, compute the right side at x = 5.', '1', '125 + 10 + 2.', ['137 = 8 &times; 17 + 1.', 'So y<sup>2</sup> = 1, and y = 1 or 16.', eq('x<sup>3</sup> + 2x + 2 &equiv; 1')], check=(5 ** 3 + 2 * 5 + 2) % 17)
K.calc('e', 'How many points, including O, does y<sup>2</sup> = x<sup>3</sup> + 2x + 2 mod 17 have?', '19', 'Count squares, add one for O.', ['18 grid points come in 9 mirror pairs.', 'Add the point at infinity.', eq('#E = 19')], check=1 + sum(1 for x in range(17) for y in range(17) if (y * y - x ** 3 - 2 * x - 2) % 17 == 0))
K.calc('e', 'For G = (5, 1) mod 17, what is the y coordinate of &minus;G?', '16', 'Negate y mod 17.', ['&minus;1 mod 17.', '= 16.', eq('&minus;G = (5, 16)')], check=-1 % 17)
K.calc('m', 'Doubling G = (5, 1) on the toy curve (a = 2, p = 17): what is &lambda;?', '13', '(3x<sup>2</sup> + a)(2y)<sup>&minus;1</sup>.', ['3 &middot; 25 + 2 = 77 &equiv; 9, 2<sup>&minus;1</sup> = 9.', '9 &times; 9 = 81 &equiv; 13.', eq('&lambda; = 13')], check=(3 * 25 + 2) * pow(2, -1, 17) % 17)
K.calc('m', 'With &lambda; = 13, what is the x coordinate of 2G for G = (5, 1) mod 17?', '6', '&lambda;<sup>2</sup> &minus; 2x<sub>1</sub>.', ['169 &minus; 10 = 159.', '159 = 9 &times; 17 + 6.', eq('x<sub>3</sub> = 6')], check=(13 * 13 - 10) % 17)
K.calc('m', 'Add (5, 1) + (6, 3) mod 17. What is the x coordinate of the sum?', '10', '&lambda; = (3 &minus; 1)/(6 &minus; 5) = 2.', ['&lambda;<sup>2</sup> = 4.', '4 &minus; 5 &minus; 6 = &minus;7 &equiv; 10.', eq('x<sub>3</sub> = 10')], check=(2 * 2 - 5 - 6) % 17)
K.calc('m', 'ECDH on the toy curve with order n = 19: a = 3, b = 10. The shared point is kG for which k between 1 and 18?', '11', 'ab mod n.', ['3 &times; 10 = 30.', '30 mod 19 = 11.', eq('S = 11G = (13, 10)')], check=30 % 19)
K.calc('m', 'By Hasse’s theorem, what is the largest possible number of points on a curve over F<sub>17</sub>? Round down.', '26', 'p + 1 + 2&radic;p.', ['2&radic;17 &asymp; 8.25.', '18 + 8.25 = 26.25.', eq('#E &le; 26')], check=int(18 + 2 * 17 ** 0.5))
K.calc('h', 'Pollard rho on a curve with a 256 bit prime order takes about 2<sup>k</sup> steps. What is k?', '128', '&radic;n.', ['&radic;(2<sup>256</sup>) = 2<sup>128</sup>.', 'Constant factors change this by under one bit.', eq('k = 128')], check=128)
K.calc('h', 'Toy ECDSA, n = 19, d = 7, h = 10, k = 3, kG = (10, 6). What is s?', '14', 's = k<sup>&minus;1</sup>(h + rd) mod n with r = 10.', ['3<sup>&minus;1</sup> mod 19 = 13, h + rd = 80 &equiv; 4.', '13 &times; 4 = 52 &equiv; 14.', eq('s = 14')], check=pow(3, -1, 19) * ((10 + 10 * 7) % 19) % 19)
K.calc('h', 'How many bytes is a compressed point on a 256 bit curve?', '33', 'One prefix byte plus x.', ['x takes 32 bytes.', 'The prefix 02 or 03 holds the parity of y.', eq('1 + 32 = 33')], check=1 + 32)
K.calc('x', 'In the style of an IIT Delhi exam: two toy ECDSA signatures (n = 19) share r = 10, with h<sub>1</sub> = 10, s<sub>1</sub> = 14, h<sub>2</sub> = 5, s<sub>2</sub> = 6. Recover the nonce k.', '3', 'k = (h<sub>1</sub> &minus; h<sub>2</sub>)(s<sub>1</sub> &minus; s<sub>2</sub>)<sup>&minus;1</sup>.', ['h<sub>1</sub> &minus; h<sub>2</sub> = 5, s<sub>1</sub> &minus; s<sub>2</sub> = 8, 8<sup>&minus;1</sup> mod 19 = 12.', '5 &times; 12 = 60 &equiv; 3.', eq('k = 3')], check=5 * pow(8, -1, 19) % 19)
K.calc('x', 'Continue: with k = 3, r = 10, s<sub>1</sub> = 14, h<sub>1</sub> = 10 and n = 19, recover the private key d.', '7', 'd = (s<sub>1</sub>k &minus; h<sub>1</sub>) r<sup>&minus;1</sup>.', ['14 &times; 3 &minus; 10 = 32 &equiv; 13, 10<sup>&minus;1</sup> mod 19 = 2.', '13 &times; 2 = 26 &equiv; 7.', eq('d = 7')], check=(14 * 3 - 10) * pow(10, -1, 19) % 19)

K.assign('count_points', 'e', 'Count the points of a curve',
         '<p>Write <code>count_points(p, a, b)</code> that returns the number of points on y<sup>2</sup> = x<sup>3</sup> + ax + b mod p, including the point at infinity. Trying every (x, y) is fine for small p.</p>',
         '''
def count_points(p, a, b):
    # your code here
    pass
''', [('count_points(17, 2, 2)', 19), ('count_points(61, 0, 7)', 1 + sum(1 for x in range(61) for y in range(61) if (y * y - x ** 3 - 7) % 61 == 0)), ('count_points(5, 1, 1)', 9)],
         '''
def count_points(p, a, b):
    count = 1
    for x in range(p):
        for y in range(p):
            if (y * y - (x ** 3 + a * x + b)) % p == 0:
                count = count + 1
    return count
''', 'Start at 1 for the point at infinity, then add 1 for every (x, y) that satisfies the equation mod p.', '<p>A faster version loops over x only and uses Euler’s criterion to decide whether the right side is a square, adding 2 for a non zero square and 1 for zero.</p>')
K.assign('ec_add', 'm', 'Add two points',
         '<p>Write <code>ec_add(P, Q, p, a)</code> for points given as tuples (x, y), with None for the point at infinity. Handle P = O, Q = O, Q = &minus;P, doubling and the general case. Return a tuple or None.</p>',
         '''
def ec_add(P, Q, p, a):
    # your code here
    pass
''', [('ec_add((5, 1), (6, 3), 17, 2) == (10, 6)', True), ('ec_add((5, 1), (5, 1), 17, 2) == (6, 3)', True), ('ec_add((5, 1), (5, 16), 17, 2) is None', True), ('ec_add(None, (5, 1), 17, 2) == (5, 1)', True)],
         '''
def ec_add(P, Q, p, a):
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    if P == Q:
        lam = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, p) % p
    x3 = (lam * lam - x1 - x2) % p
    y3 = (lam * (x1 - x3) - y1) % p
    return (x3, y3)
''', 'Deal with None first, then the vertical line case, then pick the tangent or chord slope and apply the two formulas.', '<p>The vertical line check must come before the doubling branch, so that a point with y = 0 doubles to O instead of dividing by zero.</p>')
K.assign('ec_multiply', 'm', 'Double and add',
         '<p>Write <code>ec_multiply(k, P, p, a)</code> that returns kP by double and add over the bits of k. You may include your own point addition inside. kP for k = 0 is None.</p>',
         '''
def ec_multiply(k, P, p, a):
    # your code here
    pass
''', [('ec_multiply(2, (5, 1), 17, 2) == (6, 3)', True), ('ec_multiply(11, (5, 1), 17, 2) == (13, 10)', True), ('ec_multiply(19, (5, 1), 17, 2) is None', True), ('ec_multiply(0, (5, 1), 17, 2) is None', True), ('ec_multiply(32, (5, 1), 17, 2) == (16, 4)', True)],
         '''
def ec_multiply(k, P, p, a):
    def add(P, Q):
        if P is None:
            return Q
        if Q is None:
            return P
        x1, y1 = P
        x2, y2 = Q
        if x1 == x2 and (y1 + y2) % p == 0:
            return None
        if P == Q:
            lam = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p
        else:
            lam = (y2 - y1) * pow(x2 - x1, -1, p) % p
        x3 = (lam * lam - x1 - x2) % p
        return (x3, (lam * (x1 - x3) - y1) % p)
    R = None
    for bit in bin(k)[2:]:
        R = add(R, R)
        if bit == "1":
            R = add(R, P)
    return R
''', 'Start with R = None. For each bit of bin(k)[2:], set R = R + R, and add P when the bit is "1".', '<p>Because G has order 19 on the toy curve, 32G = 13G = (16, 4), the same point the chapter program prints.</p>')

K.must('Curve', 'y<sup>2</sup> = x<sup>3</sup> + ax + b mod p plus O, 4a<sup>3</sup> + 27b<sup>2</sup> &ne; 0. Hasse |#E &minus; (p + 1)| &le; 2&radic;p.')
K.must('Add', '&lambda; = (y<sub>2</sub> &minus; y<sub>1</sub>)/(x<sub>2</sub> &minus; x<sub>1</sub>) or (3x<sup>2</sup> + a)/2y. x<sub>3</sub> = &lambda;<sup>2</sup> &minus; x<sub>1</sub> &minus; x<sub>2</sub>, y<sub>3</sub> = &lambda;(x<sub>1</sub> &minus; x<sub>3</sub>) &minus; y<sub>1</sub>.')
K.must('ECDLP and ECDH', 'Q = dG. Rho &asymp; &radic;n, 256 bit = 128 bit security. S = abG. X25519: ladder, clamping, RFC 7748.')
K.must('ECDSA', 'r = (kG)<sub>x</sub>, s = k<sup>&minus;1</sup>(h + rd). Reused k: k = &Delta;h/&Delta;s, d = (sk &minus; h)/r. RFC 6979.')
K.must('Ed25519', 'Schnorr s = k + e d, k = H(prefix, m). 32 byte keys, 64 byte signatures. RFC 8032.')
K.must('Attacks', 'Invalid curve and small subgroup points, biased nonces, timing, MOV and anomalous curves, Dual EC DRBG, CurveBall.')

T = K.topic(
    slug='cy-ecc', topic='cy-ecc', step=(2, 'Public key cryptography and its maths', 'cy-c2', 'The number theory behind public keys, then RSA, Diffie-Hellman and elliptic curves, each with its proofs and its attacks.', 'Advanced'),
    title='Elliptic curve cryptography: ECDH, X25519, ECDSA and Ed25519', short='Elliptic curves', badge='2.4', minutes=90,
    lead='Elliptic curves from the ground up: curves over finite fields and Hasse’s theorem, the chord and tangent group law with worked numbers, scalar multiplication and the ECDLP, ECDH and point compression, X25519, ECDSA with the nonce reuse attack, Schnorr and Ed25519, invalid curve and other attacks, Dual EC DRBG, and how to choose a curve.',
    desc='elliptic curve cryptography, ECC, Koblitz, Miller, Weierstrass, finite field, point at infinity, Hasse theorem, Schoof, cofactor, point addition, doubling, group law, scalar multiplication, double and add, Montgomery ladder, ECDLP, Pollard rho, ECDH, point compression, secp256k1, P-256, Curve25519, X25519, clamping, ECDSA, nonce reuse, PlayStation 3, RFC 6979, Minerva, Schnorr, Ed25519, EdDSA, Taproot, invalid curve attack, MOV, Dual EC DRBG, CurveBall',
    summary='curves over F_p, the group law, scalar multiplication and ECDLP, ECDH and X25519, ECDSA and its nonce, Ed25519, attacks and curve choice.',
    keywords=['elliptic curve', 'point addition', 'ECDLP', 'ECDH', 'X25519', 'ECDSA', 'nonce reuse', 'Ed25519', 'invalid curve', 'secp256k1'],
    recap='<p>A number times a point is easy, the reverse is hard. Short keys, but every detail counts: check points, never repeat a nonce, use constant time code and vetted curves.</p>',
    added='2026-11-14')
