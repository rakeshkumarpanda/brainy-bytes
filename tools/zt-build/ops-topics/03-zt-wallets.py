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
<h3>The bouncer who learns too much</h3>
<p>You are standing in front of a bar and are supposed to prove that you are 18. You hand over your identity card. The person at the door reads your date of birth. They also read your full name, your address and the number of the card. They needed a single yes. They received your entire data sheet.</p>
{scene('the bouncer and the sticker', '<p>Imagine a bouncer who only needs to see a green “18+” sticker that the government stuck on your card, and can check the sticker is real. He never learns your name or where you live. A wallet works like that sticker.</p>')}
<p>For most people this has never seemed strange, because with a plastic card it is not possible in any other way. You can only show it or not show it. On the internet it is even worse. There you photograph the card and send the picture to a company of which you know nothing. The picture stays there. When the company is broken into, it is in the hands of strangers, together with thousands of others.</p>
<p>A digital wallet can do something that plastic cannot: show a single sentence. &ldquo;Over 18: yes.&rdquo; With the signature of the state, so that it is believable. And nothing else.</p>
<h3>A law and its deadline</h3>
<p>The European Union has made this into a law. Since May 2024 it has been in force. Every member state was to offer its citizens at least one certified wallet by 24 December 2026. For citizens it is voluntary. For certain companies, banks for example, it will be compulsory to accept it from 2027.</p>
{case('EU Digital Identity Wallet rollout', 'Deadline 24 December 2026, Euronews 16 September 2026', 'Only 3 of 27 member states were on track. Italy’s wallet had almost 8 million monthly users, Germany planned January 2027, the Netherlands postponed to late 2027.', 'New identity systems take years. Plan for paper, cards and wallets side by side, and design services that ask for the least data.')}
<p>The box shows how things stood in September. And the date itself? It has passed. According to an analysis that was presented on 27 December 2026 at a congress in Germany, not a single country had a fully certified wallet in the European register on that day. Italy, France and Denmark had apps in use, only without this certificate, and Germany had announced its app for January 2027. The status changes from week to week, so look it up before you quote it.</p>
<p>You should not read this as a failure of the idea. An identity for 450 million people, in 27 countries with different offices and laws, is one of the largest projects of this kind. You can learn from it for smaller projects: the technical standard was finished long before the organisation was.</p>
{risk('The wallet holds high value credentials: national ID, driving licence, diplomas, bank details. A stolen or cloned wallet, or a verifier that asks for too much, harms privacy and enables fraud.')}
<p>This box should be taken seriously. If everything is in one place, then this place becomes valuable. And if showing something becomes so easy, there is a temptation to ask for it everywhere. Today no newsagent asks for your identity card. If it only takes one tap, perhaps some will. A technology that protects data can lead to more data being demanded. Laws are needed against this, and not only cryptography.</p>
''', kw=['digital identity wallet', 'EUDI wallet', 'eIDAS 2', 'Regulation 2024/1183', 'December 2026 deadline', 'verifiable credentials', 'data minimisation'])

K.lesson('roles', 'Issuer, holder, verifier', f'''
<h3>Three people around a certificate</h3>
<p>The university gives you a certificate. You put it in a folder. Years later you show it to an employer. The employer looks at the stamp and believes it. They do not call the university, and the university does not learn where you have applied.</p>
<p>There are three roles in this, and they are exactly the ones of the digital wallet. The issuer writes and signs. That is the state, the university or the bank. The holder keeps it and decides to whom they show it. That is you. The verifier wants to know something and checks the signature. That is the bar, the hotel or the employer.</p>
{flow('Getting and showing a credential', [
    ('Issuer', 'Wallet', 'OpenID4VCI: signed credential, bound to a key in the phone'),
    ('Verifier', 'Wallet', 'OpenID4VP: please show age_over_18'),
    ('Wallet', 'Ana', 'Who is asking and for what. Approve with PIN or face'),
    ('Wallet', 'Verifier', 'Only the chosen facts, plus proof of the phone key'),
    ('Verifier', 'Trust list', 'Is the issuer real and the credential not revoked?')])}
<p>Compare this with &ldquo;Sign in with Google&rdquo;. There the provider is always involved. With each login it learns where you are going. With the wallet the issuer and the verifier do not speak to each other. The state gave you the proof last year. That you are standing in front of a bar tonight, it does not learn. This is an important difference, and it was the intention.</p>
<h3>How much does whom see</h3>
{run('minimal')}
<p>The card in the program has five facts. The café sees one: over 18. The hotel sees two. The bank sees four, because the law requires it to know its customers. The principle behind it is called data minimisation: ask only for what you need for this purpose.</p>
<p>If you build something that has to verify somebody, turn the question round. Do not ask &ldquo;What could be useful to know?&rdquo; but &ldquo;What decision am I making, and what is the smallest fact that is enough for it?&rdquo;. For an age check that is a yes or no and not a date of birth. For delivery it is an address and not a nationality. What you do not have cannot be stolen from you.</p>
<h3>A language for the three</h3>
<p>So that a wallet from Portugal works in a hotel in Finland, everybody has to speak the same language.</p>
{std([
    ['eIDAS 2', 'Regulation (EU) 2024/1183, in force 20 May 2024', 'EU Digital Identity Wallets'],
    ['SD-JWT', 'RFC 9901, November 2025', 'JWTs where the holder picks which claims to show'],
    ['OpenID4VCI', '1.0 final, September 2025', 'Issuing credentials to wallets'],
    ['OpenID4VP', '1.0 final, July 2025', 'Presenting credentials to verifiers'],
    ['HAIP', '1.0, December 2025', 'High assurance profile of OpenID4VC'],
    ['ISO/IEC 18013-5', 'Mobile driving licence', 'In person checks over NFC or Bluetooth']])}
<p>The two most important ones are easy to tell apart. OpenID4VCI is about the way into the wallet: the issuing. OpenID4VP is about the way out of it: the presenting. Both are based on OAuth and OpenID Connect, with which you are already familiar. And the ISO standard is for the moment when two devices are held against each other, for example during a traffic check, without the internet.</p>
<h3>What the verifier has to do</h3>
<p>If you are ever on the side of the verifier, these are the steps. You ask, with a fresh random number, so that nobody can send an old answer. You receive the signed token, a few revealed facts and a signature from the phone.</p>
<p>You check who issued it, and whether this office is on the list of trusted ones. Anyone can sign something, after all. You check the signature of the issuer. You calculate the fingerprints of the facts and look for them in the token. You check whether the signature of the phone fits the key that is in the token, and whether your random number is in it. You look at whether it has expired or been revoked.</p>
<p>And then comes the last step, which is in no technical document: you make your decision and forget the facts. For an age check you store &ldquo;checked on 28 December, over 18: yes&rdquo;. Not the token, not the name, not the date of birth. If somebody asks you later, you can say truthfully that you do not have it.</p>
''', kw=['issuer', 'holder', 'verifier', 'OpenID4VCI', 'OpenID4VP', 'ISO 18013-5', 'mDL', 'trust list', 'key binding'])

K.lesson('sdjwt', 'Selective disclosure with SD-JWT', f'''
<h3>A certificate with scratch fields</h3>
<p>Here is a puzzle. The state has signed a document with five facts. You know that a signature becomes invalid as soon as one changes a single character. How can you then show only one of the facts, without the signature breaking?</p>
<p>Think of a lottery ticket with scratch fields. The ticket has been printed and stamped, with all the fields. You scratch open one. The others remain covered. The stamp is still valid, since it was applied to the entire ticket.</p>
<p>SD-JWT does this with hashes. SD stands for selective disclosure. The issuer does not write the facts into the token. For each fact it calculates a fingerprint and puts only the fingerprints in the token. This is what it signs. The facts themselves it gives you separately.</p>
<p>If you want to show &ldquo;over 18&rdquo;, you send the signed token with all five fingerprints and in addition this one fact in plain text. The verifier calculates the fingerprint of the fact and looks for it in the list. It is there. The list is signed. So the fact is genuine. The other four are fingerprints for them, meaningless rows of characters.</p>
{viz('ztwallet')}
<p>In the animation the café asks for the age, and the wallet shows one of five. In the second suggestion somebody shows a photograph of the entire card, and all five are visible. In the third the bank asks, and it gets more, but still only what it asked for.</p>
<h3>Why there has to be salt in it</h3>
<p>There is a trap here that is easily overlooked. A fingerprint cannot be calculated backwards. But it can be guessed. If a covered fact is &ldquo;over 18&rdquo;, then there are only two possibilities, yes and no. A curious verifier calculates both fingerprints and looks at which one is in the list. For dates of birth there are perhaps 40,000 possibilities, a matter of milliseconds.</p>
<p>So the issuer mixes a random salt into each fact, the same trick as with stored passwords. Now the curious one would have to guess the salt as well, and it has 128 random bits.</p>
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
<p>The program does this for a single fact. The disclosure is a small list with three entries: the salt, the name and the value, in base64url. The digest is its SHA-256 fingerprint. The last line plays the verifier: the fingerprint is in the list, so it is genuine. This is all the magic there is.</p>
{note('Unlinkability matters too. If the same token is shown everywhere, verifiers could compare notes and track you. Wallets can be given many single use copies of a credential to prevent that.', 'tip')}
<p>The note describes a gap that remains. If you always show the same token, then the café and the hotel could compare: &ldquo;This list of fingerprints was here too.&rdquo; They would not know your name, but they would know that it is the same person. So the wallet receives a stack of copies with different salt, and takes a fresh one each time.</p>
''', kw=['SD-JWT', 'RFC 9901', 'selective disclosure', 'disclosure', 'salt', 'digest', 'unlinkability', 'key binding JWT'])

K.lesson('defend', 'Keeping wallets and verifiers honest', f'''
<h3>What can go wrong</h3>
<p>Let us go through the wallet with the eyes of somebody with bad intentions.</p>
<p>They steal your phone. It is locked, and the wallet demands your finger or a PIN in addition. The key is in a special chip and cannot be copied out.</p>
<p>They copy the documents onto another phone. When showing them, the phone has to sign something with the key to which the document was tied when it was issued. The copy does not have this key. A photograph of the ticket is not the ticket.</p>
<p>They set up a false bar and collect data. Verifiers have to register, and your wallet shows you who is asking: &ldquo;Café Central would like to know whether you are over 18.&rdquo; If it is not registered, the wallet warns you.</p>
<p>They have a genuine bar and ask for too much. In the registration there is what it may ask for. If it suddenly wants your address, the wallet notices the difference.</p>
<p>And if you report your phone as lost? The issuer enters the document in a status list. A verifier can look there whether it is still valid. This list is built in such a way that the issuer does not see who is asking about whom.</p>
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
<h3>Questions that remain</h3>
<p>The technology solves a lot, but not everything. What about people without a modern phone? The law says that nobody may be put at a disadvantage because they do not use the wallet. In practice one will have to keep an eye on this. What happens if the battery is empty at the traffic check? And who decides which verifier may ask for what, and who controls it afterwards?</p>
<p>Organisations for digital rights such as EDRi follow this closely and have criticised some of the drafts. If you work in this field, read their objections too and not only the brochures. The best systems have come about because somebody asked the uncomfortable questions early.</p>
{see('zero-trust', 'zt-proofing', 'Identity proofing and recovery', 'How the credential gets issued to the right person.')}
<p>One last thought. The wallet proves that the document is genuine. That it was given to the right person at the time is something that it cannot prove. This depends on what happened on the first day at the office, and that takes us back to the chapter on identity proofing.</p>
<h3>Three people for whom it has to work</h3>
<p>When a system like this is judged, it helps to think of real people and not of &ldquo;the user&rdquo;.</p>
<p>Mrs Silva is 81 and has a phone with buttons. For her there has to be a card that is just as good. If the counter at the office is closed because &ldquo;it is all in the app now&rdquo;, then the system has failed for her.</p>
<p>Dev is on a journey, and his phone falls into a river. How quickly does he get his driving licence back? If the answer is &ldquo;in three weeks, in person at the office at home&rdquo;, then he needs a paper with him.</p>
<p>And Lena has left a violent partner who knows her PIN. She needs a way of blocking the wallet from another device, at once, and nobody may see where she has shown it.</p>
<p>If you build something in the field of identity, take three such people into every meeting. They ask better questions than any checklist.</p>
''', kw=['wallet security', 'device binding', 'verifier registration', 'status list', 'revocation', 'EDRi', 'privacy'])

K.lesson('recap', 'Chapter summary', f'''
<p>A digital wallet shows a single fact with a signature and not the entire card. The issuer signs, the holder decides, and the verifier checks, without the issuer learning about it. SD-JWT puts only salted fingerprints in the signed token, and the holder reveals individual facts for them. A key in the phone protects against copies, registration protects against curious verifiers, and fresh copies protect against tracking. The EU&rsquo;s deadline of 24 December 2026 passed without a complete rollout. When you build a verifier, ask for the smallest fact that is enough for your decision.</p>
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
<p>A wrong belief: &ldquo;With the wallet the state sees everything that I do.&rdquo; In the design the opposite is intended: the issuer is not asked when you show something. Whether a particular app keeps to this is something that can be examined, and for this reason it is important that the source code of such wallets is open.</p>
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
