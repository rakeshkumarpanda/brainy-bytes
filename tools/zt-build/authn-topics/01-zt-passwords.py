# Authentication 1.1: passwords done right. Checked against NIST SP 800-63B-4 (final 31 July 2025: 15 characters
# minimum when the password is the only factor, 8 when it is part of MFA, accept at least 64, no composition rules, no
# periodic changes, blocklist of common and compromised passwords, allow paste and password managers, no hints or
# security questions, rate limiting), the OWASP Password Storage Cheat Sheet (Argon2id m=19 MiB t=2 p=1, scrypt, bcrypt
# cost 10, PBKDF2-HMAC-SHA256 600,000 iterations) and the Have I Been Pwned range API (k-anonymity, first 5 hex
# characters of the SHA-1 hash). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, controls, detect, case

chapter('zt-passwords')
K = Kit()

K.code('policy', r'''
# A password check that follows NIST SP 800-63B-4
BLOCKLIST = {"password123456", "qwertyuiopasdf", "iloveyou123456", "123456789012345"}

def check(pw, part_of_mfa=False):
    need = 8 if part_of_mfa else 15
    if len(pw) < need:
        return f"too short: at least {need} characters"
    if len(pw) > 64:
        return "fine (we accept up to 64 or more)"
    if pw.lower() in BLOCKLIST:
        return "on the blocklist of common or leaked passwords"
    return "fine"

for pw, mfa in [("Tr0ub4dor&3", False), ("Tr0ub4dor&3", True), ("password123456", False),
                ("correct horse battery staple", False)]:
    print(f"{pw:30} mfa={mfa!s:5} -> {check(pw, mfa)}")
''')

K.lesson('rules', 'The new password rules', f'''
{talk('For years, websites made you mix capitals, numbers and symbols, and change your password every 90 days. Research showed this made passwords worse: people picked Password1! and then Password2!. NIST, the US standards agency, now says the opposite, and its rules in SP 800-63B-4, published in July 2025, are followed far beyond the US. A password used on its own must be at least 15 characters long. If it is only one part of multi factor sign in, at least 8. Systems must accept long passwords, at least 64 characters, and spaces. There must be no rules forcing mixes of character types, and no forced changes on a timer. Instead, every new password is checked against a list of common, guessed and leaked passwords.')}
{table(['Rule in SP 800-63B-4', 'Old habit it replaces', 'Why'], [
    ['15 characters minimum when single factor, 8 with MFA', '8 characters with symbols', 'Length matters more than odd symbols'],
    ['Accept at least 64 characters and spaces', 'Short maximum lengths', 'Passphrases are long and easy to remember'],
    ['No composition rules', 'Must contain a capital, a number and a symbol', 'Rules lead to predictable patterns'],
    ['No periodic changes', 'Change every 90 days', 'Forced changes lead to small, guessable edits'],
    ['Change only on evidence of compromise', 'Change on a timer', 'Change when it matters'],
    ['Blocklist of common and leaked passwords', 'Nothing', 'Attackers try these first'],
    ['Allow paste and password managers', 'Block paste', 'Managers make long unique passwords easy'],
    ['No hints and no security questions', 'Mother’s maiden name', 'Answers are easy to find or guess']])}
{run('policy')}
''', kw=['NIST SP 800-63B-4', 'password length', '15 characters', 'composition rules', 'password expiry', 'blocklist', 'passphrase', 'password manager'])

K.lesson('attacks', 'How passwords get stolen', f'''
{talk('Attackers rarely guess one password at a time on a login page. They use smarter ways. Credential stuffing takes username and password pairs leaked from one website and tries them on others, because many people reuse passwords. Password spraying tries one very common password against thousands of accounts, staying under lockout limits. Phishing tricks people into typing passwords into a fake page. Infostealer malware copies saved passwords and cookies from an infected computer. And if a password database is stolen, attackers try billions of guesses offline against the stored hashes.')}
{risk('One reused password can unlock email, cloud storage and work accounts at once. In 2024, attackers used passwords stolen by infostealer malware to sign in to customer accounts of the data platform Snowflake that had no MFA, and took data from about 165 companies.')}
{detect([
    ['Many failed logins for many users from one place', 'IdP sign in logs', 'Spraying: block the source, check for any success'],
    ['Successful logins with known leaked pairs', 'IdP plus leaked credential checks', 'Stuffing: force a reset, require MFA'],
    ['A login from a new country seconds after another', 'Sign in risk signals', 'Step up to strong MFA, check the device'],
    ['Many logins with the same password across accounts', 'Spray detection in the IdP', 'Lock the pattern, alert the SOC']])}
{case('Snowflake customer accounts', 'April to June 2024',
      '<p>A criminal group signed in to Snowflake accounts of many companies, including Ticketmaster and AT&amp;T, with usernames and passwords stolen earlier by infostealer malware, some years old. The accounts had no multi factor authentication. Mandiant reported about 165 affected organisations.</p>',
      'Stolen passwords stay useful for years. Require MFA everywhere, find old accounts and rotate passwords found in leak data. Snowflake later made MFA the default for new accounts.')}
''', kw=['credential stuffing', 'password spraying', 'phishing', 'infostealer', 'offline cracking', 'Snowflake 2024', 'password reuse'])

K.lesson('storage', 'Storing passwords safely', f'''
{talk('A login server must never store passwords as plain text, and not even as a plain fast hash. It stores a salted, slow hash. The salt is a random value, different for every user, so two people with the same password get different hashes and attackers cannot use ready made tables. The slow part makes each guess cost real time and memory. The OWASP Password Storage Cheat Sheet recommends Argon2id first, with at least 19 MiB of memory, 2 iterations and 1 thread. If that is not available, scrypt, then bcrypt, and for systems that need FIPS approved algorithms, PBKDF2 with HMAC-SHA256 and 600,000 iterations. The example below uses PBKDF2 because every language has it built in.')}
{poly('pbkdf2', 'Hash a password with a salt and PBKDF2-HMAC-SHA256', py=r"""
import hashlib, base64

def b64(b):
    return base64.b64encode(b).decode()

salt = bytes.fromhex("6a1f0c55b2e94d7ea0c3f1d26b8e7c90")  # random per user, stored next to the hash
iterations = 600_000
h = hashlib.pbkdf2_hmac("sha256", b"correct horse battery staple", salt, iterations, 32)
print("stored:", f"pbkdf2-sha256${iterations}${b64(salt)}${b64(h)[:16]}...")
again = hashlib.pbkdf2_hmac("sha256", b"correct horse battery staple", salt, iterations, 32)
wrong = hashlib.pbkdf2_hmac("sha256", b"correct horse battery stable", salt, iterations, 32)
print("right password matches:", again == h)
print("one letter off matches:", wrong == h)
""", js=r"""
const enc = new TextEncoder();
const b64 = bytes => btoa(String.fromCharCode(...bytes));
const hex = s => new Uint8Array(s.match(/../g).map(x => parseInt(x, 16)));

async function pbkdf2(password, salt, iterations) {
  const key = await crypto.subtle.importKey("raw", enc.encode(password), "PBKDF2", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt, iterations }, key, 256));
}

async function main() {
  const salt = hex("6a1f0c55b2e94d7ea0c3f1d26b8e7c90");
  const iterations = 600000;
  const h = await pbkdf2("correct horse battery staple", salt, iterations);
  console.log("stored:", `pbkdf2-sha256$${iterations}$${b64(salt)}$${b64(h).slice(0, 16)}...`);
  const again = await pbkdf2("correct horse battery staple", salt, iterations);
  const wrong = await pbkdf2("correct horse battery stable", salt, iterations);
  console.log("right password matches:", b64(again) === b64(h) ? "True" : "False");
  console.log("one letter off matches:", b64(wrong) === b64(h) ? "True" : "False");
}
main();
""", ts=r"""
const enc = new TextEncoder();
const b64 = (bytes: Uint8Array): string => btoa(String.fromCharCode(...bytes));
const hex = (s: string): Uint8Array<ArrayBuffer> => new Uint8Array((s.match(/../g) ?? []).map(x => parseInt(x, 16)));

async function pbkdf2(password: string, salt: Uint8Array<ArrayBuffer>, iterations: number): Promise<Uint8Array> {
  const key = await crypto.subtle.importKey("raw", enc.encode(password), "PBKDF2", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt, iterations }, key, 256));
}

async function main(): Promise<void> {
  const salt = hex("6a1f0c55b2e94d7ea0c3f1d26b8e7c90");
  const iterations = 600000;
  const h = await pbkdf2("correct horse battery staple", salt, iterations);
  console.log("stored:", `pbkdf2-sha256$${iterations}$${b64(salt)}$${b64(h).slice(0, 16)}...`);
  const again = await pbkdf2("correct horse battery staple", salt, iterations);
  const wrong = await pbkdf2("correct horse battery stable", salt, iterations);
  console.log("right password matches:", b64(again) === b64(h) ? "True" : "False");
  console.log("one letter off matches:", b64(wrong) === b64(h) ? "True" : "False");
}
main();
""", notes={7: 'In real code the salt comes from os.urandom(16) or crypto.getRandomValues. It is fixed here only so the output is the same on every run.'})}
{see('ethical-hacking', 'eh-creds', 'Password storage and credential defence', 'Argon2id settings, secrets vaults and protecting logins on computers in more depth.')}
''', kw=['password hashing', 'salt', 'Argon2id', 'scrypt', 'bcrypt', 'PBKDF2', '600000 iterations', 'OWASP Password Storage'])

K.lesson('breached', 'Checking for leaked passwords without sending them', f'''
{talk('How can a website check if your new password is in a leak without sending your password to anyone? The free service Have I Been Pwned uses a clever trick called k-anonymity. The site hashes your password with SHA-1 and sends only the first 5 characters of that hash. The service answers with every leaked hash that starts with those 5 characters, often hundreds. The site then looks for the rest of your hash in that list on its own side. The service never learns your password or even its full hash.')}
{viz('ztpwned')}
{poly('range', 'Split a SHA-1 hash for a k-anonymity range check', py=r"""
import hashlib

pw = "password123"
h = hashlib.sha1(pw.encode()).hexdigest().upper()
prefix, suffix = h[:5], h[5:]
print("full hash :", h)
print("send only :", prefix)
print("keep local:", suffix)
answer = ["0018A45C4D1DEF81644B54AB7F969B88D65:1", suffix + ":251682", "00D4F6E8FA6EECAD2A3AA415EEC418D38EC:2"]
hits = [line for line in answer if line.split(":")[0] == suffix]
print("seen in leaks:", hits[0].split(":")[1] if hits else 0, "times")
""", js=r"""
async function main() {
  const pw = "password123";
  const buf = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(pw));
  const h = [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("").toUpperCase();
  const prefix = h.slice(0, 5), suffix = h.slice(5);
  console.log("full hash :", h);
  console.log("send only :", prefix);
  console.log("keep local:", suffix);
  const answer = ["0018A45C4D1DEF81644B54AB7F969B88D65:1", suffix + ":251682", "00D4F6E8FA6EECAD2A3AA415EEC418D38EC:2"];
  const hits = answer.filter(line => line.split(":")[0] === suffix);
  console.log("seen in leaks:", hits.length ? hits[0].split(":")[1] : 0, "times");
}
main();
""", ts=r"""
async function main(): Promise<void> {
  const pw = "password123";
  const buf = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(pw));
  const h = [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("").toUpperCase();
  const prefix = h.slice(0, 5), suffix = h.slice(5);
  console.log("full hash :", h);
  console.log("send only :", prefix);
  console.log("keep local:", suffix);
  const answer: string[] = ["0018A45C4D1DEF81644B54AB7F969B88D65:1", suffix + ":251682", "00D4F6E8FA6EECAD2A3AA415EEC418D38EC:2"];
  const hits = answer.filter(line => line.split(":")[0] === suffix);
  console.log("seen in leaks:", hits.length ? hits[0].split(":")[1] : 0, "times");
}
main();
""", notes={9: 'The answer list is made up here. The real service at api.pwnedpasswords.com/range/ followed by the 5 characters returns hundreds of lines in this suffix:count shape.'})}
''', kw=['Have I Been Pwned', 'k-anonymity', 'range API', 'SHA-1 prefix', 'leaked password check', 'blocklist'])

K.lesson('defend', 'Defending the login page', f'''
{talk('Good password rules are only part of the defence. The login page itself needs protection. Rate limiting slows down guessing, and NIST says a system should allow no more than 100 failed attempts in a row on one account before it takes stronger action. Messages should not reveal whether the username exists. Signals such as a new device, an unusual place or a known bad network address should trigger a second factor. And the best defence of all is to need more than a password, with MFA or passkeys, which the next chapters cover.')}
{controls([
    ['Rate limits and throttling', 'Slows guessing and spraying', 'IdP or login service, per account and per source'],
    ['Generic error messages', 'Does not reveal which usernames exist', 'Login and reset pages'],
    ['Leaked password checks', 'Blocks known bad passwords at set and at login', 'Password change flow, IdP'],
    ['Risk based step up', 'Asks for more proof when something looks unusual', 'Conditional access in the IdP'],
    ['Bot protection', 'Slows automated stuffing', 'Edge or WAF in front of the login page'],
    ['MFA or passkeys', 'A stolen password alone is not enough', 'Every account, admins first']])}
{versus('Old rules against NIST SP 800-63B-4', ['Topic', 'Old', 'New'], [
    ['Length', '8 with symbols', '15 alone, 8 with MFA'],
    ['Expiry', 'Every 90 days', 'Only when compromised'],
    ['Paste', 'Blocked', 'Allowed for password managers'],
    ['Security questions', 'Common', 'Not allowed']],
    'Long, unique, checked against leaks, stored with a slow salted hash, and backed by MFA.')}
''', kw=['rate limiting', '100 failed attempts', 'throttling', 'generic errors', 'bot protection', 'risk based authentication'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner uses a password manager and long unique passwords. A student knows the NIST rules and why they changed. A professional builds login pages with blocklists, rate limits and proper hashing. An expert tunes hashing cost to hardware, runs leaked credential monitoring for a whole company, and plans the move away from passwords.')}
{ladder(
    '<p>Long, unique passwords in a password manager. Never reuse.</p>',
    '<p>The SP 800-63B-4 rules, stuffing and spraying, salts and slow hashes.</p>',
    '<p>Argon2id settings, k-anonymity checks, rate limits, risk based step up.</p>',
    '<p>Cost tuning, leaked credential programmes, passwordless strategy, measuring account takeover.</p>')}
{grow('Use a password manager.', 'Build a NIST style check.', 'Run credential defence for a company.')}
''', kw=['beginner', 'expert', 'password manager', 'passwordless'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>NIST SP 800-63B-4 (Jul 2025)</b>: 15 characters alone, 8 with MFA, accept 64 or more, no composition rules, no timed changes, blocklist, allow paste.',
    '<b>Attacks</b>: stuffing, spraying, phishing, infostealers, offline cracking.',
    '<b>Storage</b>: salted slow hash. Argon2id first, then scrypt, bcrypt, PBKDF2 600,000.',
    '<b>Leak checks</b>: k-anonymity sends only 5 characters of the SHA-1 hash.',
    '<b>Login page</b>: rate limits (no more than 100 failures in a row), generic errors, risk based step up, MFA.'],
    'Authentication 1.2: MFA and one time codes.')}
{files('Two tasks: a NIST length check and a k-anonymity split.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'NIST SP 800-63B-4 minimum length for a password used alone is', ['6', '8', '15', '20'], 2, 'Single factor.', '8 is allowed only as part of MFA.')
K.quiz('e', 'Should a system force password changes every 90 days?', ['Yes', 'No, only when there is evidence of compromise', 'Every week', 'Every year'], 1, 'Timed changes.', 'They lead to predictable edits.')
K.quiz('e', 'Credential stuffing means', ['Guessing one password', 'Trying leaked username and password pairs on other sites', 'Stuffing a mailbox', 'Long passwords'], 1, 'Reuse.', 'Unique passwords stop it.')
K.quiz('m', 'Password spraying tries', ['Many passwords on one account', 'One common password on many accounts', 'Only admins', 'Only APIs'], 1, 'Under lockout limits.', 'Spray detection looks across accounts.')
K.quiz('m', 'A salt is', ['A secret key for all users', 'A random value per user mixed into the hash', 'A password hint', 'A type of encryption'], 1, 'Per user.', 'It stops ready made tables and equal hashes.')
K.quiz('m', 'Which does OWASP recommend first for password storage?', ['MD5', 'SHA-256', 'Argon2id', 'base64'], 2, 'Memory hard.', 'scrypt, bcrypt and PBKDF2 follow.')
K.quiz('m', 'With k-anonymity, what does the site send to the leak service?', ['The password', 'The full hash', 'The first 5 characters of the SHA-1 hash', 'Nothing'], 2, 'A prefix.', 'Hundreds of hashes share each prefix.')
K.quiz('h', 'Why are composition rules no longer allowed?', ['They are hard to code', 'They push people to predictable patterns and do not add much strength', 'They break Unicode', 'They are too strong'], 1, 'Password1!', 'Length and blocklists work better.')
K.quiz('h', 'How many failed attempts in a row does NIST allow at most before stronger action?', ['3', '10', '100', '1000'], 2, 'Rate limiting.', 'Throttling and other checks apply sooner.')
K.quiz('h', 'In the Snowflake 2024 incidents, what made stolen passwords work?', ['Weak encryption', 'The accounts had no MFA', 'A software bug', 'An insider'], 1, 'One factor.', 'Infostealer passwords were years old.')
K.quiz('x', 'Interview: design the password part of a new customer login.', ['Symbols and 90 day expiry', 'Follow SP 800-63B-4: 15 or more characters if single factor (8 with MFA), accept 64 or more, no composition or expiry, blocklist plus leaked password check with k-anonymity, store with Argon2id and a salt, rate limit with generic errors, offer passkeys and push users towards them', 'Store passwords encrypted', 'Use security questions'], 1, 'NIST plus storage plus defence.', 'A complete answer covers rules, storage and the login page.')

K.calc('e', 'A password is 12 characters and will be used alone. How many more are needed for NIST?', '3', 'Need 15.', ['15 needed.', 'Minus 12.', eq('3 more')], check=3)
K.calc('e', 'With MFA, NIST allows 8 characters minimum. How many fewer is that than single factor?', '7', 'Subtract.', ['15.', 'Minus 8.', eq('7 fewer')], check=7)
K.calc('m', 'A SHA-1 hash has 40 hex characters. The site sends 5. How many stay on the site?', '35', 'Subtract.', ['40.', 'Minus 5.', eq('35 characters')], check=35)
K.calc('m', '5 hex characters can make how many different prefixes? (16 to the power 5)', '1048576', 'Powers of 16.', ['16 &times; 16 = 256.', '256 &times; 16 &times; 16 &times; 16 = 1,048,576.', eq('1,048,576 prefixes')], check=16 ** 5)
K.calc('h', 'An attacker can test 1,000 PBKDF2 guesses a second at 600,000 iterations. How many seconds for a list of 3,600,000 common passwords?', '3600', 'List over speed.', ['3,600,000 guesses.', '&divide; 1,000 per second.', eq('3,600 seconds, one hour per user')], check=3600)
K.calc('h', 'A lowercase only 15 letter passphrase has 26 to the power 15 choices. How many digits is that number? (log10 of 26 is about 1.415)', '22', 'Digits are floor of 15 &times; 1.415 plus 1.', ['15 &times; 1.415 = 21.2.', 'Floor is 21.', eq('21 + 1 = 22 digits')], check=len(str(26 ** 15)))

K.assign('nist', 'e', 'A NIST length check',
         '<p>Write <code>ok_length(pw, mfa)</code>. Return True if pw has at least 8 characters when mfa is True, or at least 15 when mfa is False.</p>',
         '''
def ok_length(pw, mfa):
    # your code here
    pass
''', [('ok_length("abcdefgh", True)', True), ('ok_length("abcdefgh", False)', False), ('ok_length("a" * 15, False)', True), ('ok_length("abc", True)', False)],
         '''
def ok_length(pw, mfa):
    return len(pw) >= (8 if mfa else 15)
''', 'Pick the minimum, then compare.', '<p>Length is the rule NIST keeps. Composition rules are gone.</p>')
K.assign('split', 'm', 'Split a SHA-1 hash',
         '<p>Write <code>split(pw)</code>. Hash pw with SHA-1, write it as upper case hex, and return a tuple (first 5 characters, the rest).</p>',
         '''
import hashlib

def split(pw):
    # your code here
    pass
''', [('split("password")', ['5BAA6', '1E4C9B93F3F0682250B6CF8331B7EE68FD8']), ('len(split("x")[1])', 35)],
         '''
import hashlib

def split(pw):
    h = hashlib.sha1(pw.encode()).hexdigest().upper()
    return (h[:5], h[5:])
''', 'hexdigest, upper, then slice.', '<p>Only the first part ever leaves the computer.</p>')

K.must('SP 800-63B-4 rules', 'July 2025. 15 characters alone, 8 with MFA, accept at least 64, no composition rules, no timed changes, blocklist, allow paste, no hints or security questions.')
K.must('Attacks', 'Credential stuffing (reuse), spraying (one password, many accounts), phishing, infostealers, offline cracking of stolen hashes. Snowflake 2024: infostealer passwords, no MFA.')
K.must('Storage', 'Salted slow hash: Argon2id (19 MiB, t=2, p=1), else scrypt, bcrypt (cost 10 or more), PBKDF2-HMAC-SHA256 with 600,000 iterations.')
K.must('Leak checks', 'Have I Been Pwned range API: send the first 5 hex characters of the SHA-1 hash, compare the suffix locally (k-anonymity).')
K.must('Login page', 'Rate limits (no more than 100 failures in a row), generic errors, bot protection, risk based step up, and MFA or passkeys.')

T = K.topic(
    slug='zt-passwords', topic='zt-passwords', step=(1, 'Passwords and codes', 'zt-a1', 'Good passwords, safe storage, and second factors.', 'Authentication and passkeys'),
    title='Passwords done right: NIST SP 800-63B-4, safe storage and leak checks', short='Passwords', badge='1.1', minutes=50,
    lead='The NIST SP 800-63B-4 password rules and why they changed, credential stuffing and spraying, storing passwords with salted slow hashes, k-anonymity leak checks, and defending the login page.',
    desc='password rules, NIST SP 800-63B-4, 15 characters, no expiry, no composition rules, blocklist, credential stuffing, password spraying, infostealer, Snowflake 2024, salt, Argon2id, bcrypt, PBKDF2, Have I Been Pwned, k-anonymity, rate limiting',
    summary='NIST password rules, attacks, salted slow hashing, leak checks and login defence.',
    keywords=['password rules', 'SP 800-63B-4', 'Argon2id', 'k-anonymity', 'credential stuffing'],
    recap='<p>Long and unique beats short and complex. Store with a slow salted hash, check against leaks, and add MFA.</p>',
    added='2026-12-07')
