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
{talk('Before an account can be trusted, someone has to check that the person is real and is who they say. This is called identity proofing. A bank checks your passport before opening an account. A company checks your documents during hiring before giving you a laptop. Online, it may mean photographing an ID card, taking a selfie that is compared with the photo, and checking the details with a trusted record. NIST SP 800-63A-4, published in July 2025, sets three identity assurance levels, called IAL1, IAL2 and IAL3.')}
{wwh('Checking that a person exists and is the person they claim, before giving them an account.',
     'Every later check is only as good as this first one. A fake identity with a perfect passkey is still fake.',
     'Collect evidence, check the evidence is real, then check that it belongs to the person in front of you.')}
{table(['Level', 'What it means', 'Example'], [
    ['IAL1', 'Supports that the claimed identity exists in the real world. Lower risk', 'Signing up for a library service'],
    ['IAL2', 'More evidence and stronger validation and verification. Remote or in person', 'Opening a bank account online'],
    ['IAL3', 'On site and attended by a trained representative, with at least one biometric collected', 'Issuing a government smart card']])}
{scene('the school ID card', '<p>On the first day, the school checks your birth certificate with a parent present, then prints your ID card. After that, the guard just looks at the card. If the first check was sloppy, the card is worthless, however shiny it is.</p>')}
''', kw=['identity proofing', 'IAL1', 'IAL2', 'IAL3', 'NIST SP 800-63A-4', 'evidence', 'validation', 'verification', 'KYC'])

K.lesson('remote', 'Remote proofing and deepfakes', f'''
{talk('Remote proofing is convenient, but it is now a target for forged documents and deepfake selfies. Criminals may even skip the camera and feed a fake video stream directly into the app, which is called an injection attack. NIST SP 800-63A-4 added requirements for fraud management, for detecting digital injection and forged media, and for exceptions handled by trusted referees, who are trained staff who help people who cannot use the normal path. Good systems check liveness, look at the device and camera signals, compare the document with issuer records, and send risky cases to a person.')}
{table(['Defence', 'What it checks'], [
    ['Document validation', 'Security features, issuer records, or the chip in an ePassport'],
    ['Liveness and presentation attack detection', 'A real face, not a photo, mask or screen'],
    ['Injection detection', 'The camera stream really comes from a camera'],
    ['Fraud signals', 'Device, phone number age, many sign ups from one place'],
    ['Trusted referee', 'A trained person for people who cannot use the normal path']])}
{note('Never let a single selfie match be the only gate for a high risk account.', 'warn')}
''', kw=['remote identity proofing', 'deepfake', 'injection attack', 'liveness', 'presentation attack detection', 'trusted referee', 'fraud management'])

K.lesson('recovery', 'Account recovery: the other door', f'''
{talk('Recovery is how you get back in after losing your phone or security key. It is also the door attackers love, because it skips the strong sign in. The best recovery is not needing it: NIST advises keeping at least two authenticators, such as a phone passkey and a spare security key. When recovery is needed, NIST SP 800-63B-4 section 4.2 describes options such as saved recovery codes that you print and keep, and issued recovery codes sent to a verified address. For higher levels, the person may need to go through identity proofing again. After any recovery, tell the person on every channel you have, so they notice if it was not them.')}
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
''', kw=['account recovery', 'recovery codes', 'saved recovery codes', 'issued recovery codes', 'backup authenticator', 'reproofing', 'notification'])

K.lesson('helpdesk', 'The help desk call', f'''
{talk('Many of the biggest recent breaches started with a phone call. In September 2023, criminals found an MGM Resorts employee on LinkedIn, called the IT help desk pretending to be that person, and got access reset. The attack shut down hotel and casino systems for days, and MGM told the US Securities and Exchange Commission the impact was about 100 million dollars. In July 2025, Clorox sued its help desk provider Cognizant, saying agents had reset passwords and MFA for a caller without checking who they were. The animation shows how the verification method decides whether such a call works.')}
{viz('ztrecover')}
{run('score')}
{case('MGM Resorts', 'September 2023', 'A short call to the help desk, using details from LinkedIn, led to a reset and then ransomware.', 'Never reset on knowledge questions alone. Call back on the number in the HR record, or verify on video with an ID and a manager.')}
{case('Clorox and Cognizant', 'Lawsuit filed July 2025', 'Clorox said help desk agents reset credentials for an attacker who simply asked.', 'Write the verification steps into the contract and audit calls. The help desk is part of your identity system.')}
''', kw=['help desk social engineering', 'MGM Resorts 2023', 'Clorox', 'Cognizant', 'Scattered Spider', 'call back verification', 'video verification'])

K.lesson('design', 'Designing proofing and recovery for zero trust', f'''
{talk('In a zero trust plan, proofing and recovery follow the same rule as everything else: never trust a claim just because it sounds right. Bind strong authenticators at onboarding, ideally two of them. Make the recovery path at least as strong as normal sign in. For admins, require a person to verify the caller with a second person approving. After recovery, end all old sessions, alert the user and security team, and watch the account closely for a few days.')}
{table(['Do', 'Avoid'], [
    ['Two or more passkeys or keys per person', 'A single phone as the only factor'],
    ['Call back on a number from the HR system', 'Trusting the number the caller gives'],
    ['Video check with ID plus manager approval for admins', 'Questions anyone can find on LinkedIn'],
    ['Single use recovery codes stored as hashes', 'Codes stored in plain text'],
    ['Notify on every channel after recovery', 'Silent resets'],
    ['End all sessions after recovery', 'Leaving old sessions alive']])}
{ladder(
    '<p>Proofing checks the person is real. Recovery is how you get back in.</p>',
    '<p>IAL levels, remote proofing defences, recovery codes.</p>',
    '<p>Help desk procedures, call back, risk scoring, notifications.</p>',
    '<p>Fraud programs, injection detection, contracts with help desk providers, recovery as strong as AAL.</p>')}
{grow('Explain the school ID card.', 'Write a safe help desk reset procedure.', 'Design proofing and recovery for a large company.')}
{see('cyber-security', 'cy-social', 'Social engineering', 'How pretexting and phone calls trick people.')}
''', kw=['zero trust recovery', 'onboarding', 'two authenticators', 'call back', 'manager approval', 'end sessions after recovery'])

K.lesson('recap', 'Chapter summary', f'''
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
