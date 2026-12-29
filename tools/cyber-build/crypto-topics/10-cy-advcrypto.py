# Cryptography 3.3: secret sharing, commitments, zero knowledge proofs, homomorphic encryption and secure multiparty
# computation. Checked against Shamir (1979), Blakley (1979), Pedersen (1991), Goldwasser, Micali and Rackoff (1985),
# Quisquater et al. (1989), Schnorr (1989), Fiat and Shamir (1986), Parno et al. (Pinocchio, 2013), Groth (2016),
# Ben-Sasson et al. (STARKs, 2018), Paillier (1999), Gentry (2009), Yao (1982, 1986), Goldreich, Micali and Wigderson
# (1987), Bogetoft et al. (sugar beet auction, 2009), RFC 9591 (FROST) and Bonawitz et al. (secure aggregation, 2017).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-advcrypto')
K = Kit()

K.code('shamir', r'''
# Shamir secret sharing (1979): any 3 of 5 shares rebuild the secret, 2 shares reveal nothing
import secrets

P = 2 ** 127 - 1                         # a prime. All arithmetic is mod P.

def split(secret, k, n):
    coeffs = [secret] + [secrets.randbelow(P) for i in range(k - 1)]   # f(0) = secret, degree k - 1
    shares = []
    for x in range(1, n + 1):
        y = 0
        for c in reversed(coeffs):       # Horner's rule for f(x)
            y = (y * x + c) % P
        shares.append((x, y))
    return shares

def rebuild(shares):                     # Lagrange interpolation at x = 0
    total = 0
    for i, (xi, yi) in enumerate(shares):
        num, den = 1, 1
        for j, (xj, yj) in enumerate(shares):
            if i != j:
                num = num * (-xj) % P
                den = den * (xi - xj) % P
        total = (total + yi * num * pow(den, -1, P)) % P
    return total

secret = int.from_bytes(b"vault code 7391", "big")
shares = split(secret, k=3, n=5)
print("5 shares made, any 3 rebuild the secret")
for pick in ([0, 1, 2], [1, 3, 4], [0, 2, 4]):
    got = rebuild([shares[i] for i in pick])
    print("shares", [shares[i][0] for i in pick], "->", got.to_bytes(15, "big"))
wrong = rebuild(shares[:2])
print("only 2 shares give a random looking number:", wrong == secret, "| value starts", str(wrong)[:12])
''', long=True)

K.code('commit', r'''
# Commitments: lock in a value now, reveal it later, and prove you did not change it
import hashlib
import secrets

def commit(value):
    salt = secrets.token_bytes(16)       # the salt hides small value sets (yes or no, 1 to 100)
    return hashlib.sha256(salt + value).hexdigest(), salt

def check(commitment, salt, value):
    return hashlib.sha256(salt + value).hexdigest() == commitment

c, salt = commit(b"my bid: 4200")
print("published commitment:", c[:24], "...")
print("honest reveal accepted:", check(c, salt, b"my bid: 4200"))
print("changed bid accepted:  ", check(c, salt, b"my bid: 3900"))

# Pedersen commitment: C = g^m * h^r mod p. Hiding for everyone, binding unless log_g(h) is known.
p = 1099511628443                        # toy safe prime from the Diffie-Hellman chapter
q = (p - 1) // 2
g, h = 4, 9                              # two generators of the order q subgroup, log_g(h) unknown to the committer
m1, r1 = 20, secrets.randbelow(q)
m2, r2 = 22, secrets.randbelow(q)
C1 = pow(g, m1, p) * pow(h, r1, p) % p
C2 = pow(g, m2, p) * pow(h, r2, p) % p
C_sum = C1 * C2 % p                      # commitments can be added without opening them
print("product of commitments opens to 42:", C_sum == pow(g, 42, p) * pow(h, (r1 + r2) % q, p) % p)
''', long=True)

K.code('schnorr_zkp', r'''
# Schnorr's zero knowledge proof: prove you know x with y = g^x, without revealing x
import hashlib
import secrets

p = 1099511628443                        # toy safe prime p = 2q + 1 (41 bits). Real systems use 256 bit curves.
q = (p - 1) // 2
g = 4                                    # generator of the subgroup of prime order q

x = secrets.randbelow(q)                 # the prover's secret, for example a password derived key
y = pow(g, x, p)                         # public

def one_round(knows_x):
    if knows_x:
        r = secrets.randbelow(q)
        t = pow(g, r, p)                 # 1. commitment
        c = secrets.randbelow(q)         # 2. verifier's random challenge
        s = (r + c * x) % q              # 3. response
    else:                                # a cheater guesses the challenge in advance
        guess = secrets.randbelow(q)
        s = secrets.randbelow(q)
        t = pow(g, s, p) * pow(y, -guess, p) % p
        c = secrets.randbelow(q)         # the real challenge is almost never the guess
    return pow(g, s, p) == t * pow(y, c, p) % p          # check g^s = t * y^c

print("honest prover, 20 rounds accepted:", all(one_round(True) for i in range(20)))
print("cheater, 20 rounds accepted:      ", all(one_round(False) for i in range(20)))

# Fiat-Shamir: replace the verifier's challenge by a hash, giving a non interactive proof (a signature)
def prove(message):
    r = secrets.randbelow(q)
    t = pow(g, r, p)
    c = int.from_bytes(hashlib.sha256(f"{t},{y},{message}".encode()).digest(), "big") % q
    return t, (r + c * x) % q

def verify(message, t, s):
    c = int.from_bytes(hashlib.sha256(f"{t},{y},{message}".encode()).digest(), "big") % q
    return pow(g, s, p) == t * pow(y, c, p) % p

t, s = prove("login at 10:42")
print("non interactive proof valid:", verify("login at 10:42", t, s), "| reused for another message:", verify("login at 23:59", t, s))
''', long=True)

K.code('paillier', r'''
# Paillier encryption (1999): add numbers while they stay encrypted
import random
from math import gcd, lcm

rng = random.Random(5)                   # repeatable demo. Real keys use the secrets module and 2048 bit n.

def is_prime(n):
    if n < 2 or n % 2 == 0:
        return n == 2
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        x = pow(a, d, n)
        if x in (1, n - 1) or a % n == 0:
            continue
        for j in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True

def prime(bits):
    while True:
        c = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if is_prime(c):
            return c

p, q = prime(256), prime(256)
n = p * q
n2 = n * n
g = n + 1                                # the standard simple choice
lam = lcm(p - 1, q - 1)
mu = pow(lam, -1, n)                     # works because g = n + 1

def encrypt(m):
    r = rng.randrange(1, n)
    while gcd(r, n) != 1:
        r = rng.randrange(1, n)
    return pow(g, m, n2) * pow(r, n, n2) % n2

def decrypt(c):
    L = (pow(c, lam, n2) - 1) // n
    return L * mu % n

salaries = [52000, 61000, 48500, 70500]
encrypted = [encrypt(s) for s in salaries]
total = 1
for c in encrypted:
    total = total * c % n2               # multiplying ciphertexts ADDS the hidden numbers
print("sum computed on encrypted data:", decrypt(total), "| real sum:", sum(salaries))
print("times 3 without decrypting:", decrypt(pow(encrypted[0], 3, n2)), "=", 3 * salaries[0])
print("same salary encrypts differently:", encrypt(52000) != encrypt(52000))
''', long=True)

K.code('mpc_sum', r'''
# Secure multiparty computation: three hospitals learn their total patient count, but no single count
import secrets

M = 2 ** 61 - 1                          # all shares live mod a large prime
counts = {"Asha Hospital": 1840, "Bose Clinic": 975, "City Care": 2310}

def share(value, parties):
    parts = [secrets.randbelow(M) for i in range(parties - 1)]
    parts.append((value - sum(parts)) % M)   # the parts add up to value mod M
    return parts

names = list(counts)
received = {name: [] for name in names}
for owner, value in counts.items():
    for name, part in zip(names, share(value, len(names))):
        received[name].append(part)       # each hospital gets one random looking part from everyone

print("what City Care receives (random looking):", [str(v)[:8] + "..." for v in received["City Care"]])
partial = {name: sum(parts) % M for name, parts in received.items()}
total = sum(partial.values()) % M
print("published partial sums reveal nothing alone. Total:", total, "| check:", sum(counts.values()))

# The same idea powers secure aggregation in federated learning: masks that cancel in the sum
mask = secrets.randbelow(M)
update_a, update_b = 7, 12               # two phones' model updates (as integers)
sent_a, sent_b = (update_a + mask) % M, (update_b - mask) % M
print("server sees", str(sent_a)[:8] + "...", "and", str(sent_b)[:8] + "...", "but the sum is", (sent_a + sent_b) % M)
''', long=True)

K.lesson('idea', 'Cryptography beyond encryption', f'''
<h3>Five people who do not quite trust each other</h3>
<p>Five siblings have inherited a house. They like each other, but not equally well. They would like to know whether they could together afford the roof without anybody having to say what they own. They would like nobody to be able to sell the house alone. And they want to draw lots over the telephone without anybody being able to cheat.</p>
<p>There is no secret letter in this story and no enemy outside the door. The difficulty is sitting at the table. This is what this chapter is about: tools for people who want to do something together and do not want to show each other everything.</p>
{wwh('<b>Advanced cryptographic tools</b> let several parties hold, check or compute on secrets without any one of them seeing everything: secret sharing, commitments, zero knowledge proofs, homomorphic encryption and secure multiparty computation (MPC).',
     'Real systems often need trust spread across people or machines: no single admin should hold the master key, a server should add votes without seeing them, a user should prove age without showing a birth date.',
     'Each tool rests on maths you already know: polynomials over a prime field, discrete logarithms and modular arithmetic from the RSA and Diffie-Hellman chapters.')}
{src('Shamir, How to Share a Secret (1979), Blakley (1979), Pedersen (CRYPTO 1991), Goldwasser, Micali and Rackoff (STOC 1985), Quisquater et al., How to Explain Zero Knowledge Protocols to Your Children (1989), Schnorr (1989), Fiat and Shamir (1986), Parno et al., Pinocchio (2013), Groth (2016), Ben-Sasson et al. (2018), Paillier (EUROCRYPT 1999), Gentry (STOC 2009), Yao (1982, 1986), GMW (1987), Bogetoft et al. (2009), RFC 9591, Bonawitz et al. (CCS 2017).')}
{table(['Tool', 'The question it answers', 'A real use'], [
    ['Secret sharing', 'How can a group hold a key so that no small subset can use it?', 'Splitting a root key among 5 officers, any 3 can act'],
    ['Commitment', 'How do I lock in a choice now and reveal it later?', 'Sealed bid auctions, coin flipping over the phone'],
    ['Zero knowledge proof', 'How do I prove I know a secret without showing it?', 'Zcash private payments, proving an age range'],
    ['Homomorphic encryption', 'How can a server compute on data it cannot read?', 'Encrypted voting tallies, private lookups on Apple devices'],
    ['Secure multiparty computation', 'How can several parties compute a joint result without sharing inputs?', 'Sugar beet auction, wage gap study, threshold wallets']])}
<h3>Five questions instead of five techniques</h3>
<p>Read only the middle column to begin with. Each question is an everyday one, and to each one there is an answer that sounds like a magic trick. Then you calculate it once with small numbers, and it is no longer a magic trick but still beautiful.</p>
''', kw=['advanced cryptography', 'secret sharing', 'commitment', 'zero knowledge', 'homomorphic encryption', 'multiparty computation', 'MPC', 'Yao millionaires'])

K.lesson('shamir', 'Shamir secret sharing', f'''
<h3>The treasure map in five pieces</h3>
<p>A captain tears the treasure map into five pieces and gives one to each officer. If one falls overboard, the treasure is lost. If three get together, they have three fifths of a map, and that is quite a lot already. Both are bad. He would like: any three together have everything, and two have nothing at all.</p>
{viz('cyshamir')}
<h3>Points on a curve</h3>
<p>Through two points there is exactly one straight line. Through three there is exactly one of those curves you know from throwing a ball. The secret is the place at which the curve crosses the left edge. Nobody is told the secret. Everybody is told one point of the curve.</p>
<p>In the animation the secret is 42. The five get (1, 29), (2, 18), (3, 9), (4, 2) and (5, minus 3). If three come together, there is only one curve that fits, and it starts at 42. Now use the second tip and bring only two. Through two points there are as many curves as you like. One starts at 42, one at 7, one at 99. All of them fit.</p>
{run('shamir')}
<h3>What two people know</h3>
<p>Nothing. This is what is astonishing about it. Not &ldquo;a little&rdquo; and not &ldquo;only with a lot of calculating&rdquo;. Every secret is still just as possible as before. Even an infinitely fast computer could not say which one it is. In the output two shares do give a number, but a wrong one, and nothing about it tells you that it is wrong.</p>
{wwh('<b>A (k, n) threshold scheme</b> splits a secret s into n shares so that any k shares rebuild s and any k &minus; 1 shares reveal nothing about it.',
     'It removes the single point of failure of one key holder, and also the single point of theft. Losing up to n &minus; k shares is still safe.',
     'Pick f(x) = s + a<sub>1</sub>x + &hellip; + a<sub>k&minus;1</sub>x<sup>k&minus;1</sup> mod p with random a<sub>i</sub>. Share i is (i, f(i)). Rebuild with Lagrange interpolation at x = 0.')}
{fxs(fx('Sharing polynomial', 'f(x) = s + a<sub>1</sub>x + a<sub>2</sub>x<sup>2</sup> + &hellip; + a<sub>k&minus;1</sub>x<sup>k&minus;1</sup> (mod p)', 'Toy: s = 7, f(x) = 7 + 3x + 2x<sup>2</sup> mod 11 gives shares (1, 1), (2, 10), (3, 1), (4, 7), (5, 6).', key=True),
     fx('Lagrange at zero', 's = f(0) = &sum;<sub>i</sub> y<sub>i</sub> &prod;<sub>j&ne;i</sub> x<sub>j</sub> / (x<sub>j</sub> &minus; x<sub>i</sub>) (mod p)', 'Two shares (1, 5) and (2, 9) of a line mod 11: s = 5 &middot; 2/1 + 9 &middot; 1/(&minus;1) = 10 &minus; 9 = 1.', key=True),
     fx('Perfect secrecy', 'for k &minus; 1 shares, every s in Z<sub>p</sub> is equally likely', 'Each candidate s fixes one polynomial through the known points, so the shares give no hint.'))}
<h3>Calculate it with a straight line</h3>
<p>If two are enough, then it is a straight line. Somebody has (1, 5), somebody (2, 9). From 1 to 2 it goes up by 4. So at 0 it was 1. This is the secret. You did it in your head.</p>
{deep('Why Lagrange interpolation works', '<p>For each share i build the basis polynomial &ell;<sub>i</sub>(x) = &prod;<sub>j&ne;i</sub> (x &minus; x<sub>j</sub>) / (x<sub>i</sub> &minus; x<sub>j</sub>). It equals 1 at x<sub>i</sub> and 0 at every other x<sub>j</sub>. Then f(x) = &sum; y<sub>i</sub> &ell;<sub>i</sub>(x) passes through all k points and has degree k &minus; 1, so by uniqueness it is the sharing polynomial. Putting x = 0 gives the formula above. Division means multiplying by a modular inverse, which exists because p is prime. Shamir sharing is also linear: adding two people&rsquo;s shares point by point gives shares of the sum of the secrets, which MPC protocols use heavily.</p>')}
{note('Plain Shamir sharing trusts the dealer and the share holders to be honest. A cheating holder can hand in a wrong share and change the rebuilt secret. Verifiable secret sharing (Feldman 1987, Pedersen 1991) publishes commitments to the coefficients so every share can be checked.', 'warn')}
<h3>Where people really do this</h3>
<p>The most important key of the address book of the internet is protected in such a way. Several times a year people from different countries fly to a certain room, each with a card. If some are missing, it works anyway. If only two of them had bad intentions, it would not be enough.</p>
''', kw=['Shamir secret sharing', 'threshold scheme', 'Lagrange interpolation', 'Blakley', 'information theoretic security', 'verifiable secret sharing', 'Feldman', 'FROST', 'RFC 9591', 'DNSSEC root key'])

K.lesson('commit', 'Commitments: lock now, reveal later', f'''
<h3>Guess the weight of the cake</h3>
<p>At the village fair one guesses how heavy the cake is. Everybody says their number out loud. The last person has it easy, since they hear what all the others said. So one does it differently: everybody writes their number on a piece of paper, puts it in an envelope and on the table. Then all of them are opened at the same time.</p>
<p>The envelope has to be able to do two things. Nobody may look inside. And nobody may be able to swap the paper.</p>
{run('commit')}
<h3>The envelope over the telephone</h3>
<p>The program publishes a row of characters, da4dc949 and so on. This is the envelope. Later it opens it: &ldquo;This was my number.&rdquo; Everybody calculates it for themselves and sees that it fits. Then somebody tries to claim a different number. &ldquo;False.&rdquo;</p>
{wwh('<b>A commitment scheme</b> has Commit(m, r) = C and Open(C, m, r) = accept or reject. It must be hiding (C reveals nothing about m) and binding (no one can open C to a different m).',
     'It enforces fairness when moves happen in turn: sealed bids, coin flips over a network, voting, and the first message of a zero knowledge proof.',
     'Hash commitment: C = SHA-256(r &#8214; m) with a fresh random r. Pedersen commitment: C = g<sup>m</sup> h<sup>r</sup> mod p, where log<sub>g</sub> h is unknown.')}
<h3>Why there has to be salt in it</h3>
<p>If you only took the fingerprint of the number, everybody would try 1 to 100 and know which it was. The envelope would be made of glass. So a random number is kneaded in and only revealed when it is opened.</p>
{fxs(fx('Pedersen commitment', 'C = g<sup>m</sup> h<sup>r</sup> (mod p)', 'Toy group of order 11 inside Z<sub>23</sub>: g = 4, h = 9, m = 2, r = 3 gives C = 16 &middot; 16 = 256 &equiv; 3 (mod 23).', key=True),
     fx('Additive property', 'C(m<sub>1</sub>, r<sub>1</sub>) &middot; C(m<sub>2</sub>, r<sub>2</sub>) = C(m<sub>1</sub> + m<sub>2</sub>, r<sub>1</sub> + r<sub>2</sub>)', 'The program commits to 20 and 22 and checks that the product opens to 42.', key=True),
     fx('Why binding holds', 'g<sup>m</sup>h<sup>r</sup> = g<sup>m&prime;</sup>h<sup>r&prime;</sup> gives log<sub>g</sub> h = (m &minus; m&prime;)/(r&prime; &minus; r) mod q', 'Opening two ways would solve a discrete log, which is assumed hard.'))}
<h3>Envelopes that can be added up</h3>
<p>The second kind of envelope can do something that paper cannot. Two of them, for 20 and for 22, are multiplied together, and out comes an envelope with 42 in it. Nobody has opened one. So one can check that a bill adds up without seeing a single amount.</p>
{table(['Commitment', 'Hiding', 'Binding', 'Extra'], [
    ['Hash with salt', 'Computational (salt must be random)', 'Computational (collision resistance)', 'Fast, any data'],
    ['Pedersen', 'Perfect, even with unlimited computing', 'Computational (discrete log)', 'Additive, used in ZK proofs'],
    ['Both perfect at once', 'Impossible', 'Impossible', 'One of the two must rest on a hard problem']])}
<h3>The third row</h3>
<p>&ldquo;Both perfect at once: impossible.&rdquo; This is not laziness on the part of the inventors, it can be proved. If an envelope is so dense that even an infinitely powerful person cannot look inside, then there has to be more than one thing that could be in it. And then an infinitely powerful person could swap it. So one decides which of the two should be for ever.</p>
''', kw=['commitment', 'hiding', 'binding', 'hash commitment', 'salt', 'Pedersen commitment', 'sealed bid', 'coin flipping', 'confidential transactions'])

K.lesson('zkp', 'Zero knowledge proofs', f'''
<h3>The hidden object picture</h3>
<p>You and your sister sit in front of a big picture with 500 people in it. &ldquo;I have found the man with the red umbrella.&rdquo; &ldquo;You have not.&rdquo; If you point at him, the game is over for her. How do you prove it to her without showing where he is?</p>
<p>You take a huge piece of cardboard, much bigger than the picture, with a tiny hole. You push the picture around behind it until the man appears in the hole. She sees him. She does not know where on the picture he is, since she cannot see the edges.</p>
<p>This is a zero knowledge proof. She is convinced, and she knows nothing about it that she did not know before.</p>
{viz('cyzkp')}
<h3>Eight rounds with Peggy and Victor</h3>
<p>Peggy knows a number, 7. Everybody knows that 4 to the power of this number is 8 on the wheel with 23. Now she wants to prove that she knows it.</p>
<p>In each round she thinks of something random and says where she ends up: t. Victor tosses a coin. Depending on what falls, she has to answer one of two questions. If she knows the 7, she can answer both. If she does not know it, she can prepare for one of them but not for both.</p>
<p>After one round a cheat gets through half the time. After eight in one out of 256 cases. After 20 in one out of a million. Choose the cheater in the animation and see in which round they are caught.</p>
{run('schnorr_zkp')}
{steps('Schnorr identification, one round', [
    'Commit: the prover picks a random r, sends t = g<sup>r</sup> mod p.',
    'Challenge: the verifier sends a random c.',
    'Respond: the prover sends s = r + c x mod q.',
    'Check: the verifier accepts if g<sup>s</sup> = t &middot; y<sup>c</sup> mod p, which holds because g<sup>r + cx</sup> = g<sup>r</sup>(g<sup>x</sup>)<sup>c</sup>.'])}
{fxs(fx('Schnorr check', 'g<sup>s</sup> &equiv; t &middot; y<sup>c</sup> (mod p), with s = r + cx mod q', 'Toy p = 23, q = 11, g = 4, x = 7, y = 8. r = 3, c = 5: t = 18, s = 38 mod 11 = 5, g<sup>5</sup> = 12 and 18 &middot; 8<sup>5</sup> = 18 &middot; 16 = 288 &equiv; 12.', key=True),
     fx('Soundness error', 'Pr[cheater passes n rounds] = (1/|C|)<sup>n</sup>', 'Binary challenges: 2<sup>&minus;20</sup> &asymp; one in a million after 20 rounds. With c from a group of size 2<sup>256</sup>, one round is enough.', key=True),
     fx('Fiat-Shamir', 'c = H(t, y, message)', 'The hash plays the verifier. The result is a Schnorr signature, the ancestor of EdDSA.'))}
<h3>Why Victor cannot take anything home</h3>
<p>Now the finest part. Victor filmed everything. He shows it to a friend. The friend shrugs: &ldquo;You agreed beforehand what the coin would show.&rdquo; And he is right. Victor could have made such a film without Peggy, by first tossing the coin and then thinking up something to go with it. So there is nothing in the film that he could not have made himself. And therefore he did not learn anything.</p>
<p>He was convinced because he knows that he had not told her beforehand. He cannot give this knowledge to anyone else.</p>
{deep('Why Schnorr is zero knowledge and sound', '<p><b>Zero knowledge (honest verifier)</b>: a simulator who does not know x picks c and s at random and sets t = g<sup>s</sup> y<sup>&minus;c</sup>. The triple (t, c, s) has exactly the same distribution as a real one, so a transcript teaches nothing. This is exactly the cheater&rsquo;s trick in the program, which only works when the challenge is known before t is sent. <b>Soundness (special soundness)</b>: if a prover can answer two different challenges c and c&prime; for the same t, then s &minus; s&prime; = (c &minus; c&prime;)x, so x = (s &minus; s&prime;)/(c &minus; c&prime;) mod q. A prover who passes often must know x. The same algebra explains why reusing r in ECDSA or Schnorr signatures leaks the private key, the flaw behind the 2010 PlayStation 3 break.</p>')}
<h3>Without Victor</h3>
<p>If one lets a fingerprint toss the coin, then nobody else is needed. The fingerprint is calculated from what Peggy said first. So she could not have known it beforehand. This turns a conversation into something that one can send. And if the message is also kneaded in, then it is a signature. You have seen it already, in the chapter about curves.</p>
{table(['Proof system', 'Year', 'Proof size', 'Setup', 'Used in'], [
    ['Schnorr / Sigma protocols', '1989', 'A few group elements', 'None', 'Signatures, password protocols'],
    ['Groth16 SNARK', '2016', '3 group elements, about 128 to 192 bytes', 'Trusted setup per circuit', 'Zcash (from 2018), many blockchains'],
    ['PLONK', '2019', 'About 0.5 to 1 KB', 'One universal trusted setup', 'Rollups'],
    ['STARK', '2018', 'Tens to hundreds of KB', 'None, hash based, believed quantum safe', 'StarkNet, provable computation'],
    ['Bulletproofs', '2018', 'About 0.7 KB for a 64 bit range', 'None', 'Monero amounts']])}
''', kw=['zero knowledge proof', 'ZKP', 'Ali Baba cave', 'completeness', 'soundness', 'simulator', 'Schnorr identification', 'Sigma protocol', 'Fiat-Shamir', 'SNARK', 'Groth16', 'PLONK', 'STARK', 'Bulletproofs', 'Zcash', 'trusted setup'])

K.lesson('he', 'Homomorphic encryption', f'''
<h3>The glove box</h3>
<p>In laboratories there are glass boxes with two gloves built into the side. You put your hands in and work with what is inside. You can move it, pour it together, weigh it. But you cannot take anything out, and if you covered the glass, you would not know what you are working with either.</p>
<p>A server that adds up your salaries without seeing one of them works in such a box.</p>
{viz('cypaillier')}
<h3>228 times 512</h3>
<p>The animation locks 12 away and gets 228. It locks away 9 and gets 512. The server multiplies the two and gets 361. It has no idea what it has just done. The owner of the key opens 361 and reads 21. 12 plus 9.</p>
<p>Multiplying outside is adding inside. If you try 30 and 10, 5 comes out and not 40, because the wheel only has 35 places. With real keys the wheel is so big that this never happens.</p>
{run('paillier')}
<h3>Three lines</h3>
<p>The sum of the salaries is 232,000 both ways. Three times 52,000 is 156,000, also without opening anything. And the third line, the same salary, encrypted twice, looks different. Otherwise the server could see who earns the same.</p>
{wwh('<b>Homomorphic encryption</b>: there are operations &#8853; on ciphertexts and + on plaintexts with Dec(Enc(a) &#8853; Enc(b)) = a + b. Partially homomorphic schemes support one operation, fully homomorphic (FHE) schemes support addition and multiplication any number of times.',
     'It lets you hand data to an untrusted cloud or a counting server and still get useful results, while the data stays encrypted the whole time.',
     'Paillier: c = g<sup>m</sup> r<sup>n</sup> mod n<sup>2</sup>. Multiplying ciphertexts multiplies g powers, which adds exponents. FHE schemes hide messages in lattice noise and add and multiply polynomials.')}
{fxs(fx('Paillier encryption', 'c = g<sup>m</sup> r<sup>n</sup> (mod n<sup>2</sup>), with g = n + 1', 'Toy n = 35 (p = 5, q = 7), n<sup>2</sup> = 1225, g = 36, random r coprime to n.', key=True),
     fx('Paillier decryption', 'm = L(c<sup>&lambda;</sup> mod n<sup>2</sup>) &middot; &mu; (mod n), with L(u) = (u &minus; 1)/n', '&lambda; = lcm(4, 6) = 12, &mu; = &lambda;<sup>&minus;1</sup> mod 35 = 3, because 12 &middot; 3 = 36 &equiv; 1.', key=True),
     fx('Additive homomorphism', 'Enc(a) &middot; Enc(b) = Enc(a + b mod n), and Enc(a)<sup>k</sup> = Enc(k a mod n)', 'Toy: a = 20, b = 22 decrypt to 42 mod 35 = 7. Sums wrap round n, so real keys use a 2048 bit n.', key=True),
     fx('Why g = n + 1 works', '(1 + n)<sup>m</sup> &equiv; 1 + m n (mod n<sup>2</sup>)', 'By the binomial theorem every term with n<sup>2</sup> vanishes, so the message sits in a linear term that L reads off.'))}
<h3>Why not everybody does it</h3>
<p>With this method you can add, not multiply. With others you can multiply and not add. In 2009 somebody showed for the first time how to do both, any number of times. With this one can in principle run any program in the glove box. It was a million times slower than without gloves. Today it is a thousand times for some things. For a phone number that is to be looked up in a list of spam callers this is all right. For a film it is not.</p>
{table(['Scheme', 'Type', 'Operations', 'Typical use'], [
    ['Textbook RSA', 'Partial', 'Multiply', 'A teaching example only, unpadded RSA is insecure'],
    ['ElGamal', 'Partial', 'Multiply (or add in the exponent)', 'Helios and other e-voting tallies'],
    ['Paillier (1999)', 'Partial', 'Add, multiply by a known constant', 'Sums, votes, threshold protocols'],
    ['BGV, BFV (2011, 2012)', 'Fully (levelled plus bootstrapping)', 'Exact integer add and multiply', 'Private lookups, Apple Live Caller ID'],
    ['CKKS (2017)', 'Fully, approximate', 'Real number arithmetic', 'Encrypted machine learning inference'],
    ['TFHE (2016)', 'Fully', 'Fast bootstrapped gates and lookups', 'General programs on encrypted bits']])}
''', kw=['homomorphic encryption', 'Paillier', 'additive homomorphism', 'semantic security', 'fully homomorphic encryption', 'FHE', 'Gentry', 'bootstrapping', 'BGV', 'BFV', 'CKKS', 'TFHE', 'Microsoft SEAL', 'OpenFHE', 'ElGamal', 'e-voting'])

K.lesson('mpc', 'Secure multiparty computation', f'''
<h3>Average salary at the regulars&rsquo; table</h3>
<p>Four friends are sitting together, and somebody asks: &ldquo;What do we earn on average?&rdquo; Embarrassed silence. Then somebody has an idea. The first thinks of a random number, adds their salary and whispers the result to the second. That one adds theirs and whispers on. In the end the first takes off the random number and divides by four.</p>
<p>Everybody has heard a number, and nobody knows anything about anyone else. Except if two of them talk to each other afterwards, the one before me and the one after me. Then they know mine. The method in this lesson does it a little better.</p>
{run('mpc_sum')}
<h3>Everybody receives nonsense</h3>
<p>Three hospitals want to know how many patients they have altogether. Each breaks its number into three pieces that are pure chance and only yield the number together. One piece it keeps, the others it sends to the other two. City Care receives 69856181 and so on, three huge random numbers. With this it can do nothing.</p>
<p>Then each adds up what it has, and only this is announced. The three sums give 5,125. It is right. And no one has learned the number of anyone else.</p>
{wwh('<b>MPC</b>: n parties with inputs x<sub>1</sub>, &hellip;, x<sub>n</sub> compute y = f(x<sub>1</sub>, &hellip;, x<sub>n</sub>) so that each learns y and nothing more than y implies. Security is defined by comparison with an ideal trusted third party.',
     'It replaces the trusted middleman when competitors, hospitals or governments must combine data that law or business keeps private.',
     'Secret share each input, compute on shares (addition is free, multiplication needs interaction such as Beaver triples), and reveal only the output. Two party protocols often use garbled circuits and oblivious transfer instead.')}
{fxs(fx('Additive sharing', 'x = x<sub>1</sub> + x<sub>2</sub> + &hellip; + x<sub>n</sub> (mod M), with x<sub>1</sub> to x<sub>n&minus;1</sub> random', 'Toy M = 101: x = 40 with parts 77 and 15 needs a last part (40 &minus; 77 &minus; 15) mod 101 = 49.', key=True),
     fx('Secure aggregation mask', 'client a sends u<sub>a</sub> + m<sub>ab</sub>, client b sends u<sub>b</sub> &minus; m<sub>ab</sub>', 'The masks cancel in the sum. With n clients there are n(n &minus; 1)/2 pairwise masks, 4950 for 100 clients.', key=True),
     fx('Threat models', 'semi honest (follow the protocol, try to learn more) versus malicious (deviate at will)', 'Malicious security costs more: MACs on shares (SPDZ, 2012) or cut and choose for garbled circuits.'))}
<h3>Do it with small numbers</h3>
<p>The wheel has 101 places. You want to hide 40. Choose 77 and 15 at random. The third has to fit: 40 minus 77 minus 15 is minus 52, plus 101 is 49. Now give away 77 and 15. Neither tells anybody anything about the 40.</p>
{table(['Deployment', 'Year', 'Technique', 'What stayed private'], [
    ['Danish sugar beet auction', '2008', 'Three party secret sharing', 'About 1200 farmers&rsquo; bids'],
    ['Boston wage gap study', '2015 onwards', 'Secret sharing in a web app', 'Each employer&rsquo;s salaries by gender'],
    ['Private set intersection (Google Password Checkup)', '2019 onwards', 'PSI, oblivious PRFs', 'Contact lists, leaked password checks'],
    ['Threshold wallets (FROST, RFC 9591)', '2024', 'Shamir shares plus Schnorr', 'The full private key never exists'],
    ['Federated learning secure aggregation', '2017', 'Pairwise masks plus Shamir for dropouts', 'Each phone&rsquo;s model update']])}
<h3>The sugar beets</h3>
<p>The first row is my favourite. In 2008 about 1,200 Danish farmers wanted to trade contracts for sugar beets. If the factory had seen their bids, it would have known who was in a tight spot. So the bids were broken into pieces, and three computers calculated the price together, none of which could have read a bid. The farmers were asked afterwards. Most of them said that it had been important to them. They did not have to understand how it works.</p>
{note('The Federated Learning chapter in the Advanced section builds on this: FedAvg, secure aggregation with dropouts, differential privacy noise and attacks such as gradient inversion and poisoning.', 'tip')}
''', kw=['secure multiparty computation', 'MPC', 'Yao', 'garbled circuits', 'oblivious transfer', 'GMW', 'additive secret sharing', 'Beaver triples', 'SPDZ', 'semi honest', 'malicious', 'sugar beet auction', 'wage gap', 'private set intersection', 'PSI', 'threshold signatures', 'FROST', 'secure aggregation', 'federated learning'])

K.lesson('versus', 'The privacy tools compared', f'''
<h3>Which one for which quarrel</h3>
<p>The siblings with the house need different tools for different evenings. So that nobody sells alone: share the secret. For drawing lots over the phone: envelopes. If one has to prove that he has 10,000 euros without saying how much more: the cardboard with the hole. If the bank is to add something up without seeing it: the glove box. If they add it up together, without a bank: the regulars&rsquo; table.</p>
{versus('Cryptographic privacy tools', ['', 'Secret sharing', 'Commitment', 'Zero knowledge proof', 'Homomorphic encryption', 'MPC'], [
    ['Goal', 'Split a secret among holders', 'Lock a value, reveal later', 'Prove a fact about a secret', 'Compute on encrypted data', 'Compute jointly on private inputs'],
    ['Parties', 'Dealer and n holders', 'Committer and verifier', 'Prover and verifier', 'Client and one server', 'Two or more'],
    ['Assumption', 'None (information theoretic)', 'Hash or discrete log', 'Discrete log, pairings or hashes', 'Factoring (Paillier) or lattices (FHE)', 'Honest majority or OT and encryption'],
    ['Speed', 'Very fast', 'Very fast', 'Fast to verify, slow to prove for big programs', 'Slowest, 10<sup>3</sup> to 10<sup>6</sup> times', 'Moderate, network bound'],
    ['Example', 'Root key ceremonies', 'Sealed bids', 'Zcash, age proofs', 'Apple Live Caller ID', 'Sugar beet auction, wallets']],
    'Use secret sharing for keys, commitments and ZK proofs for verifiable claims, HE when one untrusted server must compute alone, and MPC when several parties hold the data.')}
<h3>Look at the row with the parties</h3>
<p>It helps with choosing. If there is only one server and it is to work alone, it has to be the glove box. If there are several people and they do not all join forces against one, the regulars&rsquo; table is many times faster. If it is only about proving something, neither of the two is needed.</p>
<p>And look at the row with the speed. Whoever says &ldquo;Then we will do it with homomorphic encryption&rdquo; should have asked before whether a sheet of paper in an envelope would not do.</p>
''', kw=['comparison', 'trusted execution environment', 'SGX', 'SEV', 'Foreshadow', 'differential privacy'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The trick and the trapdoor</h3>
<p>Whoever sees a magic trick for the first time is amazed. The second time they look at the hands. At some point they can do it themselves, and then something strange happens: it does not become less beautiful. You just begin to see how carefully it was built.</p>
{ladder(
    '<p>A group can share a secret so that only enough members together can open it. You can prove you know something without showing it. Some encryption lets a computer add numbers it cannot read.</p>',
    '<p>Shamir sharing and Lagrange interpolation mod p, hash and Pedersen commitments, Schnorr rounds and Fiat-Shamir, Paillier encryption and its additive property, additive shares and masked sums.</p>',
    '<p>Simulation based definitions, special soundness and rewinding, Feldman and Pedersen VSS, OT and garbled circuits, Beaver triples and SPDZ, R1CS, QAP and KZG commitments, FHE noise budgets and bootstrapping.</p>',
    '<p>Prover efficiency (folding schemes, lookup arguments), lattice and hash based post quantum ZK, FHE accelerators, MPC with dishonest majorities at scale, and combining MPC, HE and differential privacy in federated learning.</p>')}
<h3>Begin with paper</h3>
<p>You do not need a computer for this chapter. Do the thing with the average salary at the next family party, with the number of pairs of shoes everybody owns. Do the thing with the envelope with children. Whoever has once played it understands the formulas afterwards in a different way.</p>
{grow('Explain what each tool is for with one everyday example.',
      'Run and check the toy programs and do the maths by hand.',
      'Reason about security definitions, costs and how to combine the tools.')}
''', kw=['beginner', 'expert', 'simulation', 'rewinding', 'R1CS', 'QAP', 'KZG', 'folding schemes', 'noise budget'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What not having to ask is worth</h3>
<p>One example. Eight clinics want to know how often a rare side effect occurs. If everybody hands over their data, eight contracts are needed, eight data protection officers, and nine months. That is about 120 hours of work each time, 960 hours at 80 euros, 76,800 euros.</p>
<p>With breaking into pieces nobody hands over a patient record. Setting it up takes 160 hours, 12,800 euros, and the eight officers still have to have a look at it, but they look at the same thing. The biggest gain is one that is hard to calculate: the question was asked at all.</p>
<h3>A second example: the fishermen of Nida</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Nida on the Curonian Spit in Lithuania eleven families smoke fish and sell it to visitors. In spring they agree with a supplier on the wood. Whoever orders most gets a better price, and everybody pretended to order less than they did, so as not to be laughed at or pressed. Every year they paid too much.</p>
<p>Rasa Jankutė, who runs the smokehouse at the harbour and was a maths teacher before that, suggested something at the spring meeting. &ldquo;I want to know how much we need altogether. I do not want to know who.&rdquo; Silence. Old Vytas said: &ldquo;You can tell by the smoke.&rdquo;</p>
<p>She gave out slips of paper. Everybody was to split their number into eleven parts, ten of them invented, some also with a minus, and the last so that it adds up. Then everybody gave one part to each of the others. They sat there and calculated, some with their tongue between their teeth. Then each added up what was lying in front of them and read it out aloud. Eleven strange numbers. Rasa added them up on the blackboard: 214 cubic metres.</p>
<p>It was more than twice as much as they had told the supplier the year before.</p>
<p>They did it a second time, because Vytas did not believe it. 209. Rasa thought about that. Somebody had miscalculated, or somebody had given a different number. &ldquo;We cannot find out who&rdquo;, she said. &ldquo;That is the point of it.&rdquo; There was grumbling. For the first time she saw the other side of the matter: whoever hides everything also hides mistakes.</p>
<p>The third time everybody first wrote their number on a slip, put it in an envelope and signed the envelope. If it did not work out again, all of them would be opened. It worked out: 211. They burned the envelopes in Vytas&rsquo;s oven, together, so that everybody saw it.</p>
<p>The price per cubic metre fell from 61 to 48 euros. That was 2,743 euros in the whole village.</p>
<p>One week later a man from the tax office rang Rasa up. He had heard that there was now a figure for how much was being smoked in Nida. She said, quite truthfully, that she did not know anything about any single family.</p>
<h3>A wrong belief: if nobody sees the data, nothing can go wrong</h3>
<p>It sounds like the ideal solution. No one sees anything, so everything is safe.</p>
<p>But look at what came out in the end: a sum. With eleven families it says little about a single one. With two it says everything, for each can take off their own. And whoever asks twice, once with and once without Vytas, knows what Vytas has. The method protects the way. It does not protect the result.</p>
<p>And it hides more than was wanted. A wrong number, whether by mistake or on purpose, no longer stands out. So ask two things: what does the result give away, and how would we notice that somebody has put in nonsense?</p>
<h3>What you should take with you</h3>
<p>Two points say nothing about where the curve begins, three say everything. An envelope needs salt, and it cannot be perfectly dense and perfectly firm at the same time. The cardboard with the hole convinces without giving anything away. Multiplying outside is adding inside. Break your number into nonsense and give the nonsense to the others. And think of what the result itself tells.</p>
<p>Something for today: play the thing with the average at the table, with something harmless. Pairs of shoes, cups of coffee a day, unread emails. Afterwards ask whether anybody would have said it out loud. The difference is what these tools are for.</p>
{recap([
    '<b>Shamir</b> (1979): secret s = f(0) of a random degree k &minus; 1 polynomial mod p. Any k shares rebuild by Lagrange, k &minus; 1 reveal nothing.',
    '<b>Commitments</b>: hiding and binding. Hash with salt, or Pedersen C = g<sup>m</sup>h<sup>r</sup>, which is perfectly hiding and additive.',
    '<b>Zero knowledge</b> (GMR 1985): completeness, soundness, zero knowledge. Cave story, cheater passes n binary rounds with 2<sup>&minus;n</sup>.',
    '<b>Schnorr</b>: t = g<sup>r</sup>, challenge c, s = r + cx, check g<sup>s</sup> = t y<sup>c</sup>. Fiat-Shamir hashes the challenge and gives a signature.',
    '<b>SNARKs and STARKs</b>: Groth16 about 128 to 192 bytes with trusted setup, STARKs larger but hash based and transparent.',
    '<b>Paillier</b> (1999): c = g<sup>m</sup>r<sup>n</sup> mod n<sup>2</sup>. Multiplying ciphertexts adds plaintexts. Gentry (2009) gave FHE with bootstrapping.',
    '<b>MPC</b>: Yao garbled circuits, GMW, additive shares. Sugar beet auction 2008, wage gap study, FROST wallets.',
    '<b>Secure aggregation</b> (Bonawitz et al. 2017): masks that cancel in the sum, the bridge to federated learning.'],
    'This completes the cryptography section. The next section, Network and Systems Security, applies it to networks, operating systems and the cloud.')}
{files('Three tasks: additive shares that sum to a value, Shamir rebuild by Lagrange interpolation, and summing Paillier ciphertexts without decrypting each one.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In a 3 of 5 Shamir scheme, what can 2 share holders learn about the secret?', ['Two thirds of it', 'Nothing at all', 'Its first digit', 'Its length only'], 1, 'Perfect secrecy.', 'Every possible secret fits a degree 2 polynomial through any 2 points, so all secrets stay equally likely.')
K.quiz('e', 'Which two properties must a commitment have?', ['Fast and small', 'Hiding and binding', 'Public and private', 'Signed and dated'], 1, 'Envelope.', 'Hiding keeps the value secret until opening, binding stops you opening it to something else.')
K.quiz('e', 'A zero knowledge proof convinces the verifier that a statement is true and reveals', ['The secret', 'Nothing beyond the truth of the statement', 'Half the secret', 'The prover’s identity'], 1, 'Zero.', 'The verifier could have produced the same transcript alone, so it learns nothing new.')
K.quiz('e', 'Additively homomorphic encryption lets a server', ['Read the data', 'Add encrypted numbers and return an encrypted sum', 'Break the key', 'Compress the data'], 1, 'Paillier.', 'Multiplying Paillier ciphertexts adds the hidden numbers.')
K.quiz('m', 'Why must a hash commitment to "yes" or "no" include a random salt?', ['To make it shorter', 'Without it anyone can hash both options and compare', 'Hashes need salt to run', 'For binding'], 1, 'Small value sets.', 'Hiding fails when the value space can be searched.')
K.quiz('m', 'In the cave story, a bluffer survives 10 rounds with probability', ['1/10', '1/1024', '1/2', '0'], 1, '(1/2)<sup>10</sup>.', 'Each round is a fair guess, so 2<sup>&minus;10</sup> = 1/1024.')
K.quiz('m', 'The Fiat-Shamir transform replaces the verifier’s challenge with', ['A fixed number', 'A hash of the commitment, public key and message', 'The secret key', 'A timestamp'], 1, 'Random oracle.', 'This turns an interactive proof into a non interactive one, a signature when a message is included.')
K.quiz('m', 'Why is Paillier encryption randomised with r<sup>n</sup>?', ['To speed it up', 'So the same message gives different ciphertexts and cannot be matched', 'To add a signature', 'To shrink ciphertexts'], 1, 'Semantic security.', 'Without randomness, equal salaries would be visible as equal ciphertexts.')
K.quiz('m', 'In additive secret sharing over three parties, what does each party receive from the others?', ['Their full inputs', 'One random looking part of each input', 'Their keys', 'Nothing'], 1, 'Parts.', 'Each part alone is uniform. Only the sum of all parts reveals the input.')
K.quiz('h', 'If a Schnorr prover answers two different challenges for the same commitment t, an extractor gets x =', ['s + s&prime;', '(s &minus; s&prime;)/(c &minus; c&prime;) mod q', 'c &middot; c&prime;', 't / y'], 1, 'Special soundness.', 's &minus; s&prime; = (c &minus; c&prime;)x. The same fact leaks keys when a signer reuses a nonce.')
K.quiz('h', 'What did Gentry’s 2009 bootstrapping solve?', ['Key distribution', 'Noise growth that limited how many operations FHE could do', 'Slow RSA', 'Quantum attacks on AES'], 1, 'Refresh.', 'Evaluating decryption homomorphically resets the noise so computation can continue without limit.')
K.quiz('h', 'Why is a Pedersen commitment perfectly hiding?', ['It uses AES', 'For every m there is an r that gives the same C, so C carries no information about m', 'It is very large', 'h is secret'], 1, 'All openings exist.', 'h generates the group, so g<sup>m</sup>h<sup>r</sup> is uniform when r is uniform.')
K.quiz('h', 'What does secure aggregation in federated learning hide from the server?', ['The final model', 'Each client’s individual update, revealing only the sum', 'The number of clients', 'The learning rate'], 1, 'Masks cancel.', 'Bonawitz et al. (2017) use pairwise masks plus Shamir shares to handle clients that drop out.')
K.quiz('x', 'In the style of an MIT 6.875 question: what goes wrong if someone keeps the secret trapdoor from a Groth16 trusted setup?', ['Nothing', 'They can forge proofs of false statements, so soundness fails while zero knowledge still holds', 'All witnesses leak', 'Proofs become larger'], 1, 'Toxic waste.', 'Zero knowledge still holds, but the trapdoor from the setup breaks soundness. Ceremonies use many participants so one honest one suffices.')
K.quiz('x', 'In the style of an IIT Madras cryptography exam: can a commitment scheme be both perfectly hiding and perfectly binding?', ['Yes, Pedersen is', 'No: perfect hiding means other openings exist, and an unbounded committer could find one', 'Yes, with hashes', 'Only with quantum computers'], 1, 'Counting.', 'If C is consistent with every m, binding can only be computational. Pedersen picks perfect hiding, hash commitments are both computational.')

K.calc('e', 'A 3 of 5 Shamir scheme uses a polynomial of what degree?', '2', 'k &minus; 1.', ['k = 3 points fix the polynomial.', 'Degree = 3 &minus; 1.', eq('degree 2')], check=3 - 1)
K.calc('e', 'How many different groups of 3 people from 5 share holders can rebuild the secret?', '10', '5 choose 3.', ['C(5, 3) = 5! / (3! 2!).', '120 / 12 = 10.', eq('10 groups')], check=__import__('math').comb(5, 3))
K.calc('e', 'Binary challenges: a cheater passes n rounds with probability 2<sup>&minus;n</sup>. For n = 10, that is 1 in how many?', '1024', '2<sup>10</sup>.', ['Each round is a coin flip.', '2<sup>10</sup> = 1024.', eq('1 in 1024')], check=2 ** 10)
K.calc('m', 'Shamir toy: f(x) = 7 + 3x + 2x<sup>2</sup> mod 11. What is share f(2)?', '10', 'Evaluate then reduce.', ['7 + 6 + 8 = 21.', '21 mod 11 = 10.', eq('share (2, 10)')], check=(7 + 3 * 2 + 2 * 4) % 11)
K.calc('m', 'A line mod 11 has shares (1, 5) and (2, 9). What is the secret f(0)?', '1', 'Lagrange: y<sub>1</sub> &middot; 2/(2 &minus; 1) + y<sub>2</sub> &middot; 1/(1 &minus; 2).', ['5 &middot; 2 = 10.', '9 &middot; (&minus;1) = &minus;9.', eq('10 &minus; 9 = 1')], check=(5 * 2 - 9) % 11)
K.calc('m', 'Schnorr toy: p = 23, g = 4, secret x = 7. What is the public key y = g<sup>x</sup> mod p?', '8', 'Square and multiply.', ['4<sup>2</sup> = 16, 4<sup>4</sup> = 256 &equiv; 3.', '4<sup>7</sup> = 3 &middot; 16 &middot; 4 = 192 &equiv; 8.', eq('y = 8')], check=pow(4, 7, 23))
K.calc('m', 'Same toy, q = 11. With r = 3 and challenge c = 5, what is the response s = r + c x mod q?', '5', '3 + 35.', ['3 + 5 &middot; 7 = 38.', '38 mod 11 = 5.', eq('s = 5')], check=(3 + 5 * 7) % 11)
K.calc('m', 'Pedersen toy: C = 4<sup>2</sup> &middot; 9<sup>3</sup> mod 23. What is C?', '3', '9<sup>3</sup> = 729.', ['4<sup>2</sup> = 16, 729 mod 23 = 16.', '16 &middot; 16 = 256, 256 mod 23 = 3.', eq('C = 3')], check=pow(4, 2, 23) * pow(9, 3, 23) % 23)
K.calc('h', 'Paillier toy with p = 5, q = 7. What is &lambda; = lcm(p &minus; 1, q &minus; 1)?', '12', 'lcm(4, 6).', ['4 = 2<sup>2</sup>, 6 = 2 &middot; 3.', 'lcm = 2<sup>2</sup> &middot; 3.', eq('&lambda; = 12')], check=__import__('math').lcm(4, 6))
K.calc('h', 'Same toy: n = 35. What is &mu; = &lambda;<sup>&minus;1</sup> mod n?', '3', '12 &middot; &mu; &equiv; 1 (mod 35).', ['12 &middot; 3 = 36.', '36 mod 35 = 1.', eq('&mu; = 3')], check=pow(12, -1, 35))
K.calc('h', 'Same toy: Enc(20) &middot; Enc(22) is decrypted. What number comes out?', '7', 'Sums wrap round n = 35.', ['20 + 22 = 42.', '42 mod 35 = 7.', eq('7, so real n must exceed any possible sum')], check=(20 + 22) % 35)
K.calc('h', 'Additive shares mod 101: secret 40, first two parts 77 and 15. What is the third part?', '49', '(40 &minus; 77 &minus; 15) mod 101.', ['40 &minus; 92 = &minus;52.', '&minus;52 + 101 = 49.', eq('49')], check=(40 - 77 - 15) % 101)
K.calc('x', 'Secure aggregation with pairwise masks: how many masks are needed for 100 clients?', '4950', 'One per pair.', ['n(n &minus; 1)/2.', '100 &middot; 99 / 2 = 4950.', eq('4950 pairs')], check=100 * 99 // 2)
K.calc('x', 'With binary challenges, what is the smallest number of rounds n so a cheater’s chance 2<sup>&minus;n</sup> is below one in a million?', '20', '2<sup>20</sup> = 1048576.', ['2<sup>19</sup> = 524288, still below 10<sup>6</sup>.', '2<sup>20</sup> = 1048576 &gt; 10<sup>6</sup>.', eq('n = 20')], check=next(n for n in range(1, 64) if 2 ** n > 10 ** 6))

K.assign('additive_shares', 'e', 'Finish a set of additive shares',
         '<p>Write <code>finish_shares(value, parts, M)</code>. You are given the random parts for all parties but the last. Return the full list of parts, with the last part chosen so that all parts add up to <code>value</code> modulo <code>M</code>. Every part must be between 0 and M &minus; 1.</p>',
         '''
def finish_shares(value, parts, M):
    # your code here
    pass
''', [('finish_shares(40, [77, 15], 101)', [77, 15, 49]), ('finish_shares(5, [1, 2, 3], 11)', [1, 2, 3, 10]), ('sum(finish_shares(1840, [123456, 98765], 2 ** 61 - 1)) % (2 ** 61 - 1)', 1840)],
         '''
def finish_shares(value, parts, M):
    last = (value - sum(parts)) % M
    return list(parts) + [last]
''', 'The last part is value minus the sum of the others, reduced mod M.', '<p>Python&rsquo;s % always returns a value from 0 to M &minus; 1 for positive M, even when the left side is negative, so &minus;52 % 101 gives 49 directly.</p>')
K.assign('shamir_rebuild', 'm', 'Rebuild a Shamir secret',
         '<p>Write <code>rebuild(shares, P)</code>, where <code>shares</code> is a list of [x, y] pairs on a polynomial mod the prime P. Use Lagrange interpolation at x = 0 and return the secret f(0) from 0 to P &minus; 1. Use <code>pow(d, -1, P)</code> for a modular inverse.</p>',
         '''
def rebuild(shares, P):
    # your code here
    pass
''', [('rebuild([[1, 1], [2, 10], [3, 1]], 11)', 7), ('rebuild([[2, 10], [4, 7], [5, 6]], 11)', 7), ('rebuild([[1, 5], [2, 9]], 11)', 1)],
         '''
def rebuild(shares, P):
    total = 0
    for i, (xi, yi) in enumerate(shares):
        num, den = 1, 1
        for j, (xj, yj) in enumerate(shares):
            if i != j:
                num = num * (-xj) % P
                den = den * (xi - xj) % P
        total = (total + yi * num * pow(den, -1, P)) % P
    return total
''', 'For each share multiply (0 &minus; x<sub>j</sub>) on top and (x<sub>i</sub> &minus; x<sub>j</sub>) below over all other shares, then add y<sub>i</sub> times top times the inverse of below.', '<p>Different groups of 3 shares from f(x) = 7 + 3x + 2x<sup>2</sup> all give 7, which is the threshold property. Two shares of that parabola would give a wrong but valid looking number.</p>')
K.assign('paillier_sum', 'h', 'Sum Paillier ciphertexts',
         '<p>Toy Paillier key: n = 35, g = 36, &lambda; = 12, &mu; = 3. Write <code>paillier_sum(ciphertexts, n, lam, mu)</code> that multiplies all ciphertexts mod n<sup>2</sup> and then decrypts the product with m = L(c<sup>&lambda;</sup> mod n<sup>2</sup>) &middot; &mu; mod n, where L(u) = (u &minus; 1) // n. The ciphertexts 88, 512 and 257 hide 4, 9 and 5.</p>',
         '''
def paillier_sum(ciphertexts, n, lam, mu):
    # your code here
    pass
''', [('paillier_sum([88], 35, 12, 3)', 4), ('paillier_sum([88, 512], 35, 12, 3)', 13), ('paillier_sum([88, 512, 257], 35, 12, 3)', 18)],
         '''
def paillier_sum(ciphertexts, n, lam, mu):
    n2 = n * n
    c = 1
    for x in ciphertexts:
        c = c * x % n2
    L = (pow(c, lam, n2) - 1) // n
    return L * mu % n
''', 'Start with c = 1, multiply in each ciphertext mod n * n, then apply L and multiply by mu mod n.', '<p>The server that multiplies never needs &lambda; or &mu;. Only the key holder decrypts the total, which is how encrypted tallies work. 88 = 36<sup>4</sup> &middot; 2<sup>35</sup> mod 1225, so it encrypts 4 with r = 2.</p>')

K.must('Shamir', 's = f(0), degree k &minus; 1 mod p, share (i, f(i)). Lagrange at 0: &sum; y<sub>i</sub> &prod; x<sub>j</sub>/(x<sub>j</sub> &minus; x<sub>i</sub>). k &minus; 1 shares: nothing. VSS checks shares.')
K.must('Commitments', 'Hiding plus binding. SHA-256(salt &#8214; m). Pedersen g<sup>m</sup>h<sup>r</sup>: perfectly hiding, binding by DL, additive. Never both perfect.')
K.must('Zero knowledge', 'Complete, sound, ZK (simulator). Cave: 2<sup>&minus;n</sup>. Schnorr: t = g<sup>r</sup>, s = r + cx, g<sup>s</sup> = t y<sup>c</sup>. Two answers extract x.')
K.must('Succinct proofs', 'Fiat-Shamir c = H(t, y, m). Groth16 about 128 to 192 bytes, trusted setup. PLONK universal. STARK transparent, hash based. Bulletproofs ranges.')
K.must('Homomorphic', 'Paillier c = g<sup>m</sup>r<sup>n</sup> mod n<sup>2</sup>, g = n + 1, m = L(c<sup>&lambda;</sup>)&mu;. Product adds. Gentry 2009 bootstrapping. BGV, BFV, CKKS, TFHE.')
K.must('MPC', 'Yao 1982 and garbled circuits 1986, GMW 1987, additive shares, Beaver triples, SPDZ. Sugar beet 2008. FROST RFC 9591. Secure aggregation 2017.')

T = K.topic(
    slug='cy-advcrypto', topic='cy-advcrypto', step=(3, 'Applied and modern cryptography', 'cy-c3', 'Certificates and TLS 1.3, the move to post quantum cryptography, and advanced tools: secret sharing, zero knowledge proofs and homomorphic encryption.', 'Advanced'),
    title='Advanced cryptography: secret sharing, zero knowledge, homomorphic encryption and MPC', short='Advanced tools', badge='1.3', minutes=90,
    lead='Cryptography for parties who do not fully trust each other: Shamir secret sharing with Lagrange interpolation, hash and Pedersen commitments, zero knowledge proofs from the cave story to Schnorr, Fiat-Shamir and SNARKs, Paillier homomorphic encryption with worked numbers and the path to FHE, and secure multiparty computation from Yao to secure aggregation for federated learning.',
    desc='advanced cryptography, Shamir secret sharing, threshold scheme, Lagrange interpolation, verifiable secret sharing, commitment scheme, hiding, binding, Pedersen commitment, zero knowledge proof, ZKP, Ali Baba cave, Schnorr identification, Sigma protocol, special soundness, Fiat-Shamir, SNARK, Groth16, PLONK, STARK, Bulletproofs, Zcash, trusted setup, homomorphic encryption, Paillier, fully homomorphic encryption, FHE, Gentry, bootstrapping, BGV, BFV, CKKS, TFHE, secure multiparty computation, MPC, Yao millionaires, garbled circuits, oblivious transfer, GMW, additive secret sharing, Beaver triples, SPDZ, private set intersection, FROST, threshold signatures, secure aggregation, federated learning',
    summary='Shamir secret sharing, commitments, zero knowledge proofs, Paillier and FHE, MPC and secure aggregation.',
    keywords=['secret sharing', 'Shamir', 'commitment', 'Pedersen', 'zero knowledge', 'Schnorr', 'SNARK', 'Paillier', 'FHE', 'MPC'],
    recap='<p>Split, lock, prove and compute without revealing: these tools let parties who do not trust each other still work on secrets together.</p>',
    added='2026-11-15')
