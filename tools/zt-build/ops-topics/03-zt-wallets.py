# Detection 2.1: digital identity wallets and verifiable credentials. Checked against Regulation (EU) 2024/1183
# (eIDAS 2, in force 20 May 2024), Euronews 16 September 2026 (every member state must offer a wallet by 24 December
# 2026, 24 of 27 will miss it, businesses must accept it by 24 December 2027, banks from July 2027, Italy almost 8
# million monthly users), RFC 9901 SD-JWT (November 2025), OpenID for Verifiable Presentations 1.0 (July 2025),
# OpenID for Verifiable Credential Issuance 1.0 (September 2025), OpenID4VC High Assurance Interoperability Profile 1.0
# (December 2025) and ISO/IEC 18013-5 mobile driving licences. Defence and privacy focus.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, controls, detect

chapter('zt-wallets')
K = Kit()

K.code('minimal', r'''
# Data minimisation: share only the facts a verifier needs
card = {"name": "Ana Rao", "birth_date": "2001-04-09", "age_over_18": True,
        "address": "12 Lake Rd", "nationality": "IN"}
asks = {
    "cafe selling wine": ["age_over_18"],
    "hotel check in": ["name", "nationality"],
    "bank account": ["name", "birth_date", "address", "nationality"],
}
for who, need in asks.items():
    shown = {k: card[k] for k in need}
    print(f"{who:18} sees {len(shown)} of {len(card)}: {shown}")
''')

K.lesson('why', 'Why carry your ID in a wallet app', f'''
{talk('Today, to prove you are over 18 you show a card that also reveals your name, birth date and address. A digital identity wallet on your phone can prove just one fact, “over 18: yes”, with a signature from the government, and nothing else. The European Union made this law. Regulation 2024/1183, known as eIDAS 2, came into force on 20 May 2024, and every member state must offer at least one certified EU Digital Identity Wallet by 24 December 2026. Euronews reported on 16 September 2026 that 24 of the 27 states would miss that date. Businesses must accept the wallet by 24 December 2027, and banks from July 2027.')}
{case('EU Digital Identity Wallet rollout', 'Deadline 24 December 2026, Euronews 16 September 2026', 'Only 3 of 27 member states were on track. Italy’s wallet had almost 8 million monthly users, Germany planned January 2027, the Netherlands postponed to late 2027.', 'New identity systems take years. Plan for paper, cards and wallets side by side, and design services that ask for the least data.')}
{risk('The wallet holds high value credentials: national ID, driving licence, diplomas, bank details. A stolen or cloned wallet, or a verifier that asks for too much, harms privacy and enables fraud.')}
{scene('the bouncer and the sticker', '<p>Imagine a bouncer who only needs to see a green “18+” sticker that the government stuck on your card, and can check the sticker is real. He never learns your name or where you live. A wallet works like that sticker.</p>')}
''', kw=['digital identity wallet', 'EUDI wallet', 'eIDAS 2', 'Regulation 2024/1183', 'December 2026 deadline', 'verifiable credentials', 'data minimisation'])

K.lesson('roles', 'Issuer, holder, verifier', f'''
{talk('Three roles make it work. The issuer, such as a government or university, signs a credential and gives it to the holder. The holder keeps it in a wallet on a phone, protected by the phone’s secure hardware and a PIN or face check. The verifier, such as a café, hotel or bank, asks for some facts and checks the issuer’s signature. The issuer does not need to know where you use the credential. OpenID for Verifiable Credential Issuance 1.0 (September 2025) covers getting the credential, and OpenID for Verifiable Presentations 1.0 (July 2025) covers showing it. ISO/IEC 18013-5 covers mobile driving licences shown in person.')}
{flow('Getting and showing a credential', [
    ('Issuer', 'Wallet', 'OpenID4VCI: signed credential, bound to a key in the phone'),
    ('Verifier', 'Wallet', 'OpenID4VP: please show age_over_18'),
    ('Wallet', 'Ana', 'Who is asking and for what. Approve with PIN or face'),
    ('Wallet', 'Verifier', 'Only the chosen facts, plus proof of the phone key'),
    ('Verifier', 'Trust list', 'Is the issuer real and the credential not revoked?')])}
{run('minimal')}
{std([
    ['eIDAS 2', 'Regulation (EU) 2024/1183, in force 20 May 2024', 'EU Digital Identity Wallets'],
    ['SD-JWT', 'RFC 9901, November 2025', 'JWTs where the holder picks which claims to show'],
    ['OpenID4VCI', '1.0 final, September 2025', 'Issuing credentials to wallets'],
    ['OpenID4VP', '1.0 final, July 2025', 'Presenting credentials to verifiers'],
    ['HAIP', '1.0, December 2025', 'High assurance profile of OpenID4VC'],
    ['ISO/IEC 18013-5', 'Mobile driving licence', 'In person checks over NFC or Bluetooth']])}
''', kw=['issuer', 'holder', 'verifier', 'OpenID4VCI', 'OpenID4VP', 'ISO 18013-5', 'mDL', 'trust list', 'key binding'])

K.lesson('sdjwt', 'Selective disclosure with SD-JWT', f'''
{talk('How can the café check a signature on one fact without seeing the rest? With SD-JWT, the issuer does not put the facts in the signed token directly. For each fact it makes a small disclosure: a random salt, the claim name and its value. It hashes each disclosure and signs the list of hashes. The holder keeps the disclosures. To show one fact, the wallet sends the signed token plus just that one disclosure. The verifier hashes it and finds the hash in the signed list. The salt stops anyone guessing hidden values from their hashes. The program builds one disclosure and its hash exactly as RFC 9901 describes. The animation shows what each verifier sees.')}
{poly('disclose', 'One SD-JWT disclosure and its digest (RFC 9901)', py=r"""
import base64, hashlib, json

def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

salt = "2GLC42sKQveCfGfryNRN9w"
disclosure = b64u(json.dumps([salt, "age_over_18", True], separators=(",", ":")).encode())
digest = b64u(hashlib.sha256(disclosure.encode()).digest())
print("disclosure:", disclosure)
print("digest    :", digest)
print("in signed list:", digest in [digest, "some-other-hash"])
""", js=r"""
const b64u = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const enc = new TextEncoder();

const salt = "2GLC42sKQveCfGfryNRN9w";
const disclosure = b64u(enc.encode(JSON.stringify([salt, "age_over_18", true])));
const digest = b64u(new Uint8Array(await crypto.subtle.digest("SHA-256", enc.encode(disclosure))));
console.log("disclosure:", disclosure);
console.log("digest    :", digest);
console.log("in signed list:", [digest, "some-other-hash"].includes(digest) ? "True" : "False");
""", ts=r"""
const b64u = (bytes: Uint8Array): string => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const enc = new TextEncoder();

const salt = "2GLC42sKQveCfGfryNRN9w";
const disclosure: string = b64u(enc.encode(JSON.stringify([salt, "age_over_18", true])));
const digest: string = b64u(new Uint8Array(await crypto.subtle.digest("SHA-256", enc.encode(disclosure))));
console.log("disclosure:", disclosure);
console.log("digest    :", digest);
console.log("in signed list:", [digest, "some-other-hash"].includes(digest) ? "True" : "False");
""")}
{viz('ztwallet')}
{note('Unlinkability matters too. If the same token is shown everywhere, verifiers could compare notes and track you. Wallets can be given many single use copies of a credential to prevent that.', 'tip')}
''', kw=['SD-JWT', 'RFC 9901', 'selective disclosure', 'disclosure', 'salt', 'digest', 'unlinkability', 'key binding JWT'])

K.lesson('defend', 'Keeping wallets and verifiers honest', f'''
{talk('Wallets bring new risks, and each has a defence. A stolen phone is protected by a key that lives in secure hardware and needs a PIN or biometric. A cloned credential fails because each presentation proves the phone key. A fake verifier is caught because verifiers must register and the wallet shows who is asking. Over asking is limited because registration lists what each verifier may request. Revoked credentials are found through status lists. The digital rights group EDRi has warned about draft rules that would weaken privacy, so watch how each country implements the law.')}
{controls([
    ['Device bound keys', 'Credential works only with a key in the phone’s secure hardware', 'Wallet app, secure element'],
    ['Holder approval', 'PIN or biometric for every presentation', 'Wallet app'],
    ['Verifier registration', 'Only registered verifiers, limited to the data they may ask for', 'National registry, trust lists'],
    ['Status lists', 'Verifier checks the credential has not been revoked', 'Issuer'],
    ['Single use copies', 'Different token each time to stop tracking', 'Issuer and wallet']])}
{detect([
    ['Verifier asks for more than its registration', 'Wallet logs', 'Warn the holder, report the verifier'],
    ['Same credential presented in two places at once', 'Issuer status checks, verifier logs', 'Suspend and reissue'],
    ['Wallet installed on a rooted or new device', 'Wallet attestation', 'Ask for fresh identity proofing']])}
{see('zero-trust', 'zt-proofing', 'Identity proofing and recovery', 'How the credential gets issued to the right person.')}
''', kw=['wallet security', 'device binding', 'verifier registration', 'status list', 'revocation', 'EDRi', 'privacy'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: prove one fact without revealing the rest. eIDAS 2 (in force 20 May 2024), wallets due 24 Dec 2026.',
    '<b>Roles</b>: issuer, holder, verifier. OpenID4VCI (Sep 2025), OpenID4VP (Jul 2025), ISO 18013-5.',
    '<b>SD-JWT</b>: salted disclosures, signed hashes, RFC 9901 (Nov 2025).',
    '<b>Defence</b>: device bound keys, approval, verifier registration, status lists, single use copies.'],
    'Detection 2.2: careers in identity and zero trust.')}
{ladder(
    '<p>The 18+ sticker.</p>',
    '<p>Issuer, holder, verifier.</p>',
    '<p>SD-JWT disclosures and OpenID4VC flows.</p>',
    '<p>Building issuers and verifiers to HAIP, trust lists and status.</p>')}
{grow('Explain the sticker.', 'Pick the facts a verifier needs.', 'Design a verifier that asks for the minimum.')}
{files('Two tasks: minimal facts and an SD-JWT digest.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A digital identity wallet lets you', ['Pay only', 'Prove some facts, such as age, without showing the rest', 'Hide from police', 'Skip passwords forever'], 1, 'Selective disclosure.', 'The 18+ sticker.')
K.quiz('e', 'By when must EU states offer a wallet?', ['2025', '24 December 2026', '2030', 'Never'], 1, 'eIDAS 2.', 'Most will be late.')
K.quiz('e', 'Who signs a credential?', ['The verifier', 'The issuer', 'The holder', 'Nobody'], 1, 'Issuer.', 'Government, university.')
K.quiz('m', 'A café should ask for', ['Your whole ID', 'Only age over 18', 'Your address', 'Your bank'], 1, 'Minimum.', 'Data minimisation.')
K.quiz('m', 'In SD-JWT the issuer signs', ['Every value in plain text', 'A list of hashes of salted disclosures', 'Nothing', 'The verifier’s name'], 1, 'Hashes.', 'RFC 9901.')
K.quiz('m', 'Why add a salt to each disclosure?', ['For taste', 'So hidden values cannot be guessed from their hashes', 'To compress', 'For speed'], 1, 'Stop guessing.', 'Age true or false is easy to guess otherwise.')
K.quiz('m', 'OpenID4VP is for', ['Issuing', 'Presenting credentials to verifiers', 'Passwords', 'Email'], 1, 'Presentations.', '1.0 final July 2025.')
K.quiz('h', 'How many of 27 states were expected to miss the deadline (Euronews, Sep 2026)?', ['3', '24', '0', '27'], 1, '24.', 'Only 3 on track.')
K.quiz('h', 'What stops a cloned credential being used?', ['Nothing', 'Each presentation proves a key held in the phone’s secure hardware', 'A photo', 'A password'], 1, 'Key binding.', 'Device bound keys.')
K.quiz('h', 'Why give wallets many single use copies?', ['To waste space', 'So verifiers cannot link your visits by the same token', 'For backups', 'For speed'], 1, 'Unlinkability.', 'Privacy.')
K.quiz('x', 'Interview: design a verifier for an online wine shop using the EU wallet.', ['Ask for full ID and store it', 'Register as a verifier for age_over_18 only, request it with OpenID4VP, check issuer signature, key binding and status, store only the yes or no and the time', 'Ask for a selfie', 'Trust any card'], 1, 'Minimum and checked.', 'Store nothing extra.')

K.calc('e', '27 states, 24 late. How many on time?', '3', 'Subtract.', ['27 - 24.', 'States.', eq('3')], check=3)
K.calc('e', 'A card has 5 facts. The café sees 1. How many hidden?', '4', 'Subtract.', ['5 - 1.', 'Hidden.', eq('4')], check=4)
K.calc('m', 'In force 20 May 2024, deadline 24 December 2026. Roughly how many years?', '2.6', 'Months / 12.', ['About 31 months.', '31 / 12 = 2.58.', eq('2.6')], check=2.6)
K.calc('m', 'SHA-256 gives 32 bytes. Base64url without padding uses 4 characters per 3 bytes. Characters, rounded up?', '43', '32 &times; 4 / 3.', ['42.67.', 'Round up.', eq('43')], check=43)
K.calc('h', 'A wallet gets 30 single use copies a month and shows 1 a day. Enough for a 31 day month?', '-1', 'Copies minus uses.', ['30 - 31.', 'Short by 1.', eq('-1')], check=-1)
K.calc('h', 'A bank asks for 4 of 5 facts, a hotel 2. Over a year Ana uses the bank once and the hotel 6 times. Facts shared in total?', '16', 'Multiply and add.', ['4 + 2 &times; 6.', '4 + 12.', eq('16')], check=16)

K.assign('minimal', 'e', 'Only what is needed',
         '<p>Write <code>share(card, need)</code>. card is a dict and need a list of keys. Return a dict with only those keys that exist in card.</p>',
         '''
def share(card, need):
    # your code here
    pass
''', [('share({"a": 1, "b": 2, "c": 3}, ["b"])', {'b': 2}), ('share({"a": 1}, ["a", "z"])', {'a': 1}), ('share({}, ["a"])', {})],
         '''
def share(card, need):
    return {k: card[k] for k in need if k in card}
''', 'A dict comprehension.', '<p>A verifier that asks for a key the card lacks gets nothing for it.</p>')
K.assign('digest', 'm', 'An SD-JWT digest',
         '<p>Write <code>digest(salt, name, value)</code>. Build the JSON array [salt, name, value] with no spaces, base64url encode it without padding to get the disclosure, then return the base64url (no padding) SHA-256 of the disclosure text.</p>',
         '''
import base64, hashlib, json

def digest(salt, name, value):
    # your code here
    pass
''', [('len(digest("s", "age_over_18", True))', 43), ('digest("a", "b", 1) == digest("a", "b", 1)', True), ('digest("a", "b", 1) == digest("x", "b", 1)', False)],
         '''
import base64, hashlib, json

def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def digest(salt, name, value):
    disclosure = b64u(json.dumps([salt, name, value], separators=(",", ":")).encode())
    return b64u(hashlib.sha256(disclosure.encode()).digest())
''', 'Two base64url steps and one hash.', '<p>A different salt gives a different digest, which is the whole point.</p>')

K.must('Why wallets', 'Prove one fact, hide the rest. eIDAS 2, Regulation (EU) 2024/1183, in force 20 May 2024.')
K.must('Timeline', 'Wallets due 24 Dec 2026, 24 of 27 states late (Euronews, 16 Sep 2026). Businesses accept by 24 Dec 2027, banks July 2027.')
K.must('Roles', 'Issuer signs, holder keeps in a wallet, verifier checks. OpenID4VCI 1.0 (Sep 2025), OpenID4VP 1.0 (Jul 2025), ISO 18013-5.')
K.must('SD-JWT', 'RFC 9901 (Nov 2025): salted disclosures, signed hash list, show only chosen disclosures.')
K.must('Defence', 'Device bound keys, holder approval, verifier registration, status lists, single use copies for unlinkability.')

T = K.topic(
    slug='zt-wallets', topic='zt-wallets', step=(2, 'What comes next', 'zt-d2', 'Digital wallets and careers in identity.', 'Detection and careers'),
    title='Digital identity wallets: verifiable credentials, SD-JWT and the EU wallet', short='Digital wallets', badge='2.1', minutes=40,
    lead='Why carry ID in a wallet app (the EU wallet deadline of 24 December 2026), issuer, holder and verifier, selective disclosure with SD-JWT, and keeping wallets and verifiers honest.',
    desc='digital identity wallet, EUDI wallet, eIDAS 2, verifiable credentials, SD-JWT, RFC 9901, OpenID4VCI, OpenID4VP, HAIP, ISO 18013-5, mDL, selective disclosure, unlinkability, data minimisation',
    summary='Wallets, verifiable credentials and selective disclosure.',
    keywords=['wallets', 'verifiable credentials', 'SD-JWT', 'eIDAS', 'privacy'],
    recap='<p>Show the sticker, not the whole card, and only to someone allowed to ask.</p>',
    added='2026-12-12')
