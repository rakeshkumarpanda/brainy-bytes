# Cryptography 1.3: hash functions, MACs and password storage. Checked against FIPS 180-4 (SHA-2 and its padding),
# FIPS 202 (SHA-3), RFC 2104 and RFC 4231 (HMAC and its test vectors), RFC 6962 (Merkle trees in Certificate
# Transparency), RFC 9106 (Argon2), RFC 8018 (PBKDF2), the OWASP Password Storage Cheat Sheet, Wang et al. (2005) on
# MD5, Stevens et al. (2017, SHAttered) and Leurent and Peyrin (2020) on SHA-1, and Duong and Rizzo (2009) on the
# Flickr length extension.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-hashing')
K = Kit()

K.code('hash_props', r'''
# Collisions and preimages on SHORT hashes, to see the 2^(n/2) and 2^n rules in action
import hashlib

def short_hash(text, bits):              # keep only the first bits of SHA-256
    full = int(hashlib.sha256(text.encode()).hexdigest(), 16)
    return full >> (256 - bits)

# Collision: any two different messages with the same 24 bit hash
seen = {}
i = 0
while True:
    msg = "text " + str(i)
    h = short_hash(msg, 24)
    if h in seen:
        print("24 bit collision after", i + 1, "tries:", repr(seen[h]), "and", repr(msg))
        break
    seen[h] = msg
    i = i + 1
print("birthday rule predicts about", round(1.1774 * 2 ** 12), "tries")

# Preimage: a message whose 16 bit hash equals a GIVEN target
target = short_hash("hello", 16)
j = 0
while short_hash("guess " + str(j), 16) != target:
    j = j + 1
print("16 bit preimage after", j + 1, "tries, the rule predicts about", 2 ** 16)
print("single runs vary a lot: the rules give the average over many runs")
''', long=True)

K.code('length_extension', r'''
# The length extension attack on SHA-256(secret + message), with SHA-256 written out in full
import hashlib
import struct

K = []
H0 = []

def is_prime(n):
    for d in range(2, int(n ** 0.5) + 1):
        if n % d == 0:
            return False
    return True

def frac_bits(x):                        # first 32 bits of the fractional part
    return int((x - int(x)) * 2 ** 32)

n = 2
while len(K) < 64:                       # constants from square and cube roots of primes (FIPS 180-4)
    if is_prime(n):
        if len(H0) < 8:
            H0.append(frac_bits(n ** 0.5))
        K.append(frac_bits(n ** (1 / 3)))
    n = n + 1

def rotr(x, r):
    return ((x >> r) | (x << (32 - r))) & 0xFFFFFFFF

def compress(state, block):              # one 64 byte block updates the 8 word state
    w = list(struct.unpack(">16I", block))
    for i in range(16, 64):
        s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3)
        s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10)
        w.append((w[i - 16] + s0 + w[i - 7] + s1) & 0xFFFFFFFF)
    a, b, c, d, e, f, g, h = state
    for i in range(64):
        t1 = (h + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) & 0xFFFFFFFF
        t2 = ((rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) & 0xFFFFFFFF
        h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
    return [(x + y) & 0xFFFFFFFF for x, y in zip(state, [a, b, c, d, e, f, g, h])]

def padding(length):                     # 0x80, zeros, then the length in bits as 8 bytes
    zeros = (55 - length) % 64
    return b"\x80" + b"\x00" * zeros + struct.pack(">Q", length * 8)

def sha256(data, state=None, done=0):
    if state is None:
        state = H0
    data = data + padding(done + len(data))
    for i in range(0, len(data), 64):
        state = compress(state, data[i:i + 64])
    return b"".join(struct.pack(">I", x) for x in state)

print("our SHA-256 matches hashlib:", sha256(b"abc").hex() == hashlib.sha256(b"abc").hexdigest())

# The server signs with SHA-256(secret + message). The attacker sees message and tag, never the secret.
secret = b"k3y-only-server-knows"
message = b"user=riya&role=reader"
tag = hashlib.sha256(secret + message).digest()

guess = 21                               # the attacker tries secret lengths until one works
glue = padding(guess + len(message))
extra = b"&role=admin"
state = list(struct.unpack(">8I", tag))  # the tag IS the internal state after the last block
forged_tag = sha256(extra, state, guess + len(message) + len(glue))
forged_message = message + glue + extra

print("forged message:", forged_message)
print("server accepts the forged tag:", hashlib.sha256(secret + forged_message).digest() == forged_tag)
''', long=True)

K.code('hmac_demo', r'''
# HMAC built by hand, compared with Python's hmac module
import hashlib
import hmac

def my_hmac(key, message):
    if len(key) > 64:
        key = hashlib.sha256(key).digest()       # long keys are hashed first
    key = key + bytes(64 - len(key))             # pad to the 64 byte block size
    inner_key = bytes(b ^ 0x36 for b in key)     # ipad
    outer_key = bytes(b ^ 0x5C for b in key)     # opad
    inner = hashlib.sha256(inner_key + message).digest()
    return hashlib.sha256(outer_key + inner).hexdigest()

key = b"shared secret"
msg = b"PAY RIYA 100"
print("by hand :", my_hmac(key, msg))
print("library :", hmac.new(key, msg, hashlib.sha256).hexdigest())

# RFC 4231 test case 2
print("RFC 4231:", my_hmac(b"Jefe", b"what do ya want for nothing?"))

# The receiver checks a tag in constant time
received = hmac.new(key, msg, hashlib.sha256).hexdigest()
print("genuine :", hmac.compare_digest(received, my_hmac(key, msg)))
print("changed :", hmac.compare_digest(received, my_hmac(key, b"PAY RIYA 900")))
''', long=True)

K.code('passwords', r'''
# Storing passwords: why fast hashes fail, and the right way with a salt and a slow function
import hashlib
import hmac
import os
import time

# 1. A leaked table of unsalted MD5 hashes, and a dictionary attack
leaked = {"riya": hashlib.md5(b"sunshine").hexdigest(), "amit": hashlib.md5(b"Tr0ub4dor&3").hexdigest()}
wordlist = ["123456", "password", "qwerty", "sunshine", "iloveyou"]
for user in leaked:
    for word in wordlist:
        if hashlib.md5(word.encode()).hexdigest() == leaked[user]:
            print(user, "cracked:", word)

# 2. The right way: a random salt per user and a slow, memory hard function
def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1)   # OWASP suggests n=2**17
    return salt, digest

def check_password(password, salt, digest):
    test = hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1)
    return hmac.compare_digest(test, digest)

salt, digest = hash_password("sunshine")
print("right password:", check_password("sunshine", salt, digest))
print("wrong password:", check_password("Sunshine", salt, digest))

salt2, digest2 = hash_password("sunshine")
print("two users with the same password get the same hash:", digest == digest2)

# 3. The cost per guess: PBKDF2-HMAC-SHA256 with OWASP's 600,000 iterations
start = time.perf_counter()
hashlib.pbkdf2_hmac("sha256", b"sunshine", os.urandom(16), 600_000)
print("one PBKDF2 guess took about", round(time.perf_counter() - start, 2), "seconds")
''')

K.code('merkle', r'''
# A Merkle tree: one short root hash commits to a whole list, and a short proof shows one item is in it
import hashlib

def h(data):
    return hashlib.sha256(data).digest()

def build(items):                         # every level of the tree, leaves first (needs 2, 4, 8, ... items)
    level = [h(x.encode()) for x in items]
    levels = [level]
    while len(level) > 1:
        level = [h(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
        levels.append(level)
    return levels

def proof(levels, index):                 # the sibling hash at every level
    path = []
    for level in levels[:-1]:
        sibling = index ^ 1               # the other node of the pair
        path.append((level[sibling], sibling < index))
        index = index // 2
    return path

def verify(item, path, root):
    value = h(item.encode())
    for sibling, sibling_is_left in path:
        if sibling_is_left:
            value = h(sibling + value)
        else:
            value = h(value + sibling)
    return value == root

items = ["riya pays amit 10", "amit pays dev 5", "dev pays riya 7", "riya pays sam 2"]
levels = build(items)
root = levels[-1][0]
print("root:", root.hex()[:32], "...")

p = proof(levels, 2)
print("proof for item 2 has", len(p), "hashes for", len(items), "items")
print("item 2 is in the tree:", verify(items[2], p, root))
print("a changed item fails :", verify("dev pays riya 70", p, root))
''')

K.lesson('idea', 'Hash functions: a fingerprint for any data', f'''
<h3>The jam jar with the paper strip</h3>
<p>Grandmother puts a paper strip over the lid of each jar and writes across it, half on the lid, half on the glass. Not to keep anybody from opening it. You can open it any time. But you cannot do it without her noticing on Sunday.</p>
<p>A hash is such a strip for data. It hides nothing. It does not lock anything. It only says, reliably and in a few characters: this is still the same as it was.</p>
{wwh('A <b>cryptographic hash function</b> H maps any input to a fixed length output (the digest) and is easy to compute but hard to reverse or to collide.',
     'Hashes let you check that data is unchanged, identify files, sign large documents by signing only their hash, and store passwords without storing the passwords.',
     'Compute <code>hashlib.sha256(data).hexdigest()</code>. Security rests on three properties, each with its own brute force cost for an n bit hash: preimage 2<sup>n</sup>, second preimage 2<sup>n</sup>, collision 2<sup>n/2</sup>.')}
{src('FIPS 180-4, FIPS 202, RFC 2104, RFC 4231, RFC 6962, RFC 8018, RFC 9106, the OWASP Password Storage Cheat Sheet, Wang et al. (2005), Stevens et al. (2017), Leurent and Peyrin (2020).')}
<h3>Three questions that sound the same</h3>
<p>&ldquo;Is it hard to cheat?&rdquo; is not one question here but three, and you need to keep them apart, as they are not equally hard.</p>
<p>The first: I give you a fingerprint, find something that fits it. The second: I give you a document, find another with the same fingerprint. The third: find any two that have the same one, you may choose both yourself.</p>
<p>The third is much easier than the other two. You are not tied to anything. It is the difference between &ldquo;Find somebody who has the same birthday as I do&rdquo; and &ldquo;Find any two people in the room with the same birthday&rdquo;.</p>
{table(['Property', 'The attacker must find', 'Brute force cost', 'Needed by'], [
    ['Preimage resistance (one way)', 'Any m with H(m) = a given h', '2<sup>n</sup>', 'Password storage, commitments'],
    ['Second preimage resistance', 'm2 &ne; m1 with H(m2) = H(m1), m1 given', '2<sup>n</sup>', 'File integrity, download checks'],
    ['Collision resistance', 'Any pair m1 &ne; m2 with H(m1) = H(m2)', '2<sup>n/2</sup> (birthday)', 'Digital signatures, certificates']])}
{run('hash_props')}
<h3>Look at the numbers</h3>
<p>So that it does not take a lifetime, the program uses very short fingerprints. With 24 bits it finds two texts with the same one after 4,461 attempts. 24 bits are 16.7 million possibilities. The root of that is 4,096. So it did not take millions of attempts but thousands.</p>
<p>Then it looks for something that fits a given fingerprint, this time with only 16 bits, and needs 76,959 attempts. Fewer bits, and still 17 times the work. That is how big the difference between the third and the first question is.</p>
{note('Collision resistance is the first property to fall, because it only costs 2<sup>n/2</sup>. MD5 and SHA-1 lost collision resistance, but nobody has found a practical preimage attack on either. They are still banned for security use, because signatures need collision resistance.', 'exam')}
<h3>Where it is of importance which one falls</h3>
<p>With MD5 and SHA-1 the third property has fallen, the first has not. So one may not say &ldquo;MD5 can be reversed&rdquo;. But one can make two contracts that have the same fingerprint, have the harmless one signed and show the other. For signatures that is the end.</p>
''', kw=['hash function', 'digest', 'preimage resistance', 'second preimage', 'collision resistance', 'MD5', 'SHA-1', 'SHA-256', 'Flame', 'one way function'])

K.lesson('birthday', 'The birthday paradox and collision maths', f'''
<h3>The school class with 23 children</h3>
<p>The teacher bets that two children in the class have the same birthday. 23 children, 365 days. The class laughs. She wins the bet about every second time.</p>
<p>The mistake in thinking is to look at it from your own point of view. &ldquo;Does anybody have the same birthday as I do?&rdquo; For this there are 22 comparisons. But she did not ask about you. She asked about any two. Child 1 with 22 others, child 2 with 21 others, and so on. Together that is 253 pairs, and with 253 attempts at one in 365 it is no longer a surprise.</p>
{wwh('The <b>birthday paradox</b>: among n random values from N possibilities, a repeat becomes likely once n is around &radic;N.',
     'It sets the real collision security of a hash (half its length in bits) and how many random nonces, IDs or blocks you can use before repeats appear.',
     'P(no repeat) = (1 &minus; 1/N)(1 &minus; 2/N)...(1 &minus; (n&minus;1)/N) &asymp; e<sup>&minus;n(n&minus;1)/2N</sup>. Set it to 1/2 and solve: n &asymp; &radic;(2 N ln 2) &asymp; 1.18 &radic;N.')}
{viz('cybirthday')}
<h3>Boxes that are filled</h3>
<p>The animation throws values into 365 boxes. After 5 the chance of a collision is 2.7 percent. After 10 it is 11.7. After 20 it is already 41.1. And number 26 falls into box 308, in which number 7 is already lying. In the second box you can choose another run. In run 3 it already happens after 8, in run 6 only after 49. A single run says little. The middle is around 23.</p>
{fxs(fx('Exact', 'P(collision) = 1 &minus; &prod;<sub>i=1</sub><sup>n&minus;1</sup> (1 &minus; i/N)', 'For N = 365 and n = 23 this is 0.507.', key=True),
     fx('Approximation', 'P(collision) &asymp; 1 &minus; e<sup>&minus;n<sup>2</sup>/2N</sup> &asymp; n<sup>2</sup>/2N when small', 'Uses 1 &minus; x &asymp; e<sup>&minus;x</sup> for small x.', key=True),
     fx('50% point', 'n<sub>1/2</sub> &asymp; &radic;(2 ln 2 &middot; N) &asymp; 1.1774 &radic;N', 'N = 365: 22.5, so 23 people. N = 2<sup>128</sup>: about 2.2 &times; 10<sup>19</sup> hashes.'),
     fx('Hash collision security', 'n bit hash &rarr; about 2<sup>n/2</sup> work', 'MD5: 2<sup>64</sup> at best (and broken far below). SHA-256: 2<sup>128</sup>.'))}
<h3>A rule of thumb for every day</h3>
<p>Take the root of the number of boxes, and you know when it begins to become dangerous. The root of 365 is 19, times 1.18 is 23. With 128 bits the root is 64 bits. With 256 bits it is 128 bits.</p>
<p>This is why fingerprints are twice as long as one would think. If you want 128 bits of protection against somebody who may choose both texts, you need 256 bits.</p>
<p>You will need this rule in places that have nothing to do with fingerprints. Someone gives every order a random number with eight digits, 100 million possibilities. It sounds like a lot. After about 12,000 orders two will probably be the same.</p>
{deep('Deriving the approximation', '<p>Take logs: ln P(no repeat) = &Sigma;<sub>i&lt;n</sub> ln(1 &minus; i/N) &asymp; &minus;&Sigma; i/N = &minus;n(n &minus; 1)/2N, using ln(1 &minus; x) &asymp; &minus;x when x is small. So P(no repeat) &asymp; e<sup>&minus;n(n&minus;1)/2N</sup>. Setting this to 1/2 gives n(n &minus; 1) = 2N ln 2, so n &asymp; &radic;(2N ln 2). Pollard’s rho method finds hash collisions in about the same number of steps while using almost no memory, by walking x &rarr; H(x) until the path loops.</p>')}
''', kw=['birthday paradox', 'birthday attack', 'collision probability', 'square root of N', '23 people', 'Pollard rho', '2^(n/2)'])

K.lesson('md', 'Inside SHA-256: the Merkle-Damgård chain and length extension', f'''
<h3>The scarf that anyone can continue</h3>
<p>You are knitting a scarf. The pattern of each row depends on the row before and on the wool that is just coming. At the end you hang it up in the shop window. Nobody can see which wool you used in what order.</p>
<p>But the last row is hanging there, with open stitches. Whoever has needles can continue knitting without knowing the beginning. And the scarf then looks as if you had knitted it in one go.</p>
{wwh('<b>Merkle-Damgård</b> builds a hash from a compression function f: H<sub>0</sub> = IV, H<sub>i</sub> = f(H<sub>i&minus;1</sub>, M<sub>i</sub>), and the hash is the last H. <b>Length extension</b>: from H(m) alone, anyone can compute H(m ‖ pad ‖ x).',
     'It explains why SHA(key ‖ message) is not a safe MAC and why HMAC exists. SHA-3 uses a different design, the sponge, which is not vulnerable.',
     'SHA-256 pads with the bit 1, then zeros, then the 64 bit message length, to a multiple of 512 bits. It then runs the compression function on each 512 bit block. The attacker uses the published hash as the state and continues.')}
{viz('cymd')}
<h3>A chain of eight steps</h3>
<p>The animation knits. The message is cut into blocks. The first is mixed with a fixed beginning, the result with the second, and so on. After the last block the state is f440ba44, and exactly this is the fingerprint.</p>
<p>And now somebody comes along who has seen f440ba44. He does not know the secret at the front. He does not need to. He sets his own machine to f440ba44 and adds a block: &ldquo;role=admin&rdquo;. The server calculates everything from the beginning with its secret, passes through f440ba44 on the way, and comes to the same result. It says: genuine.</p>
{run('length_extension')}
<h3>What matters about the output</h3>
<p>The first line is there so that you know that no trick was used: our own SHA-256 gives the same as the one in the library. The last line is the sad one: the server accepts it.</p>
<p>SHA-256 is not broken because of this. It does precisely what it is supposed to. The mistake was made by whoever thought: &ldquo;I put a secret in front of it, and then it is a seal.&rdquo; This is what I would like you to take away from this lesson. A fingerprint and a seal are two different tools, and one cannot be made out of the other by hand.</p>
{fxs(fx('Chain', 'H<sub>0</sub> = IV, H<sub>i</sub> = f(H<sub>i&minus;1</sub>, M<sub>i</sub>), hash = H<sub>t</sub>', 'If f is collision resistant, so is H (Merkle and Damgård, 1989).', key=True),
     fx('SHA-256 padding', 'm ‖ 1 ‖ 0<sup>k</sup> ‖ len<sub>64</sub>, with k the smallest number making the total a multiple of 512 bits', 'In bytes: 0x80, then (55 &minus; L) mod 64 zero bytes, then 8 length bytes.', key=True),
     fx('Length extension', 'H(m ‖ pad(m) ‖ x) = f*(H(m), x)', 'Needs only H(m) and the length of m, never m itself.'))}
{table(['Design', 'Examples', 'Length extension'], [
    ['Merkle-Damgård', 'MD5, SHA-1, SHA-256, SHA-512', 'Vulnerable'],
    ['Truncated Merkle-Damgård', 'SHA-512/256, SHA-384', 'Safe: part of the state is hidden'],
    ['Sponge', 'SHA-3, SHAKE', 'Safe: the capacity part of the state is never output'],
    ['HAIFA and tree modes', 'BLAKE2, BLAKE3', 'Safe by design']])}
<h3>Three ways of closing the stitches</h3>
<p>You can cast off the scarf, that is, knit once more over the end, and this is what the next lesson does. You can show only a part of the last row, that is the second line of the table. Or you can use a different way of knitting, in which a part of the stitches always remains hidden. That is SHA-3.</p>
''', kw=['Merkle-Damgard', 'compression function', 'SHA-256 internals', 'padding', 'length extension', 'Flickr', 'sponge', 'SHA-3', 'BLAKE2', 'SHA-512/256'])

K.lesson('mac', 'Message authentication codes and HMAC', f'''
<h3>The baker&rsquo;s signature under the crust</h3>
<p>Two bakeries deliver to each other. So that nobody slips in foreign loaves, they have agreed on a secret sign. It is cut into the dough before baking, and it depends on the shape of the loaf. Whoever does not know the rule cannot make it. Whoever knows it sees at a glance whether the loaf is genuine and has remained whole.</p>
<p>This is a seal with a shared secret, a MAC.</p>
{wwh('A <b>MAC</b> is a short tag computed from a secret key and a message. <b>HMAC</b> is the standard way to build a MAC from a hash: HMAC(K, m) = H((K0 &oplus; opad) ‖ H((K0 &oplus; ipad) ‖ m)).',
     'Without a MAC, an attacker can change encrypted or plain messages unnoticed. HMAC is simple, fast, proven, and available in every language.',
     'Pad the key to the block size (64 bytes for SHA-256). XOR with ipad (0x36 bytes), hash with the message. XOR the key with opad (0x5c bytes), hash with the inner result. Compare tags with a constant time function.')}
{viz('cyhmac')}
<h3>Twice instead of once</h3>
<p>The animation shows how it is made. The key is filled up to 64 bytes and tinted once, with 36. With this the message goes into the machine. The result goes in a second time, with the key in another shade, 5c.</p>
<p>Why the second time? Because after the first run open stitches would hang there. The second one closes them. Whoever sees the final result does not see the row on which one would have to continue.</p>
<p>Change 100 to 900 in the box. The seal has nothing in common with the old one any more.</p>
{run('hmac_demo')}
<h3>Built by hand and still the same</h3>
<p>The first two lines are the same: ours and that of the library. The third is an example from the official document, so that you can check it. And then the receiver: genuine True, changed False.</p>
<p>Look in the program at how the comparison is done. Not with two equals signs but with a comparison that always takes the same time. You know the reason from the chapter on Python.</p>
{fxs(fx('HMAC', 'HMAC(K, m) = H( (K0 &oplus; opad) ‖ H( (K0 &oplus; ipad) ‖ m ) )', 'ipad = 0x36 repeated, opad = 0x5c repeated, K0 = key padded to the block size.', key=True),
     fx('Forgery chance', 'P(guessing a valid t bit tag) = 2<sup>&minus;t</sup>', 'A full 256 bit HMAC-SHA256 tag: 2<sup>&minus;256</sup>. Even truncated to 128 bits it is safe.'))}
<h3>What a seal does not prove</h3>
<p>If the two bakeries argue about who baked a certain loaf, the sign is of no use. Both know the rule. Each could have been the one. In front of a judge it says only: &ldquo;It was one of us two.&rdquo;</p>
<p>If a third person should be able to see who it was, then you need something that only one person can do and everybody can check. That is a signature, and it comes two chapters further on.</p>
{table(['Tool', 'Proves unchanged', 'Proves who', 'Key'], [
    ['Hash (SHA-256)', 'Only if the hash travels safely', 'No', 'None'],
    ['MAC (HMAC)', 'Yes', 'Only to someone who shares the key', 'Shared secret'],
    ['Digital signature', 'Yes', 'Yes, to anyone', 'Private key signs, public key checks'],
    ['AEAD tag (GCM)', 'Yes, plus encryption', 'Only to key holders', 'Shared secret']])}
''', kw=['MAC', 'message authentication code', 'HMAC', 'ipad', 'opad', 'RFC 2104', 'RFC 4231', 'JWT', 'tag', 'compare_digest', 'integrity'])

K.lesson('passwords', 'Storing passwords: salts and slow hashes', f'''
<h3>The turnstile at the museum</h3>
<p>At the entrance is a turnstile. It takes one second. For you that is nothing. You come once. But if somebody wanted to run through with a million different tickets to see which one fits, it would take them eleven and a half days. With a wide open gate it would take them a minute.</p>
<p>A good password store is a turnstile. It is slow on purpose.</p>
{wwh('Store passwords with a <b>password hashing function</b>: a random <b>salt</b> per user and a deliberately <b>slow</b>, ideally <b>memory hard</b> function such as Argon2id, scrypt, bcrypt or PBKDF2.',
     'Password databases leak. Salting stops one table cracking everyone, and slowness makes each guess cost the attacker real time and money.',
     'On sign up: make a random 16 byte salt, compute the slow hash, store salt and hash. On login: recompute with the stored salt and compare in constant time. Raise the cost settings as computers get faster.')}
{run('passwords')}
<h3>Sunshine</h3>
<p>In the first line the program takes a stolen table with fast fingerprints and a list of words. It calculates the fingerprint of every word and compares. &ldquo;riya cracked: sunshine&rdquo;. Nothing was reversed. It was only tried out, and that is enough, since people do not take random characters but sunshine.</p>
<p>For this reason two things are done. Every person gets a pinch of salt of their own, a random number that is written next to it. It is not secret. It ensures that two people with the same password have different rows, so that whoever wants to try has to begin afresh for each person. And the calculation is repeated 600,000 times. Then one attempt takes 0.09 seconds.</p>
<h3>What this means in days</h3>
{fxs(fx('Attack time', 'time = (number of candidates) / (guesses per second)', 'All 8 letter lower case passwords: 26<sup>8</sup> &asymp; 2.1 &times; 10<sup>11</sup>. At 10<sup>10</sup> MD5 per second: 21 seconds.', key=True),
     fx('Effect of slowness', 'guesses per second &divide; iterations', 'PBKDF2 with 600,000 iterations turns those 21 seconds into about 145 days on the same hardware.', key=True))}
<p>Eight lower case letters are 209 billion possibilities. On a graphics card with 10 billion attempts a second that is 21 seconds. The same card needs 145 days with the slow method. And that per person, because of the salt.</p>
<p>You can also see from this where it ends. If the password is &ldquo;sunshine&rdquo;, it is in the first thousand of every list, and a thousand attempts at 0.09 seconds are a minute and a half. A slow turnstile helps those who are reasonably careful. It does not save the ones with the ticket that everybody has.</p>
{table(['Function', 'Year', 'Strength', 'OWASP setting (checked December 2026)'], [
    ['Argon2id', '2015 (RFC 9106)', 'Memory hard, tunable time and memory', 'm = 19 MiB, t = 2, p = 1'],
    ['scrypt', '2009', 'Memory hard', 'N = 2<sup>17</sup>, r = 8, p = 1'],
    ['bcrypt', '1999', 'Slow, uses only 4 KB, input limited to 72 bytes', 'cost 10 or more'],
    ['PBKDF2-HMAC-SHA256', '2000 (RFC 8018)', 'Slow but not memory hard, FIPS approved', '600,000 iterations'],
    ['MD5, SHA-1, SHA-256 alone', 'n/a', 'Far too fast', 'Never for passwords']])}
<h3>Why memory instead of only time</h3>
<p>There is one thing that graphics cards are bad at: they have thousands of small calculating units but little memory for each one. Argon2id demands 19 megabytes for each attempt. This does not bother your server at all. But for somebody who wants to try 5,000 at the same time, it is 95 gigabytes.</p>
{attack([
    ['Uses rainbow tables of precomputed hashes', 'A unique random salt for every password'],
    ['Runs billions of guesses per second on GPUs', 'Argon2id or scrypt with high cost settings'],
    ['Uses lists of passwords leaked from other sites', 'Check new passwords against known breached lists and add MFA'],
    ['Steals the database and the salts together', 'Add a pepper: a secret key kept outside the database, for example in an HSM']])}
<h3>The last word is about you</h3>
<p>If a website sends you your old password by email when you have forgotten it, then it has stored it readably. Leave, and change it wherever else you used it. A website that does it right cannot do that. It can only offer you a new one, because it does not know the old one itself.</p>
''', kw=['password storage', 'salt', 'pepper', 'rainbow table', 'Argon2', 'scrypt', 'bcrypt', 'PBKDF2', 'OWASP', 'LinkedIn breach', 'GPU cracking', 'memory hard'])

K.lesson('merkle', 'Merkle trees: hashing many things at once', f'''
<h3>The knockout tournament</h3>
<p>There are 16 teams. In the first round 8 matches, then 4, then 2, then the final. If you want to prove that your team was in the tournament and met the winner, you do not need all 15 results. You need four: the matches along your own way up.</p>
<p>Hashes can be arranged like this. At the bottom are the entries, each two are combined, and at the top is a single one.</p>
{wwh('A <b>Merkle tree</b> hashes items in pairs, level by level, to a single <b>root</b>. An <b>inclusion proof</b> for one item is the list of sibling hashes on its path to the root.',
     'One short root commits to millions of items, and anyone can check one item with about log<sub>2</sub>(n) hashes instead of all n.',
     'Leaves are H(item). Each parent is H(left ‖ right). To verify, start from H(item) and combine with each sibling in the right order. If you reach the root, the item is in the tree.')}
{run('merkle')}
<h3>Two hashes for four, twenty for a million</h3>
<p>The tree in the program has four entries. The proof for number 2 consists of two hashes: the neighbour, and the result of the other half. With it you calculate your way up, and if the same thing comes out at the top as is written there, your entry was there. If it is changed, it does not work, &ldquo;False&rdquo;.</p>
<p>Now the beautiful part. If the number of entries doubles, one more hash is added. With 1,048,576 entries it is 20, together 640 bytes. That fits into a text message several times over. So a phone can check whether a certain entry is in a list with a million lines without having the list.</p>
{fxs(fx('Proof size', 'hashes in a proof = log<sub>2</sub> n', 'n = 4: 2 hashes. n = 1,048,576: 20 hashes, 640 bytes with SHA-256.', key=True),
     fx('Domain separation', 'leaf = H(0x00 ‖ item), node = H(0x01 ‖ left ‖ right)', 'RFC 6962 uses different prefixes so that an inner node can never be passed off as a leaf.'))}
<h3>Where you already use it</h3>
<p>In each Git repository there is such a tree. One short row of characters at the top establishes the content of every single file. If somebody changes a comma in a file from three years ago, the row at the top changes. And there are public lists of all the certificates that have ever been issued for websites. Your browser asks for proof that the one it is seeing is on the list.</p>
{note('The program uses plain H(item) and H(left ‖ right) to stay short. Real systems add the 0x00 and 0x01 prefixes. Bitcoin’s simpler rule of copying the last hash when a level is odd allowed a real bug in 2012 (CVE-2012-2459), where two different transaction lists had the same root.', 'warn')}
''', kw=['Merkle tree', 'hash tree', 'root', 'inclusion proof', 'Git', 'Bitcoin', 'Certificate Transparency', 'RFC 6962', 'log n proof'])

K.lesson('versus', 'Hash functions compared', f'''
<h3>Which scales for what</h3>
<p>The jeweller has scales for hundredths of a gram. The farmer has scales for sacks of potatoes. In the kitchen stand a third kind. No one asks which are the best. But if the farmer puts his sack on the jeweller&rsquo;s scales, then something has gone wrong, and in the other direction too.</p>
{versus('Which hash for which job', ['', 'SHA-256', 'SHA-3-256', 'BLAKE3', 'Argon2id', 'MD5 and SHA-1', 'CRC32'], [
    ['Type', 'Merkle-Damgård', 'Sponge', 'Tree based', 'Password hash', 'Merkle-Damgård', 'Checksum'],
    ['Speed', 'Fast, hardware support', 'Medium', 'Very fast, parallel', 'Slow on purpose', 'Fast', 'Very fast'],
    ['Length extension', 'Vulnerable', 'Safe', 'Safe', 'Not relevant', 'Vulnerable', 'Not relevant'],
    ['Security status', 'Safe', 'Safe', 'Safe', 'Safe', 'Broken collisions', 'Not cryptographic'],
    ['Use for', 'Signatures, integrity, HMAC', 'Backup standard, XOF', 'Files, tools', 'Passwords', 'Nothing secure', 'Accidental errors only']],
    'SHA-256 is the default. HMAC for keyed integrity. Argon2id for passwords. MD5, SHA-1 and CRC32 only where no attacker exists.')}
<h3>Three sentences are enough</h3>
<p>For files, signatures and everything in general: SHA-256. If a secret is to be involved: HMAC with it, never with your own construction. For passwords: Argon2id, and nothing from the first three columns.</p>
<p>The frequent mistake is the last one. &ldquo;SHA-256 is secure, so we use it for passwords.&rdquo; SHA-256 is secure and very fast, and here the speed is the problem. It is the wide open gate.</p>
<p>And CRC32 belongs where only chance is at work: whether a cable had a fault. It is not made for an opponent, and whoever wants to can bend it as they please.</p>
''', kw=['comparison', 'SHA-256 vs SHA-3', 'BLAKE3', 'Argon2id', 'MD5', 'CRC32', 'xxHash'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The person who could make two of the same</h3>
<p>People used to believe that no two people have the same fingerprint, and built whole courts on it. Then somebody asked: &ldquo;Has anyone ever checked it?&rdquo; With hashes this is somebody&rsquo;s profession. They sit there and look for two that are alike.</p>
<p>With SHA-1 it took until 2017. The effort was 110 years on graphics cards. Three years later a team managed something worse, two documents with a beginning of their own choosing, for about 45,000 dollars.</p>
{ladder(
    '<p>A hash is a short fingerprint of data. The same data always gives the same hash, and a tiny change gives a different one. Websites should store passwords as salted, slow hashes, never as plain text.</p>',
    '<p>State preimage, second preimage and collision resistance with costs 2<sup>n</sup>, 2<sup>n</sup>, 2<sup>n/2</sup>. Derive the birthday bound. Explain Merkle-Damgård, padding and length extension. Build HMAC and Merkle proofs, and choose Argon2id with a salt for passwords.</p>',
    '<p>The random oracle model and its limits (Canetti, Goldreich and Halevi, 1998). Differential cryptanalysis of MD5 and SHA-1, multicollisions (Joux, 2004) showing that joining two Merkle-Damgård hashes adds little security, indifferentiability and the sponge’s 2<sup>c/2</sup> security from capacity c.</p>',
    '<p>Chosen prefix collisions (MD5 in 2007, used by Flame in 2012, SHA-1 in 2020 by Leurent and Peyrin), quantum collision search (Brassard, Høyer and Tapp: about 2<sup>n/3</sup> in theory), and arithmetization oriented hashes such as Poseidon for zero knowledge proof systems.</p>')}
<h3>What one can learn from the falling</h3>
<p>Neither MD5 nor SHA-1 broke overnight. First somebody found something on paper. Years later it was possible with enormous effort. Then it became cheap. Between the first warning and the damage there lay more than ten years each time. It was never a lack of knowledge. It was that nobody had time to replace it.</p>
<p>If you see something today of which people say &ldquo;theoretically it has a weakness&rdquo;, then write down where it is in use at your place. Not to change it tomorrow. In order to know it when the day comes.</p>
{grow('Explain hashes as fingerprints and why passwords need salted slow hashes.',
      'Use the three properties, the birthday bound, HMAC, Merkle trees and password hashing correctly.',
      'Reason in the random oracle model, analyse MD and sponge designs, and follow chosen prefix collision research.')}
''', kw=['beginner', 'expert', 'random oracle', 'multicollision', 'Joux', 'indifferentiability', 'chosen prefix collision', 'Poseidon', 'BHT'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What the right column costs</h3>
<p>One example. A shop with 80,000 customers stores the passwords with a fast fingerprint and without salt. The table is stolen. With 10 billion attempts a second and a list of a billion known passwords the whole table is checked in a tenth of a second. If only 40 percent use something from the list, then that is 32,000 people, and most of them have the same password for their email.</p>
<p>With salt and 600,000 rounds the same card manages about 16,700 attempts a second. For one person and the whole list it needs 17 hours. For 80,000 people that would be more than 150 years. The change is two lines of program and takes an afternoon including the transition.</p>
<h3>A second example: the slides in Sibiu</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Sibiu in Romania the grandson of a photographer had inherited 41,000 slides. Matei Popa had them scanned over two years, and a museum in Bucharest wanted to buy the collection. The contract said: &ldquo;The files must be delivered complete and unchanged.&rdquo; He had them on three hard disks and did not know which one was right.</p>
<p>A friend, Ilinca, wrote him a small program. It went through one disk and wrote a line for every file: name and fingerprint. A night later there were three lists. She put them side by side. 40,988 lines were the same everywhere. In 12 they differed.</p>
<p>They opened the twelve. In nine of them there was a grey stripe on the oldest disk, at the bottom of the picture. The disk was dying, and nobody had noticed. Two were missing. And one picture looked the same on all three, a wedding in 1962, and still the fingerprint was different. Matei enlarged it until he saw nothing but squares. He found nothing. In the end Ilinca asked if he had ever opened it. Yes, he said, he had turned it round, as it was upside down, and saved it again.</p>
<p>For the museum they did something more. Ilinca took the 41,000 fingerprints and combined two at a time, and those again, until a single row remained. She printed it out, 64 characters, and it was put in the contract as an appendix. &ldquo;This&rdquo;, she explained to the lawyer, &ldquo;is the whole collection.&rdquo; He held the page up to the light as if there had to be more to it.</p>
<p>A year later the museum wrote. One picture had been printed in a newspaper, and somebody claimed that it had been altered, a person had been removed. The museum sent the file and 16 short rows. Matei calculated his way up, one after another, on a Sunday, with a ruler under the line. At the top stood what was in the contract.</p>
<p>The person had never been in the picture. She had only believed for 60 years that she had been there.</p>
<h3>A wrong belief: hashing is a kind of encryption</h3>
<p>&ldquo;The passwords are encrypted with SHA-256.&rdquo; You will read this sentence in letters from companies, and it makes one prick up one&rsquo;s ears.</p>
<p>What is encrypted can be made readable again, by whoever has the key. That is the purpose. A hash has no key and no way back. From a film of 5 gigabytes 32 bytes remain. If one could make the film out of that again, it would be the greatest invention of the century.</p>
<p>The difference has practical consequences. If a database with encrypted passwords is stolen, ask where the key was. If it was a hash, ask how slow it was and whether there was salt. And if somebody mixes up the words, then ask both.</p>
<h3>What you should take with you</h3>
<p>A strip over the lid: it does not lock, it gives away. Any two are easier to find than a certain one, so take the root. The last row of the scarf hangs open, so never build a seal by hand. Two bakeries can recognise each other but cannot prove anything to a judge. For passwords slow is good. And for a million entries 20 hashes are enough.</p>
<p>Something for today: count how many of your accounts have the same password. You do not need to tell anyone. Begin with the one for your email, for whoever has that can reset all the others.</p>
{recap([
    'A hash maps any input to a fixed size digest. Security: <b>preimage</b> (2<sup>n</sup>), <b>second preimage</b> (2<sup>n</sup>), <b>collision</b> (2<sup>n/2</sup>).',
    '<b>Birthday paradox</b>: P &asymp; 1 &minus; e<sup>&minus;n<sup>2</sup>/2N</sup>, 50% at n &asymp; 1.18 &radic;N. 23 people for 365 days. SHA-256 gives 128 bit collision security.',
    'MD5 (2004) and SHA-1 (2017) have broken collision resistance. Use SHA-256, SHA-512 or SHA-3.',
    '<b>Merkle-Damgård</b>: H<sub>i</sub> = f(H<sub>i&minus;1</sub>, M<sub>i</sub>). Padding: 0x80, zeros, 64 bit length. The output is the full state, so <b>length extension</b> breaks SHA(key ‖ msg).',
    '<b>HMAC</b>(K, m) = H((K0 &oplus; opad) ‖ H((K0 &oplus; ipad) ‖ m)), ipad 0x36, opad 0x5c. Check tags with compare_digest. A MAC does not prove who sent it to a third party.',
    'Passwords: random <b>salt</b> per user plus a slow, memory hard function. Argon2id first, then scrypt, bcrypt, PBKDF2 (600,000 iterations). Never plain fast hashes.',
    '<b>Merkle trees</b>: one root commits to n items, inclusion proofs need log<sub>2</sub> n hashes. Used in Git, Bitcoin and Certificate Transparency.'],
    'The next step of this section moves to public key cryptography, starting with the number theory behind RSA: modular arithmetic, gcd, inverses, Fermat and Euler.')}
{files('Three tasks: a short hash for birthday experiments, HMAC by hand checked against RFC 4231, and a Merkle root.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does a hash function output?', ['A value as long as the input', 'A fixed size digest', 'The key', 'Encrypted text that can be decrypted'], 1, 'SHA-256 always gives the same size.', 'A hash gives a fixed size digest, 256 bits for SHA-256.')
K.quiz('e', 'Which is safe for new security uses?', ['MD5', 'SHA-1', 'SHA-256', 'CRC32'], 2, 'Two of these are broken, one is not cryptographic.', 'SHA-256 is safe. MD5 and SHA-1 have collisions, CRC32 is only a checksum.')
K.quiz('e', 'What is a salt in password storage?', ['A secret key for all users', 'A random value stored with each password hash', 'A type of hash', 'An encryption algorithm'], 1, 'Different for each user.', 'A random per user value that makes equal passwords hash differently.')
K.quiz('e', 'How many people make a shared birthday more likely than not?', ['183', '23', '50', '365'], 1, 'Count pairs, not people.', '23 people give a 50.7% chance.')
K.quiz('m', 'Collision search on an n bit hash costs about', ['2<sup>n</sup>', '2<sup>n/2</sup>', 'n<sup>2</sup>', '2n'], 1, 'Birthday bound.', 'About 2<sup>n/2</sup> random tries.')
K.quiz('m', 'Why is SHA-256(key ‖ message) a bad MAC?', ['SHA-256 is broken', 'Length extension lets attackers add data and compute a valid tag', 'It is too slow', 'Keys cannot be hashed'], 1, 'The output is the full state.', 'Anyone can continue the hash from the tag without knowing the key.')
K.quiz('m', 'What are the HMAC ipad and opad bytes?', ['0x00 and 0xFF', '0x36 and 0x5c', '0x80 and 0x00', '0x5c and 0x36'], 1, 'Inner first.', 'ipad is 0x36, opad is 0x5c (RFC 2104).')
K.quiz('m', 'Why use Argon2id instead of SHA-256 for passwords?', ['SHA-256 has collisions', 'Argon2id is slow and memory hard, so each guess is expensive', 'Argon2id is shorter', 'SHA-256 cannot take passwords'], 1, 'Think of GPUs guessing billions per second.', 'Password hashes must be slow and memory hungry to resist brute force.')
K.quiz('m', 'A Merkle proof for one item among 1,024 needs how many hashes?', ['1,024', '512', '10', '32'], 2, 'log<sub>2</sub> 1024.', 'One sibling per level: log<sub>2</sub> 1024 = 10.')
K.quiz('h', 'Which hash is NOT vulnerable to length extension?', ['MD5', 'SHA-1', 'SHA-256', 'SHA-3-256'], 3, 'Different construction.', 'SHA-3 is a sponge and never outputs its capacity part.')
K.quiz('h', 'Digital signatures on certificates mainly need which property of the hash?', ['Speed', 'Collision resistance', 'Short output', 'Preimage resistance only'], 1, 'Flame and the forged certificate.', 'With a collision, a signature on one document is valid for another.')
K.quiz('h', 'Two users have the same password. With proper salting their stored hashes are', ['Equal', 'Different', 'Empty', 'Reversible'], 1, 'Salts differ.', 'Different random salts give different hashes.')
K.quiz('x', 'In the style of a Stanford CS 255 exam: Joux’s multicollision result shows that H1(m) ‖ H2(m) for two Merkle-Damgård hashes of n bits each gives collision security of about', ['2<sup>n</sup>', 'n &middot; 2<sup>n/2</sup>, far below the 2<sup>n</sup> one might expect', '2<sup>2n</sup>', '2<sup>n/4</sup>'], 1, 'Multicollisions in an iterated hash are cheap.', '2<sup>n/2</sup> collisions chained n/2 times give 2<sup>n/2</sup> messages with one H1 value, and among them a collision in H2 is likely.')
K.quiz('x', 'In the style of an MIT 6.875 question: in the random oracle model the hash is modelled as', ['A secret key', 'A truly random function that everyone can query', 'An encryption scheme', 'A fixed public table of 256 entries'], 1, 'Idealised.', 'Proofs treat H as a random function. Canetti, Goldreich and Halevi showed schemes secure in this model that are insecure with any real hash.')

K.calc('e', 'How many bytes does a SHA-512 digest have?', '64', '512 bits.', ['512 bits.', '8 bits per byte.', eq('512 / 8 = 64 bytes')], check=512 // 8)
K.calc('e', 'What is the HMAC ipad byte in hex?', '36', 'RFC 2104.', ['ipad is repeated 64 times.', 'Its value is 0x36.', eq('36')], check='36')
K.calc('e', 'Smallest number of people with more than a 50% chance of a shared birthday (365 days)?', '23', 'n &asymp; 1.18 &radic;365.', ['&radic;365 &asymp; 19.1.', '1.1774 &times; 19.1 &asymp; 22.5.', eq('so 23 people')], check=next(n for n in range(1, 100) if 1 - __import__('math').prod((365 - i) / 365 for i in range(n)) > 0.5))
K.calc('m', 'How many bits of collision security does SHA-256 give?', '128', 'Half the output.', ['Output 256 bits.', 'Birthday bound 2<sup>n/2</sup>.', eq('256 / 2 = 128')], check=256 // 2)
K.calc('m', 'Using 1.1774 &radic;N, about how many tries find a 24 bit collision? Round to a whole number.', '4823', 'N = 2<sup>24</sup>, &radic;N = 2<sup>12</sup>.', ['&radic;N = 4,096.', '1.1774 &times; 4,096 = 4,822.6.', eq('&asymp; 4,823 tries')], check=round(1.1774 * 2 ** 12))
K.calc('m', 'About how many tries does a 16 bit preimage take?', '65536', '2<sup>n</sup>.', ['A preimage needs about 2<sup>n</sup> tries.', 'n = 16.', eq('2<sup>16</sup> = 65,536')], check=2 ** 16)
K.calc('m', 'SHA-256 padding for a 3 byte message: how many zero bytes come after 0x80?', '52', '(55 &minus; L) mod 64.', ['L = 3.', '55 &minus; 3 = 52.', eq('52 zero bytes, then 8 length bytes: 3 + 1 + 52 + 8 = 64')], check=(55 - 3) % 64)
K.calc('h', 'Length extension: secret 21 bytes plus message 21 bytes. How long is the SHA-256 padding (the "glue") in bytes?', '22', '1 + (55 &minus; 42) mod 64 + 8.', ['L = 42.', '(55 &minus; 42) mod 64 = 13 zero bytes.', eq('1 + 13 + 8 = 22 bytes')], check=1 + (55 - 42) % 64 + 8)
K.calc('h', 'For a 64 bit hash, about how many billion values give a 50% collision chance? Round to a whole number.', '5', '1.1774 &times; 2<sup>32</sup>.', ['2<sup>32</sup> &asymp; 4.295 &times; 10<sup>9</sup>.', '&times; 1.1774 &asymp; 5.06 &times; 10<sup>9</sup>.', eq('&asymp; 5 billion')], check=round(1.1774 * 2 ** 32 / 1e9))
K.calc('h', 'All 8 letter lower case passwords at 10<sup>10</sup> MD5 guesses per second. How many seconds, rounded?', '21', '26<sup>8</sup> candidates.', ['26<sup>8</sup> = 208,827,064,576.', 'Divide by 10<sup>10</sup>.', eq('&asymp; 20.9, about 21 seconds')], check=round(26 ** 8 / 1e10))
K.calc('x', 'In the style of a CMU 18-733 problem: the same attack against PBKDF2 with 600,000 iterations (each guess costs 600,000 hashes). How many days, rounded?', '145', 'Guesses per second fall by 600,000.', ['10<sup>10</sup> / 600,000 &asymp; 16,667 guesses per second.', '2.088 &times; 10<sup>11</sup> / 16,667 &asymp; 1.253 &times; 10<sup>7</sup> seconds.', eq('/ 86,400 &asymp; 145 days')], check=round(26 ** 8 / (1e10 / 600000) / 86400))

K.assign('shorthash', 'e', 'A short hash for experiments',
         '<p>Write <code>short_hash(text, bits)</code> that returns the first <code>bits</code> bits of SHA-256 of the UTF-8 text, as a whole number.</p>',
         '''
import hashlib

def short_hash(text, bits):
    # your code here
    pass
''', [('short_hash("abc", 8)', 186), ('short_hash("abc", 16)', 47736), ('short_hash("abc", 4)', 11)],
         '''
import hashlib

def short_hash(text, bits):
    full = int(hashlib.sha256(text.encode()).hexdigest(), 16)
    return full >> (256 - bits)
''', 'Turn the hex digest into a number with int(..., 16) and shift right by 256 &minus; bits.', '<p>SHA-256("abc") starts with ba78, so 8 bits give 0xba = 186. Short hashes make birthday and preimage attacks small enough to run on a laptop.</p>')
K.assign('hmac', 'm', 'HMAC-SHA256 by hand',
         '<p>Write <code>hmac_tag(key, msg)</code> for byte strings. Hash keys longer than 64 bytes first, pad with zero bytes to 64, then return the hex HMAC using ipad 0x36 and opad 0x5c. Do not use the hmac module.</p>',
         '''
import hashlib

def hmac_tag(key, msg):
    # your code here
    pass
''', [('hmac_tag(b"Jefe", b"what do ya want for nothing?")', '5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843'),
      ('hmac_tag(b"shared secret", b"PAY RIYA 100")', 'e8d3387d800cb5a07006ec9d27f3d03351363b7c56384ce321fa1a838ebecb3b')],
         '''
import hashlib

def hmac_tag(key, msg):
    if len(key) > 64:
        key = hashlib.sha256(key).digest()
    key = key + bytes(64 - len(key))
    inner_key = bytes([b ^ 0x36 for b in key])
    outer_key = bytes([b ^ 0x5C for b in key])
    inner = hashlib.sha256(inner_key + msg).digest()
    return hashlib.sha256(outer_key + inner).hexdigest()
''', 'Follow RFC 2104: K0, then the inner hash of (K0 XOR ipad) + msg, then the outer hash of (K0 XOR opad) + inner.', '<p>The first test is RFC 4231 test case 2, the official check value for HMAC-SHA256.</p>')
K.assign('merkle', 'm', 'A Merkle root',
         '<p>Write <code>merkle_root(items)</code> for a list of strings whose length is a power of 2. Leaves are SHA-256 of each UTF-8 string. Each parent is SHA-256 of left + right (raw 32 byte digests). Return the root as hex.</p>',
         '''
import hashlib

def merkle_root(items):
    # your code here
    pass
''', [('merkle_root(["a", "b", "c", "d"])', '14ede5e8e97ad9372327728f5099b95604a39593cac3bd38a343ad76205213e7'),
      ('merkle_root(["tx1", "tx2"])', 'bbea820f07f7f89aeea1ab4a354ecea39f2f72accd05c64371522ee371cd0c48'),
      ('merkle_root(["only"])', 'f905b19542ed08c9a9c26543cca32e5711d207dcffb81b4cdb44ce0b989431c9')],
         '''
import hashlib

def merkle_root(items):
    level = []
    for item in items:
        level.append(hashlib.sha256(item.encode()).digest())
    while len(level) > 1:
        parents = []
        for i in range(0, len(level), 2):
            parents.append(hashlib.sha256(level[i] + level[i + 1]).digest())
        level = parents
    return level[0].hex()
''', 'Keep a list for the current level and replace it by the list of parent hashes until one is left.', '<p>Hash the raw digests, not their hex text. A list with one item has its leaf hash as the root.</p>')

K.must('Properties', 'Preimage 2<sup>n</sup>, second preimage 2<sup>n</sup>, collision 2<sup>n/2</sup>. MD5 and SHA-1 broken for collisions.')
K.must('Birthday', 'P &asymp; 1 &minus; e<sup>&minus;n<sup>2</sup>/2N</sup>. 50% at 1.18 &radic;N. 23 people. SHA-256 = 128 bit collision security.')
K.must('Merkle-Damgård', 'H<sub>i</sub> = f(H<sub>i&minus;1</sub>, M<sub>i</sub>). Pad 0x80, zeros, 64 bit length. Length extension breaks H(key ‖ m). SHA-3 sponge is safe.')
K.must('HMAC', 'H((K0 &oplus; opad) ‖ H((K0 &oplus; ipad) ‖ m)), ipad 0x36, opad 0x5c, 64 byte block. compare_digest.')
K.must('Passwords', 'Salt per user, Argon2id (19 MiB, t = 2), scrypt N = 2<sup>17</sup>, bcrypt 10+, PBKDF2 600,000. Never fast hashes.')
K.must('Merkle trees', 'Root commits to all items. Proof = log<sub>2</sub> n sibling hashes. Git, Bitcoin, Certificate Transparency.')

T = K.topic(
    slug='cy-hashing', topic='cy-hashing', step=(1, 'Classical and symmetric cryptography', 'cy-c1', 'From Caesar to AES: how ciphers were broken, how modern block ciphers work, and how hashes and MACs protect data.', 'Intermediate'),
    title='Hash functions, MACs and password storage', short='Hashes and MACs', badge='1.3', minutes=70,
    lead='Hash functions from the inside out: the three security properties, the birthday paradox and its maths, the Merkle-Damgård chain in SHA-256 and a working length extension attack, HMAC step by step, salted slow password hashing with Argon2id, scrypt and PBKDF2, and Merkle trees with inclusion proofs.',
    desc='hash function, preimage resistance, second preimage, collision resistance, MD5, SHA-1, SHA-256, SHA-3, birthday paradox, birthday attack, Merkle-Damgard, compression function, SHA-256 padding, length extension attack, Flickr, HMAC, ipad, opad, RFC 2104, RFC 4231, MAC, password hashing, salt, pepper, rainbow table, Argon2id, scrypt, bcrypt, PBKDF2, OWASP, Merkle tree, inclusion proof, Certificate Transparency, Git',
    summary='hash properties, the birthday bound, SHA-256 and length extension, HMAC, password hashing and Merkle trees.',
    keywords=['hash', 'birthday paradox', 'SHA-256', 'length extension', 'HMAC', 'salt', 'Argon2', 'Merkle tree', 'collision', 'MAC'],
    recap='<p>Hashes give integrity, HMAC adds a key, slow salted hashes protect passwords, and Merkle trees scale integrity to millions of items.</p>',
    added='2026-11-14')
