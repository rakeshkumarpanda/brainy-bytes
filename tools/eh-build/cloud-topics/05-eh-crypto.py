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
<h3>The expensive lock on the rotten fence</h3>
<p>Somebody buys a bicycle lock for 150 dollars. Hardened steel, tested, no saw gets through it. In the evening they put the chain round the bicycle and round a fence post. In the morning the lock is lying there, whole, shining, still closed. The fence post was rotten and could be lifted out of the ground with one hand.</p>
<p>Cryptography is such a lock. The mathematics behind it has been tested by the best people in the world for decades, and nobody has got through it. If something goes wrong nevertheless, then it is almost always the fence post: the wrong lock for the purpose, a key under the doormat, a switch in the wrong position.</p>
<p>This is why this chapter is not about how the steel is made. It is about what you fasten the chain to.</p>
{risk('Weak or misused cryptography turns a data leak into a full exposure: passwords recovered, traffic read, tokens guessed or signatures forged.')}
{wwh('Cryptographic failure defence means choosing the right, current tools from trusted libraries, using them with safe settings, and managing keys and certificates carefully.',
     'Encryption and hashing protect passwords, personal data and every connection, and small mistakes undo that protection completely.',
     'Hash passwords with Argon2id, encrypt with authenticated modes from trusted libraries, use secure randomness, require TLS 1.2 or 1.3, automate certificates, keep keys in a KMS, and plan for post quantum cryptography.')}
<h3>Two leaks, one lesson</h3>
<p>In 2013 Adobe lost a table with about 150 million entries. The passwords in it were not simply lying there in plain text. They had been encrypted, all with the same key and in such a way that the same input always gives the same output. So everybody who had the password <code>123456</code> had the same scrambled string of characters. And beside it, in plain text, there were the hints that the users had given themselves. &ldquo;One to six.&rdquo; One person&rsquo;s hint was enough for all the others with the same string.</p>
<p>In 2012 it had been LinkedIn. There the passwords had been converted with a method that is very fast, and without an individual ingredient. Within a few days millions had been worked out.</p>
<p>In both cases nobody had broken any mathematics. They had simply chosen badly. You will learn how to choose in the next hour, and it is not difficult.</p>
{viz('ehcrypto')}
<h3>The table has been copied</h3>
<p>The animation begins at the point where everything has already gone wrong. Somebody has the table. How much is it worth to them now? You choose how the site stored its passwords.</p>
<p>Take SHA-1 without salt first. One cannot calculate backwards, good. But three of the four problems remain: the same passwords stand out, there are finished lists, and guessing goes at a rate of billions per second. Then take &ldquo;Encrypted with one key&rdquo;. As long as the key is safe, good. If it is gone too, then everything can be read in one go. And then Argon2id. All four lines turn green. The table has been stolen, and it is still a bad day. But it is no longer a catastrophe.</p>
''', kw=['cryptographic failures', 'A04:2025', 'Adobe 2013', 'LinkedIn 2012', 'ECB', 'unsalted hashes', 'misuse', 'OWASP'])

K.lesson('choose', 'Choosing the right tool for each job', f'''
<h3>Three devices in one office</h3>
<p>In an office there are a shredder, a filing cabinet with a lock, and a rubber stamp with a signature. Nobody would ever have the idea of putting a contract that is still needed through the shredder. Or of locking up something that should be destroyed.</p>
<p>With cryptography precisely this happens all the time, since the three devices look so similar. All of them turn something readable into something unreadable.</p>
<p>The shredder is the hash. It only goes in one direction. One uses it for passwords and for checking whether a file has remained the same. The cabinet is encryption. One gets it out again if one has the key. And the stamp is the signature. It hides nothing at all, everybody can read the document. It proves who it comes from and that nobody has added a zero afterwards.</p>
{table(['Job', 'Use', 'Avoid'], [
    ['Store passwords', 'Argon2id, scrypt or bcrypt, unique salt per user', 'Plain text, encryption, MD5, SHA-1 or a single fast SHA-256'],
    ['Encrypt data', 'AES-256-GCM or ChaCha20-Poly1305 from a library', 'ECB mode, home made ciphers, DES or 3DES'],
    ['Check integrity', 'SHA-256 or SHA-3, HMAC when a key is involved', 'MD5 and SHA-1 for security'],
    ['Sign', 'Ed25519, ECDSA P-256 or RSA 3072, and ML-DSA for post quantum', 'RSA 1024, unsigned updates'],
    ['Random tokens', 'secrets in Python, crypto.getRandomValues in browsers', 'random, Math.random, timestamps'],
    ['Protect traffic', 'TLS 1.3 or 1.2 with modern ciphers', 'SSL, TLS 1.0 and 1.1, plain HTTP']])}
<h3>Reading the table with one question</h3>
<p>With every line ask yourself, &ldquo;Do I need it back again?&rdquo; With a password the answer is no. You never have to know it, you only have to be able to check whether the same thing was typed in again. This is why &ldquo;encrypted passwords&rdquo; is always the wrong answer, even with the best encryption of all. Adobe had a cabinet where a shredder should have been.</p>
<p>With a patient&rsquo;s file the answer is yes. So a cabinet. And with an update for a program the question is a different one: &ldquo;Does it really come from the manufacturer?&rdquo; So a stamp.</p>
{run('ecb')}
<h3>The curtain through which one can see the pattern</h3>
<p>Somebody hangs a thin curtain in front of a chequered wallpaper. One can no longer see the colours, but one can see that it is chequered.</p>
<p>This is what the oldest and simplest way of encrypting does, it is called ECB. It takes the message piece by piece and encrypts each of them for itself. In the output there are three pieces, and the first two are the same, <code>1ca8ef93</code> twice. You do not know what is in them. But you know that the same thing is written there twice. With a picture one can recognise the outline in this way. With a list of salaries one can see who earns the same.</p>
<p>In the second line each piece is mixed with the one before. Three different values, although the same thing was in there. Nothing can be seen any more. Remember the abbreviations GCM and Poly1305 for good modern methods. They have a further advantage: they notice if somebody has changed something in the encrypted text.</p>
<h3>Never build it yourself</h3>
<p>Everybody can invent a secret writing that they cannot crack themselves. This proves nothing about the writing. The good methods are good because thousands of clever people have wanted to break them for twenty years, in public, and have failed. Take a well-known library, use its standard setting, and touch as few switches as possible. In this profession a lack of imagination is a virtue.</p>
''', kw=['hashing vs encryption', 'signatures', 'AES-GCM', 'ChaCha20-Poly1305', 'ECB', 'libsodium', 'Tink', 'do not roll your own crypto', 'SHA-256', 'HMAC', 'Ed25519'])

K.lesson('passwords', 'Passwords and randomness', f'''
<h3>Orange juice</h3>
<p>One can make juice out of an orange, but nobody can make an orange out of juice. If somebody wants to know whether you used the same kind as they did, then they have to squeeze one as well and compare the taste.</p>
<p>This is how checking a password works. The site has only the juice. If you log in, then what you type is squeezed again, and the two glasses are compared.</p>
{run('passwords')}
<h3>The same password twice</h3>
<p>Asha and Ben happen to have the same password. With the fast method without anything added, both of them have <code>19b056140116</code>. Whoever has found out one has the other for free. And for all the usual passwords there are finished lists, juice from a million kinds of oranges, already labelled.</p>
<p>In the column beside it each person gets an individual pinch of something, a random value that is stored next to it. It is called salt, and that is a nice name. Now it is <code>4061...</code> with one and <code>71ea...</code> with the other. The salt is not secret. It only makes sure that nobody can prepare something for everybody at the same time. They have to start afresh with each single person.</p>
<h3>Slow on purpose</h3>
<p>The second thing in this column is the number 600,000. So often is it squeezed in succession. For you when logging in that is a fraction of a second, you do not notice it. For somebody who wants to try out a billion passwords it is the difference between an afternoon and a few hundred years.</p>
<p>It is one of the few places in the whole of information technology where one deliberately builds something slow. Argon2id, the first choice today, goes one step further and also needs a lot of memory for every single attempt. Graphics cards can calculate a great deal at the same time, but each of their many small calculators has little memory. This takes their advantage away from them.</p>
{run('randomness')}
<h3>Dice and pretend dice</h3>
<p>Ask somebody to say ten random numbers. They will hardly ever name the same one twice in succession, and seldom a 1. People are bad dice.</p>
<p>Ordinary random functions are pretend dice. They calculate a sequence that looks disorderly, starting from a beginning number. If one knows this, then one knows everything that comes after. In the output it says <code>True</code>: the same beginning, the same sequence. For a game that is even practical. For the link with which somebody can reset their password it is terrible, for then somebody else can work out your link.</p>
<p>The operating system collects real disorder, from tiny fluctuations in time, for example. In Python the right place is called <code>secrets</code>. The name is a good reminder. If it is secret, then take <code>secrets</code>.</p>
''', kw=['password hashing', 'Argon2id', 'scrypt', 'bcrypt', 'PBKDF2', '600,000 iterations', 'salt', 'rehash on login', 'CSPRNG', 'secrets module', 'random tokens'])

K.lesson('tls', 'TLS and certificates', f'''
<h3>Passports expire</h3>
<p>A passport is valid for ten years. After five you look different. It might also have been stolen in the meantime. So there is a date on it, and somebody at the airport checks it.</p>
<p>A website has a passport as well, the certificate. It says, &ldquo;I really am this address,&rdquo; and an office has confirmed it. The connection itself, the envelope, is called TLS. With both there are switches that can be in the wrong position.</p>
{run('tlsaudit')}
<h3>Four servers</h3>
<p><code>www</code>, everything is fine. <code>old-api</code> still accepts TLS 1.0 and 1.1, methods from 1999 and 2006 that were officially declared outdated in 2021. Why is that a problem if a newer one is available as well? Because the two sides agree on something at the beginning, and somebody in the middle can try to talk them into the oldest. What is not on offer cannot be chosen either.</p>
<p>It also expires in 12 days. And with <code>mail</code> it has already expired. Everybody who has ever seen the warning in the browser knows what then happens. People click it away. After the third time they no longer read it, and one day it is a real one.</p>
<p><code>intranet</code> even still accepts SSLv3, from 1996. &ldquo;But that is only internal.&rdquo; Precisely there is where nobody looks.</p>
{run('renewals')}
<h3>From once a year to every six weeks</h3>
<p>This list shows something that is changing at the moment. In the past a certificate was allowed to be valid for 398 days. Since March 2026 it is 200, from March 2027 it will be 100, and from March 2029 only 47. So from once a year it goes to at least eight times.</p>
<p>Why does one do this to oneself? Because a stolen passport that expires after six weeks is worth little. And because nobody can do it by hand any more. That is intended. Once a year somebody has a note in the calendar, is on holiday, and the shop stands still. Eight times a year for 60 servers, that has to be done by a program. The method for it is called ACME, and it is free.</p>
<p>The human being is then given a different task. They no longer renew, they check whether the renewing is working. A bell that rings if something has less than 14 days left is enough.</p>
''', kw=['TLS 1.3', 'TLS 1.2', 'RFC 8996', 'deprecated TLS 1.0 1.1', 'HSTS', 'certificates', 'expiry', 'SC-081', '47 days', 'ACME', 'Let’s Encrypt', 'certificate monitoring'])

K.lesson('keys', 'Key management and the post quantum future', f'''
<h3>Where is the key to the key cupboard</h3>
<p>In a school all of the keys hang in a cupboard. The cupboard is locked. Where is its key? In the drawer. The drawer is locked. Where is that key? At some point there has to be one that somebody carries with them.</p>
<p>With data it is the same. Everything is encrypted, excellent. And the key is in a file next to it. That is a safe with the number written on the door.</p>
{show('Key management rules', KEYS, {1: 'Secrets in code end up in repositories, builds and backups.', 3: 'The master key never leaves the KMS, only small data keys move.', 7: 'An inventory is the first step of any post quantum migration.'}, 'text')}
<h3>Boxes in boxes</h3>
<p>Line 3 describes the usual solution, and it is clever. Each piece of data gets a small key of its own. All these small keys are locked in turn with one large one. The large one never leaves a special device or service, called a KMS. If you want to open something, you send the small locked key there and get it back open. You never get to see the large one.</p>
<p>What does this bring? If somebody steals one small key, then one box is open and not all of them. If the large one is to be exchanged, then one does not have to encrypt millions of files again, only the small keys. And since every opening goes through one place, one can write down who opened what. If the KMS suddenly unlocks 40,000 boxes on a Sunday, then you know that something is happening.</p>
<p>Line 1 sounds obvious and is the most frequent mistake nevertheless. Keys do not belong in the program. You know this from the chapter on apps. A program is copied, sent, stored and shown to new colleagues.</p>
<h3>Letters for the day after tomorrow</h3>
<p>Line 7 speaks of a list, and behind it there is something astonishing. There is a new kind of computer, the quantum computer, that could solve certain calculations one day which today&rsquo;s methods rely on nobody being able to solve. None of today&rsquo;s machines can do it yet. Nobody knows when.</p>
<p>So why not wait? Because of the letters that are travelling today. Somebody can record encrypted messages now and put them in a cellar until the machine exists. For your shopping list this does not matter. For a patient&rsquo;s file that has to stay secret for another 40 years it does.</p>
<p>In August 2024 the American institute NIST therefore published the first methods that such computers do not get through either, one for exchanging keys and two for signing. Many browsers already use a mixture of old and new, and you have not noticed anything. For a company the first step is quite unspectacular: a list. Where do we use what? Whoever does not have this list will not be able to exchange anything later.</p>
{attck([['T1552.001', 'Unsecured credentials: credentials in files', 'Secret scanning, KMS or vault, rotation'],
        ['T1557', 'Adversary in the middle', 'TLS 1.2 or 1.3 only, HSTS, certificate checks'],
        ['T1110.002', 'Brute force: password cracking', 'Argon2id with salts, MFA, breached password checks']])}
''', kw=['key management', 'KMS', 'HSM', 'envelope encryption', 'rotation', 'post quantum', 'ML-KEM', 'ML-DSA', 'SLH-DSA', 'FIPS 203', 'harvest now decrypt later', 'crypto inventory', 'hybrid key exchange'])

K.lesson('setup', 'Setting it up: check your own crypto', f'''
<h3>Checking your own locks</h3>
{setup('Practise cryptography safely', [
    ['TLS check', 'Run <code>openssl s_client -connect example.com:443 -tls1_3</code> against your own site, or use the free SSL Labs test.'],
    ['Old versions', 'Confirm <code>openssl s_client -connect yoursite:443 -tls1_1</code> fails on your own servers.'],
    ['Password hashing', 'In Python, <code>pip install argon2-cffi</code>, then hash and verify a test password in your lab.'],
    ['Secure random', 'Use <code>python -c "import secrets; print(secrets.token_urlsafe(32))"</code> for test tokens.'],
    ['Certificates', 'Install certbot in a lab VM with a test domain and set up automatic renewal.'],
    ['Secret scanning', 'Run gitleaks on your own repositories to find keys written in code.']])}
<p>The first two commands take one minute and give you a real result about a real server, your own. The second one has to fail. That is unusual, one is pleased about an error message. If it does not fail, then you have found something.</p>
{lab('Audit one small app you wrote: how it stores passwords, which random function makes tokens, which TLS versions its server allows, and where its keys live. Write each finding with the fix from this chapter.')}
<h3>Four questions for each program</h3>
<p>The exercise contains a pattern that you can use in every company for the rest of your life. How are the passwords stored? Where does chance come from? Which old methods are still accepted? Where are the keys? In most cases it takes a quarter of an hour, and in most cases one of the four answers is wrong.</p>
''', kw=['setup', 'openssl s_client', 'SSL Labs', 'argon2-cffi', 'secrets.token_urlsafe', 'certbot', 'gitleaks', 'lab'])

K.lesson('teams', 'Red, Blue and Purple for cryptography', f'''
<h3>From a find to a rule</h3>
{teams('With written permission, reviews how an application stores passwords, protects data and configures TLS, and reports weak choices with safe evidence.',
       'Sets crypto standards, scans TLS and certificates, enforces secret scanning, runs the KMS and keeps a cryptography inventory.',
       'Turns findings into automated checks in pipelines, such as banning weak functions and failing builds that contain secrets.')}
<p>In one review Red found an old piece of code in which a reset link was made with the ordinary random function. The developer was embarrassed. It had been a copied line, from 2017. It was corrected within ten minutes.</p>
<p>Purple asked a second question, &ldquo;How many of them are there still?&rdquo; They searched all the repositories. Eleven places. Eight were harmless, a colour, a waiting time. Three were not. After that they wrote a small rule for the pipeline. Whoever uses the ordinary random function in a file in which the word <code>token</code> or <code>password</code> occurs gets a message with the right line to copy.</p>
<p>The developer who had been embarrassed wrote the message. It says, &ldquo;This happened to me too. Take this one instead.&rdquo;</p>
{detect('Crypto warning signs', [
    ['Certificate expiring within 14 days', 'Certificate monitoring', 'Renew, check ACME automation'],
    ['TLS 1.0 or 1.1 still accepted', 'TLS scans', 'Disable old versions'],
    ['MD5, SHA-1 or ECB in code', 'Static analysis', 'Replace with library defaults'],
    ['Key or password found in a repository', 'Secret scanning', 'Rotate the key, remove it from history'],
    ['Unusual master key use', 'KMS logs', 'Investigate the caller, restrict permissions']])}
''', kw=['red team', 'blue team', 'purple team', 'static analysis', 'secret scanning', 'certificate monitoring'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Hashing versus encryption, HTTPS everywhere, never write your own crypto.</p>',
    '<p>Argon2id, AES-GCM, secure randomness, TLS 1.2 and 1.3, certificate lifetimes.</p>',
    '<p>KMS and envelope encryption, rotation, ACME automation, secret scanning, crypto standards.</p>',
    '<p>Cryptographic architecture, crypto agility, post quantum migration with ML-KEM and ML-DSA.</p>')}
{grow('Explain hashing versus encryption.', 'Audit an app’s cryptography.', 'Lead a post quantum migration.')}
<h3>Guessing against time</h3>
<p>Somebody has a stolen table and a list of the billion most common passwords. How long do they need to go through this list for one single person?</p>
<p>With a fast hash a good graphics card manages, let us say, ten billion attempts per second. That is a tenth of a second. With a slow method with a good setting perhaps 1,000 per second are left.</p>
{f"Fast: {1e9/1e10} seconds. Slow: {1e9/1e3/86400:.1f} days, for one single person"}
<p>And without salt the fast one would even take care of all the users of the table at once. With salt each has to be done individually. For a million users the slow way with one card then takes</p>
{f"{1e9/1e3/86400*1e6/365:,.0f} years"}
<p>These are rough numbers, and somebody can rent more cards. But the direction is clear. Nothing was added that costs you anything. You only chose a different word in one line of the program.</p>
<h3>A second example: the exam papers of Musanze</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Rwanda all the pupils in the country write their final examination on the same day, at the same hour. The papers are printed weeks beforehand. In between they have to travel to hundreds of schools, through the mountains, in cars that break down, past people who would give a lot to see them for five minutes.</p>
<p>In the district of Musanze Claudine Uwase is responsible for 26 schools. When she took over the job, there was a strong steel box for each school, with a good lock. The key was sent along, in an envelope, taped to the lid. &ldquo;So that it does not get lost,&rdquo; said her predecessor.</p>
<p>&ldquo;The box was perfect,&rdquo; says Claudine. &ldquo;One could have thrown it off a bridge.&rdquo;</p>
<p>She changed one thing after the other. Now the key travels on a different day, with a different person. For each box there is a different one, since formerly one had fitted all 26, and nobody had thought anything of it. A lost one is now one school and not a district.</p>
<p>Then there was the matter of the seals. A lead seal with a number was on each lock. In the second year she noticed that nobody compared the numbers. They looked at whether there was a seal on it, and there was one. A seal that nobody checks is a decoration. Now the headmistress has to read the number aloud on the telephone, and Claudine ticks it off on her list. In the third year one of them was wrong. It was a mistake at the printing works, but they had noticed it at 6:40, and at 8:00 there was a replacement box.</p>
<p>The numbers themselves used to be consecutive. 4417, 4418, 4419. Whoever had seen one could have had the next one made. Now a colleague draws them from a bag at the start of the year. &ldquo;My husband wanted to simply make up numbers,&rdquo; says Claudine. &ldquo;He wrote down twenty, and eleven of them ended in 7.&rdquo;</p>
<p>And finally the date. After three years the seals are thrown away, all of them, even if they are still good. By then somebody knows what they look like. She has a drawer with the new model already, although the old one is valid until the summer. &ldquo;I do not want to be looking for a supplier in the week in which I need it.&rdquo;</p>
<p>On the morning of the examination she stands in one of the schools, always a different one. At eight o&rsquo;clock the lock clicks open in front of all the pupils. They can see that the seal is still whole. They like this moment, she says. Nobody has said anything to them about steel or locks. They just see that everybody is starting at the same time.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We use AES-256, so our data is safe.&rdquo; This is a statement about the steel. Ask on. Where is the key? Who may use it? Does each have its own? Can one see patterns through the curtain? Would anybody notice if something had been changed? With Claudine the box had been perfect for years. And the key was stuck to the lid.</p>
''', kw=['beginner', 'expert', 'crypto agility'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look at your bicycle, your cellar, your garden shed. Which lock is hanging there, and what is it fastened to? Would you begin with the lock if you wanted to get in? Nearly everywhere you will find that the weakest place is somewhere next to it.</p>
<p>Then open the browser and click on the small symbol beside the address of a website that is important to you. Look for the certificate. Who issued it, and until when is it valid? If only a few weeks are left, then somebody has automated it, and that is a good sign. In former times one would have been worried.</p>
<p>This is the end of the section about clouds, apps, devices and keys. In the last one everybody comes together, those who test, those who protect, and those who have to explain to somebody what it was all worth.</p>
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
