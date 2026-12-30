# Cryptography 3.1: certificates, PKI and TLS 1.3. Checked against RFC 5280, RFC 6962, RFC 8446, RFC 8448 (the key
# schedule values were checked by running the program), RFC 8555, RFC 6797, RFC 8996, the CA/Browser Forum Baseline
# Requirements and ballot SC-081 (2025), and the BEAST, CRIME, Lucky Thirteen, Heartbleed, POODLE, FREAK, Logjam, DROWN
# and ROBOT papers and advisories.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-tls')
K = Kit()

K.code('x509_real', r'''
# Real X.509 certificates: make a small CA, issue a server certificate, and verify it (pip install cryptography)
import datetime
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.x509.verification import PolicyBuilder, Store, VerificationError
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

now = datetime.datetime(2026, 11, 14, tzinfo=datetime.timezone.utc)

def name(text):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, text)])

ca_key = ec.generate_private_key(ec.SECP256R1())
ca_cert = (x509.CertificateBuilder()
           .subject_name(name("Demo Root CA")).issuer_name(name("Demo Root CA"))
           .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
           .not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + datetime.timedelta(days=3650))
           .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
           .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
           .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
           .sign(ca_key, hashes.SHA256()))

site_key = ec.generate_private_key(ec.SECP256R1())
site_cert = (x509.CertificateBuilder()
             .subject_name(name("shop.example")).issuer_name(ca_cert.subject)
             .public_key(site_key.public_key()).serial_number(x509.random_serial_number())
             .not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + datetime.timedelta(days=90))
             .add_extension(x509.SubjectAlternativeName([x509.DNSName("shop.example")]), critical=False)
             .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
             .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
             .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
             .sign(ca_key, hashes.SHA256()))

print("subject:", site_cert.subject.rfc4514_string(), "| issuer:", site_cert.issuer.rfc4514_string())
print("valid until:", site_cert.not_valid_after_utc.date(), "| signature hash:", site_cert.signature_hash_algorithm.name)

store = Store([ca_cert])
verifier = PolicyBuilder().store(store).time(now).build_server_verifier(x509.DNSName("shop.example"))
chain = verifier.verify(site_cert, [])
print("verified chain length:", len(chain))

wrong = PolicyBuilder().store(store).time(now).build_server_verifier(x509.DNSName("bank.example"))
try:
    wrong.verify(site_cert, [])
except VerificationError:
    print("bank.example rejected: the name does not match")
''')

K.code('chain_verify', r'''
# How a browser checks a certificate chain, with toy RSA keys and certificates as dictionaries
import hashlib
from datetime import date

def make_key(p, q, e=65537):
    n = p * q
    return {"n": n, "e": e, "d": pow(e, -1, (p - 1) * (q - 1))}

def digest(cert, n):
    text = repr(sorted((k, v) for k, v in cert.items() if k != "sig"))
    return int.from_bytes(hashlib.sha256(text.encode()).digest(), "big") % n

def sign(cert, issuer_key):
    cert["sig"] = pow(digest(cert, issuer_key["n"]), issuer_key["d"], issuer_key["n"])

root_key = make_key(1000000007, 998244353)              # toy primes, far too small for real use
mid_key = make_key(1000000009, 999999937)
site_key = make_key(1000000021, 999999929)

root = {"subject": "Toy Root CA", "issuer": "Toy Root CA", "ca": True, "key": (root_key["n"], 65537),
        "from": date(2020, 1, 1), "to": date(2035, 1, 1)}
mid = {"subject": "Toy Issuing CA", "issuer": "Toy Root CA", "ca": True, "key": (mid_key["n"], 65537),
       "from": date(2024, 1, 1), "to": date(2029, 1, 1)}
leaf = {"subject": "shop.example", "issuer": "Toy Issuing CA", "ca": False, "key": (site_key["n"], 65537),
        "names": ["shop.example", "www.shop.example"], "from": date(2026, 9, 1), "to": date(2026, 11, 30)}
sign(root, root_key)                                     # a root signs itself
sign(mid, root_key)
sign(leaf, mid_key)

trusted = {"Toy Root CA": root}                          # the browser's root store
revoked = set()

def check(chain, host, today):
    for cert, issuer in zip(chain, chain[1:] + [None]):
        issuer = issuer or trusted.get(cert["issuer"])
        if issuer is None:
            return "unknown issuer: " + cert["issuer"]
        n, e = issuer["key"]
        if pow(cert["sig"], e, n) != digest(cert, n):
            return "bad signature on " + cert["subject"]
        if not (cert["from"] <= today <= cert["to"]):
            return "expired or not yet valid: " + cert["subject"]
        if cert is not chain[0] and not cert["ca"]:
            return cert["subject"] + " is not allowed to issue certificates"
        if cert["subject"] in revoked:
            return "revoked: " + cert["subject"]
    if host not in chain[0]["names"]:
        return "name mismatch: certificate is not for " + host
    return "OK, chain trusted"

today = date(2026, 11, 14)
print("1.", check([leaf, mid], "shop.example", today))
print("2.", check([leaf, mid], "bank.example", today))
print("3.", check([leaf, mid], "shop.example", date(2026, 12, 25)))
leaf["names"].append("bank.example")                     # tampering breaks the signature
print("4.", check([leaf, mid], "bank.example", today))
leaf["names"].remove("bank.example")
revoked.add("shop.example")
print("5.", check([leaf, mid], "shop.example", today))
''', long=True)

K.code('ssl_context', r'''
# Safe TLS settings in Python's standard ssl module (no network needed to inspect them)
import ssl

ctx = ssl.create_default_context()        # the right starting point for a client
print("checks the server name:", ctx.check_hostname)
print("requires a valid certificate:", ctx.verify_mode == ssl.CERT_REQUIRED)
print("oldest version allowed:", ctx.minimum_version.name)

ctx.minimum_version = ssl.TLSVersion.TLSv1_3   # only when every server you talk to supports TLS 1.3
print("after hardening:", ctx.minimum_version.name)

# The dangerous pattern seen in many tutorials. It turns off every check above.
bad = ssl.create_default_context()
bad.check_hostname = False
bad.verify_mode = ssl.CERT_NONE
print("bad context verifies certificates:", bad.verify_mode != ssl.CERT_NONE, "-> any man in the middle wins")

print("OpenSSL in use:", ssl.OPENSSL_VERSION.split()[0], ssl.OPENSSL_VERSION.split()[1])
print("TLS 1.3 supported:", ssl.HAS_TLSv1_3)
''')

K.code('ct_merkle', r'''
# Certificate Transparency: a public append only log built as a Merkle tree (RFC 6962 hashing)
import hashlib

def leaf_hash(entry):
    return hashlib.sha256(b"\x00" + entry).digest()      # 0x00 marks a leaf

def node_hash(left, right):
    return hashlib.sha256(b"\x01" + left + right).digest()   # 0x01 marks an inner node

def root(hashes):
    if len(hashes) == 1:
        return hashes[0]
    k = 1
    while k * 2 < len(hashes):                          # largest power of two below the size
        k = k * 2
    return node_hash(root(hashes[:k]), root(hashes[k:]))

def proof(hashes, index):                               # the sibling hashes from the leaf up to the root
    if len(hashes) == 1:
        return []
    k = 1
    while k * 2 < len(hashes):
        k = k * 2
    if index < k:
        return proof(hashes[:k], index) + [("R", root(hashes[k:]))]
    return proof(hashes[k:], index - k) + [("L", root(hashes[:k]))]

def verify(entry, path, expected_root):
    h = leaf_hash(entry)
    for side, sibling in path:
        h = node_hash(h, sibling) if side == "R" else node_hash(sibling, h)
    return h == expected_root

certs = [f"certificate {i} for site{i}.example".encode() for i in range(7)]
hashes = [leaf_hash(c) for c in certs]
signed_root = root(hashes)                              # the log signs this and publishes it
print("log of", len(certs), "certificates, root", signed_root.hex()[:16], "...")

path = proof(hashes, 5)
print("inclusion proof for certificate 5 has", len(path), "hashes (about log2 of the log size)")
print("certificate 5 is in the log:", verify(certs[5], path, signed_root))
print("a forged certificate passes:", verify(b"certificate 5 for evil.example", path, signed_root))
print("a log of 1 billion entries needs about", (10 ** 9).bit_length(), "hashes per proof")
''', long=True)

K.code('tls_keyschedule', r'''
# The TLS 1.3 key schedule (RFC 8446, section 7.1), checked against the RFC 8448 example handshake
import hashlib
import hmac

def hkdf_extract(salt, ikm):
    return hmac.new(salt, ikm, hashlib.sha256).digest()

def hkdf_expand_label(secret, label, context, length):
    full = b"tls13 " + label
    info = length.to_bytes(2, "big") + bytes([len(full)]) + full + bytes([len(context)]) + context
    out, block, i = b"", b"", 1
    while len(out) < length:
        block = hmac.new(secret, block + info + bytes([i]), hashlib.sha256).digest()
        out, i = out + block, i + 1
    return out[:length]

def derive_secret(secret, label, messages):
    return hkdf_expand_label(secret, label, hashlib.sha256(messages).digest(), 32)

zeros = bytes(32)
early = hkdf_extract(zeros, zeros)                        # no pre shared key
print("early secret:    ", early.hex()[:16], "...")
print("matches RFC 8448:", early.hex() == "33ad0a1c607ec03b09e6cd9893680ce210adf300aa1f2660e1b22e10f170f92a")

derived = derive_secret(early, b"derived", b"")
print("derived:         ", derived.hex()[:16], "...")
print("matches RFC 8448:", derived.hex() == "6f2615a108c702c5678f54fc9dbab69716c076189c48250cebeac3576c3611ba")

ecdhe = bytes.fromhex("8bd4054fb55b9d63fdfbacf9f04b9f0d35e6d63f537563efd46272900f89492d")   # X25519 result in RFC 8448
handshake = hkdf_extract(derived, ecdhe)
print("handshake secret:", handshake.hex()[:16], "...")
print("matches RFC 8448:", handshake.hex() == "1dc826e93606aa6fdc0aadc12f741b01046aa6b99f691ed221a9f0ca043fbeac")

master = hkdf_extract(derive_secret(handshake, b"derived", b""), zeros)
print("master secret:   ", master.hex()[:16], "...")
print("every traffic key comes from these three steps, so it depends on the fresh ECDHE value")
''', long=True)

K.lesson('idea', 'Why we need PKI', f'''
<h3>&ldquo;I am from the gas board&rdquo;</h3>
<p>Someone is standing at the door in a blue jacket. &ldquo;I am from the gas board, I need to go into your cellar.&rdquo; The jacket proves nothing. So you ask for a pass. He shows one. You have never seen a pass from the gas board. How do you know that it is real?</p>
<p>You know because you trust somebody else. You ring the gas board, on the number that is in your own phone book, not on the one on the pass. The trust does not come from the man. It comes from the phone book.</p>
<p>In the browser there is this phone book. It is a list with about 150 names, and you have never looked at it.</p>
{wwh('<b>PKI</b> (public key infrastructure) is the system of certificate authorities, certificates, root stores and revocation that ties public keys to names such as domain names.',
     'Without it, a man in the middle could hand you his own public key and read everything. Encryption without authentication protects only against passive listeners.',
     'A CA checks that you control a domain, then signs a certificate containing your name and public key. Browsers trust a set of root CAs and verify a chain of signatures from your certificate up to one of them.')}
{src('RFC 5280 (X.509 profile), RFC 6962 and RFC 9162 (Certificate Transparency), RFC 8446 (TLS 1.3), RFC 8448 (example handshakes), RFC 8555 (ACME), RFC 6797 (HSTS), RFC 8996 (deprecating TLS 1.0 and 1.1), CA/Browser Forum Baseline Requirements and ballot SC-081 (2025).')}
<h3>What was missing up to now</h3>
<p>In the last three chapters you learned how two people who have never met agree on a secret. And there was the interpreter who sat in the middle and had two secrets. What was missing was an answer to the question: whose number is this? Mathematics cannot answer it. Somebody has to vouch for it.</p>
{table(['Version', 'Year', 'Status'], [
    ['SSL 2.0 and 3.0', '1995, 1996', 'Broken (DROWN, POODLE). Forbidden'],
    ['TLS 1.0 and 1.1', '1999, 2006', 'Deprecated by RFC 8996 in 2021'],
    ['TLS 1.2', '2008', 'Still common. Safe with AEAD suites and ECDHE'],
    ['TLS 1.3', '2018', 'Current. Faster, simpler, encrypted handshake'],
    ['QUIC with TLS 1.3', '2021', 'HTTP/3 transport, joins the transport and TLS handshakes']])}
<h3>Look at the third column</h3>
<p>Five versions, and only the last three are still allowed. The first two were broken, the third was retired. If you see a device somewhere that can only do TLS 1.0, a till or an old printer, then it is not simply old. It speaks a language in which nobody can keep a secret any more.</p>
''', kw=['PKI', 'public key infrastructure', 'certificate authority', 'CA', 'root store', 'X.509', 'SSL', 'DigiNotar', 'TLS versions'])

K.lesson('certs', 'X.509 certificates', f'''
<h3>The passport</h3>
<p>In a passport there is a name, a photo, an issuing authority, a date up to which it is valid, and a pattern that is hard to forge. In a certificate there is a name, a public key instead of the photo, an issuing authority, two dates and a signature. It says one single sentence: &ldquo;This key belongs to this name, says the authority.&rdquo;</p>
<p>It does not say that the person is nice. A fraudster has a passport too.</p>
{wwh('An <b>X.509 certificate</b> binds a subject (such as a domain name) to a public key, for a validity period, signed by an issuer. Extensions limit what it can be used for.',
     'It lets a browser trust a public key it has never seen, by trusting the CA that signed it. Its fields decide which names and uses are allowed.',
     'The CA fills in the fields, hashes the to be signed part with SHA-256, and signs the hash with its private key (RSA or ECDSA). Anyone can check the signature with the CA’s public key.')}
{local('x509_real', 'It needs the cryptography package: python3 -m pip install cryptography.')}
<h3>Four lines of output</h3>
<p>The program is an authority itself for a moment and issues a passport for shop.example. In the output there is the name, who issued it, until when it is valid. Then it is checked for shop.example: fine. Then somebody tries to use it for bank.example. &ldquo;Rejected: the name does not match.&rdquo; The passport is genuine and still not right. It belongs to somebody else.</p>
{table(['Field or extension', 'Meaning', 'Example'], [
    ['Subject, Issuer', 'Who it is for, who signed it', 'CN=shop.example, CN=Example Issuing CA'],
    ['Validity', 'Not Before, Not After', '90 days for Let’s Encrypt, at most 47 days from 2029'],
    ['Subject Alternative Name', 'Names the certificate covers', 'shop.example, *.shop.example'],
    ['Basic Constraints', 'CA or not, path length', 'CA:TRUE, pathlen:0 for an issuing CA'],
    ['Key Usage, Extended Key Usage', 'What the key may do', 'digitalSignature, serverAuth'],
    ['Authority Information Access', 'Where to fetch the issuer and OCSP', 'URLs'],
    ['SCT list', 'Proof of Certificate Transparency logging', 'Two or more log signatures']])}
<h3>The three fields that matter</h3>
<p>Alternative names: here is the list of names for which it is valid. If a name is missing there, it does not help that everything else is right. CA or not: this says whether somebody may issue passports for others. Without this field everybody with a passport could print passports. And the validity.</p>
<h3>Why they are getting shorter and shorter</h3>
<p>A passport is valid for ten years. Such certificates used to be valid for up to five. Since March 2026 a new one may be valid for 200 days at most, from March 2027 for 100, and from March 2029 for 47. This sounds like harassment. The reason is in the lesson after next: it is very hard to call back a passport that has been stolen. It is easier if it soon expires by itself.</p>
<p>It also means that nobody will be able to do this by hand any more. And that is intended.</p>
{note('A wildcard *.shop.example matches a.shop.example but not shop.example itself and not a.b.shop.example. Exam questions and real bugs both come from forgetting this.', 'exam')}
''', kw=['X.509', 'certificate', 'ASN.1', 'DER', 'PEM', 'subject alternative name', 'basic constraints', 'key usage', 'wildcard', 'ACME', 'Let us Encrypt', 'certificate lifetime'])

K.lesson('chain', 'Chains of trust and how browsers verify them', f'''
<h3>The letter of recommendation</h3>
<p>You apply in a town in which nobody knows you. You bring a letter from your former boss. The people there do not know her either. But she brings a letter from a professor whom everybody there knows. So you trust the professor, he vouches for the boss, she vouches for you.</p>
{viz('cychain')}
<h3>Eight questions in 30 milliseconds</h3>
<p>The animation goes through what your browser does every time. Who issued this? Do I have the one at the top in my list? Is the signature under the lower one right? Under the middle one? Was the middle one allowed to issue at all? Is it within its dates? Does the name match what was typed in? Has it been called back?</p>
<p>If a single answer is no, then it is over. Choose &ldquo;Wrong host name&rdquo; and &ldquo;Certificate changed after signing&rdquo;, and watch at which question it stops.</p>
{run('chain_verify')}
<h3>Five attempts, one of which succeeds</h3>
<p>The program plays through the same thing with small numbers. Number 1 is right. Number 2: a genuine passport, the wrong name. Number 3: expired. Number 4: somebody has added &ldquo;bank.example&rdquo; to the list afterwards. The signature no longer fits, as it covers the whole thing. Number 5: called back.</p>
{steps('What the browser checks, in order', [
    'Build a path from the leaf through intermediates to a root in the local trust store.',
    'Verify each signature with the public key of the certificate above it.',
    'Check every certificate is within its validity dates.',
    'Check that every issuer has Basic Constraints CA = true and respects path length and name constraints.',
    'Check the host name against the leaf’s Subject Alternative Name list, and the Extended Key Usage allows serverAuth.',
    'Check revocation (stapled OCSP or CRL data) and Certificate Transparency proofs.'])}
<h3>Why the one at the top stays in the cellar</h3>
<p>The professor hardly ever writes letters himself. The key at the very top lies in a safe, not connected to anything. A few times a year people come together, take it out and sign for somebody in the middle. If something happens to one in the middle, it is replaced. If something happened to the one at the top, it would have to be removed from every phone in the world.</p>
{run('ssl_context')}
<h3>The three most dangerous words</h3>
<p>Look at the line &ldquo;bad context verifies certificates: False&rdquo;. Somebody wanted to try something out, there was a certificate error, and on the internet it said: switch off the check. Then it worked. Then they forgot about it.</p>
<p>Now there is encryption, there is a padlock, and the interpreter is sitting in the middle. There is nothing in the output that would point to it. Search your code for these settings. You will probably find one.</p>
{note('Never set verify_mode = CERT_NONE or check_hostname = False, and never pass verify=False to requests, outside a throw away lab. Fix the trust store instead, or add your own CA for internal services.', 'warn')}
''', kw=['chain of trust', 'root CA', 'intermediate CA', 'certificate verification', 'trust store', 'goto fail', 'CurveBall', 'verify=False', 'ssl module'])

K.lesson('revoke', 'Revocation and Certificate Transparency', f'''
<h3>The lost library card</h3>
<p>You have lost your library card. You ring up, and they cross it out in their list. But the branch across town only gets the list once a week. For six days somebody can borrow books in your name.</p>
<p>With certificates it is the same: a key was stolen, and the passport still runs for months. The authority can cross it out. But does the browser hear about it?</p>
{wwh('<b>Revocation</b> marks a certificate as untrusted before it expires (CRL, OCSP, stapling). <b>Certificate Transparency</b> (CT) puts every public certificate in public Merkle tree logs.',
     'Revocation limits the damage of stolen keys. CT makes it impossible for a CA, hacked or dishonest, to issue a certificate in secret.',
     'The CA submits a certificate to logs and gets back signed promises (SCTs) to include it. The log publishes signed tree heads, and anyone can request inclusion and consistency proofs of a few dozen hashes.')}
<h3>Three attempts and a way out</h3>
<p>First there were lists that got longer and longer. Then the browser asked each time: &ldquo;Is this one still valid?&rdquo; That was slow, and the authority learned which pages you visited. Then the server was to bring the answer along itself. And if no answer came, many browsers simply opened the page.</p>
<p>The biggest free authority switched off the individual questions in August 2025 and only publishes lists now, which the browsers fetch in compressed form in the background. And everything is getting shorter lived. A card that is only valid for six weeks does not need to be crossed out so urgently.</p>
<h3>The second problem is bigger</h3>
<p>Every one of the 150 in the phone book may issue a passport for any name. For yours as well. In 2011 somebody broke into one of them and had a passport made out for Google. How would you have noticed?</p>
<p>The answer was a public noticeboard. Every passport that is issued has to be hung up on it, and nobody can take one off. If it does not hang there, the browser does not accept it.</p>
{viz('cyctlog')}
<p>This is the knockout tournament from the chapter on fingerprints. Eight certificates, and to prove that number 5 hangs there, three rows are enough. With a billion it is 30.</p>
{run('ct_merkle')}
{fxs(fx('RFC 6962 hashing', 'leaf = SHA-256(0x00 &#8214; entry), node = SHA-256(0x01 &#8214; left &#8214; right)', 'The prefixes stop an attacker presenting an inner node as a leaf (a second preimage trick).', key=True),
     fx('Proof size', 'about &lceil;log<sub>2</sub> n&rceil; hashes', '8 entries: 3 hashes. 1 million: 20. 1 billion: 30.', key=True))}
<h3>What you can do with it</h3>
<p>The noticeboard is public. You can look up which passports have been made out for your own name. If there is one there that nobody in your company knows, then somebody has either set up something without telling anyone, or something is wrong. Both are worth a phone call.</p>
''', kw=['revocation', 'CRL', 'OCSP', 'OCSP stapling', 'CRLite', 'Certificate Transparency', 'CT log', 'Merkle tree', 'SCT', 'inclusion proof'])

K.lesson('tls13', 'The TLS 1.3 handshake', f'''
<h3>Ordering in the café you know</h3>
<p>In the café you do not know you ask: &ldquo;Do you have a menu?&rdquo; It is brought. &ldquo;Do you have oat milk?&rdquo; &ldquo;Yes.&rdquo; &ldquo;Then a coffee with oat milk.&rdquo; In the one you know you say as you come in: &ldquo;One coffee with oat milk, please&rdquo;, and usually it works. If they are out of oat milk, they ask.</p>
<p>The new handshake does this. Your browser does not ask what the server can do. It guesses and sends its half along straight away.</p>
{viz('cytls13')}
<h3>Nine steps</h3>
<p>First message: &ldquo;Hello, this is what I can do, and here is my half.&rdquo; Second: &ldquo;We take this one, here is mine.&rdquo; From this moment both have a common secret, after two messages. Everything further is already encrypted, including the passport.</p>
<p>Then the server shows its passport. But a passport can be copied, it was on the public noticeboard. So comes the most important message of all: a signature over everything that has been said up to now, made with the key that belongs to the passport. The interpreter in the middle cannot do this. He does not have the key, and in his conversation other numbers were exchanged.</p>
<p>At the end both check whether they heard the same. And then the question goes out for which all of this was done.</p>
{wwh('<b>TLS 1.3</b> is the current Transport Layer Security protocol. It runs an authenticated ephemeral (EC)DHE handshake and then protects records with AES-GCM or ChaCha20-Poly1305.',
     'It secures HTTPS, email transport, VPNs and APIs. Version 1.3 cut a round trip, encrypted the handshake, and removed the options behind a decade of attacks.',
     'ClientHello with key shares, ServerHello with the server share, then encrypted EncryptedExtensions, Certificate, CertificateVerify and Finished messages. Keys come from HKDF over the ECDHE secret and the transcript hash.')}
<h3>Choose the other two</h3>
<p>In the second flow the guess was wrong: no oat milk. It costs one more round trip. In the third they know each other from last time, and the request already goes along in the first message. That is fast and has a catch: somebody can record this first message and send it a second time. For &ldquo;Show me the page&rdquo; it does not matter. For &ldquo;Transfer 100 euros&rdquo; it does.</p>
{table(['TLS 1.2', 'TLS 1.3'], [
    ['2 round trips before data', '1 round trip (0 with resumption)'],
    ['RSA key transport or (EC)DHE', 'Always ephemeral (EC)DHE, forward secrecy'],
    ['CBC, RC4, AEAD suites, dozens of combinations', '5 AEAD suites only'],
    ['Certificate sent in clear', 'Certificate encrypted'],
    ['Downgrade attacks (FREAK, Logjam)', 'Downgrade sentinel in ServerHello random, transcript signed'],
    ['Renegotiation, compression', 'Removed']])}
<h3>The right column is mostly shorter</h3>
<p>Read it once from this point of view. &ldquo;Always&rdquo;, &ldquo;only&rdquo;, &ldquo;removed&rdquo;. The new version is better mainly because there are fewer possibilities. Before there were dozens of combinations, and somebody could persuade both sides to take the worst. Now there are five, and none of them is bad.</p>
{note('ServerHello.random ends with the bytes 44 4F 57 4E 47 52 44 01 ("DOWNGRD" and 01) when a TLS 1.3 server is forced to speak TLS 1.2. A TLS 1.3 client that sees this aborts, which defeats version downgrade attacks.', 'tip')}
''', kw=['TLS 1.3', 'handshake', 'ClientHello', 'ServerHello', 'key share', 'CertificateVerify', 'Finished', '0-RTT', 'replay', 'cipher suites', 'downgrade'])

K.lesson('keys', 'The TLS 1.3 key schedule', f'''
<h3>One dough, many loaves</h3>
<p>A baker makes one big dough in the morning. From it come rolls, loaves and plaits. Each piece is kneaded once more and gets its own shape. If one roll falls on the floor, the rest is not affected by it.</p>
<p>From the one common secret many keys are made in this way: one for each direction, one for the handshake, one for the conversation afterwards.</p>
{run('tls_keyschedule')}
<h3>Three kneadings</h3>
<p>The program kneads three times. The first time there is nothing in it yet, only zeros. The second time the common secret goes in, freshly agreed upon. The third time it is kneaded for the actual conversation. After each step it compares with the example that is printed in the official document. True, True, True.</p>
{fxs(fx('HKDF-Expand-Label', 'HKDF-Expand(secret, length &#8214; "tls13 " + label &#8214; context, length)', 'Labels such as "derived", "c hs traffic", "s ap traffic" separate every key.', key=True),
     fx('Key schedule', 'early = Extract(0, PSK), handshake = Extract(Derive(early), ECDHE), master = Extract(Derive(handshake), 0)', 'Traffic secrets = Derive-Secret(stage secret, label, transcript hash).', key=True),
     fx('Record nonce', 'nonce = write_iv XOR sequence number (12 bytes)', 'Each record gets a unique nonce without sending it, so AES-GCM nonces never repeat.'))}
<h3>Why the whole conversation goes into it</h3>
<p>With each key a fingerprint is mixed in of everything that both have said so far. If somebody has changed a single word on the way, then the two have different fingerprints and different keys, and nothing fits together any more. One does not have to look for the deception. It simply does not work.</p>
<p>And because each packet is numbered and the number goes into the nonce, there is never the same one twice. You remember the counter that began at 1 again after a restart. Here that cannot happen, for after a restart there is a new dough.</p>
''', kw=['key schedule', 'HKDF-Expand-Label', 'early secret', 'handshake secret', 'master secret', 'transcript hash', 'RFC 8448', 'formal verification'])

K.lesson('attacks', 'A history of TLS attacks', f'''
<h3>The logbook of the lifeboat</h3>
<p>In the shed of a lifeboat station hangs a list. &ldquo;1954, the line was too short. 1961, the lamp was not waterproof. 1978, nobody could find the spare key.&rdquo; Behind every regulation there is a night on which something was missing.</p>
<p>The table here is such a list.</p>
{table(['Attack', 'Year', 'Cause', 'Fixed by'], [
    ['BEAST', '2011', 'Predictable CBC IV in TLS 1.0', 'TLS 1.1+, AEAD'],
    ['CRIME, BREACH', '2012, 2013', 'Compression length leaks', 'No TLS compression, careful HTTP compression'],
    ['Lucky Thirteen', '2013', 'CBC padding timing', 'AEAD only in TLS 1.3'],
    ['Heartbleed', '2014', 'OpenSSL missing bounds check', 'Patch, revoke and reissue keys'],
    ['POODLE', '2014', 'SSL 3.0 padding', 'Disable SSL 3.0'],
    ['FREAK, Logjam', '2015', 'Export grade RSA and DH', 'Remove export suites, 2048 bit groups'],
    ['DROWN', '2016', 'SSL 2.0 on the same key', 'Disable SSL 2.0 everywhere'],
    ['ROBOT', '2017', 'RSA PKCS #1 v1.5 padding oracle', 'No RSA key transport (TLS 1.3)']])}
<h3>Three kinds of nights</h3>
<p>If you sort it, there are only three groups. The first: something old was still switched on. SSL 2.0, SSL 3.0, the weak keys from the nineties, which nobody used any more. They were simply still there, and somebody could steer the conversation towards them. The remedy: throw out what you do not need.</p>
<p>The second: something gave away more than it should. An error message, a few microseconds, the size of a compressed packet. The remedy: always the same behaviour.</p>
<p>The third: a mistake in a program. Heartbleed was a missing check of whether the number in a packet is right. You know that from the form that lies. The mathematics was in order all the time.</p>
{safe('Use testssl.sh, nmap’s ssl-enum-ciphers script or the SSL Labs test only on servers you own or are authorised to test.')}
<h3>How such a night goes</h3>
<p>In April 2014 it became known, and within a few days a large part of the internet had to put in a new version, make new keys and call the old certificates back. Whoever knew where they used which version was finished by the evening. Whoever did not know needed weeks, most of them for searching.</p>
''', kw=['BEAST', 'CRIME', 'BREACH', 'Lucky Thirteen', 'Heartbleed', 'POODLE', 'FREAK', 'Logjam', 'DROWN', 'ROBOT', 'testssl.sh', 'SSL Labs'])

K.lesson('deploy', 'Deploying TLS well', f'''
<h3>The tyre pressure</h3>
<p>Nobody has an accident because they do not know that tyres need air. It happens because it was fine three months ago. With certificates it is no different. Hardly any page fails because of a clever attack. It fails since something ran out on a Sunday.</p>
{steps('A good HTTPS setup', [
    'Automate certificates with ACME (certbot, Caddy, cert-manager) and monitor expiry.',
    'Allow TLS 1.2 and 1.3 only, ECDHE plus AES-GCM or ChaCha20-Poly1305.',
    'Redirect HTTP to HTTPS and send <code>Strict-Transport-Security: max-age=63072000&#59; includeSubDomains&#59; preload</code>.',
    'Enable OCSP stapling where supported, and watch CT logs for your domains (for example with crt.sh).',
    'Use mutual TLS for internal services, and prefer the hybrid X25519MLKEM768 group where available.',
    'Scan regularly with testssl.sh or SSL Labs and fix anything below an A grade.'])}
<h3>Two that people leave out</h3>
<p>The third step is the one whose use one does not see. If somebody types in your address without anything in front of it, the browser first asks without encryption. In this one moment the interpreter can sit down in between. With the line from the third step the browser remembers for two years: with this name, never without.</p>
<p>But be careful with &ldquo;includeSubDomains&rdquo; and &ldquo;preload&rdquo;. If you still have an old device somewhere that can only do it without, it will no longer be reachable, for two years. First look at what is there, then switch it on.</p>
{fxs(fx('Latency before the first request byte', 'TCP + TLS 1.2: 3 RTT, TCP + TLS 1.3: 2 RTT, QUIC: 1 RTT, QUIC 0-RTT: 0 RTT', 'With an 80 ms round trip, TLS 1.3 over TCP waits 160 ms, QUIC 80 ms.', key=True))}
<h3>How often there and back</h3>
<p>With 80 milliseconds there and back the old version needed 240 before the first word of the actual question was spoken, the new one 160, and with QUIC it is 80. If somebody says that encryption makes pages slow, then this is what they remember. It was once true.</p>
<h3>Renewing without people</h3>
<p>If your certificates are renewed by hand, somebody needs to think of it. In 2029 they would have to do so eight times a year. Set up the automatic renewal, and then set up something that tells you if it has failed, three weeks before the end and not on the last day. The second thing is what is forgotten.</p>
''', kw=['deployment', 'HSTS', 'preload', 'ACME', 'certbot', 'mutual TLS', 'mTLS', 'certificate pinning', 'HPKP', 'X25519MLKEM768', 'QUIC', 'crt.sh'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the padlock to the phone book</h3>
<p>A child learns: padlock good, no padlock bad. An adult ought to know a bit more: the padlock says that nobody is listening in, and which name is at the other end. Somebody who runs a page knows about dates and lists. And a few people decide who is in the phone book, and that is not a question of technology at all but one of trust. In 2018 one of the biggest was taken out.</p>
{ladder(
    '<p>The padlock means the connection is encrypted and the site proved its identity with a certificate from a trusted authority. Never click through a certificate warning.</p>',
    '<p>Read certificate fields, verify a chain step by step, explain revocation and CT, trace the TLS 1.3 handshake and key schedule, and configure HTTPS with ACME, HSTS and modern suites.</p>',
    '<p>Authenticated key exchange models and the TLS 1.3 proofs, state machine attacks, downgrade resistance, 0-RTT replay, PKI governance (root programs, distrust of Symantec), and mutual TLS at scale.</p>',
    '<p>Verified implementations (Project Everest), Encrypted Client Hello, post quantum and hybrid key exchange in TLS, Merkle tree certificates and other proposals to change the CA model.</p>')}
{grow('Explain what the padlock means and why warnings matter.',
      'Verify chains, trace TLS 1.3 and configure a secure server.',
      'Analyse TLS security proofs, PKI governance and post quantum migration.')}
''', kw=['beginner', 'expert', 'formal analysis', 'Project Everest', 'Encrypted Client Hello', 'ECH', 'Symantec distrust', 'Merkle tree certificates'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What a Sunday costs</h3>
<p>One example. A shop turns over 18,000 euros on a Sunday. At 6 in the morning the certificate expires. The first customer who calls does so at 9, somebody finds the responsible person at 11, and at 1 it is running again. Seven hours, and it is the better part of the day: about 5,500 euros. Plus those who saw a red warning page and do not come back.</p>
<p>Setting up automatic renewal: two hours. Setting up the alarm: half an hour.</p>
<h3>A second example: the harbour office of Horta</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Horta on the island of Faial in the Azores is where the yachts call in that cross the Atlantic. The harbour office has a page on which you book a berth, by satellite, from out at sea. Lídia Garcia looked after it, next to everything else.</p>
<p>One day in June 60 boats were on their way and the page was red. &ldquo;The connection is not private.&rdquo; Lídia had never seen that before. On the phone was a skipper with a crackling line: &ldquo;Shall I click on Continue anyway?&rdquo;</p>
<p>She had almost said yes. She was standing in the office, could look through the window at the server cabinet, and knew that it was their page. But then she thought: he does not know that. He cannot look through my window.</p>
<p>&ldquo;No&rdquo;, she said. &ldquo;Wait.&rdquo;</p>
<p>The certificate had expired at midnight. The colleague who had set it up had an alarm in his calendar. He had retired in January, and with him the calendar.</p>
<p>It took her until the afternoon to get a new one, since she had to prove that the name belonged to her, and the letter about this went to the address of the colleague. She rang him up. He was on his boat. He read her the number, letter by letter.</p>
<p>In the meantime she wrote the bookings on paper, by radio, as they had done in the eighties. An old harbour pilot helped her, and it went amazingly well.</p>
<p>In the evening, when everybody had a berth, she looked at the other question. She found the public noticeboard and typed in the name of the harbour. There were nine entries. Eight she could explain. The ninth was from March, for &ldquo;reservas&rdquo; with the name of the harbour behind it. Nobody knew it.</p>
<p>It was a test page that a student had set up during his placement. It was still running. It had all of last year&rsquo;s bookings on it, with passport numbers, and no password.</p>
<p>She has often thought about the fact that she would never have found it if the certificate had not expired.</p>
<p>Now the renewal runs by itself. If it fails, a lamp goes on, a real one, green, on the wall next to the tide table. The student built it. He came back specially.</p>
<h3>A wrong belief: in this case you can click on &ldquo;Continue&rdquo;</h3>
<p>&ldquo;I know the page.&rdquo; &ldquo;It is only the certificate.&rdquo; &ldquo;It was working yesterday.&rdquo; Each of these sentences is reasonable, and mostly it really is only the date.</p>
<p>But from the outside the two cases look exactly the same. The page with the expired certificate, and the page with the interpreter in the middle. The browser cannot tell them apart, and you cannot either. If you get used to clicking it away, then you will click away the one time as well when it matters.</p>
<p>If it is your own page: repair it. If it is somebody else&rsquo;s: call them. If it is your bank: close it, and take a different network.</p>
<h3>What you should take with you</h3>
<p>The trust comes from the phone book and not from the man at the door. A passport binds a name to a key and says nothing about character. A chain of letters, eight questions, one no is enough. What is short lived does not need to be called back. The noticeboard is public, look at it. Order the coffee as you come in. And hang a lamp on the wall.</p>
<p>Something for today: click on the padlock of a page that you use often, and look at the certificate. For whom, by whom, until when. Then follow the chain to the top, and look at a name to which you entrust your bank account and which you have never heard before.</p>
{recap([
    '<b>PKI</b> binds names to keys: CAs sign X.509 certificates, browsers trust about 150 roots. DigiNotar (2011) showed what a hacked CA can do.',
    '<b>Certificates</b>: subject, issuer, validity, public key, SAN, Basic Constraints, Key Usage, all signed by the issuer. Lifetimes fall to 47 days by 2029.',
    '<b>Chain checks</b>: path to a trusted root, every signature, dates, CA flags, host name in SAN, revocation. Never disable verification.',
    '<b>Revocation</b>: CRL, OCSP, stapling, CRLite, short lifetimes. <b>CT</b>: public Merkle logs, proofs of about log<sub>2</sub> n hashes.',
    '<b>TLS 1.3</b>: 1-RTT, always ephemeral (EC)DHE, five AEAD suites, encrypted certificate, CertificateVerify signs the transcript. 0-RTT data can be replayed.',
    '<b>Key schedule</b>: HKDF from early to handshake to master secret, labels and transcript hashes bind every key.',
    '<b>Attacks</b>: BEAST, CRIME, Lucky Thirteen, Heartbleed, POODLE, FREAK, Logjam, DROWN, ROBOT, each removed or fixed.',
    '<b>Deploy</b>: ACME automation, TLS 1.2 and 1.3 only, HSTS with preload, mTLS inside, hybrid X25519MLKEM768 for quantum safety.'],
    'Cryptography 3.2 explains that quantum threat and the new NIST standards: ML-KEM, ML-DSA and SLH-DSA, with the lattice maths behind them.')}
{files('Three tasks: count days to expiry, match host names with wildcards, and compute a CT Merkle root.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does a TLS certificate bind together?', ['A password and a user', 'A name (such as a domain) and a public key', 'Two private keys', 'An IP address and a MAC address'], 1, 'Identity and key.', 'The CA signs a statement that this public key belongs to this name.')
K.quiz('e', 'Which certificate does the website NOT send in the handshake?', ['Its own leaf certificate', 'The intermediate', 'The root', 'It sends all three'], 2, 'Already in the browser.', 'The root must already be in the browser’s trust store, or the chain is not trusted.')
K.quiz('e', 'How many round trips does a full TLS 1.3 handshake take before the client sends data?', ['0', '1', '2', '3'], 1, 'Key share in the first message.', 'The client sends its key share in ClientHello, so data follows after one round trip.')
K.quiz('e', 'Which extension lists the domain names a certificate covers?', ['Basic Constraints', 'Subject Alternative Name', 'Key Usage', 'Issuer'], 1, 'SAN.', 'Browsers check the host name only against the Subject Alternative Name list.')
K.quiz('m', 'Does *.shop.example match a.b.shop.example?', ['Yes', 'No, a wildcard covers exactly one label', 'Only on Tuesdays', 'Only with HSTS'], 1, 'One label.', 'The * stands for one label, so a.shop.example matches but a.b.shop.example and shop.example do not.')
K.quiz('m', 'Which key exchange is removed in TLS 1.3?', ['ECDHE', 'DHE', 'RSA key transport', 'X25519'], 2, 'No forward secrecy.', 'TLS 1.3 only allows ephemeral (EC)DHE and PSK modes.')
K.quiz('m', 'Why is 0-RTT data risky?', ['It is not encrypted', 'An attacker can replay it', 'It uses RSA', 'It skips the certificate check on every connection'], 1, 'Replay.', 'Early data has no fresh server input, so it can be resent. Only accept it for safe, repeatable requests.')
K.quiz('m', 'What does Certificate Transparency prevent?', ['Expired certificates', 'Certificates issued in secret by a CA without anyone being able to see them', 'Weak ciphers', 'Phishing pages'], 1, 'Public logs.', 'Browsers require proof of logging, and domain owners watch the logs.')
K.quiz('m', 'What does the HSTS header do?', ['Speeds up TLS', 'Tells browsers to always use HTTPS for the domain, stopping downgrade to plain HTTP', 'Revokes certificates', 'Enables 0-RTT'], 1, 'Strict transport.', 'After the first visit the browser refuses plain HTTP for that domain for max-age seconds.')
K.quiz('h', 'In TLS 1.3, what proves to the client that the server holds the certificate’s private key?', ['Finished', 'CertificateVerify, a signature over the handshake transcript', 'ServerHello random', 'The SCT list'], 1, 'Signature.', 'CertificateVerify signs the transcript hash with the certificate key, binding the key exchange to the identity.')
K.quiz('h', 'Heartbleed (2014) was', ['A protocol design flaw in TLS', 'A missing bounds check in OpenSSL’s heartbeat code that leaked up to 64 KB of memory per request', 'A weak cipher', 'A CA breach'], 1, 'Implementation bug.', 'Servers had to patch, revoke and reissue certificates because private keys could have leaked.')
K.quiz('h', 'Why does RFC 6962 hash leaves with a 0x00 prefix and inner nodes with 0x01?', ['For speed', 'So an inner node can never be presented as a leaf (a second preimage trick)', 'It is required by SHA-256', 'For compression'], 1, 'Domain separation.', 'Without the prefixes, the concatenation of two child hashes could be passed off as a leaf entry.')
K.quiz('h', 'The ServerHello random ends with "DOWNGRD 01". What should a TLS 1.3 client do?', ['Continue with TLS 1.2', 'Abort the handshake, because someone forced a version downgrade', 'Retry with SSL 3.0', 'Ignore it'], 1, 'Sentinel.', 'A TLS 1.3 capable server sets this only when negotiating TLS 1.2, so a 1.3 client knows it was downgraded.')
K.quiz('x', 'In the style of an MIT 6.858 question: an app sets verify=False because of a certificate error in testing and ships it. What can a coffee shop Wi-Fi attacker do?', ['Nothing, TLS still encrypts', 'Present any certificate and read and change all traffic as a man in the middle', 'Only see domain names', 'Only slow it down'], 1, 'No authentication.', 'Encryption to an unauthenticated key is encryption to the attacker. The fix is a correct trust store or pinning.')
K.quiz('x', 'In the style of a Stanford CS 255 exam: why does every TLS 1.3 key derivation include the transcript hash?', ['For speed', 'To bind keys to the exact messages both sides saw, so tampering or downgrades produce different keys and the Finished check fails', 'To compress records', 'Because HKDF needs a salt'], 1, 'Binding.', 'Any change to an earlier message changes the transcript hash and hence all later keys.')

K.calc('e', 'How many round trips does TLS 1.3 resumption with 0-RTT need before the client sends data?', '0', 'Data rides in the first flight.', ['The PSK gives early keys at once.', 'The request goes with ClientHello.', eq('0 RTT')], check=0)
K.calc('e', 'How many round trips does a full TLS 1.2 handshake need before data?', '2', 'One more than TLS 1.3.', ['Hello exchange, then key exchange and Finished.', 'TLS 1.3 merged them.', eq('2 RTT')], check=2)
K.calc('e', 'How many cipher suites does RFC 8446 define for TLS 1.3?', '5', 'All AEAD.', ['AES-128-GCM, AES-256-GCM, ChaCha20-Poly1305,', 'AES-128-CCM and AES-128-CCM-8.', eq('5 suites')], check=5)
K.calc('m', 'A CT log holds 8 certificates. How many hashes are in an inclusion proof?', '3', 'log<sub>2</sub> 8.', ['One sibling per level.', '8 leaves give 3 levels.', eq('3 hashes')], check=3)
K.calc('m', 'A CT log holds 1,000,000 certificates. How many hashes are in an inclusion proof, at most?', '20', '&lceil;log<sub>2</sub> 10<sup>6</sup>&rceil;.', ['2<sup>19</sup> = 524,288 &lt; 10<sup>6</sup>.', '2<sup>20</sup> = 1,048,576 &ge; 10<sup>6</sup>.', eq('20 hashes')], check=(10 ** 6 - 1).bit_length())
K.calc('m', 'Round trip time is 80 ms. How long before the first request byte with TCP and TLS 1.3?', '160', 'TCP 1 RTT + TLS 1 RTT.', ['TCP handshake: 80 ms.', 'TLS 1.3: 80 ms.', eq('160 ms')], check=2 * 80, unit='ms')
K.calc('m', 'Same 80 ms round trip, TCP with TLS 1.2. How long before the first request byte?', '240', 'TCP 1 RTT + TLS 2 RTT.', ['80 + 2 &times; 80.', 'TLS 1.3 saves 80 ms per new connection.', eq('240 ms')], check=3 * 80, unit='ms')
K.calc('m', 'From March 2029, what is the maximum lifetime in days of a public TLS certificate (CA/Browser Forum ballot SC-081)?', '47', 'Stepped down from 398.', ['200 days from 2026, 100 from 2027.', '47 from 2029.', eq('47 days')], check=47, unit='days')
K.calc('h', 'How many signatures does a browser verify for a chain of leaf plus one intermediate up to a trusted root?', '2', 'One per link.', ['Leaf checked with the intermediate’s key.', 'Intermediate checked with the root’s key. The root is trusted as is.', eq('2 signatures')], check=2)
K.calc('h', 'With QUIC (HTTP/3) and an 80 ms round trip, how long before the first request byte on a new connection?', '80', 'Transport and TLS handshakes are combined.', ['QUIC carries the TLS 1.3 messages in its first packets.', 'One round trip in total.', eq('80 ms')], check=80, unit='ms')
K.calc('h', 'How many bytes is the TLS 1.3 per record nonce for AES-GCM?', '12', 'write_iv XOR sequence number.', ['The IV is 96 bits.', '96 / 8 = 12.', eq('12 bytes')], check=96 // 8)
K.calc('x', 'In the style of a CMU 18-631 question: Heartbleed’s payload length field was 16 bits. What is the largest number of bytes one request could ask for?', '65535', '2<sup>16</sup> &minus; 1.', ['A 16 bit unsigned field holds 0 to 65,535.', 'OpenSSL copied that many bytes without checking the real length.', eq('65,535 bytes, about 64 KB')], check=2 ** 16 - 1)
K.calc('x', 'HSTS max-age = 63072000 seconds. How many days is that?', '730', 'Divide by 86,400.', ['63,072,000 / 86,400.', '= 730 days, two years.', eq('730 days')], check=63072000 // 86400, unit='days')

K.assign('days_left', 'e', 'Days until a certificate expires',
         '<p>Write <code>days_left(not_after, today)</code> where both are strings like "2026-11-30". Return the number of days from today to not_after (negative if already expired). Use datetime.date.fromisoformat.</p>',
         '''
from datetime import date

def days_left(not_after, today):
    # your code here
    pass
''', [('days_left("2026-11-30", "2026-11-14")', 16), ('days_left("2026-10-30", "2026-11-14")', -15), ('days_left("2027-02-12", "2026-11-14")', 90)],
         '''
from datetime import date

def days_left(not_after, today):
    end = date.fromisoformat(not_after)
    now = date.fromisoformat(today)
    return (end - now).days
''', 'Turn both strings into date objects, subtract, and read .days.', '<p>Monitoring tools run exactly this check every day and alert when fewer than about 20 days remain, so automated renewal failures are noticed in time.</p>')
K.assign('name_matches', 'm', 'Host name matching with wildcards',
         '<p>Write <code>name_matches(host, names)</code> that returns True if host matches any entry in names. Matching ignores case. A wildcard entry like "*.shop.example" matches exactly one extra label on the left: a.shop.example yes, shop.example no, a.b.shop.example no.</p>',
         '''
def name_matches(host, names):
    # your code here
    pass
''', [('name_matches("shop.example", ["shop.example"])', True), ('name_matches("WWW.Shop.Example", ["*.shop.example"])', True),
      ('name_matches("shop.example", ["*.shop.example"])', False), ('name_matches("a.b.shop.example", ["*.shop.example"])', False),
      ('name_matches("bank.example", ["shop.example", "*.shop.example"])', False)],
         '''
def name_matches(host, names):
    host = host.lower()
    for name in names:
        name = name.lower()
        if name == host:
            return True
        if name.startswith("*."):
            rest = name[2:]
            if host.endswith("." + rest) and "." not in host[:-len(rest) - 1]:
                return True
    return False
''', 'For a wildcard, check that host ends with "." + rest and that the part before it has no dot.', '<p>RFC 6125 and the CA/Browser Forum rules allow the wildcard only as the whole left most label, which is what this check enforces.</p>')
K.assign('ct_root', 'm', 'A Certificate Transparency Merkle root',
         '<p>Write <code>ct_root(entries)</code> for a list of byte strings. Hash leaves as SHA-256(0x00 + entry), inner nodes as SHA-256(0x01 + left + right), and split a list of size n at the largest power of two below n (RFC 6962). Return the root as a hex string.</p>',
         '''
import hashlib

def ct_root(entries):
    # your code here
    pass
''', [('ct_root([b"a"])', __import__('hashlib').sha256(b"\x00a").hexdigest()),
      ('ct_root([b"a", b"b"])', __import__('hashlib').sha256(b"\x01" + __import__('hashlib').sha256(b"\x00a").digest() + __import__('hashlib').sha256(b"\x00b").digest()).hexdigest()),
      ('len(ct_root([b"x"] * 7))', 64)],
         '''
import hashlib

def ct_root(entries):
    def tree(items):
        if len(items) == 1:
            return hashlib.sha256(b"\\x00" + items[0]).digest()
        k = 1
        while k * 2 < len(items):
            k = k * 2
        return hashlib.sha256(b"\\x01" + tree(items[:k]) + tree(items[k:])).digest()
    return tree(entries).hex()
''', 'Write a helper that returns raw bytes for a list, recurse on items[:k] and items[k:], and call .hex() only at the end.', '<p>Splitting at the largest power of two below n keeps the tree append only: adding entries never changes the shape of the part already built.</p>')

K.must('PKI', 'CAs sign certificates binding names to keys. About 150 roots in browsers. DigiNotar 2011. Lifetimes down to 47 days by 2029.')
K.must('Certificate', 'Subject, issuer, validity, key, SAN, Basic Constraints, Key Usage, EKU, signature. Wildcard = one label.')
K.must('Verify', 'Path to trusted root, signatures, dates, CA flags, host in SAN, revocation, CT. Never verify=False.')
K.must('TLS 1.3', '1-RTT, (EC)DHE only, 5 AEAD suites, encrypted certificate, CertificateVerify, Finished, 0-RTT replayable, DOWNGRD sentinel.')
K.must('Keys and logs', 'HKDF schedule early, handshake, master with transcript hashes. CT leaf 0x00, node 0x01, proof log<sub>2</sub> n.')
K.must('Deploy', 'ACME auto renewal, TLS 1.2 and 1.3 only, HSTS preload, OCSP stapling or CRLite, mTLS inside, X25519MLKEM768.')

T = K.topic(
    slug='cy-tls', topic='cy-tls', step=(3, 'Applied and modern cryptography', 'cy-c3', 'Certificates and TLS 1.3, the move to post quantum cryptography, and advanced tools: secret sharing, zero knowledge proofs and homomorphic encryption.', 'Advanced'),
    title='Certificates, PKI and TLS 1.3', short='PKI and TLS', badge='1.1', minutes=85,
    lead='How the web proves who you are talking to: the PKI model, X.509 certificates and their extensions, chains of trust and how browsers check them, revocation and Certificate Transparency with Merkle proofs, the TLS 1.3 handshake and key schedule checked against RFC 8448, a history of TLS attacks, and a checklist for deploying HTTPS well.',
    desc='PKI, certificate authority, X.509, ASN.1, subject alternative name, basic constraints, wildcard, chain of trust, root store, certificate verification, revocation, CRL, OCSP stapling, CRLite, Certificate Transparency, Merkle tree, SCT, TLS 1.3, handshake, ClientHello, key share, CertificateVerify, 0-RTT, key schedule, HKDF-Expand-Label, RFC 8448, BEAST, CRIME, Heartbleed, POODLE, FREAK, Logjam, DROWN, ROBOT, HSTS, ACME, Let us Encrypt, mutual TLS, certificate pinning, QUIC, X25519MLKEM768',
    summary='PKI, X.509, chain verification, revocation and CT, the TLS 1.3 handshake and key schedule, TLS attacks, HTTPS deployment.',
    keywords=['PKI', 'X.509', 'certificate chain', 'revocation', 'Certificate Transparency', 'TLS 1.3', 'key schedule', 'Heartbleed', 'HSTS', 'ACME'],
    recap='<p>Encryption is only as good as the check on who holds the other key. Certificates, public logs and a short, signed TLS 1.3 handshake make that check work at internet scale.</p>',
    added='2026-11-14')
