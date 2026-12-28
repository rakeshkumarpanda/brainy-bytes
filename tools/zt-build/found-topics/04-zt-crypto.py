# Foundations 2.2: the cryptography identity needs. Checked against FIPS 180-4 (SHA-256), RFC 2104 (HMAC), RFC 4648
# section 5 (base64url), RFC 7518 (JWA: HS256, RS256, ES256, EdDSA through RFC 8037), FIPS 186-5 (Feb 2023, adds
# EdDSA), NIST SP 800-63B-4 (password hashing with a salt and a slow function), and the Python and Web Crypto API
# documentation. Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly

chapter('zt-crypto')
K = Kit()

K.code('avalanche', r'''
# A hash is a fingerprint of data: same input, same output. One letter changes everything
import hashlib

for text in ["pay ana 10", "pay ana 90", "pay ana 10"]:
    h = hashlib.sha256(text.encode()).hexdigest()
    print(f"{text:11} {h[:24]}...")
a = hashlib.sha256(b"pay ana 10").digest()
b = hashlib.sha256(b"pay ana 90").digest()
diff = sum(bin(x ^ y).count("1") for x, y in zip(a, b))
print("bits that changed:", diff, "of", len(a) * 8)
''')

K.code('b64', r'''
# base64url turns bytes into safe text for URLs and tokens, without + / or = padding
import base64, json

header = {"alg": "HS256", "typ": "JWT"}
raw = json.dumps(header, separators=(",", ":")).encode()
std = base64.b64encode(raw).decode()
url = base64.urlsafe_b64encode(raw).decode().rstrip("=")
print("bytes:  ", len(raw))
print("base64: ", std)
print("b64url: ", url)
back = base64.urlsafe_b64decode(url + "=" * (-len(url) % 4))
print("decoded:", back.decode())
''')

K.lesson('why', 'Why identity needs a little cryptography', f'''
<h3>A letter with a seal</h3>
<p>Four hundred years ago a king sends a letter. He folds it, drips hot wax on the edge and presses his ring into it. The recipient sees two things at a glance. If the wax is unbroken, nobody has changed the letter. If the picture in the wax is the king&rsquo;s, it comes from him.</p>
<p>Note what the seal does not do. It does not hide anything. Whoever breaks the letter open can read it. For secrecy the king would need something else, such as a language that only the recipient knows.</p>
<p>Nearly everything that happens in a login today is a modern version of these things: a seal, a ring, a secret language and dice. They are made of numbers, and the science behind them is called cryptography. The good news is that you do not have to understand the mathematics in order to use them correctly. You have to know what each tool promises, and what it does not promise. Most real errors do not come from broken mathematics. They come from people who took the wrong tool.</p>
<h3>Five tools and their promises</h3>
<p>A hash makes a short fingerprint out of any amount of data. It promises: the same data give the same fingerprint, and from the fingerprint nobody can get back to the data.</p>
<p>A MAC is a seal for which both sides know the same secret word. It promises: this message was not changed, and it was sealed by somebody who knows the word.</p>
<p>A digital signature is the king&rsquo;s ring. Only one person has it, but everyone can recognise the imprint. It promises: this comes from the owner of the ring.</p>
<p>Encryption is the secret language. It promises: only the person with the right key can read this.</p>
<p>And the dice are the random numbers. They promise: nobody can guess what comes next.</p>
{table(['Tool', 'Promise', 'Identity example'], [
    ['Hash (SHA-256)', 'Same input, same fingerprint. Cannot go backwards', 'The S256 code challenge in PKCE'],
    ['Slow salted hash (Argon2id, bcrypt)', 'Stored passwords are very slow to guess', 'The password table of a login server'],
    ['MAC (HMAC-SHA256)', 'Not changed, and made by someone with the shared key', 'HS256 signed tokens, TOTP codes'],
    ['Digital signature (ES256, RS256, EdDSA)', 'Made by the private key holder. Anyone can verify', 'ID tokens, passkeys, SAML assertions'],
    ['Encryption (AES-GCM, TLS)', 'Only the key holder can read it', 'HTTPS for every login page'],
    ['Secure random', 'Impossible to guess', 'Session IDs, state, nonce, PKCE verifier']])}
<h3>Writing in mirror writing is not a secret</h3>
<p>Here is a sentence in mirror writing: &ldquo;tset a si sihT&rdquo;. At first glance it is unreadable. After two seconds you have it. Mirror writing is an encoding. It gives the data another shape, but it has no key, and so anyone can turn it back.</p>
{note('Encoding is not encryption. base64 and base64url change the shape of data so it fits in text, but anyone can turn it back. A JWT payload is readable by anyone.', 'warn')}
<p>This error is so common that it deserves attention. A token looks like this: eyJhbGciOiJIUzI1NiIs, and so on. This looks encrypted. Many developers believe that it is, and write things into it that nobody should see: internal notes, a salary group, sometimes even a password. Everyone who has the token in front of them can read this within a second. You will do it yourself at the end of this chapter.</p>
''', kw=['cryptography', 'hash', 'MAC', 'HMAC', 'digital signature', 'encryption', 'secure random', 'encoding is not encryption'])

K.lesson('hash', 'Hashes: fingerprints of data', f'''
<h3>A fingerprint for texts</h3>
<p>A fingerprint is small, and still it identifies a whole person. If you find the same fingerprint in two places, the same person was there. But nobody can draw a face from a fingerprint.</p>
<p>A hash function does this with data. SHA-256 takes a letter, a photograph or a whole film and calculates 256 bits from it, that is 32 bytes. It is always 32 bytes, no matter how large the input was.</p>
{fx('SHA-256', 'H(message) = 256 bit fingerprint', 'Same input gives the same output. Changing one bit changes about half of the 256 output bits.')}
{run('avalanche')}
<p>The program calculates the fingerprint of a payment order. &ldquo;pay ana 10&rdquo; was calculated twice, and both times it gives 2921015e at the beginning. In between it says &ldquo;pay ana 90&rdquo;, with a single character changed, and the fingerprint begins with 1e2af0c4. There is no similarity whatsoever.</p>
<p>The last line measures it exactly: 127 of 256 bits are different. This is almost exactly half, and half is what you would also get if you compared two completely random sequences. A tiny change therefore sweeps through the entire result. This is called the avalanche effect. It prevents an attacker from approaching the goal step by step: &ldquo;warmer, warmer, hot&rdquo; does not exist here.</p>
<p>Could two different texts not have the same fingerprint? In theory yes, for there are infinitely many texts and only 2<sup>256</sup> fingerprints. In practice nobody has ever found such a pair for SHA-256. The number 2<sup>256</sup> has 78 digits. If all the computers in the world searched for as long as the universe has existed, they would still be at the very beginning.</p>
<p>With older functions this is different. For MD5 and SHA-1 people have found such pairs. So if you see one of these names in connection with security, ask why it has not been replaced yet.</p>
<h3>What it is good for in a login</h3>
<p>You will meet hashes in three places. In a signature it is not the long message that is signed but its short fingerprint. In OAuth, with a method called PKCE, an app first shows only the fingerprint of a secret and later the secret itself, and so proves that both times it was the same app. And when a password has to be checked, you do not want to store the password itself.</p>
<p>For this last task, though, SHA-256 on its own is the wrong choice, and the reason surprises many people: it is too fast. A graphics card calculates billions of SHA-256 fingerprints per second. If somebody steals a list of fingerprints of passwords, they do not calculate backwards. They simply try out: &ldquo;123456&rdquo;, &ldquo;password&rdquo;, &ldquo;ana2015&rdquo;, and compare. After a few hours most of them are found. For passwords you need a function that is intentionally slow, and that gets its own additional ingredient for each person. The chapter on passwords shows it.</p>
{see('cyber-security', 'cy-hashing', 'Hash functions, MACs and password storage', 'The Cybersecurity chapter shows how hashes work inside, with more practice.')}
''', kw=['SHA-256', 'hash function', 'fingerprint', 'avalanche effect', 'one way', 'digest'])

K.lesson('mac', 'HMAC: a seal made with a shared secret', f'''
<h3>Two friends and a secret word</h3>
<p>You and your friend have agreed on a secret word: &ldquo;blueberry&rdquo;. You write a note, &ldquo;Meeting at 5&rdquo;, and hand it to a messenger. How can your friend be sure that the messenger has not turned the 5 into a 6?</p>
<p>You calculate a fingerprint, but not of the note alone. You mix the note with the word &ldquo;blueberry&rdquo; and take the fingerprint of the mixture. You write this next to the text. Your friend takes the text that arrived, mixes it with &ldquo;blueberry&rdquo; too, and compares. If the two fingerprints agree, the text is unchanged.</p>
<p>The messenger can read the note and could change it. But they cannot calculate a new matching fingerprint, because they do not know the word. That is the idea of the MAC, the message authentication code. If a hash function is used for it, it is called HMAC, and with SHA-256 it is HMAC-SHA256.</p>
{viz('ztseal')}
<p>Go through the animation in its original form. The message is &ldquo;user=ana&role=student&rdquo;, and the seal begins with DfY-MbLJD15H. The server calculates with its own copy of the secret and gets the same.</p>
<p>Then take the second suggestion. On the way student becomes teacher. The server now calculates a completely different seal, and the forgery is noticed.</p>
<p>The third suggestion is the most important. The attacker also types in the real secret. Now they can make a valid seal for their forged message, and the server accepts it. The seal does not prove that the message comes from Ana. It only proves that it comes from somebody who knows the word.</p>
<h3>The same in three languages</h3>
{poly('hmac', 'Make and check an HMAC-SHA256 seal', py=r"""
import hmac, hashlib, base64

def b64url(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

key = b"school-shared-secret-2026"
msg = b"user=ana&role=student"
tag = b64url(hmac.new(key, msg, hashlib.sha256).digest())
print("seal:", tag)
for m in [b"user=ana&role=student", b"user=ana&role=teacher"]:
    ok = hmac.compare_digest(tag, b64url(hmac.new(key, m, hashlib.sha256).digest()))
    print(m.decode(), "->", "valid" if ok else "CHANGED")
""", js=r"""
const enc = new TextEncoder();
const b64url = bytes => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

async function seal(key, msg) {
  const k = await crypto.subtle.importKey("raw", enc.encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64url(new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(msg))));
}

async function main() {
  const key = "school-shared-secret-2026";
  const tag = await seal(key, "user=ana&role=student");
  console.log("seal:", tag);
  for (const m of ["user=ana&role=student", "user=ana&role=teacher"]) {
    const ok = (await seal(key, m)) === tag;
    console.log(m, "->", ok ? "valid" : "CHANGED");
  }
}
main();
""", ts=r"""
const enc = new TextEncoder();
const b64url = (bytes: Uint8Array): string => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

async function seal(key: string, msg: string): Promise<string> {
  const k = await crypto.subtle.importKey("raw", enc.encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64url(new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(msg))));
}

async function main(): Promise<void> {
  const key = "school-shared-secret-2026";
  const tag = await seal(key, "user=ana&role=student");
  console.log("seal:", tag);
  for (const m of ["user=ana&role=student", "user=ana&role=teacher"]) {
    const ok = (await seal(key, m)) === tag;
    console.log(m, "->", ok ? "valid" : "CHANGED");
  }
}
main();
""", notes={9: 'In the Python tab, hmac.compare_digest compares in constant time, so the time taken does not leak how many characters matched. Use it whenever you compare secrets.'})}
<p>The program makes the seal and then checks two messages. With role=student it says valid, with role=teacher CHANGED. In Python the comparison is not made with two equals signs but with <code>compare_digest</code>. This is not a matter of taste. An ordinary comparison stops at the first character that is different. So it takes a tiny bit longer if the first three characters are right than if none is. An attacker who measures very precisely can find out the correct seal character by character from this. <code>compare_digest</code> always takes the same time.</p>
<h3>Where the seal reaches its limit</h3>
<p>As long as only two sides are involved, the HMAC is wonderful: fast, short and simple. The codes with six digits in your authenticator app are made in this way. Your phone and the server know the same secret, and the time is the message.</p>
<p>But imagine that an identity provider wants to work with a thousand apps. Each one has to be able to check whether a token is genuine. So each of them needs the secret. But whoever can check can also forge, as the third suggestion has shown. If a single one of the thousand apps is broken into, the attacker can issue tokens for all the others. For this case we need the king&rsquo;s ring.</p>
''', kw=['HMAC', 'message authentication code', 'shared secret', 'HS256', 'tamper', 'compare_digest', 'constant time'])

K.lesson('sign', 'Signatures and public keys', f'''
<h3>The ring and the picture of it</h3>
<p>The king has his ring. He never gives it out of his hand. But he can have a drawing of the imprint sent to all the towns in the country. With this drawing every official can check a letter. Nobody can seal one with it.</p>
<p>With a digital signature there are two keys that belong together. The private key is the ring. It makes signatures and never leaves its owner. The public key is the drawing. It may be given to anyone, even put on a website, and it can only check. The two are connected by a mathematical relationship that can easily be calculated in one direction and practically not in the other.</p>
<p>With this the problem with the thousand apps is solved. The identity provider keeps the private key in a well-guarded place. It publishes the public one at a fixed web address, the JWKS endpoint. Each app fetches it from there and checks the tokens by itself. If an app is broken into, the attacker finds a public key there, which is public anyway.</p>
{versus('HMAC against signatures', ['Question', 'HMAC (HS256)', 'Signature (ES256, RS256, EdDSA)'], [
    ['Keys', 'One shared secret', 'Private key signs, public key verifies'],
    ['Who can check?', 'Only holders of the secret', 'Anyone with the public key'],
    ['Who can make a valid one?', 'Every holder of the secret', 'Only the private key holder'],
    ['Good for', 'One service talking to itself', 'Many apps trusting one issuer'],
    ['Speed and size', 'Very fast, short', 'Slower, longer (ES256 signatures are 64 bytes)']],
    'Use signatures whenever more than one party must verify. Use HMAC only when the signer and the checker are the same system.')}
<h3>Why a stolen database no longer helps</h3>
<p>The same idea makes the passkey so strong. When you register at a website, your phone produces a new pair of keys. The website gets the public one. The private one stays in the phone.</p>
<p>Now let us suppose that the database of the website is stolen. With passwords this would be a disaster, since the attacker would begin to try things out. With passkeys they find a list of public keys. With these you can check signatures but not make any. You cannot log in anywhere with them. A theft like this would be embarrassing but without consequences for the logins.</p>
<h3>The names on the labels</h3>
<p>In every token it says in the first part by what method it was signed.</p>
{table(['Algorithm name in a JWT', 'What it is', 'Notes'], [
    ['HS256', 'HMAC with SHA-256', 'Shared secret. Keep it long and random'],
    ['RS256', 'RSA signature with SHA-256', 'Very common. Keys of 2048 bits or more'],
    ['PS256', 'RSA-PSS with SHA-256', 'Required by FAPI 2.0 instead of RS256'],
    ['ES256', 'ECDSA on P-256 with SHA-256', 'Small and fast. Used by passkeys and FAPI'],
    ['EdDSA', 'Ed25519', 'Modern, fast, in FIPS 186-5 since Feb 2023']])}
<p>HS256 is not a signature at all but the HMAC from the previous lesson. All the others are genuine signatures. RS256 is the most widespread. ES256 is newer, and its keys and signatures are much shorter with the same strength, which is useful on phones. EdDSA is the most modern.</p>
<p>For your own work there is a simple rule. If the same program issues and checks the token, then HS256 is all right. As soon as a second party has to check, take RS256 or ES256. And never accept a token just because of the method that it names itself. An attacker could write anything there. Your program must know beforehand which methods it allows. This is the subject of a lesson of its own in the chapter on JWT.</p>
<h3>A question that people often ask</h3>
<p>&ldquo;If I sign something, is it then secret?&rdquo; No. The king&rsquo;s letter with the seal can be read by everyone who holds it in their hands. A signature protects against forgery, encryption against reading. If you need both, you do both. When you log in, the second task is usually taken over by TLS, the lock in the address bar. It encrypts the whole path between browser and server.</p>
''', kw=['digital signature', 'public key', 'private key', 'JWKS', 'RS256', 'ES256', 'PS256', 'EdDSA', 'Ed25519', 'asymmetric'])

K.lesson('encode', 'base64url, random numbers and certificates', f'''
<h3>Letters that survive the journey</h3>
<p>Some texts have to pass through places where certain characters are not allowed. In a web address the slash separates folders, the question mark begins the parameters, and the plus sign may be turned into a space. If you put raw bytes in there, chaos is the result.</p>
<p>So one translates the bytes into a small alphabet that gets through everywhere: 26 capital letters, 26 small ones, 10 digits and two other characters. That is 64 in total, hence the name base64. The variant for web addresses takes minus and underscore for the last two and leaves out the equals signs at the end. It is called base64url.</p>
{run('b64')}
<p>27 bytes went in, and 36 characters came out. The calculation is simple: three bytes are 24 bits, and these are divided into four groups of 6 bits, each of which becomes one character. So everything grows by a third: 27 ÷ 3 × 4 = 36.</p>
<p>Look at the beginning: eyJ. Remember these three letters. They are always the translation of a curly bracket followed by a quotation mark and an a, so of the beginning of nearly every JSON text that begins with {{"a. If you see something that begins with eyJ in a log file or in a web address, then it is very probably a token, and tokens have no business there.</p>
<p>And look at the last line. The program has turned everything back into readable text without needing any key. That is the proof for the warning from the beginning.</p>
<h3>Dice that are really dice</h3>
<p>Session numbers, one-time codes and secrets must not be predictable. But a computer is a machine that always does the same thing. Ordinary random functions, such as <code>Math.random</code>, only look random. They begin with a starting number and calculate the next one from it, always according to the same rule. For a game this is all right. If somebody knows a few values in a row, however, they can work out the following ones. If these were session numbers, they could take over the session of the next visitor.</p>
<p>For secrets there is a separate source. The operating system collects true chance for it, for example from tiny irregularities in the timing of devices, and makes unpredictable bytes from it. In Python the module is called <code>secrets</code>, and in the browser it is <code>crypto.getRandomValues</code>.</p>
{table(['Need', 'Use this', 'Never this'], [
    ['Random token in Python', 'secrets.token_urlsafe(32)', 'random.random()'],
    ['Random bytes in a browser', 'crypto.getRandomValues(new Uint8Array(32))', 'Math.random()'],
    ['Comparing secrets', 'hmac.compare_digest or a constant time compare', 'a == b on secrets'],
    ['Storing passwords', 'Argon2id, scrypt or bcrypt with a salt', 'SHA-256 alone, or encryption']])}
<p>How long should such a secret be? 32 random bytes are 256 bits, and nobody can guess that. The length is not the hard part. The hard part is not to use the wrong function by mistake, because the result looks exactly the same.</p>
<h3>Who says that this key belongs to the bank</h3>
<p>One gap is left. You receive a public key and the message: &ldquo;This is the key of your bank.&rdquo; How do you know that this is true?</p>
<p>For this there are certificates. A certificate is a document that says &ldquo;this public key belongs to bank.example&rdquo;, and it is signed by an office that your browser trusts. These offices are called certificate authorities. Your browser brings a list of about a hundred of them with it. When you open the page of the bank, the browser checks the certificate, and only then does it send your password.</p>
<p>Such a certificate proves that you are really speaking to bank.example. It does not prove that bank.example is an honest bank. A fraudster can get a perfectly valid certificate for bamk.example. The lock in the address bar says &ldquo;the connection is secure&rdquo;. It does not say &ldquo;the person at the other end is good&rdquo;. This is one of the reasons why people fall for false pages in spite of the lock, and why passkeys, which check the name of the page themselves, are such a great step forward.</p>
{see('cyber-security', 'cy-tls', 'Certificates, PKI and TLS 1.3', 'How certificates and TLS protect every login page.')}
''', kw=['base64url', 'RFC 4648', 'padding', 'secure random', 'secrets module', 'getRandomValues', 'certificate', 'PKI', 'TLS'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>When to stop thinking for yourself</h3>
<p>A rule applies in cryptography that you will rarely hear in other fields: do not build anything of your own. Not a hash function, not a protocol, not even a clever combination of existing ones. Not because you are not clever enough. The methods used today have been attacked by the best mathematicians in the world for decades and have withstood it. Your idea from Tuesday has been tested by you.</p>
<p>As a beginner it is therefore enough to choose the right tool from the box and to use it with a well-known library. Later you will learn how to change keys without anybody being locked out: you publish the new one, wait until all apps know it, sign with it from then on, and only remove the old one when the last token signed with it has expired.</p>
{ladder(
    '<p>Fingerprints, seals and locks. Encoding is not secret.</p>',
    '<p>SHA-256, HMAC, public and private keys, base64url, secure random.</p>',
    '<p>HS256 against RS256 and ES256, JWKS and key rotation, constant time compares, password hashing choices.</p>',
    '<p>Key management, hardware security modules, post quantum signatures such as ML-DSA (FIPS 204, Aug 2024), crypto agility.</p>')}
{deep('post quantum signatures', '<p>Large quantum computers could one day break RSA and elliptic curve signatures. NIST published ML-DSA (FIPS 204) and SLH-DSA (FIPS 205) in August 2024. Identity systems will need crypto agility, which means being able to swap algorithms without rebuilding everything. The JWT header already names the algorithm, which helps.</p>')}
<p>You do not have to worry about quantum computers today. But you can build in such a way that the change will be easy one day: never write the name of a method into forty places in your program, but into one.</p>
<p>A wrong belief: longer keys are always better. A key with 256 bits is not twice as good as one with 128. Both are impossible to guess. What fails in practice is nearly always something else: the key was in the program code, it was sent by e-mail, or nobody knew who still had a copy.</p>
{grow('Explain hash against encryption.', 'Pick HMAC or a signature for a design.', 'Run key rotation for an identity platform.')}
''', kw=['beginner', 'expert', 'post quantum', 'ML-DSA', 'crypto agility', 'key rotation'])

K.lesson('recap', 'Chapter summary', f'''
<p>Each tool has one promise. A hash is a fingerprint, and it cannot be turned back. An HMAC is a seal for two parties who know the same secret, and each of them can also make seals. A signature is made with a private key and checked with a public one, so thousands can check and only one can sign. Encoding is only another way of writing and protects nothing. Secrets need genuine chance from the right function, and passwords need a slow hash. Take well-known libraries and do not invent anything yourself.</p>
{recap([
    '<b>Hash</b>: same input, same fingerprint, one way. Not enough alone for passwords.',
    '<b>HMAC</b>: a seal from a shared secret. Every checker can also make seals.',
    '<b>Signatures</b>: private key signs, public key verifies. Used by ID tokens, SAML and passkeys.',
    '<b>Encoding is not encryption</b>: base64url is readable by anyone.',
    '<b>Secure random</b>: secrets and getRandomValues, never Math.random for secrets.'],
    'Foundations 3.1: build your identity lab.')}
{files('Two tasks: base64url and a constant time style compare.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A hash is like', ['A lock', 'A fingerprint of data', 'A password', 'A network'], 1, 'Same data, same print.', 'It cannot be turned back into the data.')
K.quiz('e', 'Is base64url encryption?', ['Yes', 'No, anyone can decode it', 'Only with a key', 'Only in JWTs'], 1, 'Encoding.', 'It only changes the shape of the bytes.')
K.quiz('e', 'Which should make a session ID?', ['Math.random()', 'A secure random source such as secrets or getRandomValues', 'The user name', 'The time'], 1, 'Unguessable.', 'Normal random functions can be predicted.')
K.quiz('m', 'With HMAC, who can make a valid seal?', ['Only one person', 'Anyone who holds the shared secret', 'Anyone at all', 'Only the browser'], 1, 'Shared key.', 'That is why HS256 is poor when many apps must verify.')
K.quiz('m', 'An identity provider signs ID tokens with', ['Its public key', 'Its private key', 'The user password', 'base64'], 1, 'Private signs.', 'Apps verify with the public key from JWKS.')
K.quiz('m', 'Why does a passkey breach of a website database not leak logins?', ['It is encrypted twice', 'The site stores only public keys, which cannot sign', 'There is no database', 'Passkeys are passwords'], 1, 'Public keys only verify.', 'The private key stays on the user device.')
K.quiz('m', 'The avalanche effect means', ['Hashes are slow', 'A tiny input change changes about half the output bits', 'Hashes repeat', 'Keys get bigger'], 1, 'Big change.', 'The program shows about 128 of 256 bits.')
K.quiz('h', 'Why use hmac.compare_digest instead of ==?', ['It is shorter', 'It takes the same time whatever matches, so timing does not leak the secret', 'It hashes twice', 'It is required by HTTP'], 1, 'Timing.', 'A normal compare may stop at the first difference.')
K.quiz('h', 'FAPI 2.0 asks for which RSA signature scheme instead of RS256?', ['RS1', 'PS256 (RSA-PSS)', 'HS512', 'MD5'], 1, 'PSS.', 'ES256 and EdDSA are also allowed.')
K.quiz('h', 'Which is right for storing passwords?', ['SHA-256 alone', 'Argon2id with a salt', 'AES encryption', 'base64'], 1, 'Slow and salted.', 'Encryption can be reversed by anyone with the key.')
K.quiz('x', 'Interview: one API team signs internal tokens with HS256 and ten other teams verify them. What is the risk and the fix?', ['No risk', 'All ten teams hold the secret, so any of them, or anyone who steals it from them, can mint tokens. Move to an asymmetric algorithm such as ES256 with the private key in one place and public keys published in a JWKS, and rotate keys', 'Use base64', 'Make tokens longer'], 1, 'Shared secret spread.', 'Signatures separate making from checking.')

K.calc('e', 'SHA-256 gives 32 bytes. How many bits is that?', '256', 'Bytes times 8.', ['32 bytes.', '&times; 8.', eq('256 bits')], check=256)
K.calc('e', 'base64 turns every 3 bytes into 4 characters. How many characters for 30 bytes?', '40', 'Groups of 3.', ['30 / 3 = 10 groups.', '&times; 4 characters.', eq('40 characters')], check=40)
K.calc('m', 'About half of 256 bits change after one letter changes. About how many bits?', '128', 'Half.', ['256 bits.', '&divide; 2.', eq('128 bits')], check=128)
K.calc('m', 'A 32 byte random token. How many bits of randomness?', '256', 'Bytes times 8.', ['32.', '&times; 8.', eq('256 bits')], check=256)
K.calc('h', 'An attacker can guess 10 billion fast SHA-256 hashes a second. How many seconds to try every 8 digit PIN (100,000,000)?', '0.01', 'Guesses over speed.', ['100,000,000 guesses.', '&divide; 10,000,000,000 per second.', eq('0.01 seconds')], check=0.01)
K.calc('h', 'A 16 byte value is base64url encoded without padding. How many characters? (Every 3 bytes give 4, and a last group of 1 byte gives 2.)', '22', 'Groups of 3 and a remainder.', ['16 = 5 &times; 3 + 1.', '5 &times; 4 = 20, plus 2 for the last byte.', eq('22 characters')], check=22)

K.assign('b64u', 'e', 'Encode with base64url',
         '<p>Write <code>b64url(text)</code> that encodes the UTF-8 bytes of text with URL safe base64 and removes any = padding at the end.</p>',
         '''
import base64

def b64url(text):
    # your code here
    pass
''', [('b64url("hi")', 'aGk'), ('b64url("??>")', 'Pz8-'), ('b64url("")', '')],
         '''
import base64

def b64url(text):
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")
''', 'urlsafe_b64encode then rstrip.', '<p>JWT headers, payloads and signatures are all base64url without padding.</p>')
K.assign('same', 'm', 'Compare without an early exit',
         '<p>Write <code>same(a, b)</code> for two strings. Return False at once if the lengths differ. Otherwise look at every position and build a number with <code>diff |= ord(x) ^ ord(y)</code>, then return whether diff is 0. Do not stop early at the first difference.</p>',
         '''
def same(a, b):
    # your code here
    pass
''', [('same("abc", "abc")', True), ('same("abc", "abd")', False), ('same("ab", "abc")', False), ('same("", "")', True)],
         '''
def same(a, b):
    if len(a) != len(b):
        return False
    diff = 0
    for x, y in zip(a, b):
        diff |= ord(x) ^ ord(y)
    return diff == 0
''', 'Use OR to collect differences.', '<p>This is the idea behind constant time comparison. In real code use hmac.compare_digest.</p>')

K.must('Six tools', 'Hash (fingerprint), slow salted hash (passwords), HMAC (shared secret seal), signature (private signs, public verifies), encryption (secret), secure random (unguessable).')
K.must('HMAC against signatures', 'HMAC: every checker can also make seals. Signatures: only the private key holder signs, anyone verifies. Use signatures when many parties verify.')
K.must('JWT algorithms', 'HS256 (HMAC), RS256 and PS256 (RSA), ES256 (P-256, passkeys and FAPI), EdDSA (Ed25519, FIPS 186-5 Feb 2023).')
K.must('Encoding is not encryption', 'base64url (RFC 4648 section 5) uses minus and underscore and drops padding. Anyone can decode a JWT payload.')
K.must('Secure random and compares', 'secrets.token_urlsafe and crypto.getRandomValues, never Math.random. Compare secrets with hmac.compare_digest or a constant time compare.')

T = K.topic(
    slug='zt-crypto', topic='zt-crypto', step=(2, 'Maps and building blocks', 'zt-f2', 'The zero trust maps teams use, and the cryptography that makes identity safe.', 'Foundations'),
    title='The cryptography identity needs: hashes, HMAC, signatures and base64url', short='Crypto for identity', badge='2.2', minutes=50,
    lead='Hashes, HMAC seals, digital signatures with public and private keys, the JWT algorithm names, base64url, secure random numbers and certificates, with real code in Python, JavaScript and TypeScript.',
    desc='SHA-256, hash, HMAC, HS256, RS256, PS256, ES256, EdDSA, digital signature, public key, private key, JWKS, base64url, secure random, constant time compare, encoding is not encryption, certificates',
    summary='Hashes, HMAC, signatures, base64url and secure random, the crypto behind every token.',
    keywords=['HMAC', 'signature', 'base64url', 'SHA-256', 'JWKS'],
    recap='<p>Fingerprints, seals and signatures. Encoding hides nothing, and every secret needs a secure random source.</p>',
    added='2026-12-07')
