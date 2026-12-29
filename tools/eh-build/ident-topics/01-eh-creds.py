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
<h3>The list in the drawer</h3>
<p>In a small hotel the owner has a list in the drawer. On it there are the codes of all the guests&rsquo; safes, &ldquo;in case somebody forgets theirs&rdquo;. It is well meant. One day the drawer is open and the list is gone. Now all the safes are open, and that is not all. Half of the guests use the same four digits for their bank card.</p>
<p>Every website has such a drawer. In it there is something for each customer by which it can recognise the password. The question of this chapter is, &ldquo;What does it say on the list if somebody steals it?&rdquo; Not whether. One plans as if it were going to be stolen, and arranges it in such a way that nobody can do anything with it then.</p>
{risk('If passwords are stored in plain text, encrypted, or with a fast unsalted hash, a database leak exposes them, and because people reuse passwords, accounts on other sites fall too. Secrets left in code or config give direct access to systems.')}
{wwh('Credential defence means storing passwords with slow salted hashes, keeping secrets out of code, and protecting credentials on computers.',
     'Leaked passwords and keys are among the most common ways into systems, and one leak can affect many other sites.',
     'Use Argon2id, scrypt, bcrypt or PBKDF2 with OWASP settings, upgrade old hashes, use a secrets vault and scanning, protect Windows credentials, and set honey accounts.')}
<h3>Three drawers that were open</h3>
<p>In 2009 at RockYou there were 32 million passwords in the drawer, written out in full. In 2012 at LinkedIn they were scrambled, but in a way that can be tried out very quickly, and so most of them were known again after a short time. In 2013 at Adobe they were encrypted, all with the same key, and beside each there stood the hint that the customer had written in plain text. &ldquo;Name of my dog.&rdquo; If ten people have the same encrypted value, and one of them writes as a hint &ldquo;one to six&rdquo;, then one knows all ten.</p>
<p>Three companies with good engineers. None of them had wanted this. It had been like that for years, and nobody had looked in the drawer.</p>
{viz('ehhash')}
<h3>Asha and Ravi have the same idea</h3>
<p>In the animation both have chosen <code>sunshine2024</code>. With the fast method the same value is in the drawer twice. Whoever sees the list knows immediately, &ldquo;These two have the same one,&rdquo; without knowing which.</p>
<p>Then choose Argon2id. Now there are two completely different values there, although the password is the same. And try &ldquo;Plain text&rdquo; as well, and enter something of your own. It is an odd feeling to see it standing there. This is what it looks like for whoever steals the list.</p>
''', kw=['credentials', 'password storage', 'password cracking defence', 'LinkedIn 2012', 'Adobe 2013', 'RockYou', 'SHA-1', 'unsalted', 'encryption vs hashing'])

K.lesson('hash', 'Hashing, salts and why speed is the enemy', f'''
<h3>Yellow and blue</h3>
<p>You mix yellow and blue paint and get green. This is easy. Now somebody gives you a tin of green and asks you to separate the yellow and the blue again. Nobody can do that. But if somebody claims, &ldquo;I took this yellow and this blue,&rdquo; then you can mix it yourself and hold the two tins side by side. If the green is the same, then they were right.</p>
<p>This is hashing. The password is stirred until something comes out from which one cannot get back. When somebody logs in, one stirs again and compares. The website never knows your password. It only knows your green.</p>
<p>Encrypting is something different. There a key exists with which one can get back. A lock and not a paint pot. If the key is lying in the same house, then it is stolen as well.</p>
{run('salted')}
<h3>A pinch for each person</h3>
<p>Look at the first two lines. Two people with the same password, twice <code>a353b0de...</code>. One mixed the same colours and got the same green.</p>
<p>For this reason each person gets a pinch of something of their own, chosen at random. It is called salt. It is stirred in, and it is written beside it in the open, for it is not a secret. In the lines below, the two greens are completely different.</p>
<p>What is it good for if it is not secret? Without salt somebody can mix a million well known passwords in advance, once, and keep a catalogue of all the greens. After that they need one second per stolen list. With salt this catalogue is worthless. For each single person they would have to begin all over again.</p>
{versus('Ways to store a password', ['', 'Plain text', 'Encrypted', 'Fast hash', 'Slow salted hash'], [
    ['Readable after a leak', 'At once', 'If the key leaks', 'By fast guessing', 'Only by slow guessing'],
    ['Same passwords look the same', 'Yes', 'Often', 'Yes without salt', 'No'],
    ['Example', 'RockYou 2009', 'Adobe 2013', 'LinkedIn 2012', 'Argon2id, scrypt, bcrypt, PBKDF2'],
    ['Acceptable', 'Never', 'No', 'No', 'Yes']],
    'Only slow, salted password hashes are acceptable.')}
<h3>Too fast</h3>
<p>The last line of the output says that this is not yet enough. The method used there was built to check large files, and for that it should be quick. A good graphics card manages thousands of millions of attempts per second. For stirring paint this is a disaster. One would like a paint that takes a long time to stir.</p>
''', kw=['hashing', 'encryption', 'salt', 'rainbow table', 'pre computed table', 'SHA-256', 'fast hash', 'slow hash', 'work factor', 'one way function'])

K.lesson('algos', 'The right algorithms and settings', f'''
<h3>The thick dough</h3>
<p>There are kinds of dough that one can stir with a finger, and there are some for which one needs both arms and ten minutes. If you make one loaf a day, then the thick one does not matter to you. Whoever wants to try out a million recipes gives up.</p>
<p>Methods for passwords are thick doughs. One can set how thick. And the good ones need not only time but also a large bowl, that is memory. A graphics card has thousands of small arms but only little table for each. With large bowls only a few fit beside each other.</p>
{run('pbkdf2')}
<h3>A tenth of a second</h3>
<p>In the output there is the entire recipe. The name of the method, 600,000 rounds of stirring, the salt, and then the result. Everything stands together in one line, and that is intended. If in three years you raise it to a million, then the old lines still say how they were made.</p>
<p>One hash took 0.1 seconds. You do not notice this when logging in. For somebody with a stolen list it is ten attempts per second instead of thousands of millions.</p>
{show('Argon2id in Python', ARGON, {4: 'OWASP minimum: 19 MiB memory, 2 passes, 1 lane.', 5: 'The salt is created for you and kept inside the stored string.', 7: 'Raise settings later and upgrade hashes as users sign in.'}, 'python')}
{show('Spring Security in Java', JAVA_BCRYPT, {2: 'The stored value starts with the algorithm name, so it can change later.'}, 'java')}
{table(['Algorithm', 'OWASP minimum settings', 'Notes'], [
    ['Argon2id', 'm = 19 MiB, t = 2, p = 1', 'First choice, memory hard'],
    ['scrypt', 'N = 2^17, r = 8, p = 1', 'Memory hard, good second choice'],
    ['bcrypt', 'Work factor 10 or more', 'Only the first 72 bytes count'],
    ['PBKDF2-HMAC-SHA256', '600,000 iterations', 'When FIPS approval is required']])}
<h3>Which one to take</h3>
<p>The first in the table. If it is not available in your language, then the second. If some rule prescribes a particular one, then the last, and then with the large number. That is the entire decision.</p>
<p>With <code>bcrypt</code> there is a peculiarity that one has to know. It only looks at the first 72 characters. Whoever puts a long sentence in front of it, or something else in front of the password in order to make it &ldquo;safer&rdquo;, may be cutting off the actual password without noticing.</p>
<p>And do not write the stirring yourself. It is ten lines, and everybody believes that they can do it. In each of the three cases at the beginning somebody believed that.</p>
''', kw=['Argon2id', 'RFC 9106', 'scrypt', 'bcrypt', 'PBKDF2', '600,000 iterations', 'OWASP Password Storage Cheat Sheet', 'pepper', 'HSM', 'argon2-cffi', 'Spring Security', 'DelegatingPasswordEncoder', 'FIPS'])

K.lesson('upgrade', 'Upgrading old password storage', f'''
<h3>Moving house without closing the shop</h3>
<p>You have understood all of this, look in your own drawer, and find the thin dough from 2011. What now? You cannot stir the old ones again, because you do not know the passwords. This is precisely the point of it.</p>
<p>But there is a moment at which you do know the password, for a fraction of a second. When somebody logs in.</p>
{run('rehash')}
<h3>Asha logs in</h3>
<p><code>asha: signed in, hash upgraded from sha1 to pbkdf2</code>. She typed in her password as always. The program checked it with the old method, it was right. And while it still had it in its hand, it stirred it anew with the new one, wrote that into the drawer and threw the old one away. Asha did not notice anything.</p>
<p>After a month 70 percent have been done in this way, after half a year perhaps 85. The rest never come back.</p>
<h3>The ones who never come back</h3>
<p>For these there is a trick. One takes the old green and stirs that into the thick dough. So the password is stirred twice, first thin and then thick. At the next login one does both, one after the other. With this the whole drawer is protected on one afternoon, even for people who have not logged in for eight years.</p>
<p>And then one asks oneself something else too. Why do we still have data of people who have not been here for eight years? What is not in the drawer cannot be stolen either.</p>
''', kw=['legacy hashes', 'rehash on sign in', 'hash wrapping', 'migration', 'password reset', 'check_needs_rehash'])

K.lesson('secrets', 'Other secrets: keys, tokens and service accounts', f'''
<h3>The slip of paper under the keyboard</h3>
<p>People have passwords, and so do programs. The app has one for the database, one for the payment service, one for sending mail. Where are these kept? In many projects in a file, right in the middle of the program. It is the slip of paper under the keyboard.</p>
{run('secrets_scan')}
<h3>Two slips found</h3>
<p>In <code>settings.py</code> there is a password, in <code>deploy.yaml</code> a key for a cloud. Such keys always begin with the same four letters, and so one can search for them easily. You can, and others can too. There are programs that look at each new file in public projects around the clock. From publishing to the first use it often takes only a few minutes.</p>
{steps('When a secret leaks', ['Revoke or rotate the secret immediately at its source.',
       'Check logs for any use of the old secret since it was exposed.',
       'Remove it from code and history, and add a scanning rule so it cannot happen again.',
       'Move the new secret into the vault with least privilege.',
       'Record what happened and why, and share the lesson.'])}
<h3>Deleting is not enough</h3>
<p>Notice the order. The first step is not &ldquo;delete it&rdquo;. The first step is &ldquo;make it invalid&rdquo;. Whoever has photographed the slip of paper under the keyboard does not care whether you throw it away.</p>
<p>Many people get this wrong. They delete the line, say, &ldquo;Phew,&rdquo; and nobody saw it. But in the history of the project it still stands, everybody can turn back. Nor do you know whether somebody has already copied it. A new key takes five minutes. Not having made one has cost companies a lot of money.</p>
<h3>Where they belong</h3>
<p>In a vault. This is a program that has only one task, to keep secrets and to write down who fetched which one when. Even better are secrets that hardly exist. The app asks for access, gets one that is valid for an hour, and after that it is worthless. If somebody finds it a day later, then they have found an old ticket.</p>
''', kw=['secrets management', 'API keys', 'HashiCorp Vault', 'AWS Secrets Manager', 'Azure Key Vault', 'gitleaks', 'secret scanning', 'push protection', 'rotation', 'short lived credentials', 'service accounts'])

K.lesson('endpoint', 'Protecting credentials on computers', f'''
<h3>What the computer itself remembers</h3>
<p>When you log in at work in the morning, you type your password once. After that the mail opens, the shared folder, the printer. Nobody asks you again. So the computer has kept something in mind. It is lying in a particular place in memory, and whoever has got into the computer would like to have a look there.</p>
<p>With Windows this place is called LSASS. One can put a fence around it.</p>
{table(['Protection', 'Platform', 'What it does'], [
    ['LSA protection (RunAsPPL)', 'Windows', 'Stops untrusted code reading LSASS memory'],
    ['Credential Guard', 'Windows', 'Isolates secrets with virtualisation based security'],
    ['Windows LAPS', 'Windows', 'Unique, rotated local admin password per computer'],
    ['No local admin for users', 'Windows and macOS', 'Limits what any stolen session can do'],
    ['/etc/shadow with yescrypt', 'Linux', 'Hashes only root can read, slow by default'],
    ['SSH keys with passphrases and agents', 'Linux and macOS', 'Stolen key files are not enough on their own']])}
<h3>The master key at the wrong computer</h3>
<p>Everything in the table is worth switching on. But the greatest danger is a habit. The administrator is at a colleague&rsquo;s desk, &ldquo;I will just quickly sort this out,&rdquo; and logs in with their own account, which is allowed to do everything. Now this computer has the keys of the whole company in its memory. If something was already on it, then it now has them too.</p>
<p>So administrators have several accounts. One for reading mail, one for helping at desks, and one for the servers. It is annoying, and it is one of the most effective measures there are.</p>
<p>The third line helps with the desks. In the past the local administrator on each computer had the same password, since it was easier that way. Whoever had one had all of them. With LAPS each has a different one, and it changes by itself.</p>
''', kw=['LSASS', 'LSA protection', 'RunAsPPL', 'Credential Guard', 'virtualisation based security', 'Windows LAPS', 'local admin', '/etc/shadow', 'yescrypt', 'SSH keys'])

K.lesson('setup', 'Setting it up', f'''
<h3>Seven steps for a rainy afternoon</h3>
{setup('Credential protection setup', [
    ['Argon2id in Python', '<code>pip install argon2-cffi</code>, then use <code>PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)</code>'],
    ['Argon2id in Node.js', '<code>npm install argon2</code>, then <code>await argon2.hash(pw, {{ type: argon2.argon2id, memoryCost: 19456, timeCost: 2 }})</code>'],
    ['Check Linux hashing method', '<code>sudo grep -c yescrypt /etc/shadow</code> and check <code>ENCRYPT_METHOD</code> in <code>/etc/login.defs</code>'],
    ['Secret scanning', '<code>gitleaks detect --source .</code> in a repository, and add it as a pre-commit hook'],
    ['Windows LSA protection', 'Group Policy or Intune setting “Configure LSASS to run as a protected process”, then check with <code>Get-ItemProperty HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Lsa -Name RunAsPPL</code>'],
    ['Windows LAPS', 'Built into current Windows. Configure with Group Policy or Intune, and read a password with <code>Get-LapsADPassword</code>'],
    ['Vault in a lab', '<code>docker run --rm -p 127.0.0.1:8200:8200 hashicorp/vault server -dev</code> for practice only']])}
<h3>In this order</h3>
<p>Begin with the search for secrets, as it takes ten minutes and nearly always finds something. Then check how the passwords in your own app are stored. Open the table and look at the beginning of the value. If it says <code>$argon2id$</code> or <code>$2b$</code>, then somebody did it right. If there are 32 or 40 characters without anything in front, then it is the thin dough.</p>
<p>With the last line, the vault in the laboratory, please notice the word <code>-dev</code>. In this mode it forgets everything when it is switched off, and the key to it is printed on the screen. This is right for trying things out and only for that.</p>
''', kw=['setup', 'argon2-cffi', 'argon2 npm', 'login.defs', 'gitleaks', 'pre-commit', 'RunAsPPL', 'Get-LapsADPassword', 'Vault dev server'])

K.lesson('detect', 'Detecting credential misuse', f'''
<h3>The marked banknote</h3>
<p>Some shopkeepers have a banknote in the till that they never give out. The number is written down. If it turns up somewhere, then one knows that somebody has had their hand in the till.</p>
<p>In the computer one can do this with accounts. One creates one that looks interesting, <code>admin_legacy</code> or <code>svc_backup_old</code>. Nobody uses it. It is allowed to do nothing at all. And if anybody ever tries to log in with it, then an alarm sounds.</p>
{run('honey')}
<h3>Three lines, each one serious</h3>
<p>At 9:14 and at 9:15 somebody tried <code>admin_legacy</code>, without success. At 10:02 <code>svc_backup_old</code>, with success.</p>
<p>Think about how rare such a thing is. With almost every other alert one first asks, &ldquo;Could this be harmless?&rdquo; Here there is no harmless explanation. Nobody can use this account by mistake, since nobody knows about it. Somebody has found a list and is working through it. And the third line says that they now have the right password. So the list comes from inside.</p>
<p>It costs an hour to set up and then nothing any more. Only, write down in a safe place that it exists. Otherwise in two years a colleague will tidy up and delete it, or, which is more embarrassing, set off the alarm.</p>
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
<h3>The banknote is taken out</h3>
{teams('With written permission, reviews how applications store passwords, searches the organisation’s own code for secrets, and checks whether Windows credential protections are on.',
       'Moves storage to Argon2id or another OWASP method, upgrades old hashes, runs a vault and secret scanning, turns on LSA protection, Credential Guard and LAPS, and plants honey credentials.',
       'Agrees a harmless test, such as signing in once with a honey account from a lab machine, and checks the alert fires and reaches the SOC within minutes.')}
<p>Purple agrees with the leader, and only with her, that on Wednesday at 15:00 a login with the honey account will take place on a laboratory machine. At 15:00 it happens. In the system the alert appears at 15:01. At 15:20 nobody has reacted.</p>
<p>It turned out that the alert went to a mailbox belonging to a colleague who had left in the spring. The trap was perfect, the bell was ringing in an empty room. On Thursday the same thing again. This time at 15:04 somebody was on the telephone.</p>
{lab('Run the PBKDF2 program in this chapter and change ITER to 1,000, 100,000 and 600,000, noting the time each takes. Then install gitleaks on your lab machine and run it against a small test repository where you have placed a fake key, and see it found.')}
''', kw=['red team', 'blue team', 'purple team', 'gitleaks', 'lab'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Never plain text, never encrypted, never fast hashes. Use a password manager yourself.</p>',
    '<p>Argon2id, scrypt, bcrypt or PBKDF2 with OWASP settings, salts, constant time checks, secret scanning.</p>',
    '<p>Legacy hash migration, vaults with rotation, LSA protection, Credential Guard, LAPS, honey credentials.</p>',
    '<p>Short lived workload identities, peppers in HSMs, passwordless at scale.</p>')}
{grow('Explain hashing, salts and cost.', 'Store passwords and secrets correctly.', 'Run credential protection across an organisation.')}
<h3>How long does stirring protect</h3>
<p>Somebody steals a list and wants to know one particular password. It has eight small letters, chosen at random. This makes 26 to the power of 8, around 209 thousand million possibilities.</p>
<p>With the thin dough a graphics card manages perhaps ten thousand million per second. So 21 seconds. With the thick dough, let us say that even with good equipment only 1,000 per second. That is 209 million seconds, more than six years.</p>
{f"Thin: {26**8/1e10:.0f} seconds. Thick: {26**8/1000/86400/365:.1f} years"}
<p>But look at the other side too. If the password is <code>sunshine2024</code>, then it is among the first million of any list of favourites. With the thick dough that is 1,000 seconds, a quarter of an hour. The best dough cannot save a password that everybody has. So one needs both, a good method in the drawer and a check at the entrance.</p>
<h3>A second example: the dyers of Fès</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the old town of Fès in Morocco there is a lane in which wool is dyed. The colours run along the stones, and over the lane skeins hang out to dry. In the third generation the dyer here is Hamza Benjelloun. Customers bring wool and fetch it again a week later, and since many cannot or do not want to write, there has always been a custom. When handing it in, each says two or three colours quietly into the dyer&rsquo;s ear. &ldquo;Saffron, indigo, a little madder.&rdquo; When they come back, they say it again.</p>
<p>His grandfather kept a list. Name, wool, the words. One morning the list was gone, and in the afternoon three people came, very polite, who knew the words and fetched the best wool.</p>
<p>His father came up with something better. He no longer wrote down the words. He took the colours that somebody had named, mixed them in a small bowl, dipped a thread in, and hung the thread onto the parcel. When somebody comes, he mixes what they say and lays a fresh thread beside it. If they are the same, then the wool belongs to them. &ldquo;If somebody steals the thread,&rdquo; Hamza says, &ldquo;then he has a thread. Nobody can see from a brown what was in it.&rdquo;</p>
<p>Except that there was something. Many people said the same thing. Half of the lane said &ldquo;saffron and indigo&rdquo;. And soon some people recognised this green when they saw it. So since then a pinch of something has been added to each bowl, a little pomegranate, a little ash, different each time, and beside the parcel it stands written which. Two people with the same words have different threads.</p>
<p>And the bowl stands over a small flame. It takes a good quarter of an hour until the colour is ready. Customers get a glass of tea. &ldquo;One quarter of an hour is not much for somebody who wants to fetch his wool,&rdquo; says Hamza. &ldquo;For somebody who wants to try out a hundred words it is a day, and I am sitting beside him the whole time.&rdquo;</p>
<p>There are still old parcels in the store with threads from grandfather&rsquo;s time, without a pinch. When one of the owners comes, he checks it in the old way, and while they are drinking tea he mixes the new thread and exchanges it. They never notice.</p>
<p>On the shelf at the very top there is a parcel with silk, beautiful, blue. A slip is attached to it, &ldquo;Lalla Zineb, saffron and white&rdquo;. There is no Lalla Zineb. Twice in eleven years somebody has asked for it. Both times Hamza poured tea and sent the boy round the corner to his cousin, who is with the police.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Our passwords are encrypted, so everything is fine.&rdquo; This sentence is an alarm signal. If they are encrypted, then there is a key, and somebody can read all of them. If a website can send you your old password by email, then it has it lying there in a readable form. Ask in such a case, kindly, and use a different password there from everywhere else.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a glass of water and a little ink, or paint, or beetroot juice. Mix two colours and hold the result out to somebody who was not there. &ldquo;What was in it?&rdquo; They can guess, they cannot know. Then let them guess, mix their suggestion, and compare the two. You have just checked a password.</p>
<p>Afterwards look under your own keyboard, literally and otherwise. Is there a note on the telephone called &ldquo;passwords&rdquo;? A photo of a slip of paper? A file on the desktop? This is the list in the drawer. A password manager is a drawer with a lock, and it takes one evening to move in.</p>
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
