# Authentication 2.2: passkeys. Checked against the FIDO Alliance passkey pages, W3C WebAuthn Level 3 (Recommendation
# 25 Aug 2026: conditional mediation, hybrid transport, related origin requests, signal methods), NIST SP 800-63B-4
# (Jul 2025: syncable authenticators allowed at AAL2, not AAL3), FIDO State of Passkeys (7 May 2026: about 5 billion
# passkeys, 90 percent awareness, 75 percent enabled, 68 percent of organisations deploying), FIDO Passkey Index
# (15 Oct 2026: 93 percent sign in success vs 78 percent for other MFA, 36 percent of sign ins, 27 seconds saved),
# and the FIDO Credential Exchange Format and Protocol (CXF, CXP). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std

chapter('zt-passkeys')
K = Kit()

K.code('choose', r'''
# Which sign in options should a site show this person right now?
def options(has_passkey, on_device_with_passkey, passkey_synced, needs_aal3):
    shown = []
    if has_passkey and on_device_with_passkey:
        shown.append("passkey in the autofill list")
    if has_passkey and not on_device_with_passkey:
        shown.append("use a phone nearby (QR code, hybrid)")
    if needs_aal3 and passkey_synced:
        shown.append("ask for a device bound security key")
    if not has_passkey:
        shown.append("password, then offer to create a passkey")
    return shown

people = [
    ("Ana on her own phone", (True, True, True, False)),
    ("Ana on a library PC", (True, False, True, False)),
    ("Admin with synced key", (True, True, True, True)),
    ("New user", (False, False, False, False)),
]
for name, args in people:
    print(name, "->", options(*args))
''')

K.lesson('what', 'What a passkey is', f'''
{talk('A passkey is simply a WebAuthn credential that is easy to use. Instead of typing a password, you unlock your phone or laptop with your face, fingerprint or screen PIN, and you are in. There is nothing to remember and nothing to type into a fake page. Behind the scenes it is the same key pair you met in the WebAuthn chapter: the private key stays protected on your device or in your password manager, and the website keeps only the public key. Apple, Google and Microsoft all support passkeys, and so do password managers such as 1Password, Bitwarden and Dashlane.')}
{wwh('A sign in key pair made for one website, unlocked with the same face, finger or PIN you use for your phone.',
     'No password to forget, reuse or leak. Fake sites cannot use it. Sign in is faster.',
     'Create it once on a site. Next time, pick it from the autofill list and unlock your device.')}
{scene('the house key and the bakery', '<p>A password is like telling the baker a secret word every morning. Anyone who overhears it can say it too. A passkey is like a key that only fits the bakery door. Even if someone builds a copy of the bakery down the road, your key will not turn in their lock, and it never leaves your pocket.</p>')}
{table(['Fact', 'Number', 'Source'], [
    ['Passkeys in use worldwide', 'About 5 billion', 'FIDO Alliance, State of Passkeys, 7 May 2026'],
    ['Consumers aware of passkeys', '90 percent', 'Same report'],
    ['Organisations deploying passkeys', '68 percent', 'Same report'],
    ['Sign in success with passkeys', '93 percent, against 78 percent for other MFA', 'FIDO Passkey Index, 15 Oct 2026'],
    ['Time saved per sign in', 'About 27 seconds', 'Same index']])}
''', kw=['passkey', 'what is a passkey', 'passwordless', 'FIDO', 'face unlock', 'fingerprint', 'screen lock PIN', 'password manager'])

K.lesson('kinds', 'Synced passkeys and device bound passkeys', f'''
{talk('There are two kinds. A synced passkey is backed up, end to end encrypted, to your Apple, Google or Microsoft account or your password manager, so it shows up on all your devices and survives a lost phone. A device bound passkey lives on one piece of hardware, such as a YubiKey or a phone that does not sync it, and can never be copied out. Synced passkeys are easier for everyday people. Device bound passkeys give the strongest proof that one physical object was present, which is why NIST SP 800-63B-4 allows synced passkeys at AAL2 but asks for non exportable keys at AAL3. The animation shows what happens to each kind in everyday moments.')}
{viz('ztpasskey')}
{versus('Synced passkey', 'Device bound passkey', [
    ['Where the private key is', 'Your platform account or password manager, encrypted end to end', 'One security key or device, never exported'],
    ['Lost phone', 'Still on your other devices', 'Gone, use your backup key'],
    ['BE and BS flags', 'Usually set', 'Not set'],
    ['NIST SP 800-63B-4', 'Allowed at AAL2', 'Needed for AAL3'],
    ['Best for', 'Customers and most staff', 'Admins, high risk roles, regulated work']])}
{note('Synced is only as safe as the account it syncs through. Protect that cloud account with a strong passkey or security key too.', 'warn')}
''', kw=['synced passkey', 'device bound passkey', 'multi device credential', 'single device credential', 'security key', 'YubiKey', 'AAL2', 'AAL3', 'backup eligible'])

K.lesson('ux', 'How people actually use passkeys', f'''
{talk('Three browser features make passkeys feel natural. Autofill, called conditional mediation in the standard, puts your passkey in the same drop down list as saved passwords, so people do not need to learn a new button. Hybrid sign in lets you use the passkey on your phone to sign in on a computer that is not yours: the computer shows a QR code, you scan it with the phone, and the phone and computer check they are close using Bluetooth before anything happens. Signal methods in WebAuthn Level 3 let a site tell the password manager that a passkey was deleted or a user name changed, so the list stays tidy. The program decides which options a site should show.')}
{run('choose')}
{flow('Hybrid sign in on a library computer', [
    ('Computer', 'Person', 'Shows a QR code for login.example'),
    ('Phone', 'Computer', 'Scans it, then checks the computer is physically close over Bluetooth'),
    ('Phone', 'Person', 'Unlock with face or fingerprint'),
    ('Phone', 'Computer', 'Signs the challenge for login.example through an encrypted tunnel'),
    ('Computer', 'Server', 'Sends the signed response. Nothing is stored on the library computer')])}
''', kw=['conditional mediation', 'autofill', 'hybrid transport', 'QR code', 'Bluetooth proximity', 'cross device sign in', 'signal API', 'signalUnknownCredential'])

K.lesson('code', 'Checking what kind of passkey you got', f'''
{talk('A server can read the BE flag, which says a passkey may sync, and decide what it is allowed to protect. A shop can accept both kinds. A bank admin console might allow only passkeys that cannot sync, or ask for a second check. The program below turns flags into a simple decision, the same in Python, JavaScript and TypeScript.')}
{poly('kind', 'Decide what a passkey is allowed to protect', py=r"""
def classify(flags, admin):
    up, uv, be = bool(flags & 0x01), bool(flags & 0x04), bool(flags & 0x08)
    if not (up and uv):
        return "refuse: user not verified"
    if be and admin:
        return "step up: admin needs a device bound key"
    return "allow: " + ("synced passkey" if be else "device bound passkey")

for flags, admin in [(0x1D, False), (0x1D, True), (0x05, True), (0x01, False)]:
    print(hex(flags), "admin" if admin else "user ", "->", classify(flags, admin))
""", js=r"""
function classify(flags, admin) {
  const up = (flags & 0x01) !== 0, uv = (flags & 0x04) !== 0, be = (flags & 0x08) !== 0;
  if (!(up && uv)) return "refuse: user not verified";
  if (be && admin) return "step up: admin needs a device bound key";
  return "allow: " + (be ? "synced passkey" : "device bound passkey");
}

for (const [flags, admin] of [[0x1d, false], [0x1d, true], [0x05, true], [0x01, false]]) {
  console.log("0x" + flags.toString(16), admin ? "admin" : "user ", "->", classify(flags, admin));
}
""", ts=r"""
function classify(flags: number, admin: boolean): string {
  const up = (flags & 0x01) !== 0, uv = (flags & 0x04) !== 0, be = (flags & 0x08) !== 0;
  if (!(up && uv)) return "refuse: user not verified";
  if (be && admin) return "step up: admin needs a device bound key";
  return "allow: " + (be ? "synced passkey" : "device bound passkey");
}

const cases: [number, boolean][] = [[0x1d, false], [0x1d, true], [0x05, true], [0x01, false]];
for (const [flags, admin] of cases) {
  console.log("0x" + flags.toString(16), admin ? "admin" : "user ", "->", classify(flags, admin));
}
""")}
''', kw=['BE flag', 'policy', 'admin', 'step up', 'classify passkey'])

K.lesson('rollout', 'Rolling out passkeys at a company or on a website', f'''
{talk('Start by offering a passkey right after a successful sign in, when people already trust the moment. Let everyone register more than one, such as a phone and a laptop, or a phone and a spare security key. Keep a safe recovery path, because a weak recovery path, such as an SMS reset, quietly becomes the easiest way in. Over time, measure how many sign ins use passkeys and, for staff, remove passwords from accounts that have two or more passkeys. Password managers can now move passkeys between each other through the FIDO Credential Exchange Format and Protocol, and Apple added passkey import and export based on it in iOS 26, so people are not locked to one vendor.')}
{deep('Enterprise tips', '<p>Use your identity provider (Microsoft Entra ID, Okta, Google Workspace, Ping and others) to issue passkeys. Allow only approved security key models for admins with attestation. Give help desks a strong identity check before they reset anything. Track the share of phishing resistant sign ins as a key metric.</p>')}
{risk('The attack moves to recovery. In several breaches, criminals called the help desk pretending to be staff and asked for a reset. A passkey rollout is only as strong as its recovery process, covered in the next step.')}
{ladder(
    '<p>A passkey is a key per site, unlocked with your face, finger or PIN.</p>',
    '<p>Synced and device bound kinds, autofill, hybrid QR sign in.</p>',
    '<p>Flags, policies per role, several passkeys per person, rollout metrics.</p>',
    '<p>AAL3 design, attestation allow lists, credential exchange, recovery that matches the strength of sign in.</p>')}
{grow('Explain a passkey to a grandparent.', 'Pick synced or device bound for a role.', 'Plan a company wide rollout.')}
{see('zero-trust', 'zt-proofing', 'Identity proofing and recovery', 'How to stop recovery from becoming the weak door.')}
''', kw=['passkey rollout', 'enrolment', 'recovery', 'Credential Exchange Protocol', 'CXP', 'CXF', 'password manager', 'help desk', 'metrics'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Passkey</b>: a WebAuthn credential unlocked with face, finger or PIN. About 5 billion in use (FIDO, May 2026).',
    '<b>Synced</b>: backed up end to end, survives lost devices, AAL2. <b>Device bound</b>: one hardware key, AAL3.',
    '<b>UX</b>: autofill (conditional mediation), hybrid QR sign in with a Bluetooth proximity check, signal methods.',
    '<b>Policy</b>: read UV and BE, step up admins to device bound keys.',
    '<b>Rollout</b>: offer after sign in, several passkeys per person, safe recovery, measure usage.'],
    'Authentication 3.1: sessions, cookies and tokens after sign in.')}
{files('Two tasks: choose the right passkey kind and count phishing resistant sign ins.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How do you usually unlock a passkey?', ['Type a long password', 'With face, fingerprint or the device PIN', 'With an SMS code', 'With an email link'], 1, 'Same as unlocking your phone.', 'The biometric never leaves the device.')
K.quiz('e', 'Why can a fake site not use your passkey?', ['It is too long', 'It only works for the real website it was made for', 'It expires daily', 'It is secret'], 1, 'Bound to the site.', 'The browser checks the domain.')
K.quiz('e', 'Which survives losing your phone more easily?', ['A device bound passkey', 'A synced passkey', 'Neither', 'An SMS code'], 1, 'Backed up.', 'It is on your other devices.')
K.quiz('m', 'Hybrid sign in uses', ['Email', 'A QR code plus a Bluetooth proximity check with your phone', 'A password', 'Wi-Fi only'], 1, 'Phone nearby.', 'Proximity stops remote relays.')
K.quiz('m', 'Conditional mediation means', ['Passkeys appear in the autofill list', 'A lawyer approves sign in', 'The site has no passwords', 'Nothing'], 0, 'Autofill.', 'People pick the passkey like a saved password.')
K.quiz('m', 'Under NIST SP 800-63B-4, synced passkeys are allowed at', ['AAL1 only', 'AAL2, not AAL3', 'AAL3 only', 'No level'], 1, 'Exportable keys.', 'AAL3 needs non exportable keys.')
K.quiz('m', 'A passkey response has the BE flag set. What does it suggest?', ['Broken', 'The credential is backup eligible, likely synced', 'Admin', 'Expired'], 1, 'Backup.', 'Device bound keys do not set it.')
K.quiz('h', 'After a passkey rollout, where do attackers usually turn?', ['Brute force', 'Account recovery and help desk resets', 'The passkey itself', 'DNS'], 1, 'The other door.', 'Recovery must be as strong as sign in.')
K.quiz('h', 'What do the FIDO CXF and CXP specifications do?', ['Replace WebAuthn', 'Let password managers move passkeys between each other securely', 'Send SMS', 'Track users'], 1, 'Exchange.', 'People are not locked to one vendor.')
K.quiz('h', 'The FIDO Passkey Index (Oct 2026) reported sign in success of', ['50 percent', '93 percent for passkeys against 78 percent for other MFA', '100 percent', '10 percent'], 1, 'Higher.', 'Fewer failures mean fewer help desk calls.')
K.quiz('x', 'Interview: should a bank force device bound passkeys for all customers?', ['Yes, always', 'Usually no. Synced passkeys meet AAL2 and are far easier for customers to keep. Device bound keys suit admins and high risk actions, with a step up check where needed', 'Never use passkeys', 'Use SMS'], 1, 'Match strength to risk.', 'Usability drives adoption.')

K.calc('e', 'Ana has passkeys on her phone and laptop for 6 sites. How many passkeys is that if each device has its own?', '12', 'Per device per site.', ['2 devices.', '&times; 6 sites.', eq('12 passkeys')], check=12)
K.calc('e', 'A passkey sign in saves about 27 seconds. How many minutes are saved by 100 sign ins?', '45', 'Seconds to minutes.', ['27 &times; 100 = 2700 seconds.', '2700 / 60.', eq('45 minutes')], check=27 * 100 / 60)
K.calc('m', 'Out of 1000 sign in tries, how many more succeed with passkeys at 93 percent than with other MFA at 78 percent?', '150', 'Difference.', ['930 succeed with passkeys.', '780 with other MFA.', eq('150 more')], check=930 - 780)
K.calc('m', 'A company has 400 staff and 300 of them have enrolled a passkey. What percent is that?', '75', 'Part over whole.', ['300 / 400 = 0.75.', 'Times 100.', eq('75 percent')], check=75)
K.calc('h', 'Flags 0x1D. Is BE set? Give 1 for yes, 0 for no. (0x1D = 16 + 8 + 4 + 1.)', '1', 'The 8 bit.', ['0x1D = 29.', '29 = 16 + 8 + 4 + 1.', eq('1, BE is set')], check=1 if 0x1D & 8 else 0)
K.calc('h', 'Each of 50 admins needs 2 device bound security keys (one spare). Keys cost 55 each. Total cost?', '5500', 'Admins times keys times price.', ['50 &times; 2 = 100 keys.', '100 &times; 55.', eq('5500')], check=50 * 2 * 55)

K.assign('kind', 'e', 'Synced or device bound',
         '<p>Write <code>kind(flags)</code>. Return "synced" if the BE bit (8) is set, otherwise "device bound".</p>',
         '''
def kind(flags):
    # your code here
    pass
''', [('kind(0x1D)', 'synced'), ('kind(0x05)', 'device bound'), ('kind(0x08)', 'synced')],
         '''
def kind(flags):
    return "synced" if flags & 8 else "device bound"
''', 'Bitwise and with 8.', '<p>The BE flag tells you the passkey may sync.</p>')
K.assign('share', 'm', 'Share of phishing resistant sign ins',
         '<p>Write <code>share(methods)</code> for a list of sign in method names. Count "passkey" and "security_key" as phishing resistant. Return the percent as a whole number, rounded. Return 0 for an empty list.</p>',
         '''
def share(methods):
    # your code here
    pass
''', [('share(["passkey", "sms", "passkey", "totp"])', 50), ('share(["security_key", "passkey", "push"])', 67), ('share([])', 0)],
         '''
def share(methods):
    if not methods:
        return 0
    good = sum(1 for m in methods if m in ("passkey", "security_key"))
    return round(100 * good / len(methods))
''', 'Count, divide, round.', '<p>This is the metric most passkey rollouts report each month.</p>')

K.must('Passkey', 'A WebAuthn credential unlocked with face, fingerprint or device PIN. Bound to one site, so fake sites get nothing. About 5 billion in use (FIDO, May 2026).')
K.must('Synced vs device bound', 'Synced: end to end encrypted backup, survives lost devices, BE flag set, AAL2. Device bound: one hardware key, not exportable, needed for AAL3.')
K.must('Autofill and hybrid', 'Conditional mediation shows passkeys in autofill. Hybrid sign in uses a QR code and a Bluetooth proximity check with your phone.')
K.must('Numbers', 'FIDO Passkey Index (15 Oct 2026): 93 percent sign in success vs 78 percent for other MFA, about 27 seconds saved per sign in.')
K.must('Rollout', 'Offer after sign in, allow several passkeys per person, harden recovery and help desk, measure phishing resistant share, use CXF and CXP for portability.')

T = K.topic(
    slug='zt-passkeys', topic='zt-passkeys', step=(2, 'Phishing resistant sign in', 'zt-a2', 'WebAuthn and passkeys: sign in that fake sites cannot steal.', 'Authentication and passkeys'),
    title='Passkeys: synced and device bound keys, autofill, hybrid sign in and rollout', short='Passkeys', badge='2.2', minutes=45,
    lead='What passkeys are, synced versus device bound keys and the NIST levels they meet, autofill and QR code sign in, how to set a policy from the flags, and how to roll passkeys out without a weak recovery door.',
    desc='passkey, synced passkey, device bound passkey, security key, conditional mediation, autofill, hybrid transport, QR code, Bluetooth, AAL2, AAL3, BE flag, rollout, recovery, CXF, CXP, FIDO Passkey Index',
    summary='Passkeys, synced and device bound kinds, autofill, hybrid sign in and rollout.',
    keywords=['passkey', 'synced passkey', 'device bound', 'hybrid', 'rollout'],
    recap='<p>One key per site, unlocked like your phone, and backed up so a lost phone is not a lost account.</p>',
    added='2026-12-07')
