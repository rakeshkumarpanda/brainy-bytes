# Identity 1.1: password storage and credential defence. Checked against the OWASP Password Storage Cheat Sheet
# (Argon2id with at least 19 MiB of memory, 2 iterations and 1 degree of parallelism, scrypt N=2^17 r=8 p=1, bcrypt
# work factor of 10 or more with its 72 byte input limit, PBKDF2-HMAC-SHA256 with 600,000 iterations), RFC 9106
# (Argon2), NIST SP 800-63B-4 on storing memorised secrets with a salt and a cost factor, the Python hashlib, hmac
# and secrets documentation, reporting on the LinkedIn breach (2012, unsalted SHA-1 hashes, later found to cover
# about 117 million accounts) and the Adobe breach (2013, passwords encrypted rather than hashed, with password hints
# stored in clear text), Microsoft documentation on Credential Guard and LSA protection, the gitleaks project, and
# GitHub's secret scanning and push protection documentation.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-creds')
K = Kit()

K.code('salted', r'''
# Why salts matter: the same password gives different stored values (fast hash shown only for comparison)
import hashlib, secrets

pw = "sunshine2024"
print("no salt, user A:", hashlib.sha256(pw.encode()).hexdigest()[:24])
print("no salt, user B:", hashlib.sha256(pw.encode()).hexdigest()[:24], "<- identical, shared password revealed")
for user in ["A", "B"]:
    salt = secrets.token_bytes(16)
    print(f"salted,  user {user}:", hashlib.sha256(salt + pw.encode()).hexdigest()[:24], f"(salt {salt.hex()[:8]}...)")
print("Salts stop matching, but SHA-256 is still far too fast for passwords. Use a slow password hash.")
''')

K.code('pbkdf2', r'''
# A slow, salted password hash with Python's standard library: PBKDF2-HMAC-SHA256 at the OWASP 600,000 iterations
import hashlib, hmac, secrets, time

ITER = 600_000

def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, ITER)
    return f"pbkdf2_sha256${ITER}${salt.hex()}${dk.hex()}"

def verify(pw: str, stored: str) -> bool:
    _, it, salt_hex, dk_hex = stored.split("$")
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), int(it))
    return hmac.compare_digest(dk.hex(), dk_hex)        # constant time comparison

t = time.perf_counter()
stored = hash_password("correct horse battery staple")
print("stored:", stored[:60] + "...")
print(f"one hash took about {time.perf_counter() - t:.2f} s here, which is fine once per sign in")
print("right password:", verify("correct horse battery staple", stored))
print("wrong password:", verify("correct horse battery stapler", stored))
''')

K.code('rehash', r'''
# Upgrading old hashes safely: verify with the old method at sign in, then store with the new one (made up records)
import hashlib, secrets

users = {"asha": ("sha1", hashlib.sha1(b"long unique phrase 42").hexdigest())}   # legacy, unsalted

def new_hash(pw):
    salt = secrets.token_bytes(16)
    return ("pbkdf2", salt.hex() + ":" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 600_000).hex())

def sign_in(user, pw):
    kind, value = users[user]
    ok = kind == "sha1" and hashlib.sha1(pw.encode()).hexdigest() == value
    if ok and kind != "pbkdf2":
        users[user] = new_hash(pw)               # upgrade while we briefly know the password
        print(f"{user}: signed in, hash upgraded from {kind} to pbkdf2")
    return ok

sign_in("asha", "long unique phrase 42")
print("now stored as:", users["asha"][0])
print("For users who never sign in again, wrap the old hash inside the new one, or force a reset.")
''')

K.code('secrets_scan', r'''
# Find secrets accidentally written into code or config (made up file contents), like gitleaks does
import re

PATTERNS = {
    "AWS access key id": r"AKIA[0-9A-Z]{16}",
    "Private key block": r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "Password in config": r"(?i)password\s*[:=]\s*['\"][^'\"]{6,}['\"]",
    "Generic API token": r"(?i)(api|secret)_?key\s*[:=]\s*['\"][A-Za-z0-9_\-]{20,}['\"]",
}
files = {
    "settings.py": 'DEBUG = False\nDB_PASSWORD = "Winter2026!xyz"\n',
    "deploy.yaml": "region: ap-south-1\naccess_key: AKIAABCDEFGHIJKLMNOP\n",
    "README.md": "Run the app with your own key from the vault.\n",
}
for name, text in files.items():
    for label, pat in PATTERNS.items():
        for m in re.finditer(pat, text):
            print(f"{name}: {label}: {m.group(0)[:12]}... -> remove, rotate the secret, move it to a vault")
''')

K.code('honey', r'''
# Honey credentials: fake accounts that no real person ever uses, so any sign in attempt is an alert (made up log)
HONEY = {"svc_backup_old", "admin_legacy"}
events = [("09:01", "asha", "success"), ("09:14", "admin_legacy", "fail"), ("09:15", "admin_legacy", "fail"),
          ("09:20", "ravi", "success"), ("10:02", "svc_backup_old", "success")]
for t, user, result in events:
    if user in HONEY:
        print(f"{t} ALERT: honey account {user} used ({result}) -> someone is trying stolen or discovered credentials")
''')

ARGON = '''# Python with the argon2-cffi library (pip install argon2-cffi): the recommended way
from argon2 import PasswordHasher

ph = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)   # OWASP minimum
stored = ph.hash("correct horse battery staple")      # salt is generated and stored inside
ph.verify(stored, "correct horse battery staple")     # raises an error if it does not match
if ph.check_needs_rehash(stored):                     # settings raised later? upgrade at next sign in
    stored = ph.hash("correct horse battery staple")'''

JAVA_BCRYPT = '''// Java with Spring Security: a delegating encoder lets you upgrade algorithms over time
PasswordEncoder encoder = PasswordEncoderFactories.createDelegatingPasswordEncoder();
String stored = encoder.encode(rawPassword);           // e.g. "{bcrypt}$2a$10$..."
boolean ok = encoder.matches(rawPassword, stored);'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why stolen credentials are the easiest way in', f'''
{talk('Password guessing and cracking sound technical, but the defender’s view is simple: any password database might leak one day, so store passwords in a way that makes a leak as useless as possible, and protect every other secret, such as keys and tokens, just as carefully. History shows what happens otherwise. In 2012 LinkedIn stored passwords as SHA-1 hashes without salts, and when a copy leaked, a huge share were recovered quickly. In 2013 Adobe was found to have encrypted passwords instead of hashing them, with the password hints stored in clear text beside them, which made guessing easy. In 2009 the RockYou site stored about 32 million passwords in plain text, and that list is still used to teach which passwords people choose. This chapter covers how to store passwords properly, how to look after other secrets, and how to notice when credentials are misused.')}
{risk('If passwords are stored in plain text, encrypted, or with a fast unsalted hash, a database leak exposes them, and because people reuse passwords, accounts on other sites fall too. Secrets left in code or config give direct access to systems.')}
{wwh('Credential defence means storing passwords with slow salted hashes, keeping secrets out of code, and protecting credentials on computers.',
     'Leaked passwords and keys are among the most common ways into systems, and one leak can affect many other sites.',
     'Use Argon2id, scrypt, bcrypt or PBKDF2 with OWASP settings, upgrade old hashes, use a secrets vault and scanning, protect Windows credentials, and set honey accounts.')}
{viz('ehhash')}
''', kw=['credentials', 'password storage', 'password cracking defence', 'LinkedIn 2012', 'Adobe 2013', 'RockYou', 'SHA-1', 'unsalted', 'encryption vs hashing'])

K.lesson('hash', 'Hashing, salts and why speed is the enemy', f'''
{talk('Encryption can be reversed with a key, so if the key leaks, every password leaks. Hashing is one way: you can check a password against a hash, but not turn the hash back. A salt is a random value stored next to each hash and mixed in, so two people with the same password get different hashes, and pre computed tables of common passwords stop working. The last ingredient is cost. Hashes such as SHA-256 are built to be fast, which is great for checking files but terrible for passwords, because anyone holding a leaked copy can try guesses very quickly. Password hashes are slow and use memory on purpose, so each guess is expensive while a real sign in still takes a fraction of a second.')}
{run('salted')}
{versus('Ways to store a password', ['', 'Plain text', 'Encrypted', 'Fast hash', 'Slow salted hash'], [
    ['Readable after a leak', 'At once', 'If the key leaks', 'By fast guessing', 'Only by slow guessing'],
    ['Same passwords look the same', 'Yes', 'Often', 'Yes without salt', 'No'],
    ['Example', 'RockYou 2009', 'Adobe 2013', 'LinkedIn 2012', 'Argon2id, scrypt, bcrypt, PBKDF2'],
    ['Acceptable', 'Never', 'No', 'No', 'Yes']],
    'Only slow, salted password hashes are acceptable.')}
''', kw=['hashing', 'encryption', 'salt', 'rainbow table', 'pre computed table', 'SHA-256', 'fast hash', 'slow hash', 'work factor', 'one way function'])

K.lesson('algos', 'The right algorithms and settings', f'''
{talk('The OWASP Password Storage Cheat Sheet gives clear choices. First choice is Argon2id, the winner of the Password Hashing Competition and described in RFC 9106, with at least 19 MiB of memory, 2 iterations and 1 lane. If Argon2id is not available, use scrypt with N of 2 to the power 17, r of 8 and p of 1. For older systems, bcrypt with a work factor of 10 or more, remembering that bcrypt only uses the first 72 bytes of a password. Where a FIPS approved method is required, use PBKDF2 with HMAC-SHA256 and 600,000 iterations. Store the algorithm and settings with each hash, so you can raise them later. Some teams also add a pepper, a secret kept outside the database, for example in a hardware security module, so a database only leak is even less useful.')}
{run('pbkdf2')}
{show('Argon2id in Python', ARGON, {4: 'OWASP minimum: 19 MiB memory, 2 passes, 1 lane.', 5: 'The salt is created for you and kept inside the stored string.', 7: 'Raise settings later and upgrade hashes as users sign in.'}, 'python')}
{show('Spring Security in Java', JAVA_BCRYPT, {2: 'The stored value starts with the algorithm name, so it can change later.'}, 'java')}
{table(['Algorithm', 'OWASP minimum settings', 'Notes'], [
    ['Argon2id', 'm = 19 MiB, t = 2, p = 1', 'First choice, memory hard'],
    ['scrypt', 'N = 2^17, r = 8, p = 1', 'Memory hard, good second choice'],
    ['bcrypt', 'Work factor 10 or more', 'Only the first 72 bytes count'],
    ['PBKDF2-HMAC-SHA256', '600,000 iterations', 'When FIPS approval is required']])}
''', kw=['Argon2id', 'RFC 9106', 'scrypt', 'bcrypt', 'PBKDF2', '600,000 iterations', 'OWASP Password Storage Cheat Sheet', 'pepper', 'HSM', 'argon2-cffi', 'Spring Security', 'DelegatingPasswordEncoder', 'FIPS'])

K.lesson('upgrade', 'Upgrading old password storage', f'''
{talk('Many real systems still hold old fast hashes. You cannot convert them directly, because you do not know the passwords. There are two standard ways out. The first is to upgrade at sign in: when a user signs in successfully, you briefly have their real password, so check it with the old method and immediately store a new slow hash. The second handles users who never come back: wrap the old hash inside the new one, by hashing the old hash value with Argon2id, so the whole database is protected at once, and verify by applying both steps. Combine both, and after a while force a password reset for any account still on the oldest format.')}
{run('rehash')}
''', kw=['legacy hashes', 'rehash on sign in', 'hash wrapping', 'migration', 'password reset', 'check_needs_rehash'])

K.lesson('secrets', 'Other secrets: keys, tokens and service accounts', f'''
{talk('People are not the only ones with passwords. Applications use database passwords, API keys, cloud access keys and certificates. These secrets often end up written in code, config files or chat messages, and then in a public repository. Keep them in a secrets manager such as HashiCorp Vault, AWS Secrets Manager or Azure Key Vault, give each service its own secret with the least rights it needs, rotate them on a schedule, and prefer short lived credentials issued on demand over long lived keys. Scan code for secrets before every commit with a tool such as gitleaks, and turn on GitHub secret scanning and push protection. If a secret is ever exposed, removing it from the code is not enough. Revoke and replace it straight away, because copies may already exist.')}
{run('secrets_scan')}
{steps('When a secret leaks', ['Revoke or rotate the secret immediately at its source.',
       'Check logs for any use of the old secret since it was exposed.',
       'Remove it from code and history, and add a scanning rule so it cannot happen again.',
       'Move the new secret into the vault with least privilege.',
       'Record what happened and why, and share the lesson.'])}
''', kw=['secrets management', 'API keys', 'HashiCorp Vault', 'AWS Secrets Manager', 'Azure Key Vault', 'gitleaks', 'secret scanning', 'push protection', 'rotation', 'short lived credentials', 'service accounts'])

K.lesson('endpoint', 'Protecting credentials on computers', f'''
{talk('On a Windows computer, the LSASS process holds credentials for signed in users, which makes it a target. Turn on LSA protection, which makes LSASS a protected process, and Credential Guard, which uses virtualisation to isolate secrets. Microsoft enables both by default on many new Windows 11 installations that meet the requirements. Remove local admin rights from everyday users, give each computer a unique local administrator password managed by Windows LAPS, and do not sign in to ordinary computers with highly privileged accounts, a theme chapter 2.1 covers. On Linux, password hashes live in /etc/shadow, readable only by root, and modern distributions use the slow yescrypt method by default. Keep it that way, and protect SSH private keys with passphrases.')}
{table(['Protection', 'Platform', 'What it does'], [
    ['LSA protection (RunAsPPL)', 'Windows', 'Stops untrusted code reading LSASS memory'],
    ['Credential Guard', 'Windows', 'Isolates secrets with virtualisation based security'],
    ['Windows LAPS', 'Windows', 'Unique, rotated local admin password per computer'],
    ['No local admin for users', 'Windows and macOS', 'Limits what any stolen session can do'],
    ['/etc/shadow with yescrypt', 'Linux', 'Hashes only root can read, slow by default'],
    ['SSH keys with passphrases and agents', 'Linux and macOS', 'Stolen key files are not enough on their own']])}
''', kw=['LSASS', 'LSA protection', 'RunAsPPL', 'Credential Guard', 'virtualisation based security', 'Windows LAPS', 'local admin', '/etc/shadow', 'yescrypt', 'SSH keys'])

K.lesson('setup', 'Setting it up', f'''
{setup('Credential protection setup', [
    ['Argon2id in Python', '<code>pip install argon2-cffi</code>, then use <code>PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)</code>'],
    ['Argon2id in Node.js', '<code>npm install argon2</code>, then <code>await argon2.hash(pw, {{ type: argon2.argon2id, memoryCost: 19456, timeCost: 2 }})</code>'],
    ['Check Linux hashing method', '<code>sudo grep -c yescrypt /etc/shadow</code> and check <code>ENCRYPT_METHOD</code> in <code>/etc/login.defs</code>'],
    ['Secret scanning', '<code>gitleaks detect --source .</code> in a repository, and add it as a pre-commit hook'],
    ['Windows LSA protection', 'Group Policy or Intune setting “Configure LSASS to run as a protected process”, then check with <code>Get-ItemProperty HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Lsa -Name RunAsPPL</code>'],
    ['Windows LAPS', 'Built into current Windows. Configure with Group Policy or Intune, and read a password with <code>Get-LapsADPassword</code>'],
    ['Vault in a lab', '<code>docker run --rm -p 127.0.0.1:8200:8200 hashicorp/vault server -dev</code> for practice only']])}
''', kw=['setup', 'argon2-cffi', 'argon2 npm', 'login.defs', 'gitleaks', 'pre-commit', 'RunAsPPL', 'Get-LapsADPassword', 'Vault dev server'])

K.lesson('detect', 'Detecting credential misuse', f'''
{talk('Defenders watch for credentials being taken and used. On Windows, any unusual program opening LSASS memory is a strong signal, which Sysmon event ID 10 and EDR tools record. Honey credentials are a cheap and powerful trick: create accounts, keys or tokens that no real person or system uses, place them where an intruder might find them, and alert on any use at all. Secret scanning alerts, cloud key usage from new places, and sign ins with service accounts from interactive sessions are other good signals.')}
{run('honey')}
{detect('Credential signals', [
    ['Unusual process reading LSASS memory', 'Sysmon event ID 10, EDR', 'Isolate the host, reset credentials used there'],
    ['Any use of a honey account or honey key', 'Directory logs, cloud audit logs', 'High priority alert, someone found credentials'],
    ['Secret found in a commit', 'gitleaks, GitHub secret scanning', 'Revoke and rotate at once'],
    ['Service account used interactively', 'Windows event 4624 with logon type 2 or 10', 'Investigate, service accounts should not sign in by hand'],
    ['Cloud key used from a new country or network', 'Cloud audit logs', 'Check and rotate the key']])}
{attck([
    ['Credential Access: OS credential dumping, LSASS memory (T1003.001)', 'Prevent: LSA protection, Credential Guard. Detect: Sysmon event ID 10.'],
    ['Credential Access: unsecured credentials in files (T1552.001)', 'Prevent: vaults, scanning. Detect: secret scanning alerts.'],
    ['Credential Access: brute force, password cracking (T1110.002)', 'Prevent: slow salted hashes so leaked hashes resist guessing.'],
    ['Valid Accounts (T1078)', 'Detect: honey accounts, unusual sign ins.']])}
''', kw=['detection', 'Sysmon event ID 10', 'LSASS access', 'honey credentials', 'honeytokens', 'event 4624', 'logon type', 'T1003.001', 'T1552.001', 'T1110.002', 'T1078'])

K.lesson('teams', 'Red, Blue and Purple on credentials', f'''
{teams('With written permission, reviews how applications store passwords, searches the organisation’s own code for secrets, and checks whether Windows credential protections are on.',
       'Moves storage to Argon2id or another OWASP method, upgrades old hashes, runs a vault and secret scanning, turns on LSA protection, Credential Guard and LAPS, and plants honey credentials.',
       'Agrees a harmless test, such as signing in once with a honey account from a lab machine, and checks the alert fires and reaches the SOC within minutes.')}
{lab('Run the PBKDF2 program in this chapter and change ITER to 1,000, 100,000 and 600,000, noting the time each takes. Then install gitleaks on your lab machine and run it against a small test repository where you have placed a fake key, and see it found.')}
''', kw=['red team', 'blue team', 'purple team', 'gitleaks', 'lab'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that passwords must never be stored in plain text. A student implements Argon2id and secret scanning. A professional upgrades legacy storage and protects credentials across a company. An expert designs identity systems where secrets are short lived and rarely touched by people.')}
{ladder(
    '<p>Never plain text, never encrypted, never fast hashes. Use a password manager yourself.</p>',
    '<p>Argon2id, scrypt, bcrypt or PBKDF2 with OWASP settings, salts, constant time checks, secret scanning.</p>',
    '<p>Legacy hash migration, vaults with rotation, LSA protection, Credential Guard, LAPS, honey credentials.</p>',
    '<p>Short lived workload identities, peppers in HSMs, passwordless at scale.</p>')}
{grow('Explain hashing, salts and cost.', 'Store passwords and secrets correctly.', 'Run credential protection across an organisation.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Lessons</b>: RockYou 2009 plain text, LinkedIn 2012 unsalted SHA-1, Adobe 2013 encrypted with clear hints.',
    '<b>Store</b>: slow salted hashes. Argon2id (19 MiB, t=2, p=1), scrypt, bcrypt (10 or more, 72 bytes), PBKDF2 600,000.',
    '<b>Upgrade</b>: rehash at sign in, wrap old hashes, reset accounts still on the oldest format.',
    '<b>Secrets</b>: vaults, least privilege, rotation, short lived credentials, gitleaks and push protection, revoke on leak.',
    '<b>Computers</b>: LSA protection, Credential Guard, Windows LAPS, no local admin, yescrypt on Linux.',
    '<b>Detect</b>: LSASS access, honey credentials, secret scanning alerts, service accounts used interactively.'],
    'Identity 1.2: Linux hardening.')}
{files('Two tasks: a PBKDF2 verifier and a secret finder.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which way of storing passwords is acceptable?', ['Plain text', 'Encrypted', 'Fast hash', 'Slow salted password hash'], 3, 'Slow and salted.', 'Argon2id is the first choice.')
K.quiz('e', 'What is a salt?', ['A secret key', 'A random value stored with each hash so identical passwords look different', 'A password rule', 'A firewall'], 1, 'Random per user.', 'It defeats pre computed tables.')
K.quiz('e', 'Where should application secrets such as API keys live?', ['In the code', 'In a secrets manager such as Vault', 'In chat', 'In a README'], 1, 'Vault.', 'Code gets copied and shared.')
K.quiz('e', 'A key was pushed to a public repository. What first?', ['Delete the file only', 'Revoke and replace the key immediately', 'Wait', 'Rename the file'], 1, 'Copies may exist.', 'Removing it from code is not enough.')
K.quiz('m', 'Why is SHA-256 a poor choice for passwords?', ['It is broken', 'It is fast, so leaked hashes can be guessed quickly', 'It is too long', 'It needs a licence'], 1, 'Speed.', 'Password hashes are slow on purpose.')
K.quiz('m', 'What are OWASP’s minimum Argon2id settings?', ['1 MiB, 1 pass', '19 MiB memory, 2 iterations, 1 lane', '1 GiB, 10 passes', 'No settings'], 1, '19, 2, 1.', 'Raise them if your servers allow.')
K.quiz('m', 'How many PBKDF2-HMAC-SHA256 iterations does OWASP recommend?', ['1,000', '10,000', '100,000', '600,000'], 3, 'Hundreds of thousands.', 'Use it when FIPS approval is required.')
K.quiz('m', 'What limit does bcrypt have?', ['8 characters', 'Only the first 72 bytes are used', 'No limit', 'Numbers only'], 1, '72 bytes.', 'Very long passphrases are cut.')
K.quiz('m', 'How can old fast hashes be upgraded for users who sign in?', ['Decrypt them', 'Check with the old method at sign in, then store a new slow hash', 'Ask users to email passwords', 'Leave them'], 1, 'Rehash on sign in.', 'You briefly know the real password then.')
K.quiz('h', 'What does Windows LAPS provide?', ['Faster sign in', 'A unique, rotated local administrator password for each computer', 'Free antivirus', 'A VPN'], 1, 'Local admin.', 'One stolen local password no longer opens every machine.')
K.quiz('h', 'What is a honey credential?', ['A sweet password', 'A fake account or key nobody uses, so any use triggers an alert', 'A shared password', 'A backup key'], 1, 'Trap.', 'Very low false positives.')
K.quiz('h', 'Which Sysmon event records one process opening another, such as LSASS?', ['1', '3', '10', '22'], 2, 'Process access.', 'Event 1 is process creation, 3 network, 22 DNS.')
K.quiz('x', 'What made the 2013 Adobe password leak especially bad?', ['Passwords were salted', 'Passwords were encrypted, not hashed, and hints were stored in clear text', 'There was no leak', 'It used Argon2'], 1, 'Encryption and hints.', 'Identical encrypted values plus hints helped guessing.')
K.quiz('x', 'What is a pepper?', ['A salt stored in the database', 'A secret added to hashing and kept outside the database, for example in an HSM', 'A kind of firewall', 'A password manager'], 1, 'Outside the database.', 'A database only leak is then less useful.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A salt of 16 random bytes has how many bits?', '128', '16 &times; 8.', ['One byte = 8 bits.', '16 &times; 8.', eq('128 bits')], check=128)
K.calc('e', '19 MiB in KiB?', '19456', '19 &times; 1,024.', ['1 MiB = 1,024 KiB.', '19 &times; 1,024.', eq('19,456 KiB')], check=19456)
K.calc('e', 'A site has 50,000 users, 12,000 still on old hashes. What percent is that?', '24', '12,000 / 50,000.', ['Old: 12,000.', '/ 50,000 = 0.24.', eq('24%')], check=24)
K.calc('m', 'One Argon2id hash takes 50 ms. How many sign ins per second can one server core check?', '20', '1,000 / 50.', ['Milliseconds per second: 1,000.', '/ 50.', eq('20')], check=20)
K.calc('m', 'A bcrypt work factor of 10 means 2^10 rounds. A factor of 12 means how many times more work?', '4', '2^12 / 2^10.', ['2^(12 &minus; 10).', '= 2^2.', eq('4 times')], check=4)
K.calc('m', 'Each week 2,000 old hashes are upgraded at sign in. Starting from 12,000, how many weeks to finish?', '6', '12,000 / 2,000.', ['Total: 12,000.', 'Per week: 2,000.', eq('6 weeks')], check=6)
K.calc('h', 'Guessing cost: a fast hash allows 10^10 guesses per second on some hardware, Argon2id allows about 10^3 on the same. How many times slower is guessing? Give the power of 10.', '7', '10^10 / 10^3.', ['Divide the speeds.', '10^(10 &minus; 3).', eq('10^7, so the answer is 7')], check=7)
K.calc('h', 'A 4 word passphrase from a 7,776 word list has 7,776^4 options. At 1,000 guesses per second, about how many years to try all? Round down to whole years (365 days).', '115936', '7,776^4 / 1,000 / 31,536,000.', ['7,776^4 &asymp; 3.656 &times; 10^15.', 'Divide by 1,000 to get about 3.656 &times; 10^12 seconds.', 'Divide by 31,536,000 seconds in a year to get about 115,936.02.', eq('&asymp; 115,936 years')], check=round(7776 ** 4 / 1000 / 31536000 - 0.5))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('verifypw', 'e', 'A PBKDF2 verifier',
         '<p>Write <code>verify(pw, stored)</code>. stored looks like <code>"pbkdf2_sha256$ITER$SALTHEX$HASHHEX"</code>. Recompute <code>hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(SALTHEX), int(ITER))</code> and compare its hex with HASHHEX using <code>hmac.compare_digest</code>. Return True or False.</p>',
         '''
import hashlib, hmac

def verify(pw, stored):
    # your code here
    pass
''', [('verify("abc", "pbkdf2_sha256$1000$00$" + __import__("hashlib").pbkdf2_hmac("sha256", b"abc", bytes.fromhex("00"), 1000).hex())', True),
      ('verify("abd", "pbkdf2_sha256$1000$00$" + __import__("hashlib").pbkdf2_hmac("sha256", b"abc", bytes.fromhex("00"), 1000).hex())', False)],
         '''
import hashlib, hmac

def verify(pw, stored):
    _, it, salt_hex, dk_hex = stored.split("$")
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), int(it))
    return hmac.compare_digest(dk.hex(), dk_hex)
''', 'Split on the separator, recompute with the same salt and iterations, compare in constant time.', '<p>Storing the settings with the hash is what makes later upgrades possible.</p>')
K.assign('findsecrets', 'm', 'A secret finder',
         '<p>Write <code>find_keys(text)</code>. Return the list of every substring of text that matches the pattern <code>AKIA[0-9A-Z]{16}</code>, in order.</p>',
         '''
import re

def find_keys(text):
    # your code here
    pass
''', [('find_keys("key: AKIAABCDEFGHIJKLMNOP end")', ['AKIAABCDEFGHIJKLMNOP']), ('find_keys("nothing here")', []),
      ('find_keys("AKIA0000000000000000 AKIA1111111111111111")', ['AKIA0000000000000000', 'AKIA1111111111111111'])],
         '''
import re

def find_keys(text):
    return re.findall(r"AKIA[0-9A-Z]{16}", text)
''', 'One regular expression with findall.', '<p>Tools like gitleaks run hundreds of such patterns on every commit.</p>')

K.must('Lessons', 'RockYou 2009 plain text, LinkedIn 2012 unsalted SHA-1, Adobe 2013 encryption with clear hints. Assume any database can leak.')
K.must('Storage', 'Slow salted hashes only. Argon2id m=19 MiB t=2 p=1, scrypt N=2^17 r=8 p=1, bcrypt 10 or more (72 bytes), PBKDF2-HMAC-SHA256 600,000. Store settings with the hash. Optional pepper in an HSM.')
K.must('Upgrade', 'Rehash at sign in, wrap old hashes for inactive users, force resets for the oldest. Constant time comparisons.')
K.must('Secrets', 'Vaults, least privilege, rotation, short lived credentials, gitleaks and push protection. Revoke at once on any leak.')
K.must('Endpoints and detection', 'LSA protection, Credential Guard, Windows LAPS, no local admin, yescrypt. Detect LSASS access (Sysmon 10), honey credentials, interactive service account sign ins.')

T = K.topic(
    slug='eh-creds', topic='eh-creds', step=(1, 'Credentials and hardening', 'eh-i1', 'Storing passwords and secrets safely, and hardening Linux and Windows computers.', 'Identity and endpoint defence'),
    title='Password storage and credential defence: Argon2id, secrets vaults and protecting logins on computers', short='Credential defence', badge='1.1', minutes=80,
    lead='How defenders make leaked password databases useless and keep other secrets safe: hashing versus encryption, salts and cost, OWASP algorithm settings, upgrading old hashes, vaults and secret scanning, Windows and Linux credential protection, and honey credentials.',
    desc='password storage, hashing, salt, Argon2id, scrypt, bcrypt, PBKDF2, OWASP Password Storage Cheat Sheet, pepper, rehash, legacy hashes, LinkedIn 2012, Adobe 2013, RockYou, secrets management, Vault, gitleaks, secret scanning, LSASS, LSA protection, Credential Guard, Windows LAPS, yescrypt, honey credentials, honeytokens',
    summary='Why credentials leak, hashing and salts, the right algorithms, upgrading storage, secrets management, endpoint protection, detection and team roles.',
    keywords=['password storage', 'Argon2id', 'salt', 'secrets management', 'Credential Guard', 'honey credentials'],
    recap='<p>Store passwords only as slow salted hashes, upgrade old ones, keep secrets in vaults with scanning, protect credentials on computers, and set honey credentials.</p>',
    added='2026-12-02')
