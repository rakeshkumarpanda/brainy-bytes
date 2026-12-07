# Authentication 1.2: MFA and one time codes. Checked against NIST SP 800-63B-4 (July 2025: authenticator assurance
# levels AAL1, AAL2, AAL3, a phishing resistant option must be offered at AAL2 and is required at AAL3, SMS and voice
# codes are restricted), RFC 4226 (HOTP, Dec 2005), RFC 6238 (TOTP, May 2011, test vectors in Appendix B), Microsoft's
# number matching for Authenticator push (enforced from 8 May 2023), CISA's fact sheet on phishing resistant MFA
# (Oct 2022) and public reporting on the Uber breach (September 2022, repeated push prompts). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, controls, detect, case

chapter('zt-mfa')
K = Kit()

K.code('factors', r'''
# Count factor TYPES, not factors: two passwords are still one type
KIND = {"password": "know", "PIN": "know", "security question": "know",
        "phone app code": "have", "security key": "have", "SMS code": "have",
        "fingerprint": "are", "face": "are"}

def is_mfa(used):
    kinds = {KIND[f] for f in used}
    return len(kinds) >= 2, sorted(kinds)

for used in [["password"], ["password", "PIN"], ["password", "phone app code"], ["security key", "fingerprint"]]:
    ok, kinds = is_mfa(used)
    print(f"{' + '.join(used):28} kinds={kinds} -> {'MFA' if ok else 'not MFA'}")
''')

K.lesson('what', 'Something you know, have or are', f'''
{talk('Multi factor authentication, or MFA, means proving who you are with at least two different kinds of proof. There are three kinds, called factors. Something you know, such as a password or a PIN. Something you have, such as your phone or a small security key. Something you are, such as your fingerprint or face. The kinds must be different. A password and a PIN are both things you know, so together they are still single factor. A bank card and its PIN at a cash machine is the everyday example: the card is something you have and the PIN is something you know.')}
{wwh('MFA asks for proof from at least two different factor kinds: know, have, are.',
     'A stolen password alone stops being enough. Microsoft has reported that MFA blocks well over 99 percent of automated account attacks.',
     'After the password, the user also shows a phone code, a push approval, a security key or a passkey, often unlocked with a fingerprint or face.')}
{scene('the cash machine', '<p>To take money out you need your card (have) and your PIN (know). If someone sees your PIN, they still need the card. If someone steals the card, they still need the PIN. Two kinds of proof protect you much better than one.</p>')}
{run('factors')}
''', kw=['MFA', 'multi factor authentication', '2FA', 'something you know', 'something you have', 'something you are', 'factor types'])

K.lesson('kinds', 'The MFA methods, from weakest to strongest', f'''
{talk('Not all second factors are equal. SMS codes are better than nothing, but a criminal can sometimes move your phone number to their own SIM card, which is called SIM swapping, and anyone on a fake login page can ask you for the code. App codes, from apps like Google Authenticator or Microsoft Authenticator, are safer from SIM swaps but can still be typed into a fake page. Push approvals are easy but can be abused by sending many prompts until a tired person taps Approve. Phishing resistant methods, such as passkeys and security keys, are bound to the real website, so a fake site gets nothing useful. NIST says services at AAL2 must offer at least one phishing resistant option, and AAL3 requires one.')}
{viz('ztmfa')}
{table(['Method', 'Factor kind', 'Main weakness', 'Phishing resistant?'], [
    ['SMS or voice code', 'Have (phone number)', 'SIM swap, interception, fake pages', 'No'],
    ['Email code or link', 'Have (mailbox)', 'Mailbox takeover, fake pages', 'No'],
    ['Authenticator app code (TOTP)', 'Have (app secret)', 'Can be typed into a fake page', 'No'],
    ['Push approval', 'Have (phone)', 'Prompt bombing, fake pages', 'No, better with number matching'],
    ['Passkey (synced or device bound)', 'Have plus are or know', 'Account recovery paths', 'Yes'],
    ['Security key (FIDO2) or smart card (PIV)', 'Have plus know', 'Losing the key', 'Yes']])}
''', kw=['SMS', 'SIM swap', 'TOTP app', 'push notification', 'prompt bombing', 'MFA fatigue', 'phishing resistant MFA', 'security key', 'FIDO2', 'PIV'])

K.lesson('totp', 'How a six digit code works', f'''
{talk('An authenticator app and the server share a secret, set up once when you scan a QR code. Every 30 seconds, both sides take the current time, count how many 30 second steps have passed since 1 January 1970, and mix that number with the secret using HMAC. Then they cut the result down to a short number. Because both sides have the same secret and the same clock, they get the same code without talking to each other. This is TOTP, the time based one time password from RFC 6238, built on HOTP from RFC 4226. The program below reproduces the official test values from RFC 6238.')}
{fx('TOTP', 'code = Truncate(HMAC(secret, floor(unix time / 30))) mod 10<sup>digits</sup>', 'The time step is 30 seconds by default and the code is usually 6 digits. Truncate picks 4 bytes from the HMAC using its last 4 bits as the position.', key=True)}
{poly('totp', 'TOTP from RFC 6238, checked against its test vectors', py=r"""
import hmac, hashlib, struct

def totp(secret, unix_time, digits=8, step=30):
    counter = struct.pack(">Q", unix_time // step)          # 8 byte big endian counter
    mac = hmac.new(secret, counter, hashlib.sha1).digest()
    offset = mac[-1] & 0x0F                                  # dynamic truncation
    number = int.from_bytes(mac[offset:offset + 4], "big") & 0x7FFFFFFF
    return str(number % 10 ** digits).zfill(digits)

secret = b"12345678901234567890"                            # the RFC 6238 test secret
for t in [59, 1111111109, 1234567890, 2000000000]:
    print(t, totp(secret, t))
print("6 digit code at 59:", totp(secret, 59, digits=6))
""", js=r"""
async function totp(secret, unixTime, digits = 8, step = 30) {
  const counter = new Uint8Array(8);
  let c = Math.floor(unixTime / step);
  for (let i = 7; i >= 0; i--) { counter[i] = c % 256; c = Math.floor(c / 256); }
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-1" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, counter));
  const offset = mac[mac.length - 1] & 0x0f;
  const number = ((mac[offset] & 0x7f) * 2 ** 24) + (mac[offset + 1] << 16) + (mac[offset + 2] << 8) + mac[offset + 3];
  return String(number % 10 ** digits).padStart(digits, "0");
}

async function main() {
  const secret = "12345678901234567890";
  for (const t of [59, 1111111109, 1234567890, 2000000000]) console.log(t, await totp(secret, t));
  console.log("6 digit code at 59:", await totp(secret, 59, 6));
}
main();
""", ts=r"""
async function totp(secret: string, unixTime: number, digits = 8, step = 30): Promise<string> {
  const counter = new Uint8Array(8);
  let c = Math.floor(unixTime / step);
  for (let i = 7; i >= 0; i--) { counter[i] = c % 256; c = Math.floor(c / 256); }
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-1" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, counter));
  const offset = mac[mac.length - 1] & 0x0f;
  const number = ((mac[offset] & 0x7f) * 2 ** 24) + (mac[offset + 1] << 16) + (mac[offset + 2] << 8) + mac[offset + 3];
  return String(number % 10 ** digits).padStart(digits, "0");
}

async function main(): Promise<void> {
  const secret = "12345678901234567890";
  for (const t of [59, 1111111109, 1234567890, 2000000000]) console.log(t, await totp(secret, t));
  console.log("6 digit code at 59:", await totp(secret, 59, 6));
}
main();
""", notes={2: 'RFC 6238 Appendix B lists 94287082, 07081804, 89005924 and 69279037 for these four times with SHA-1 and 8 digits. The output matches them exactly.'})}
{note('A TOTP code is valid for about 30 seconds, and servers usually also accept one step before and after to allow for clock drift. A code typed into a fake page can be used by the attacker inside that window.', 'warn')}
''', kw=['TOTP', 'HOTP', 'RFC 6238', 'RFC 4226', 'time step', '30 seconds', 'dynamic truncation', 'shared secret', 'authenticator app'])

K.lesson('fatigue', 'Push fatigue and number matching', f'''
{talk('Push approvals are popular because you just tap Approve. Attackers who already have a password learned to abuse this. They trigger prompt after prompt, sometimes late at night, sometimes while pretending to be the help desk on a chat app, until the person taps Approve to make it stop. This is called MFA fatigue or prompt bombing. The fix is number matching: the login page shows a number and you must type it into the app, so you cannot approve a login you are not looking at. Microsoft made number matching mandatory for Authenticator push from 8 May 2023. Apps should also show where the login comes from and limit how many prompts can be sent.')}
{case('Uber', 'September 2022',
      '<p>An attacker who had bought a contractor’s stolen password sent repeated push prompts to the contractor’s phone, then messaged them on WhatsApp pretending to be Uber IT and said the prompts would stop if they accepted one. The contractor accepted, and the attacker got into Uber’s internal systems.</p>',
      'Push without number matching can be worn down. Use number matching, limit prompts, alert on bursts of denied prompts, and move staff to phishing resistant MFA.')}
{detect([
    ['Many push prompts denied in a short time', 'IdP MFA logs', 'Treat as an attack: reset the password, contact the user by a known channel'],
    ['MFA approved after several denials', 'IdP MFA logs', 'High risk: revoke sessions, investigate the device'],
    ['A new MFA method added right after sign in', 'IdP audit log', 'Confirm with the user. Attackers add their own phone'],
    ['MFA from a country the user never visits', 'Sign in logs', 'Step up or block, check impossible travel']])}
''', kw=['MFA fatigue', 'prompt bombing', 'push bombing', 'number matching', 'Uber 2022', 'help desk impersonation'])

K.lesson('aal', 'Assurance levels: AAL1, AAL2 and AAL3', f'''
{talk('NIST groups sign in strength into three authenticator assurance levels. AAL1 allows a single factor, such as a password alone. AAL2 needs two factors and the service must offer at least one phishing resistant option. AAL3 needs a phishing resistant, hardware backed authenticator with a key that cannot be copied, such as a security key or a smart card, and it does not allow synced passkeys. The higher the level, the shorter the allowed session: at AAL3 a session must end after at most 12 hours and should end after about 15 minutes of inactivity.')}
{table(['Level', 'What it needs', 'Examples', 'Session limits (SP 800-63B-4)'], [
    ['AAL1', 'One factor', 'Password alone', 'Reauthenticate at least every 30 days'],
    ['AAL2', 'Two factors, phishing resistant option offered', 'Password plus app code, or a synced passkey', 'Should be at most 24 hours, inactivity about 1 hour'],
    ['AAL3', 'Phishing resistant, non exportable hardware key', 'Security key with PIN, PIV smart card', 'At most 12 hours, inactivity about 15 minutes']])}
{controls([
    ['Phishing resistant MFA for admins first', 'Protects the accounts that can change everything', 'IdP conditional access'],
    ['Number matching and prompt limits', 'Stops push fatigue', 'Authenticator settings'],
    ['No SMS for high value accounts', 'Avoids SIM swap and interception', 'IdP method policy'],
    ['Strong checks before adding a new method', 'Stops attackers registering their own phone', 'Security info registration policy'],
    ['Alert on MFA anomalies', 'Finds attacks in progress', 'SIEM rules on IdP logs']])}
{see('cyber-security', 'cy-authn', 'Authentication: passwords, MFA, passkeys and single sign on', 'A shorter overview of the same methods in the Cybersecurity subject.')}
''', kw=['AAL1', 'AAL2', 'AAL3', 'authenticator assurance level', 'NIST SP 800-63B-4', 'session limits', 'admins first'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner turns on MFA for their own accounts and prefers an app or passkey over SMS. A student explains the factor kinds, TOTP and push fatigue. A professional rolls out MFA to a company with number matching and phishing resistant methods for admins. An expert designs assurance levels across a whole organisation and moves it to passwordless.')}
{ladder(
    '<p>Two different kinds of proof. Turn on MFA everywhere.</p>',
    '<p>Know, have, are. SMS against app against push against passkey. How TOTP works.</p>',
    '<p>MFA rollout, number matching, registration policy, AAL mapping, detection rules.</p>',
    '<p>Phishing resistant MFA at scale, AAL3 for privileged roles, passwordless programmes.</p>')}
{grow('Turn on MFA.', 'Compute a TOTP code.', 'Roll out phishing resistant MFA.')}
''', kw=['beginner', 'expert', 'MFA rollout'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>MFA</b>: two different kinds: know, have, are. Two passwords are still one kind.',
    '<b>Methods</b>: SMS, email, TOTP, push, passkeys, security keys. Only the last two are phishing resistant.',
    '<b>TOTP</b>: HMAC of the secret and floor(time / 30), truncated to 6 digits (RFC 6238).',
    '<b>Push fatigue</b>: Uber 2022. Fix with number matching (Microsoft from 8 May 2023) and prompt limits.',
    '<b>AAL1, AAL2, AAL3</b>: one factor, two factors with a phishing resistant option offered, non exportable phishing resistant hardware.'],
    'Authentication 2.1: WebAuthn, the standard behind passkeys.')}
{files('Two tasks: count factor kinds and compute a TOTP code.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which pair is real MFA?', ['Password and PIN', 'Password and a code from a phone app', 'Two passwords', 'Username and password'], 1, 'Different kinds.', 'Know plus have.')
K.quiz('e', 'A fingerprint is something you', ['Know', 'Have', 'Are', 'Want'], 2, 'Your body.', 'Biometrics are the are factor.')
K.quiz('e', 'A TOTP code usually changes every', ['5 seconds', '30 seconds', '1 hour', '1 day'], 1, 'Time step.', 'RFC 6238 default step is 30 seconds.')
K.quiz('m', 'SIM swapping attacks which method?', ['Security keys', 'SMS codes', 'Passkeys', 'Smart cards'], 1, 'Phone number.', 'The code goes to the attacker’s SIM.')
K.quiz('m', 'Number matching stops', ['SIM swaps', 'Approving a push you are not looking at', 'Password reuse', 'Clock drift'], 1, 'Prompt bombing.', 'You must type the number shown on the real login page.')
K.quiz('m', 'Which methods are phishing resistant?', ['SMS and email', 'Passkeys and FIDO2 security keys', 'TOTP and push', 'Security questions'], 1, 'Bound to the real site.', 'A fake site gets nothing useful.')
K.quiz('m', 'TOTP needs the phone and server to share', ['A password', 'A secret and a roughly matching clock', 'An internet link at login', 'A certificate'], 1, 'Secret plus time.', 'No network is needed on the phone.')
K.quiz('h', 'AAL3 in SP 800-63B-4 needs', ['Any two factors', 'A phishing resistant authenticator with a non exportable key', 'SMS', 'A long password'], 1, 'Hardware bound.', 'Synced passkeys are not allowed at AAL3.')
K.quiz('h', 'Why alert when a new MFA method is added right after a sign in?', ['It is slow', 'Attackers who get in often add their own phone to keep access', 'It costs money', 'It breaks TOTP'], 1, 'Persistence.', 'Confirm through a known channel.')
K.quiz('h', 'In the Uber 2022 breach, what tipped the contractor into approving?', ['A virus', 'Repeated prompts plus a WhatsApp message pretending to be IT', 'A weak password rule', 'A broken app'], 1, 'Fatigue plus social engineering.', 'Number matching and phishing resistant MFA help.')
K.quiz('x', 'Interview: your company uses SMS codes for everyone. Plan the next 12 months.', ['Keep SMS', 'Move admins and high risk roles to security keys or device bound passkeys first, offer passkeys to all staff, move remaining users to app push with number matching, remove SMS where possible, protect method registration, add MFA anomaly alerts, and track coverage monthly', 'Turn off MFA', 'Use email codes'], 1, 'Phased by risk.', 'Admins first is the common winning order.')

K.calc('e', 'How many kinds of factor are there?', '3', 'Know, have, are.', ['Know.', 'Have and are.', eq('3 kinds')], check=3)
K.calc('e', 'A 6 digit code has how many possible values?', '1000000', '10 to the power 6.', ['10 choices per digit.', '6 digits.', eq('1,000,000 values')], check=10 ** 6)
K.calc('m', 'Unix time is 1,111,111,109. What is the TOTP counter with a 30 second step?', '37037036', 'Divide and drop the remainder.', ['1,111,111,109 / 30 = 37,037,036.97.', 'Floor it.', eq('37,037,036')], check=1111111109 // 30)
K.calc('m', 'A server accepts the current code plus one step before and after. How many codes are valid at once?', '3', 'Count the windows.', ['One before.', 'Now and one after.', eq('3 codes')], check=3)
K.calc('h', 'An attacker guesses 6 digit codes and gets 5 tries before lockout. What is the chance of success, as a percent with 4 decimals, if 3 codes are valid?', '0.0015', 'Valid codes times tries over all codes.', ['3 valid &times; 5 tries = 15.', '15 / 1,000,000 = 0.000015.', eq('0.0015 percent')], check=0.0015, tol=0.00001)
K.calc('h', 'At AAL3 a session may last at most 12 hours. How many times must a user sign in during a 36 hour on call shift (count the first)?', '3', 'Shift over limit.', ['36 / 12 = 3 sessions.', 'Each starts with a sign in.', eq('3 sign ins')], check=3)

K.assign('mfa', 'e', 'Is it MFA?',
         '<p>Write <code>is_mfa(kinds)</code>. kinds is a list of words like "know", "have", "are". Return True if there are at least two different kinds.</p>',
         '''
def is_mfa(kinds):
    # your code here
    pass
''', [('is_mfa(["know", "have"])', True), ('is_mfa(["know", "know"])', False), ('is_mfa([])', False), ('is_mfa(["are", "have", "have"])', True)],
         '''
def is_mfa(kinds):
    return len(set(kinds)) >= 2
''', 'Use a set to remove repeats.', '<p>Counting kinds, not items, is the whole rule.</p>')
K.assign('totp', 'h', 'Compute a TOTP code',
         '<p>Write <code>totp(secret, t, digits)</code> with secret as bytes, using HMAC-SHA1, a 30 second step, an 8 byte big endian counter and dynamic truncation, as in the lesson. Return the code as a string padded with zeros.</p>',
         '''
import hmac, hashlib, struct

def totp(secret, t, digits):
    # your code here
    pass
''', [('totp(b"12345678901234567890", 59, 8)', '94287082'), ('totp(b"12345678901234567890", 1111111109, 8)', '07081804'), ('totp(b"12345678901234567890", 59, 6)', '287082')],
         '''
import hmac, hashlib, struct

def totp(secret, t, digits):
    mac = hmac.new(secret, struct.pack(">Q", t // 30), hashlib.sha1).digest()
    o = mac[-1] & 0x0F
    n = int.from_bytes(mac[o:o + 4], "big") & 0x7FFFFFFF
    return str(n % 10 ** digits).zfill(digits)
''', 'Counter, HMAC, offset from the last byte, 31 bits, modulo.', '<p>Your code now matches RFC 6238 Appendix B.</p>')

K.must('MFA', 'At least two different kinds: something you know, have, are. Two passwords are one kind.')
K.must('Methods by strength', 'SMS and email (SIM swap, fake pages), TOTP app, push (fatigue), then phishing resistant passkeys and FIDO2 or PIV keys.')
K.must('TOTP', 'RFC 6238 on HOTP (RFC 4226): HMAC-SHA1(secret, floor(time / 30)), dynamic truncation, 6 digits. Test value: 94287082 at time 59.')
K.must('Push fatigue', 'Uber Sept 2022: repeated prompts plus fake IT message. Number matching (Microsoft mandatory from 8 May 2023), prompt limits, alerts on denied bursts.')
K.must('AAL levels', 'AAL1 one factor. AAL2 two factors and a phishing resistant option must be offered. AAL3 phishing resistant non exportable hardware, sessions at most 12 hours.')

T = K.topic(
    slug='zt-mfa', topic='zt-mfa', step=(1, 'Passwords and codes', 'zt-a1', 'Good passwords, safe storage, and second factors.', 'Authentication and passkeys'),
    title='MFA and one time codes: factors, TOTP, push fatigue and assurance levels', short='MFA and TOTP', badge='1.2', minutes=50,
    lead='The three factor kinds, every MFA method from SMS to security keys, how a TOTP code is made (with the RFC 6238 test values), push fatigue and number matching, and the NIST AAL1, AAL2 and AAL3 levels.',
    desc='MFA, multi factor authentication, 2FA, factors, SMS, SIM swap, TOTP, HOTP, RFC 6238, RFC 4226, authenticator app, push notification, MFA fatigue, number matching, Uber 2022, phishing resistant MFA, AAL1, AAL2, AAL3',
    summary='Factor kinds, MFA methods, TOTP, push fatigue and assurance levels.',
    keywords=['MFA', 'TOTP', 'number matching', 'AAL2', 'phishing resistant'],
    recap='<p>Two different kinds of proof. Prefer phishing resistant methods, and never let one tired tap open the door.</p>',
    added='2026-12-07')
