# Cloud 2.3: cryptographic failure defence (OWASP Top 10:2025 A04). Checked against the OWASP Cryptographic Storage,
# Password Storage and Transport Layer Security cheat sheets (Argon2id with 19 MiB, 2 iterations and 1 lane, or
# PBKDF2-HMAC-SHA256 with 600,000 iterations), RFC 8446 (TLS 1.3, 2018), RFC 8996 (TLS 1.0 and 1.1 deprecated, March
# 2021), NIST FIPS 203, 204 and 205 (post quantum standards ML-KEM, ML-DSA and SLH-DSA, August 2024), NIST IR 8547 (draft
# transition plan, November 2024), CA/Browser Forum ballot SC-081 (April 2025: maximum public TLS certificate lifetime
# falling to 200 days from March 2026, 100 days from March 2027 and 47 days from March 2029), the Python secrets module
# documentation, reporting on Adobe's 2013 breach (passwords encrypted with 3DES in ECB mode, with plain text hints) and
# LinkedIn's 2012 breach (unsalted SHA-1 password hashes).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-crypto')
K = Kit()

K.code('ecb', r'''
# Why ECB mode leaks patterns. A TOY block function stands in for a real cipher, only to show the idea
import hashlib

def toy_block(key, block):                      # NOT encryption: a stand in that maps equal blocks to equal outputs
    return hashlib.sha256(key + block).hexdigest()[:8]

key = b"demo-key"
message = b"PAY 100 TO ASHA." + b"PAY 100 TO ASHA." + b"PAY 999 TO BEN.."
blocks = [message[i:i + 16] for i in range(0, len(message), 16)]
print("ECB style:", [toy_block(key, b) for b in blocks])
prev = b"start-value-0001"                        # chaining with a random start value hides repeats
out = []
for b in blocks:
    prev = bytes(x ^ y for x, y in zip(b, hashlib.sha256(key + prev).digest()[:16]))
    out.append(prev.hex()[:8])
print("chained:  ", out)
print("Blocks 1 and 2 match in ECB style, so a reader learns the message repeats. Use AES-GCM from a trusted library.")
''')

K.code('passwords', r'''
# Salts make equal passwords look different, and slow hashing makes each guess cost more (fixed salts for a stable demo)
import hashlib
users = [("asha", b"Sunshine1", bytes.fromhex("a1b2c3d4e5f60718")), ("ben", b"Sunshine1", bytes.fromhex("0f1e2d3c4b5a6978"))]
for name, pw, salt in users:
    fast = hashlib.sha1(pw).hexdigest()[:12]
    slow = hashlib.pbkdf2_hmac("sha256", pw, salt, 600_000).hex()[:12]
    print(f"{name:5} unsalted SHA-1 {fast}   PBKDF2 600k with salt {slow}")
print("Same password, same SHA-1. With salts the stored values differ. Argon2id is the first choice where available.")
''')

K.code('randomness', r'''
# Security tokens need a cryptographic random source, not the random module
import random, secrets

random.seed(2026)                                 # anyone who learns or guesses the seed gets the same "random" numbers
a = [random.randint(0, 999999) for _ in range(3)]
random.seed(2026)
b = [random.randint(0, 999999) for _ in range(3)]
print("random module, same seed twice:", a == b, "(predictable)")
token = secrets.token_urlsafe(32)
print("secrets.token_urlsafe(32) gives", len(token), "characters from the operating system's secure source")
''')

K.code('tlsaudit', r'''
# Review TLS settings for a few of our own servers (made up scan results)
servers = [("www", ["TLSv1.2", "TLSv1.3"], 61), ("old-api", ["TLSv1.0", "TLSv1.1", "TLSv1.2"], 12),
           ("mail", ["TLSv1.2"], -3), ("intranet", ["SSLv3", "TLSv1.0"], 200)]
OLD = {"SSLv3", "TLSv1.0", "TLSv1.1"}
for name, versions, days_left in servers:
    notes = []
    bad = sorted(set(versions) & OLD)
    if bad: notes.append("turn off " + ", ".join(bad))
    if "TLSv1.3" not in versions: notes.append("add TLS 1.3")
    if days_left < 0: notes.append("certificate EXPIRED")
    elif days_left < 14: notes.append(f"certificate expires in {days_left} days")
    print(f"{name:9}", "ok" if not notes else "; ".join(notes))
''')

K.code('renewals', r'''
# Public TLS certificate lifetimes are shrinking (CA/Browser Forum ballot SC-081). Renewals per year at each step
import math
for when, days in [("before March 2026", 398), ("from March 2026", 200), ("from March 2027", 100), ("from March 2029", 47)]:
    n = math.ceil(365 / days)
    print(f"{when:18} max {days:3} days -> at least {n} renewal{'s' if n > 1 else ''} a year")
print("At 8 or more renewals a year, manual renewal stops being realistic. Automate with ACME.")
''')

KEYS = '''Key management rules for a small team
1. Never write keys in code, config files or chat. Use a key management service (KMS) or vault.
2. Generate keys with the platform's secure generator, never from a password or the time.
3. Use envelope encryption: a data key encrypts the data, a master key in the KMS encrypts the data key.
4. Give each key one purpose (one for files, another for backups) and one owner.
5. Rotate keys on a schedule and at once after any suspected leak.
6. Log every use of master keys, and alert on unusual use.
7. Keep an inventory of where RSA and elliptic curve keys are used, ready for post quantum migration.'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why cryptography fails in real systems', f'''
{talk('The maths behind modern cryptography is very strong. It usually fails because of how people use it: the wrong tool, a home made design, a weak setting or a key left lying around. OWASP lists Cryptographic Failures as A04 in its Top 10:2025. Two famous leaks show the pattern. In 2013, Adobe lost a table of about 150 million user records where passwords were encrypted with one key in ECB mode instead of being hashed, so everyone with the same password had the same scrambled value, and the plain text password hints next to them gave many away. In 2012, LinkedIn stored passwords as SHA-1 hashes without salt, and millions were quickly recovered once the hashes leaked. In both cases the algorithm was not broken. The choices around it were.')}
{risk('Weak or misused cryptography turns a data leak into a full exposure: passwords recovered, traffic read, tokens guessed or signatures forged.')}
{wwh('Cryptographic failure defence means choosing the right, current tools from trusted libraries, using them with safe settings, and managing keys and certificates carefully.',
     'Encryption and hashing protect passwords, personal data and every connection, and small mistakes undo that protection completely.',
     'Hash passwords with Argon2id, encrypt with authenticated modes from trusted libraries, use secure randomness, require TLS 1.2 or 1.3, automate certificates, keep keys in a KMS, and plan for post quantum cryptography.')}
{viz('ehcrypto')}
''', kw=['cryptographic failures', 'A04:2025', 'Adobe 2013', 'LinkedIn 2012', 'ECB', 'unsalted hashes', 'misuse', 'OWASP'])

K.lesson('choose', 'Choosing the right tool for each job', f'''
{talk('Most mistakes come from using one tool for another tool’s job. Hashing is one way and is for checking passwords and file integrity. Encryption is two way and is for data you need to read back later. Signatures prove who created something and that it was not changed. And each job has a current, safe choice. The best habit of all: do not write your own cryptography. Use a well reviewed library such as libsodium, Google Tink or your platform’s standard library, which picks safe defaults for you.')}
{table(['Job', 'Use', 'Avoid'], [
    ['Store passwords', 'Argon2id, scrypt or bcrypt, unique salt per user', 'Plain text, encryption, MD5, SHA-1 or a single fast SHA-256'],
    ['Encrypt data', 'AES-256-GCM or ChaCha20-Poly1305 from a library', 'ECB mode, home made ciphers, DES or 3DES'],
    ['Check integrity', 'SHA-256 or SHA-3, HMAC when a key is involved', 'MD5 and SHA-1 for security'],
    ['Sign', 'Ed25519, ECDSA P-256 or RSA 3072, and ML-DSA for post quantum', 'RSA 1024, unsigned updates'],
    ['Random tokens', 'secrets in Python, crypto.getRandomValues in browsers', 'random, Math.random, timestamps'],
    ['Protect traffic', 'TLS 1.3 or 1.2 with modern ciphers', 'SSL, TLS 1.0 and 1.1, plain HTTP']])}
{run('ecb')}
''', kw=['hashing vs encryption', 'signatures', 'AES-GCM', 'ChaCha20-Poly1305', 'ECB', 'libsodium', 'Tink', 'do not roll your own crypto', 'SHA-256', 'HMAC', 'Ed25519'])

K.lesson('passwords', 'Passwords and randomness', f'''
{talk('Passwords must be hashed with a slow, salted function. OWASP’s first choice is Argon2id, with a minimum of 19 MiB of memory, 2 iterations and 1 degree of parallelism. Where Argon2id is not available, scrypt and bcrypt are good, and PBKDF2 with HMAC-SHA256 needs about 600,000 iterations. Each user gets a unique random salt, stored next to the hash. To move away from an old scheme, rehash each password the next time its owner signs in. Tokens for password resets, sessions and API keys must come from a cryptographic random source, because the ordinary random functions in most languages are predictable.')}
{run('passwords')}
{run('randomness')}
''', kw=['password hashing', 'Argon2id', 'scrypt', 'bcrypt', 'PBKDF2', '600,000 iterations', 'salt', 'rehash on login', 'CSPRNG', 'secrets module', 'random tokens'])

K.lesson('tls', 'TLS and certificates', f'''
{talk('TLS protects data on the move. Allow only TLS 1.2 and 1.3, because TLS 1.0 and 1.1 were formally deprecated in March 2021 by RFC 8996. Use HSTS so browsers always choose HTTPS. Certificates prove the server’s identity and must be renewed before they expire, and that is becoming much more frequent: in April 2025 the CA/Browser Forum agreed to cut the maximum lifetime of public certificates step by step to 47 days by March 2029. So automatic renewal with the ACME protocol, as used by Let’s Encrypt, is now a basic requirement, together with monitoring for certificates about to expire.')}
{run('tlsaudit')}
{run('renewals')}
''', kw=['TLS 1.3', 'TLS 1.2', 'RFC 8996', 'deprecated TLS 1.0 1.1', 'HSTS', 'certificates', 'expiry', 'SC-081', '47 days', 'ACME', 'Let’s Encrypt', 'certificate monitoring'])

K.lesson('keys', 'Key management and the post quantum future', f'''
{talk('Encryption is only as safe as its keys. Keep keys in a key management service or hardware security module, give each key one purpose, rotate them, and log their use. Envelope encryption is the common pattern: each piece of data is encrypted with its own data key, and those data keys are encrypted by a master key that never leaves the KMS. Looking ahead, large quantum computers could one day break RSA and elliptic curve cryptography. In August 2024, NIST published the first post quantum standards: ML-KEM for key exchange and ML-DSA and SLH-DSA for signatures, and a NIST draft plan proposes moving away from today’s public key algorithms by 2035. Because data recorded today could be decrypted later, teams start now by listing where they use public key cryptography and choosing libraries that support hybrid post quantum key exchange.')}
{show('Key management rules', KEYS, {1: 'Secrets in code end up in repositories, builds and backups.', 3: 'The master key never leaves the KMS, only small data keys move.', 7: 'An inventory is the first step of any post quantum migration.'}, 'text')}
{attck([['T1552.001', 'Unsecured credentials: credentials in files', 'Secret scanning, KMS or vault, rotation'],
        ['T1557', 'Adversary in the middle', 'TLS 1.2 or 1.3 only, HSTS, certificate checks'],
        ['T1110.002', 'Brute force: password cracking', 'Argon2id with salts, MFA, breached password checks']])}
''', kw=['key management', 'KMS', 'HSM', 'envelope encryption', 'rotation', 'post quantum', 'ML-KEM', 'ML-DSA', 'SLH-DSA', 'FIPS 203', 'harvest now decrypt later', 'crypto inventory', 'hybrid key exchange'])

K.lesson('setup', 'Setting it up: check your own crypto', f'''
{setup('Practise cryptography safely', [
    ['TLS check', 'Run <code>openssl s_client -connect example.com:443 -tls1_3</code> against your own site, or use the free SSL Labs test.'],
    ['Old versions', 'Confirm <code>openssl s_client -connect yoursite:443 -tls1_1</code> fails on your own servers.'],
    ['Password hashing', 'In Python, <code>pip install argon2-cffi</code>, then hash and verify a test password in your lab.'],
    ['Secure random', 'Use <code>python -c "import secrets; print(secrets.token_urlsafe(32))"</code> for test tokens.'],
    ['Certificates', 'Install certbot in a lab VM with a test domain and set up automatic renewal.'],
    ['Secret scanning', 'Run gitleaks on your own repositories to find keys written in code.']])}
{lab('Audit one small app you wrote: how it stores passwords, which random function makes tokens, which TLS versions its server allows, and where its keys live. Write each finding with the fix from this chapter.')}
''', kw=['setup', 'openssl s_client', 'SSL Labs', 'argon2-cffi', 'secrets.token_urlsafe', 'certbot', 'gitleaks', 'lab'])

K.lesson('teams', 'Red, Blue and Purple for cryptography', f'''
{teams('With written permission, reviews how an application stores passwords, protects data and configures TLS, and reports weak choices with safe evidence.',
       'Sets crypto standards, scans TLS and certificates, enforces secret scanning, runs the KMS and keeps a cryptography inventory.',
       'Turns findings into automated checks in pipelines, such as banning weak functions and failing builds that contain secrets.')}
{detect('Crypto warning signs', [
    ['Certificate expiring within 14 days', 'Certificate monitoring', 'Renew, check ACME automation'],
    ['TLS 1.0 or 1.1 still accepted', 'TLS scans', 'Disable old versions'],
    ['MD5, SHA-1 or ECB in code', 'Static analysis', 'Replace with library defaults'],
    ['Key or password found in a repository', 'Secret scanning', 'Rotate the key, remove it from history'],
    ['Unusual master key use', 'KMS logs', 'Investigate the caller, restrict permissions']])}
''', kw=['red team', 'blue team', 'purple team', 'static analysis', 'secret scanning', 'certificate monitoring'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the difference between hashing and encryption and uses HTTPS. A student picks the right tool for each job and audits TLS. A professional runs key management, certificate automation and crypto standards. An expert designs cryptographic architecture and leads post quantum migration.')}
{ladder(
    '<p>Hashing versus encryption, HTTPS everywhere, never write your own crypto.</p>',
    '<p>Argon2id, AES-GCM, secure randomness, TLS 1.2 and 1.3, certificate lifetimes.</p>',
    '<p>KMS and envelope encryption, rotation, ACME automation, secret scanning, crypto standards.</p>',
    '<p>Cryptographic architecture, crypto agility, post quantum migration with ML-KEM and ML-DSA.</p>')}
{grow('Explain hashing versus encryption.', 'Audit an app’s cryptography.', 'Lead a post quantum migration.')}
''', kw=['beginner', 'expert', 'crypto agility'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: crypto fails through misuse, not broken maths. Adobe 2013 (ECB encryption), LinkedIn 2012 (unsalted SHA-1). OWASP A04:2025.',
    '<b>Right tool</b>: hash passwords, encrypt data with AES-GCM or ChaCha20-Poly1305, sign with modern algorithms, use trusted libraries.',
    '<b>Passwords and random</b>: Argon2id (19 MiB, t=2, p=1), unique salts, rehash on login, secrets not random.',
    '<b>TLS</b>: TLS 1.2 and 1.3 only (RFC 8996), HSTS, certificate lifetimes falling to 47 days by 2029, automate with ACME.',
    '<b>Keys</b>: KMS, envelope encryption, rotation, logging. Post quantum: ML-KEM and ML-DSA (FIPS 203 and 204), start with an inventory.'],
    'Section 7: purple teaming, vulnerability management and careers.')}
{files('Two tasks: a TLS version checker and a renewal planner.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the difference between hashing and encryption?', ['None', 'Hashing is one way, encryption can be reversed with a key', 'Encryption is one way', 'Hashing needs a key'], 1, 'One way versus two way.', 'Passwords are hashed.')
K.quiz('e', 'Should you write your own encryption algorithm?', ['Yes, it is safer', 'No, use well reviewed libraries', 'Only for passwords', 'Only on weekends'], 1, 'Never.', 'Libraries pick safe defaults.')
K.quiz('e', 'Which Python module should make security tokens?', ['random', 'secrets', 'time', 'math'], 1, 'secrets.', 'random is predictable.')
K.quiz('e', 'Which TLS versions should a server allow today?', ['SSLv3 and TLS 1.0', 'TLS 1.2 and 1.3', 'Only TLS 1.0', 'Any version'], 1, 'Modern only.', 'TLS 1.0 and 1.1 were deprecated in 2021.')
K.quiz('m', 'What is OWASP’s first choice for password hashing?', ['MD5', 'SHA-1', 'Argon2id', 'AES'], 2, 'Argon2id.', 'With unique salts.')
K.quiz('m', 'What does a salt do?', ['Speeds up hashing', 'Makes equal passwords hash differently and defeats precomputed tables', 'Encrypts the password', 'Replaces MFA'], 1, 'Uniqueness.', 'Stored next to the hash.')
K.quiz('m', 'Why is ECB mode unsafe?', ['It is slow', 'Identical blocks give identical ciphertext, revealing patterns', 'It needs no key', 'It is too new'], 1, 'Patterns leak.', 'Adobe 2013 showed this.')
K.quiz('m', 'What is envelope encryption?', ['Encrypting email only', 'Data keys encrypt data, a master key in the KMS encrypts the data keys', 'Two passwords', 'Printing keys'], 1, 'Layers of keys.', 'The master key stays in the KMS.')
K.quiz('m', 'About how many PBKDF2-HMAC-SHA256 iterations does OWASP recommend?', ['1,000', '10,000', '600,000', '10 million'], 2, '600,000.', 'Argon2id is still preferred.')
K.quiz('h', 'Why automate certificate renewal now?', ['Certificates are free', 'Maximum lifetimes fall to 47 days by 2029, so manual renewal will fail', 'It is faster to type', 'Browsers ignore expiry'], 1, 'SC-081.', 'Use ACME.')
K.quiz('h', 'What did NIST publish in August 2024?', ['TLS 1.4', 'Post quantum standards ML-KEM, ML-DSA and SLH-DSA', 'A new MD6', 'A ban on AES'], 1, 'FIPS 203, 204, 205.', 'Start with a crypto inventory.')
K.quiz('h', 'What made LinkedIn’s 2012 password leak so damaging?', ['Strong hashing', 'Unsalted SHA-1, so equal passwords matched and tables worked', 'Passwords were encrypted', 'Nothing leaked'], 1, 'No salt, fast hash.', 'Use slow salted hashing.')
K.quiz('x', 'What does harvest now, decrypt later mean?', ['Saving backups', 'Recording encrypted traffic today to decrypt it once quantum computers can', 'Picking fruit', 'Faster TLS'], 1, 'Future risk.', 'Why post quantum planning starts now.')
K.quiz('x', 'How do you move users from an old hash to Argon2id without resetting everyone?', ['Decrypt all hashes', 'Rehash each password with Argon2id when its owner next signs in', 'Delete all accounts', 'Email passwords'], 1, 'Rehash on login.', 'Optionally wrap old hashes meanwhile.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '365 days divided by a 47 day certificate lifetime, rounded up. How many renewals a year?', '8', '365 / 47.', ['365 / 47 &asymp; 7.8.', 'Round up.', eq('8')], check=8)
K.calc('e', 'A message of 48 bytes in 16 byte blocks has how many blocks?', '3', '48 / 16.', ['Divide.', '= 3.', eq('3 blocks')], check=3)
K.calc('e', 'Argon2id minimum memory is 19 MiB. How many KiB is that?', '19456', '19 &times; 1024.', ['1 MiB = 1024 KiB.', 'Multiply.', eq('19,456 KiB')], check=19456)
K.calc('m', 'A 16 byte salt is how many bits?', '128', '16 &times; 8.', ['8 bits per byte.', 'Multiply.', eq('128 bits')], check=128)
K.calc('m', 'secrets.token_urlsafe(32) uses 32 random bytes. How many bits of randomness?', '256', '32 &times; 8.', ['8 bits per byte.', 'Multiply.', eq('256 bits')], check=256)
K.calc('m', 'A certificate has 200 days of validity and renewal is set for 30 days before expiry. After how many days is it renewed?', '170', '200 &minus; 30.', ['Lifetime 200.', 'Renew 30 days early.', eq('day 170')], check=170)
K.calc('h', 'A GPU tries 10 billion fast hashes per second. A slow hash allows only 10 per second. How many times slower is guessing?', '1000000000', '10,000,000,000 / 10.', ['Fast: 10^10 per s.', 'Slow: 10 per s.', eq('1,000,000,000 times slower')], check=1000000000)
K.calc('h', 'Adobe’s leak had about 150 million records. If 2% shared the single most common password, how many people is that?', '3000000', '150,000,000 &times; 0.02.', ['2% = 0.02.', 'Multiply.', eq('3,000,000 people with identical ciphertext')], check=3000000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('tlsversions', 'e', 'A TLS version checker',
         '<p>Write <code>to_disable(versions)</code> that returns, in sorted order, every version in the list that is one of <code>"SSLv3"</code>, <code>"TLSv1.0"</code> or <code>"TLSv1.1"</code>.</p>',
         '''
def to_disable(versions):
    # your code here
    pass
''', [('to_disable(["TLSv1.2", "TLSv1.3"])', []), ('to_disable(["TLSv1.0", "SSLv3", "TLSv1.2"])', ['SSLv3', 'TLSv1.0']), ('to_disable(["TLSv1.1"])', ['TLSv1.1'])],
         '''
def to_disable(versions):
    old = {"SSLv3", "TLSv1.0", "TLSv1.1"}
    return sorted(v for v in versions if v in old)
''', 'Keep a set of old versions and filter, then sort.', '<p>Old protocol versions are one of the most common findings in TLS scans.</p>')
K.assign('renewplan', 'm', 'A renewal planner',
         '<p>Write <code>renew_day(lifetime, margin)</code> that returns the day to renew a certificate: lifetime minus margin, but never earlier than day 1. Then write <code>per_year(lifetime)</code> that returns how many certificates a year are needed, rounded up (365 divided by lifetime).</p>',
         '''
import math

def renew_day(lifetime, margin):
    # your code here
    pass

def per_year(lifetime):
    # your code here
    pass
''', [('renew_day(200, 30)', 170), ('renew_day(10, 30)', 1), ('per_year(47)', 8), ('per_year(398)', 1)],
         '''
import math

def renew_day(lifetime, margin):
    return max(1, lifetime - margin)

def per_year(lifetime):
    return math.ceil(365 / lifetime)
''', 'Use max for the floor of 1 and math.ceil for rounding up.', '<p>Planning renewals is part of crypto hygiene now that lifetimes are shrinking.</p>')

K.must('Why', 'Crypto fails through misuse, not broken maths. Adobe 2013 ECB encryption, LinkedIn 2012 unsalted SHA-1. OWASP A04:2025.')
K.must('Right tool', 'Hash passwords, encrypt with AES-GCM or ChaCha20-Poly1305, sign with modern algorithms, use trusted libraries, never ECB.')
K.must('Passwords and random', 'Argon2id (19 MiB, t=2, p=1), unique salts, PBKDF2 600,000 if needed, rehash on login, secrets not random.')
K.must('TLS', 'TLS 1.2 and 1.3 only (RFC 8996), HSTS, certificate lifetimes to 47 days by 2029, ACME automation, expiry monitoring.')
K.must('Keys and future', 'KMS, envelope encryption, one purpose per key, rotation, logging. Post quantum ML-KEM, ML-DSA, inventory first.')

T = K.topic(
    slug='eh-crypto', topic='eh-crypto', step=(2, 'Devices and data', 'eh-c2', 'Defending mobile apps, IoT and OT devices, and using cryptography correctly.', 'Cloud, devices and crypto'),
    title='Cryptographic failure defence: the right tools, passwords, TLS, keys and post quantum', short='Cryptographic failures', badge='2.3', minutes=80,
    lead='How defenders avoid OWASP A04 cryptographic failures: choosing the right tool for each job, hashing passwords with Argon2id, secure randomness, modern TLS and shrinking certificate lifetimes, key management and post quantum planning.',
    desc='cryptographic failures, A04:2025, hashing vs encryption, Argon2id, bcrypt, PBKDF2, salt, ECB, AES-GCM, secrets module, TLS 1.3, RFC 8996, HSTS, SC-081, 47 day certificates, ACME, KMS, envelope encryption, post quantum, ML-KEM, ML-DSA, Adobe 2013, LinkedIn 2012',
    summary='Why crypto fails, the right tool for each job, passwords and randomness, TLS and certificates, keys and post quantum, a lab and team roles.',
    keywords=['cryptography', 'Argon2id', 'TLS', 'key management', 'post quantum', 'ECB'],
    recap='<p>Use trusted libraries, hash passwords with Argon2id, make tokens with secrets, allow only TLS 1.2 and 1.3, automate certificates, keep keys in a KMS, and start a post quantum inventory.</p>',
    added='2026-12-02')
