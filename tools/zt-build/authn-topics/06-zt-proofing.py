# Authentication 3.2: identity proofing and account recovery. Checked against NIST SP 800-63A-4 (Jul 2025: updated
# IAL1, IAL2 with more evidence and stronger validation, IAL3 on site attended by a trained CSP representative with at
# least one biometric, fraud management, digital injection and forged media detection, trusted referees and applicant
# references), NIST SP 800-63B-4 (Sec. 4.2 account recovery with saved recovery codes 4.2.1.1 and issued recovery codes
# 4.2.1.2, advice to keep at least two authenticators), the MGM Resorts incident (Sep 2023, help desk call, about
# 100 million dollars impact in its SEC filing) and Clorox v. Cognizant (lawsuit filed Jul 2025 over help desk resets).
# Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-proofing')
K = Kit()

K.code('score', r'''
# A help desk risk check before any password or passkey reset
def reset_risk(req):
    score = 0
    reasons = []
    if req["new_phone_number"]:
        score += 30; reasons.append("asks to change the phone number")
    if req["privileged"]:
        score += 30; reasons.append("admin account")
    if req["urgent"]:
        score += 15; reasons.append("pressure: urgent")
    if not req["callback_ok"]:
        score += 25; reasons.append("refused a call back on the HR number")
    action = "manager plus video ID check" if score >= 50 else "call back, then reset" if score >= 20 else "normal reset"
    return score, action, reasons

requests = {
    "lost phone, staff": {"new_phone_number": True, "privileged": False, "urgent": False, "callback_ok": True},
    "urgent admin caller": {"new_phone_number": True, "privileged": True, "urgent": True, "callback_ok": False},
}
for name, r in requests.items():
    s, a, why = reset_risk(r)
    print(f"{name}: score {s} -> {a}")
    print("   because:", ", ".join(why))
''')

K.lesson('what', 'Proving who someone is in the first place', f'''
<h3>The very first day</h3>
<p>On the first day at school the mother comes along and brings the birth certificate. The secretary compares the names, looks at the child and prints an identity card. From now on the guard at the gate only looks at the card. They never saw the birth certificate.</p>
<p>What if the secretary had not looked properly on this first day? Then a genuine card would now exist for a wrong person. The card is flawless, the stamp is right, the photograph matches. And everything that is based on it is wrong.</p>
{scene('the school ID card', '<p>On the first day, the school checks your birth certificate with a parent present, then prints your ID card. After that, the guard just looks at the card. If the first check was sloppy, the card is worthless, however shiny it is.</p>')}
<p>All the chapters up to now began with an account that already existed. The question here is a different one: how does an account come about, and how do we know that the right person stands behind it? This is called identity proofing. A bank that opens an account does it. A company that hires somebody does it. A public office that issues a document does it.</p>
{wwh('Checking that a person exists and is the person they claim, before giving them an account.',
     'Every later check is only as good as this first one. A fake identity with a perfect passkey is still fake.',
     'Collect evidence, check the evidence is real, then check that it belongs to the person in front of you.')}
<h3>Three steps and three levels</h3>
<p>Every such check consists of three steps. First, evidence is collected: a passport, a bill, an entry in a register. Second, it is examined whether the evidence is genuine. Is this really a passport, and is it still valid? Third, it is examined whether it belongs to the person who is showing it. These last two are often confused. A stolen passport is perfectly genuine. It only belongs to somebody else.</p>
<p>How thorough one has to be depends on what is at stake. NIST distinguishes three levels.</p>
{table(['Level', 'What it means', 'Example'], [
    ['IAL1', 'Supports that the claimed identity exists in the real world. Lower risk', 'Signing up for a library service'],
    ['IAL2', 'More evidence and stronger validation and verification. Remote or in person', 'Opening a bank account online'],
    ['IAL3', 'On site and attended by a trained representative, with at least one biometric collected', 'Issuing a government smart card']])}
<p>For a library card it is enough that a person with this name probably exists. For a bank account more is required, since false accounts are used to move stolen money around. And for the badge that opens a power station the person has to come in person, and somebody with training looks at them.</p>
<p>Take care not to ask for more than you need. If a forum about recipes asks for a passport, it collects data that somebody will one day steal. Every copy of a passport in your database is a risk. The best protection is not to have it.</p>
''', kw=['identity proofing', 'IAL1', 'IAL2', 'IAL3', 'NIST SP 800-63A-4', 'evidence', 'validation', 'verification', 'KYC'])

K.lesson('remote', 'Remote proofing and deepfakes', f'''
<h3>A face made of numbers</h3>
<p>Today you can open a bank account from your sofa. You photograph your passport, hold the phone in front of your face and turn your head. A program compares the two pictures. This takes three minutes, and nobody has to travel anywhere.</p>
<p>For fraudsters this is an invitation. In the past they held a photograph in front of the camera. Then one had to blink, so that a photograph no longer worked. So they played a video. Then one had to turn the head in a direction chosen at random. Today a program produces a face from a single picture on social media that blinks, turns its head and speaks, all at the moment when it is asked to. This is called a deepfake.</p>
<p>And there is an even more elegant way. The fraudster does not hold anything in front of the camera. They tell the app that their program is the camera and feed the false film directly into it. No reflection, no edge of a screen, nothing that a camera could see. This is called an injection attack.</p>
<h3>Several small hurdles</h3>
<p>There is no single test that is always right. So several are combined, and each catches a part.</p>
{table(['Defence', 'What it checks'], [
    ['Document validation', 'Security features, issuer records, or the chip in an ePassport'],
    ['Liveness and presentation attack detection', 'A real face, not a photo, mask or screen'],
    ['Injection detection', 'The camera stream really comes from a camera'],
    ['Fraud signals', 'Device, phone number age, many sign ups from one place'],
    ['Trusted referee', 'A trained person for people who cannot use the normal path']])}
<p>The strongest among them is the chip. Modern passports contain a tiny radio chip with your data and your photograph, signed by the issuing country. A phone can read it. You know from the chapter on cryptography what a signature means: nobody except the country can make it. With this the forged document is practically out of the question. What remains is the question whether the person in front of the camera is the one in the picture.</p>
<p>Also look at what is happening around it. Is this the fourth new account from the same device today? Has the telephone number existed for only two days? Does the phone claim to be in Pune while its connection comes from somewhere else? A single one of these signs means nothing. Three of them together are a reason to have a person look at it.</p>
{note('Never let a single selfie match be the only gate for a high risk account.', 'warn')}
<h3>People who do not fit into the scheme</h3>
<p>Not everybody has a passport. Not everybody has a phone with a camera. Some people have a face that the program does not recognise, because of a scar, a disability or because the program was trained mainly with other faces. If your only way is the automatic one, you shut these people out.</p>
<p>That is why the standard demands a trusted referee: a trained person who can decide in special cases, by video, on the telephone or on site. This is not a gap in the system but a part of it. Make sure, however, that this path is not easier for fraudsters than the normal one. Otherwise all of them will suddenly be special cases.</p>
''', kw=['remote identity proofing', 'deepfake', 'injection attack', 'liveness', 'presentation attack detection', 'trusted referee', 'fraud management'])

K.lesson('recovery', 'Account recovery: the other door', f'''
<h3>The spare key under the flowerpot</h3>
<p>You have a new door with three locks. And because you are forgetful, there is a key under the flowerpot. Anyone who thinks for a moment looks under the flowerpot and leaves the three locks in peace.</p>
<p>&ldquo;Forgotten your password?&rdquo; is the flowerpot. Every account has such a second way, and it has to exist, because people lose phones and forget things. But if this second way consists of a message to an old e-mail address, then your account is as secure as this e-mail address and not as secure as your passkey.</p>
<h3>The best recovery is the one that nobody needs</h3>
<p>The most effective advice sounds almost too simple: have two keys. A passkey on the phone and a security key in the drawer. If the phone falls into the water, you take the other one, log in quite normally and register the new phone. No help desk, no e-mail, no gap.</p>
<p>Ask people about it at a good moment. Not &ldquo;please register a second factor&rdquo; in a hurry, but once, calmly: &ldquo;What will you do if you lose this phone? Let us set up something for that now.&rdquo;</p>
<p>If that is not enough, there are recovery codes. You get a few of them when you set up the account, print them out and put them in the folder with your certificates. Each one is valid once.</p>
{poly('codes', 'Store recovery codes as hashes and use each once', py=r"""
import hashlib

def h(code):
    return hashlib.sha256(code.encode()).hexdigest()

codes = ["7KQ2-9MZD", "P4TX-B8WN", "R6YH-3CJF"]       # shown to the person once, then forgotten by the server
stored = {h(c) for c in codes}

def use(code):
    key = h(code.strip().upper())
    if key in stored:
        stored.remove(key)
        return "accepted, " + str(len(stored)) + " left"
    return "rejected"

print("p4tx-b8wn ->", use("p4tx-b8wn"))
print("P4TX-B8WN again ->", use("P4TX-B8WN"))
print("1111-2222 ->", use("1111-2222"))
print("stored values look like:", h(codes[0])[:16] + "...")
""", js=r"""
async function h(code) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(code));
  return Array.from(new Uint8Array(d), b => b.toString(16).padStart(2, "0")).join("");
}

async function main() {
  const codes = ["7KQ2-9MZD", "P4TX-B8WN", "R6YH-3CJF"];
  const stored = new Set(await Promise.all(codes.map(h)));

  async function use(code) {
    const key = await h(code.trim().toUpperCase());
    if (stored.has(key)) {
      stored.delete(key);
      return "accepted, " + stored.size + " left";
    }
    return "rejected";
  }

  console.log("p4tx-b8wn ->", await use("p4tx-b8wn"));
  console.log("P4TX-B8WN again ->", await use("P4TX-B8WN"));
  console.log("1111-2222 ->", await use("1111-2222"));
  console.log("stored values look like:", (await h(codes[0])).slice(0, 16) + "...");
}
main();
""", ts=r"""
async function h(code: string): Promise<string> {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(code));
  return Array.from(new Uint8Array(d), b => b.toString(16).padStart(2, "0")).join("");
}

async function main(): Promise<void> {
  const codes: string[] = ["7KQ2-9MZD", "P4TX-B8WN", "R6YH-3CJF"];
  const stored = new Set<string>(await Promise.all(codes.map(h)));

  async function use(code: string): Promise<string> {
    const key = await h(code.trim().toUpperCase());
    if (stored.has(key)) {
      stored.delete(key);
      return "accepted, " + stored.size + " left";
    }
    return "rejected";
  }

  console.log("p4tx-b8wn ->", await use("p4tx-b8wn"));
  console.log("P4TX-B8WN again ->", await use("P4TX-B8WN"));
  console.log("1111-2222 ->", await use("1111-2222"));
  console.log("stored values look like:", (await h(codes[0])).slice(0, 16) + "...");
}
main();
""")}
<p>The program shows how a server handles such codes. It does not store the codes themselves but only their hashes, just as with passwords. The first code is accepted, even in small letters, because people type like that. The same code a second time is rejected, for it has been used up. And at the end you see what is in the database: a sequence from which nobody can get the code.</p>
<p>Perhaps you remember that a fast hash is not enough for passwords. Why is it all right here? Because the codes were rolled with the dice. Nobody chooses &ldquo;Bruno1&rdquo;. With 8 characters from 32 possibilities there are 32<sup>8</sup>, more than a thousand billion codes. For a real system take longer ones, though, and brake here too after a few wrong attempts.</p>
<h3>Say what has happened</h3>
<p>After every recovery inform the person, on all the channels that you have. &ldquo;Your access was reset at 14:20. If this was not you, press here.&rdquo; The genuine owner is pleased or shrugs. The victim of an attack has a chance to react within minutes and not weeks later.</p>
<p>And let a little time pass before great things are possible. If somebody recovers an account and wants to transfer all the money ten minutes later, this is rarely a coincidence. Many banks therefore lower the limits for a day after a recovery. This hardly bothers an honest customer, and for a thief it ruins the plan.</p>
''', kw=['account recovery', 'recovery codes', 'saved recovery codes', 'issued recovery codes', 'backup authenticator', 'reproofing', 'notification'])

K.lesson('helpdesk', 'The help desk call', f'''
<h3>A friendly voice on the telephone</h3>
<p>The people at a help desk have a job that consists of helping. They are measured by how quickly they help and by how satisfied the callers are. Then somebody calls, is in despair, is in a hurry, knows the name of the boss, and asks for help. What should a good person do?</p>
{viz('ztrecover')}
<p>In the animation the caller says that their phone is broken and that the board meeting begins in ten minutes. The help desk asks for the date of birth and the staff number. The impostor has both, from LinkedIn and an old data leak, and answers immediately. The agent resets everything. No program was attacked. Two people had a friendly conversation.</p>
<p>Now change the check to a call back to the number that is stored in the personnel system. The impostor cannot answer this call, since the phone of the real person rings. With the third suggestion the real employee calls and is checked by video. It takes longer, and it works. This is important: a good procedure must not only stop the wrong ones but also let the right ones through.</p>
{case('MGM Resorts', 'September 2023', 'A short call to the help desk, using details from LinkedIn, led to a reset and then ransomware.', 'Never reset on knowledge questions alone. Call back on the number in the HR record, or verify on video with an ID and a manager.')}
<p>One hundred million dollars, and the beginning was a telephone call. The knowledge needed for it was in a public profile.</p>
{case('Clorox and Cognizant', 'Lawsuit filed July 2025', 'Clorox said help desk agents reset credentials for an attacker who simply asked.', 'Write the verification steps into the contract and audit calls. The help desk is part of your identity system.')}
<p>The second case raises a different question: who is responsible? The help desk was run by another company. For the attacker it does not matter whose name is on the wage slip. A reset is a reset. If you hand over a part of your identity system to somebody else, then the rules must be in the contract, and you must check whether they are kept. Call yourself once a month and try to get a reset without proof.</p>
<h3>Take the decision away from people</h3>
{run('score')}
<p>The program collects signs. In the first case somebody wants to give a new telephone number, 30 points. The call back works. The result is: call back, then reset. In the second it is an administrator, with a new number, in a hurry, and they refuse the call back. 30 + 30 + 15 + 25 make 100. The answer is: manager plus video check.</p>
<p>The greatest benefit of such a table is not the calculation. It protects the employee. They no longer have to say &ldquo;I do not believe you&rdquo; to somebody. They can say: &ldquo;I would love to help you. The system demands a call back, I will ring you in one minute.&rdquo; And a manager in a hurry who shouts at them does not change anything about it. Make it clear in public that nobody gets into trouble for following the procedure, not even if it was the chief executive who had to wait.</p>
''', kw=['help desk social engineering', 'MGM Resorts 2023', 'Clorox', 'Cognizant', 'Scattered Spider', 'call back verification', 'video verification'])

K.lesson('design', 'Designing proofing and recovery for zero trust', f'''
<h3>Think of the whole path</h3>
<p>Let us put it all together, by means of a new employee named Meera.</p>
<p>Before her first day Meera shows her passport by video, and the chip is read. On the first morning she gets her laptop from a person who compares her face with the photograph. In front of this person she registers a passkey on her phone and a security key for the drawer. Now three things are connected: the real person, the account and two strong keys. This moment is the most valuable in the entire life of the account. Never again will it be so easy to be sure.</p>
<p>Half a year later Meera loses her phone in the train. In the evening she takes the security key out of the drawer, logs in, removes the lost phone and registers the new one. The company only learns of it from a line in the log. Nobody had to call anybody.</p>
<p>A year later everything happens at the same time: the bag with the phone and the security key is stolen. Now she calls. The help desk calls her back on the private number that is in the personnel file, starts a video call, and her manager confirms that it is really her. All old sessions are ended, and all old keys are deleted. The new access can do only the essentials for a day. It takes forty minutes and is annoying. It happens once in a career.</p>
{table(['Do', 'Avoid'], [
    ['Two or more passkeys or keys per person', 'A single phone as the only factor'],
    ['Call back on a number from the HR system', 'Trusting the number the caller gives'],
    ['Video check with ID plus manager approval for admins', 'Questions anyone can find on LinkedIn'],
    ['Single use recovery codes stored as hashes', 'Codes stored in plain text'],
    ['Notify on every channel after recovery', 'Silent resets'],
    ['End all sessions after recovery', 'Leaving old sessions alive']])}
<h3>The rule behind it</h3>
<p>Everything in this chapter can be summed up in one sentence: the way back in must be at least as strong as the normal way in. If you demand a passkey for the login and are satisfied with an SMS for the recovery, then your protection is an SMS.</p>
<p>Go through this for your own accounts. Click on &ldquo;Forgotten password&rdquo; at your e-mail provider, only to look. Which ways does it offer? Is there still a telephone number that you gave up five years ago, and which belongs to somebody else today?</p>
{ladder(
    '<p>Proofing checks the person is real. Recovery is how you get back in.</p>',
    '<p>IAL levels, remote proofing defences, recovery codes.</p>',
    '<p>Help desk procedures, call back, risk scoring, notifications.</p>',
    '<p>Fraud programs, injection detection, contracts with help desk providers, recovery as strong as AAL.</p>')}
<p>A wrong belief: security questions are a good addition. &ldquo;What was the name of your first pet?&rdquo; Your friends know it, and perhaps it is under a photograph on the internet. NIST no longer allows such questions. If a page forces you to use them, give it a random answer and store this in your password manager. Nobody checks whether your dog was really called x7Kp2.</p>
{grow('Explain the school ID card.', 'Write a safe help desk reset procedure.', 'Design proofing and recovery for a large company.')}
{see('cyber-security', 'cy-social', 'Social engineering', 'How pretexting and phone calls trick people.')}
''', kw=['zero trust recovery', 'onboarding', 'two authenticators', 'call back', 'manager approval', 'end sessions after recovery'])

K.lesson('recap', 'Chapter summary', f'''
<p>Before an account can be trusted, somebody has to check who stands behind it: is the evidence genuine, and does it belong to this person. Remote checks have to deal with deepfakes and injected films, so several hurdles and trained people are needed. Recovery is the second door of every account. Two keys per person make it nearly superfluous, and printed codes are valid once and are stored as hashes. Help desks need a fixed procedure with a call back or a video, so that no friendly voice gets through. After every recovery everybody is informed, and all old sessions end.</p>
{recap([
    '<b>Proofing</b>: NIST SP 800-63A-4 IAL1, IAL2, IAL3 (on site, attended, biometric).',
    '<b>Remote risks</b>: forged documents, deepfakes, injection. Use liveness, injection detection, fraud checks, trusted referees.',
    '<b>Recovery</b>: keep two authenticators. Saved or issued recovery codes, reproofing for higher levels, notify after.',
    '<b>Help desk</b>: MGM 2023 and Clorox v. Cognizant 2025 show calls are an attack path.',
    '<b>Zero trust</b>: recovery as strong as sign in, end old sessions, watch the account.'],
    'Next section: OAuth 2.0 and OpenID Connect.')}
{files('Two tasks: one time recovery codes and a help desk decision.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Identity proofing means', ['Choosing a password', 'Checking a person is real and who they claim to be', 'Encrypting files', 'Blocking spam'], 1, 'Before the account.', 'Like a bank checking a passport.')
K.quiz('e', 'Why do attackers like account recovery?', ['It is fun', 'It can skip the strong sign in', 'It is encrypted', 'It is slow'], 1, 'The other door.', 'Recovery must be as strong as sign in.')
K.quiz('e', 'Best way to need recovery less often?', ['One password', 'Keep at least two authenticators', 'Write passwords down', 'Turn off MFA'], 1, 'A spare.', 'NIST advises two or more.')
K.quiz('m', 'IAL3 in NIST SP 800-63A-4 needs', ['An email only', 'On site attended proofing with at least one biometric', 'A selfie', 'Nothing'], 1, 'Highest.', 'A trained representative is present.')
K.quiz('m', 'An injection attack in remote proofing is', ['SQL injection', 'Feeding a fake video stream instead of the real camera', 'A virus', 'Spam'], 1, 'Camera stream.', '800-63A-4 asks for injection detection.')
K.quiz('m', 'How should recovery codes be stored?', ['Plain text', 'As hashes, each usable once', 'In email', 'In cookies'], 1, 'Like passwords.', 'Remove each one after use.')
K.quiz('m', 'A trusted referee is', ['A sports judge', 'Trained staff who help people who cannot use the normal proofing path', 'An AI', 'A password'], 1, 'Exceptions.', 'Introduced in 800-63A-4.')
K.quiz('h', 'In the MGM 2023 breach, the first step was', ['A zero day', 'A phone call to the help desk using details from LinkedIn', 'Malware in email', 'A stolen laptop'], 1, 'Social engineering.', 'Call back and video checks would help.')
K.quiz('h', 'After a successful recovery you should', ['Do nothing', 'End all old sessions, notify the person on every channel and watch the account', 'Delete the account', 'Reset again'], 1, 'Clean up.', 'An attacker recovery should be noticed fast.')
K.quiz('h', 'Which help desk check is weakest?', ['Call back on HR number', 'Video with ID and manager approval', 'Asking for date of birth and employee ID', 'Existing passkey sign in'], 2, 'Public data.', 'Those details are easy to find.')
K.quiz('x', 'Interview: design an admin reset process for a 5000 person company.', ['Reset on request', 'Prefer self service with a second passkey. Otherwise call back on the HR number, video check with ID, second person approval, then end sessions, alert security and monitor', 'Email the new password', 'Use security questions'], 1, 'Layers.', 'Admin resets get the strongest path.')

K.calc('e', 'A person gets 10 recovery codes and has used 3. How many are left?', '7', 'Subtract.', ['10 codes.', 'Minus 3 used.', eq('7 left')], check=7)
K.calc('e', 'A help desk score adds 30 for a phone change, 30 for admin and 25 for refusing a call back. Total?', '85', 'Add.', ['30 + 30 = 60.', '+ 25.', eq('85')], check=85)
K.calc('m', 'A recovery code has 8 characters from 32 symbols. How many bits is that? (32 = 2 to the 5.)', '40', '5 bits each.', ['Each character is 5 bits.', '8 &times; 5.', eq('40 bits')], check=40)
K.calc('m', 'MGM reported about 100 million dollars impact. If the attack shut systems for 10 days, roughly how much per day in millions?', '10', 'Divide.', ['100 / 10.', 'Per day.', eq('10 million a day')], check=10)
K.calc('h', 'A help desk gets 2000 reset calls a month. 0.5 percent are attackers. How many attacker calls a month?', '10', 'Percent.', ['0.5 percent = 0.005.', '2000 &times; 0.005.', eq('10 calls')], check=10)
K.calc('h', 'A 40 bit code has 2 to the 40 values, about 1100 billion. With 10 tries allowed, the chance is 1 in how many billion?', '110', 'Divide by the tries.', ['2 to the 40 is about 1100 billion.', '1100 / 10.', eq('about 1 in 110 billion')], check=110)

K.assign('codes', 'e', 'One time recovery codes',
         '<p>Write <code>use(stored, code)</code>. stored is a set of SHA-256 hex hashes. Hash code (after strip and upper), and if it is in stored, remove it and return True. Otherwise return False.</p>',
         '''
import hashlib

def use(stored, code):
    # your code here
    pass
''', [('use({hashlib.sha256(b"AB12").hexdigest()}, " ab12 ")', True), ('use({hashlib.sha256(b"AB12").hexdigest()}, "ZZ99")', False), ('(lambda s: (use(s, "AB12"), use(s, "AB12")))({hashlib.sha256(b"AB12").hexdigest()})', (True, False))],
         '''
import hashlib

def use(stored, code):
    key = hashlib.sha256(code.strip().upper().encode()).hexdigest()
    if key in stored:
        stored.remove(key)
        return True
    return False
''', 'Hash, check, remove.', '<p>Removing the hash is what makes each code single use.</p>')
K.assign('desk', 'm', 'Help desk decision',
         '<p>Write <code>decide(admin, phone_change, callback_ok)</code>. Return "video and manager" if admin is True or callback_ok is False. Else return "call back" if phone_change is True. Else "self service".</p>',
         '''
def decide(admin, phone_change, callback_ok):
    # your code here
    pass
''', [('decide(True, False, True)', 'video and manager'), ('decide(False, True, True)', 'call back'), ('decide(False, False, True)', 'self service'), ('decide(False, True, False)', 'video and manager')],
         '''
def decide(admin, phone_change, callback_ok):
    if admin or not callback_ok:
        return "video and manager"
    if phone_change:
        return "call back"
    return "self service"
''', 'Check the strongest rule first.', '<p>Write these rules into help desk scripts and contracts.</p>')

K.must('Proofing', 'NIST SP 800-63A-4 (Jul 2025): IAL1, IAL2 (more evidence, stronger checks), IAL3 (on site, attended, at least one biometric).')
K.must('Remote risks', 'Forged documents, deepfakes, injection attacks. Liveness, injection detection, fraud management, trusted referees.')
K.must('Recovery', 'Keep two authenticators. 800-63B-4 Sec. 4.2: saved and issued recovery codes, reproofing for higher levels, notify after recovery.')
K.must('Help desk incidents', 'MGM Resorts (Sep 2023, call using LinkedIn details, about 100 million dollars). Clorox v. Cognizant (Jul 2025 lawsuit over resets).')
K.must('Zero trust recovery', 'Recovery as strong as sign in, call back on HR number, video plus manager for admins, end sessions, alert and monitor.')

T = K.topic(
    slug='zt-proofing', topic='zt-proofing', step=(3, 'Sessions and recovery', 'zt-a3', 'What happens after sign in, and how to get back in safely.', 'Authentication and passkeys'),
    title='Identity proofing and account recovery: IAL levels, deepfakes and the help desk', short='Proofing and recovery', badge='3.2', minutes=45,
    lead='How organisations check a person is real (NIST IAL1 to IAL3), how deepfakes and injection attacks target remote proofing, safe recovery codes, and why help desk calls caused some of the largest recent breaches.',
    desc='identity proofing, IAL1, IAL2, IAL3, NIST SP 800-63A-4, remote proofing, deepfake, injection attack, liveness, trusted referee, account recovery, recovery codes, help desk, MGM Resorts, Clorox, call back',
    summary='Identity proofing levels, remote proofing risks, recovery codes and help desk defence.',
    keywords=['identity proofing', 'IAL', 'account recovery', 'help desk', 'deepfake'],
    recap='<p>Check the person well once, keep a spare key, and make the way back in as strong as the way in.</p>',
    added='2026-12-07')
