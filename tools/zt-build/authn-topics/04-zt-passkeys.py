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
<h3>The key that fits only one door</h3>
<p>You say a secret word to the baker every morning and get your bread. One day somebody is standing behind you and hears the word. The next morning they get your bread.</p>
<p>Then the baker gives you a key. It opens the door of the bakery, and you never have to say anything again. If somebody stands behind you, they see a person with a key. And if a stranger builds a copy of the bakery at the end of the street, your key does not turn in the lock.</p>
{scene('the house key and the bakery', '<p>A password is like telling the baker a secret word every morning. Anyone who overhears it can say it too. A passkey is like a key that only fits the bakery door. Even if someone builds a copy of the bakery down the road, your key will not turn in their lock, and it never leaves your pocket.</p>')}
<p>A passkey is this key. If you have read the chapter on WebAuthn, you already know everything that is technical about it. A passkey is a WebAuthn key with a friendly name and a friendly way of using it. You unlock it with the same movement with which you unlock your phone fifty times a day: finger, face or a short number.</p>
{wwh('A sign in key pair made for one website, unlocked with the same face, finger or PIN you use for your phone.',
     'No password to forget, reuse or leak. Fake sites cannot use it. Sign in is faster.',
     'Create it once on a site. Next time, pick it from the autofill list and unlock your device.')}
<h3>From a good idea to an everyday thing</h3>
<p>The technology has existed since 2019. For years hardly anybody used it, and the reason was simple. The key was in one device. If the device was lost, the access was lost. Most people do not want to buy two security keys for 5,000 rupees each and keep one of them with their grandmother.</p>
<p>In 2022 Apple, Google and Microsoft agreed on a joint step. The keys may travel between the devices of a person, encrypted so that not even the company in between can read them. Suddenly a new phone was no problem any more. And because the word &ldquo;WebAuthn credential&rdquo; cannot be sold to anybody, it was called a passkey.</p>
{table(['Fact', 'Number', 'Source'], [
    ['Passkeys in use worldwide', 'About 5 billion', 'FIDO Alliance, State of Passkeys, 7 May 2026'],
    ['Consumers aware of passkeys', '90 percent', 'Same report'],
    ['Organisations deploying passkeys', '68 percent', 'Same report'],
    ['Sign in success with passkeys', '93 percent, against 78 percent for other MFA', 'FIDO Passkey Index, 15 Oct 2026'],
    ['Time saved per sign in', 'About 27 seconds', 'Same index']])}
<p>Look at the second to last line. In 93 of 100 cases a login with a passkey succeeds, with other methods in 78. In the other 22 somebody had forgotten the password, the code did not arrive or had expired. For a shop these are customers who wanted to buy something and gave up. This is why many companies introduced passkeys not because of security but because more people get through the door. It is rare that the safer way is also the more comfortable one.</p>
''', kw=['passkey', 'what is a passkey', 'passwordless', 'FIDO', 'face unlock', 'fingerprint', 'screen lock PIN', 'password manager'])

K.lesson('kinds', 'Synced passkeys and device bound passkeys', f'''
<h3>A key in the cloud or a key on a chain</h3>
<p>There are two kinds, and the difference between them is a single question: may the key be copied?</p>
<p>A synced passkey may. It is in your phone, in your laptop and in an encrypted backup with Apple, Google, Microsoft or in your password manager. A device bound passkey may not. It is in one single object, often in a small security key on your key ring, and there is no way of getting it out, not even for you.</p>
{viz('ztpasskey')}
<p>The animation sends Ana through everyday life with her key. First with the synced one. A new laptop: the passkey is simply there. The computer in the library: she scans a picture with her phone. A fake page: the list is empty. The phone is lost: the laptop still has the key. Only with the last event does it become uncomfortable. If somebody takes over the account through which everything is synchronised, they may be able to get the keys onto their own device.</p>
<p>Now choose the device bound key and compare the same moments. The cloud can no longer do it any harm. But if the key is lost, it is lost. This is the exchange: one kind protects better against loss, the other better against attackers. There is no kind that wins on both counts.</p>
{versus('Synced passkey', 'Device bound passkey', [
    ['Where the private key is', 'Your platform account or password manager, encrypted end to end', 'One security key or device, never exported'],
    ['Lost phone', 'Still on your other devices', 'Gone, use your backup key'],
    ['BE and BS flags', 'Usually set', 'Not set'],
    ['NIST SP 800-63B-4', 'Allowed at AAL2', 'Needed for AAL3'],
    ['Best for', 'Customers and most staff', 'Admins, high risk roles, regulated work']])}
<h3>Who gets which</h3>
<p>For customers and for most employees the synced one is right. What threatens them is phishing and forgetting, and both are solved by it.</p>
<p>For the few people who can change everything, the administrators, a different consideration applies. For them an attacker will take the trouble to attack even their private cloud account. Here you want to be certain that the login was done by somebody who was holding this one object in their hand. NIST says the same in its language: synced is allowed up to level AAL2, and AAL3 demands a key that cannot be exported.</p>
{note('Synced is only as safe as the account it syncs through. Protect that cloud account with a strong passkey or security key too.', 'warn')}
<p>And always give out two. A security key with a red ribbon for every day and one with a blue ribbon for the drawer at home. Register both at once. A second key that is registered only after the first has been lost comes too late.</p>
<h3>Where the synced copies really are</h3>
<p>&ldquo;Encrypted end to end&rdquo; is easily said, so let us follow one passkey on its journey. Ana creates it on her phone. The phone encrypts it with a key that only her own devices have. The encrypted package goes to the provider&rsquo;s computer. There it lies like a sealed box in a storage hall. The provider can keep it, copy it and pass it on, but not open it.</p>
<p>Now Ana buys a laptop. It fetches the box, but it does not have the key yet either. For this one of her existing devices has to agree, or she has to type in the unlocking code of her phone. Only then can the laptop open the box. This is the moment that an attacker would have to get through. The password of the provider&rsquo;s account on its own is therefore usually not enough. They also need the code of a device or an existing device.</p>
<p>From this follow two pieces of advice that you can pass on to anyone. Choose a proper code for the phone, six digits at least and not the year of your birth, since it also protects the passkeys. And if somebody calls and asks you to &ldquo;confirm a new device&rdquo;, then it is always no.</p>
''', kw=['synced passkey', 'device bound passkey', 'multi device credential', 'single device credential', 'security key', 'YubiKey', 'AAL2', 'AAL3', 'backup eligible'])

K.lesson('ux', 'How people actually use passkeys', f'''
<h3>Nobody wants to learn something new</h3>
<p>An important part of the success has nothing to do with cryptography. It is about how little changes for people.</p>
<p>You click on the field for the user name, as always. The list with your saved entries opens, as always. In it there is now an entry with the small sign of a key. You tap on it, lay your finger on the sensor, and are logged in. There is no new button that you would have to understand. This is called autofill, and the standard calls it conditional mediation. If you build a page, take this way. A large button &ldquo;Log in with a passkey&rdquo; makes people think who do not know whether they have one.</p>
<h3>A stranger&rsquo;s computer</h3>
<p>What if you are sitting at a computer that is not yours? In the library, at a friend&rsquo;s, at the hotel?</p>
{flow('Hybrid sign in on a library computer', [
    ('Computer', 'Person', 'Shows a QR code for login.example'),
    ('Phone', 'Computer', 'Scans it, then checks the computer is physically close over Bluetooth'),
    ('Phone', 'Person', 'Unlock with face or fingerprint'),
    ('Phone', 'Computer', 'Signs the challenge for login.example through an encrypted tunnel'),
    ('Computer', 'Server', 'Sends the signed response. Nothing is stored on the library computer')])}
<p>The computer shows a square picture. You point your phone at it, confirm with your finger, and the computer is logged in. The passkey never leaves the phone. When you leave, nothing remains on the strange computer except the session, and you end that by logging out.</p>
<p>One detail in it is clever. The phone uses Bluetooth to check that the computer is really close by. Why? Without this check a fraudster could send you the picture by e-mail: &ldquo;Please scan this in order to confirm your account.&rdquo; You would scan it in Pune, and they would be logged in in another country. Since the two devices have to be close to each other, this trick fails.</p>
<h3>Which offer at which moment</h3>
{run('choose')}
<p>The program decides for four people what they should see. Ana on her own phone gets the entry in the list. Ana at the library computer gets the picture to scan. The administrator with a synced key may use it, but is asked for a security key in addition. And somebody who does not have a passkey yet logs in with a password and is then offered one.</p>
<p>The last case is the most important for the introduction. Never begin with the question &ldquo;Do you want to set up a passkey?&rdquo; on a page that somebody has opened in order to do something quite different. Ask after a successful login, with one sentence about the benefit: &ldquo;Next time without a password?&rdquo; Most people say yes at this moment.</p>
''', kw=['conditional mediation', 'autofill', 'hybrid transport', 'QR code', 'Bluetooth proximity', 'cross device sign in', 'signal API', 'signalUnknownCredential'])

K.lesson('code', 'Checking what kind of passkey you got', f'''
<h3>The byte that decides</h3>
<p>In the previous chapter you got to know the marks in the answer. Now we use them. BE says whether a key may be copied. With this a server can make decisions without having to ask the person anything.</p>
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
<p>Go through the four cases. 0x1D in binary form is 00011101, so touched, checked and copyable. For an ordinary user the answer is &ldquo;allow&rdquo;. For an administrator with the same key the answer is &ldquo;step up&rdquo;: we want to see a device bound one. 0x05 is 00000101: touched, checked, not copyable. For the administrator this is accepted. And 0x01 only means that somebody pressed the button, without a finger or PIN. This is refused for everybody.</p>
<p>In the third step you see an important attitude. The program does not say &ldquo;no&rdquo; to the administrator. It says what is missing. A system that refuses without explaining produces calls to the help desk, and a system that says &ldquo;please insert your security key&rdquo; does not.</p>
<h3>Where to put such a rule</h3>
<p>Do not write it into every page of your application. It belongs in the place where decisions are made, in the identity provider or in the policy engine from the second chapter. There it might be: &ldquo;For everyone in the group administrators: only device bound keys.&rdquo; If the rule changes, one line changes.</p>
<h3>What a server should keep about each passkey</h3>
<p>When somebody registers a passkey, you store the public key. Store a few more things with it, since you will need them later. The date of registration and of the last use. A name that the person understands, such as &ldquo;Ana&rsquo;s phone&rdquo;. The two marks for copyable and copied. And the type of device, if it was given.</p>
<p>With these you can build a page that people really use: &ldquo;You have three passkeys: phone, used today. Laptop, used on Monday. Security key, last used in March.&rdquo; Beside each of them there is a button for removing. If somebody finds a fourth one there that they do not know, then they have discovered a break-in, without any security department.</p>
<p>Never let the last passkey be removed without another way being there, or else the person locks themselves out. And when one is removed, send a message to all channels. It is the same rule as for changing a password.</p>
''', kw=['BE flag', 'policy', 'admin', 'step up', 'classify passkey'])

K.lesson('rollout', 'Rolling out passkeys at a company or on a website', f'''
<h3>The first hundred days</h3>
<p>A company with 2,000 employees wants to get away from passwords. How does this go in practice?</p>
<p>In the first month only the IT department uses it, 40 people. They find everything that does not work: the old meeting room computer without Bluetooth, the program from 2015 that only knows passwords, the colleague with two accounts.</p>
<p>In the second month the administrators get two security keys each, and at the same time their passwords are switched off. Not &ldquo;please use the key&rdquo;, but switched off. As long as the password still works, an attacker will use it.</p>
<p>In the third month everybody is asked after the login whether they want a passkey. 60 percent say yes within two weeks. The rest are not against it. They were in a hurry. After a month they are asked again.</p>
<p>After that the difficult part begins: the last 10 percent. There are people without a phone, people who work with gloves and people who share a computer with six others. For each group there has to be a solution, usually a security key or a card. If you plan this from the beginning, it takes a few weeks. If you discover it at the end, it takes a year.</p>
<h3>The back door</h3>
{risk('The attack moves to recovery. In several breaches, criminals called the help desk pretending to be staff and asked for a reset. A passkey rollout is only as strong as its recovery process, covered in the next step.')}
<p>This is the most important sentence of this lesson. Somebody calls the help desk: &ldquo;I have lost my phone and have to give a presentation in ten minutes.&rdquo; If the help desk now sends a new access by text message, the whole beautiful technology was for nothing. Before you introduce passkeys, write down how recovery works. The next chapter but one is about nothing else.</p>
{deep('Enterprise tips', '<p>Use your identity provider (Microsoft Entra ID, Okta, Google Workspace, Ping and others) to issue passkeys. Allow only approved security key models for admins with attestation. Give help desks a strong identity check before they reset anything. Track the share of phishing resistant sign ins as a key metric.</p>')}
<h3>Moving house with your keys</h3>
<p>For a long time there was a justified objection: anyone who has all their passkeys with one provider can never leave. For this the FIDO Alliance has defined a format and a protocol with which password managers can hand over passkeys to one another in encrypted form. Apple introduced import and export on this basis with iOS 26. If you choose a password manager for your company, ask whether it supports this. You want to be able to leave, even if you do not intend to.</p>
{ladder(
    '<p>A passkey is a key per site, unlocked with your face, finger or PIN.</p>',
    '<p>Synced and device bound kinds, autofill, hybrid QR sign in.</p>',
    '<p>Flags, policies per role, several passkeys per person, rollout metrics.</p>',
    '<p>AAL3 design, attestation allow lists, credential exchange, recovery that matches the strength of sign in.</p>')}
<p>A wrong belief: if I lose my phone, the finder can get into all my accounts. The finder has a locked phone. The passkeys in it can only be used with your finger, your face or your number, and the phone locks itself after a few wrong attempts. With passwords saved in the browser of an unlocked laptop you would be much worse off. All the same, remove the lost device from your account the same day.</p>
{grow('Explain a passkey to a grandparent.', 'Pick synced or device bound for a role.', 'Plan a company wide rollout.')}
{see('zero-trust', 'zt-proofing', 'Identity proofing and recovery', 'How to stop recovery from becoming the weak door.')}
''', kw=['passkey rollout', 'enrolment', 'recovery', 'Credential Exchange Protocol', 'CXP', 'CXF', 'password manager', 'help desk', 'metrics'])

K.lesson('recap', 'Chapter summary', f'''
<p>A passkey is a WebAuthn key that you unlock with your finger, your face or a number. Synced passkeys travel encrypted between your devices and survive a loss, and they fit most people. Device bound ones are in a single object and are meant for administrators and AAL3. Autofill makes using them easy, and at strange computers the phone helps by means of a picture and Bluetooth. The server recognises the kind by the BE mark. When introducing them, offer them after the login, give everybody two, switch off the password, and make the recovery just as strong.</p>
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
