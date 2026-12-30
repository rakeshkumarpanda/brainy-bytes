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
<h3>The advice that made everything worse</h3>
<p>You surely know this message: &ldquo;Your password must contain a capital letter, a digit and a special character.&rdquo; And ninety days later: &ldquo;Your password has expired. Please choose a new one.&rdquo;</p>
<p>What does a normal person do then? They have a dog called Bruno. So the password is Bruno1!. After ninety days it becomes Bruno2!. Then Bruno3!. All the rules have been followed, and still anyone who knows the first one can guess the fourth. Bill Burr, who had written down these rules for NIST in 2003, said publicly in 2017 that he regretted much of it.</p>
<p>The mistake was that the rules looked at the password and not at the person. A person has a limited memory. If you make life difficult for them in one place, they will make it easy for themselves in another.</p>
<h3>What length does</h3>
<p>Let us calculate how much an additional character brings. Somebody chooses each character completely at random from the 26 small letters. With 8 characters there are 26<sup>8</sup>, about 209 billion possibilities. A graphics card that tries out ten billion per second goes through all of them in about 21 seconds. With 15 characters there are 26<sup>15</sup>, about 1.7 × 10<sup>21</sup>. The same card would now need more than five thousand years.</p>
<p>Now for comparison 8 characters, but from all 95 characters of the keyboard. This gives 95<sup>8</sup>, about 6.6 × 10<sup>15</sup>, and the card is finished in a week. So seven more simple letters bring far more than all the special characters in the world. And a long row of ordinary words is easier to remember than &ldquo;xK7$pQ2!&rdquo;.</p>
<p>This calculation is only correct for characters chosen at random. &ldquo;iloveyou123456&rdquo; is long too, and it is still among the first things that every attacker tries. That is why the new rules contain two things: long, and not on the list of well-known ones.</p>
<h3>What NIST says today</h3>
<p>In July 2025 the fourth version of SP 800-63B appeared. It is the most important rule book on this subject, and many countries and companies follow it. The rules have become shorter and more humane.</p>
{table(['Rule in SP 800-63B-4', 'Old habit it replaces', 'Why'], [
    ['15 characters minimum when single factor, 8 with MFA', '8 characters with symbols', 'Length matters more than odd symbols'],
    ['Accept at least 64 characters and spaces', 'Short maximum lengths', 'Passphrases are long and easy to remember'],
    ['No composition rules', 'Must contain a capital, a number and a symbol', 'Rules lead to predictable patterns'],
    ['No periodic changes', 'Change every 90 days', 'Forced changes lead to small, guessable edits'],
    ['Change only on evidence of compromise', 'Change on a timer', 'Change when it matters'],
    ['Blocklist of common and leaked passwords', 'Nothing', 'Attackers try these first'],
    ['Allow paste and password managers', 'Block paste', 'Managers make long unique passwords easy'],
    ['No hints and no security questions', 'Mother’s maiden name', 'Answers are easy to find or guess']])}
<p>Two of them deserve an explanation. The first is the difference between 15 and 8. If the password is the only proof, it needs at least 15 characters. If a second proof is demanded as well, 8 are enough, since an attacker cannot do much with the password alone.</p>
<p>The second is pasting. In the past many pages forbade inserting a password from the clipboard. It felt safer. But it punished exactly those who do everything right, namely the people with a password manager, a program that remembers a different long password for each page. Allow pasting, and more people will use long passwords.</p>
<h3>The rules as a program</h3>
{run('policy')}
<p>Look at the four lines. &ldquo;Tr0ub4dor&3&rdquo; has a digit, a special character and a capital letter, and in the past it would have been praised. As the only proof it fails, because it has just 11 characters. Together with a second factor it is accepted. &ldquo;password123456&rdquo; is too short with 14 characters. And &ldquo;correct horse battery staple&rdquo;, four ordinary words with spaces, is accepted without objection.</p>
<p>There is a small gap in this program that you can find yourself. If somebody uses &ldquo;password123456&rdquo; together with a second factor, what happens then? Its length is sufficient, so the list is consulted, and there it is. Change the call and check it.</p>
''', kw=['NIST SP 800-63B-4', 'password length', '15 characters', 'composition rules', 'password expiry', 'blocklist', 'passphrase', 'password manager'])

K.lesson('attacks', 'How passwords get stolen', f'''
<h3>Five ways to a password</h3>
<p>In films somebody sits in front of a black screen and guesses the password on the third attempt. In reality nobody guesses. There are five ways, and each needs a different defence.</p>
<p>The first is called credential stuffing. Somewhere a small forum about gardening is broken into, and a list with a million e-mail addresses and passwords appears on the internet. A program tries out this list at banks, shops and mail providers. Most do not work. But many people use the same password in several places, and if it works for only one in a thousand, that is a thousand accounts. The gardener has not done anything wrong at the bank. They only took the same key for both doors.</p>
<p>The second is called password spraying. If you try a thousand passwords for one account, it is locked. So you do it the other way round. You take one single password, such as &ldquo;Summer2026!&rdquo;, and try it with ten thousand accounts, one attempt each. No account is locked, because none had more than one failed attempt. In a large company there is nearly always somebody with exactly this password.</p>
<p>The third is phishing. An e-mail says that your mailbox is full, and leads to a page that looks genuine. You type in your password, and it lands with the attacker. Here even the longest password does not help.</p>
<p>The fourth is a malicious program on your computer. It is called an infostealer and copies everything that the browser has saved: passwords, cookies, credit cards. This takes a few seconds. The spoils are sold in packages.</p>
<p>The fifth begins with a break-in at the provider itself. The attacker has the table with all the stored passwords, and can now try things out at home for as long as they want, without anybody locking anything. How much they find depends on how the provider stored them. This is the subject of the next lesson.</p>
{risk('One reused password can unlock email, cloud storage and work accounts at once. In 2024, attackers used passwords stolen by infostealer malware to sign in to customer accounts of the data platform Snowflake that had no MFA, and took data from about 165 companies.')}
<h3>Old spoils do not go bad</h3>
{case('Snowflake customer accounts', 'April to June 2024',
      '<p>A criminal group signed in to Snowflake accounts of many companies, including Ticketmaster and AT&amp;T, with usernames and passwords stolen earlier by infostealer malware, some years old. The accounts had no multi factor authentication. Mandiant reported about 165 affected organisations.</p>',
      'Stolen passwords stay useful for years. Require MFA everywhere, find old accounts and rotate passwords found in leak data. Snowflake later made MFA the default for new accounts.')}
<p>Three details of this case deserve your attention. The passwords were sometimes years old, and they still worked, because nobody had changed them. Nobody broke into Snowflake itself: the keys of the customers had been stolen. And one single measure, a second factor, would have stopped it completely.</p>
<p>In retrospect the rule of not changing passwords without a reason seems strange here. But read it to the end: change them if there is evidence that they have been stolen. For this you have to look for this evidence actively, for example in collections of stolen data. The rule does not say &ldquo;never change&rdquo;. It says &ldquo;change when it matters&rdquo;.</p>
<h3>How to recognise it</h3>
{detect([
    ['Many failed logins for many users from one place', 'IdP sign in logs', 'Spraying: block the source, check for any success'],
    ['Successful logins with known leaked pairs', 'IdP plus leaked credential checks', 'Stuffing: force a reset, require MFA'],
    ['A login from a new country seconds after another', 'Sign in risk signals', 'Step up to strong MFA, check the device'],
    ['Many logins with the same password across accounts', 'Spray detection in the IdP', 'Lock the pattern, alert the SOC']])}
<p>Compare the first and the last line. If you only look at individual accounts, you see nothing with spraying: one failed attempt, that happens to everybody. Only when you look at all accounts together does the pattern become visible: ten thousand accounts, one failed attempt each, all within an hour and from the same place. For defence you often have to take a step back in order to see the picture.</p>
''', kw=['credential stuffing', 'password spraying', 'phishing', 'infostealer', 'offline cracking', 'Snowflake 2024', 'password reuse'])

K.lesson('storage', 'Storing passwords safely', f'''
<h3>The list in the drawer</h3>
<p>A hotel notes down the numbers of all the safes in the rooms, in case a guest forgets theirs. The list is in a drawer at reception. As long as nobody opens the drawer, all is well. If somebody opens it, all safes are open.</p>
<p>A website that stores the passwords of its users has such a drawer. The first rule is therefore: do not write down the numbers at all. But then how can you check whether somebody typed in the right one?</p>
<p>This is where the fingerprint helps. You store the hash of the password. At the next login you calculate the hash of what was typed and compare. If they agree, it was the right one. From the hash nobody can calculate backwards.</p>
<h3>Why this alone is not enough</h3>
<p>Imagine that you steal a table with a million hashes. Calculating backwards does not work. But you can calculate forwards. You take a list of the ten million most frequent passwords, calculate the hash for each and compare. This takes a graphics card less than a second. After that you know the password of everybody whose choice was on the list.</p>
<p>It gets even worse. If two people have the same password, they have the same hash. You see at a glance that 4,000 people have the same one, and it will not be a good one. And somebody has already done the calculating work for all common passwords in advance and offers the finished table for download.</p>
<p>Against this there are two ingredients.</p>
<p>The first is salt. For each person the server rolls the dice and gets a random sequence, and mixes it with the password before calculating. The salt is stored openly next to the hash. It is not a secret. But it makes sure that the same password gives a different hash for each person. The finished table is worthless, and each account has to be attacked separately.</p>
<p>The second is slowness. In place of a fast function you take one that deliberately needs a lot of time or a lot of memory. If checking a password takes a tenth of a second, no user notices. For the attacker who wants to try out ten million passwords for each of a million people, the tenth of a second turns into thousands of years.</p>
<h3>Which function to take</h3>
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
<p>In the program the function is called PBKDF2, and it repeats its calculation 600,000 times. Look at the first line of the output. Everything needed for checking is stored there, separated by dollar signs: the name of the method, the number of repetitions, the salt and the hash. That is practical, because in five years you may want 1,200,000 repetitions. Old entries keep their number, and new ones get the new one.</p>
<p>The last two lines compare. With the right password it matches. &ldquo;stable&rdquo; in place of &ldquo;staple&rdquo;, a single letter, and nothing matches.</p>
<p>Today Argon2id is recommended first. It needs not only time but also memory, at least 19 mebibytes per attempt according to OWASP. This hits attackers especially hard. A graphics card has thousands of small calculating units but not 19 mebibytes of memory for each of them. If Argon2id is not available, scrypt or bcrypt are good. PBKDF2 is the choice when a regulation requires officially approved methods.</p>
{see('ethical-hacking', 'eh-creds', 'Password storage and credential defence', 'Argon2id settings, secrets vaults and protecting logins on computers in more depth.')}
<p>Do not build this yourself. Every language has a library that does the salt, the comparison and the format correctly. In your program you should see only two calls: one that makes a hash when registering, and one that checks it when logging in.</p>
''', kw=['password hashing', 'salt', 'Argon2id', 'scrypt', 'bcrypt', 'PBKDF2', '600000 iterations', 'OWASP Password Storage'])

K.lesson('breached', 'Checking for leaked passwords without sending them', f'''
<h3>Asking without telling</h3>
<p>You want to find out whether a certain book is in the library. But you do not want anyone to know which one. What do you do? You say: &ldquo;Please bring me all books whose title begins with &rsquo;Se&rsquo;.&rdquo; The librarian comes with a trolley of three hundred books. You look through them on your own and see whether yours is among them. The librarian knows only that you are interested in one of three hundred.</p>
<p>A website has the same problem. When somebody chooses a new password, it wants to check whether it has already appeared in a leak. There is a service for this, Have I Been Pwned, founded by Troy Hunt, with hundreds of millions of stolen passwords. But of course you may not send it the password of your user.</p>
<p>The solution is the trolley of books. The website calculates the SHA-1 hash of the password, 40 characters long, and sends only the first five. The service replies with all endings that begin with these five. The website compares by itself.</p>
{viz('ztpwned')}
<p>In the animation &ldquo;password123&rdquo; becomes CBFDAC6008F9CAB4…. Only CBFDA leaves the house. With five characters of 16 possibilities each there are 16<sup>5</sup> = 1,048,576 different beginnings, and hundreds of stolen passwords belong to each one. The service cannot know which was meant. The website finds the ending in the list and refuses the password.</p>
<p>Now type in a long sentence of your own. Five characters are sent again, a list comes back again, and this time there is no match.</p>
<p>This method is called k-anonymity. The k stands for the number of others among whom you can hide. It is a beautiful example of the fact that security and privacy do not have to contradict each other.</p>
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
<p>In the output you see the division: what is sent and what stays here. Perhaps you are wondering why SHA-1 is used here, which was described as outdated in the chapter on cryptography. Here it does not have to protect anything. It only serves to sort passwords into drawers. Its weakness, that two different inputs with the same result can be constructed, does no harm here.</p>
<p>When should you check? When a password is newly chosen, and ideally at every login too, since at that moment the website has the password in front of it for a second. A password that was good yesterday may have appeared in a leak this morning.</p>
''', kw=['Have I Been Pwned', 'k-anonymity', 'range API', 'SHA-1 prefix', 'leaked password check', 'blocklist'])

K.lesson('defend', 'Defending the login page', f'''
<h3>A door with a doorman</h3>
<p>So far we have talked about the password. Now it is about the door at which it is presented. Even a good password is no use if somebody is allowed to try it out ten million times without being disturbed.</p>
<p>The simplest measure is a brake. After five wrong attempts one has to wait for a few seconds, after ten for a minute. A person who mistypes hardly notices it. A program that wants to try out a million has to give up. NIST draws an upper limit: after 100 failed attempts in a row at the latest, something stronger must happen.</p>
<p>Be careful with a complete lock. If an account is locked after five attempts, then anyone can lock out anyone else, simply by typing in the wrong password five times for their name. On the morning of an election or an examination this would be a cheap way of doing harm. So brake rather than lock, and count not only per account but also per source.</p>
{controls([
    ['Rate limits and throttling', 'Slows guessing and spraying', 'IdP or login service, per account and per source'],
    ['Generic error messages', 'Does not reveal which usernames exist', 'Login and reset pages'],
    ['Leaked password checks', 'Blocks known bad passwords at set and at login', 'Password change flow, IdP'],
    ['Risk based step up', 'Asks for more proof when something looks unusual', 'Conditional access in the IdP'],
    ['Bot protection', 'Slows automated stuffing', 'Edge or WAF in front of the login page'],
    ['MFA or passkeys', 'A stolen password alone is not enough', 'Every account, admins first']])}
<h3>Say as little as necessary</h3>
<p>&ldquo;This user does not exist&rdquo; is friendly and wrong. An attacker can use it to find out which of a million e-mail addresses have an account with you. For a page about a certain illness, this information alone would be a serious betrayal. So always give the same answer: &ldquo;The name or the password is not correct.&rdquo;</p>
<p>Remember the page for forgotten passwords too. There it should say: &ldquo;If there is an account with this address, we have sent you a message.&rdquo; And the answer must take the same time in both cases. If it takes a tenth of a second for unknown names, and half a second for known ones because the slow hash is calculated there, then the time gives away what the text conceals.</p>
{versus('Old rules against NIST SP 800-63B-4', ['Topic', 'Old', 'New'], [
    ['Length', '8 with symbols', '15 alone, 8 with MFA'],
    ['Expiry', 'Every 90 days', 'Only when compromised'],
    ['Paste', 'Blocked', 'Allowed for password managers'],
    ['Security questions', 'Common', 'Not allowed']],
    'Long, unique, checked against leaks, stored with a slow salted hash, and backed by MFA.')}
<h3>The honest conclusion</h3>
<p>With everything in this chapter you can make passwords as good as they can be. And still the basic problem remains: a password is a secret that has to be told to another in order to use it. Whoever can bring you to say it in the wrong place has it. No length protects against this. So the next chapters look for proofs that do not have to be told to anybody.</p>
''', kw=['rate limiting', '100 failed attempts', 'throttling', 'generic errors', 'bot protection', 'risk based authentication'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Begin with yourself</h3>
<p>Before you explain anything to others, spend an evening on your own accounts. Install a password manager. Give it a long sentence as its main password that you have never used anywhere else. Then change the passwords of the five most important accounts, beginning with your e-mail. Why e-mail first? Because every other page sends its link for a new password there. Whoever has your mailbox has everything.</p>
<p>After that you will understand the people for whom you are building something. You will notice which page refuses pasting and which one cuts off a password after 16 characters without saying so. These experiences make you a better developer.</p>
{ladder(
    '<p>Long, unique passwords in a password manager. Never reuse.</p>',
    '<p>The SP 800-63B-4 rules, stuffing and spraying, salts and slow hashes.</p>',
    '<p>Argon2id settings, k-anonymity checks, rate limits, risk based step up.</p>',
    '<p>Cost tuning, leaked credential programmes, passwordless strategy, measuring account takeover.</p>')}
<p>A wrong belief: a password manager puts all the eggs into one basket, so it is dangerous. It is one basket, that is true. But the alternative is not many good baskets. The alternative is the same egg in fifty bad ones. A manager makes it possible to have a different long password for each page, and if one is stolen, the other forty-nine are safe.</p>
{grow('Use a password manager.', 'Build a NIST style check.', 'Run credential defence for a company.')}
''', kw=['beginner', 'expert', 'password manager', 'passwordless'])

K.lesson('recap', 'Chapter summary', f'''
<p>Length is worth more than special characters, and forced changes make passwords worse. NIST demands 15 characters if the password is the only proof and 8 with a second one, together with a comparison against known leaks. Passwords are lost through reuse, spraying, phishing, malicious programs and stolen databases. They are stored with salt and a deliberately slow function such as Argon2id. With k-anonymity you can ask about leaks without revealing the password. The login page brakes, gives nothing away, and demands a second proof.</p>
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
