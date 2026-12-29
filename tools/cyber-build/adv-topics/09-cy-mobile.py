# Advanced 4.2: mobile security. Checked against the Android security documentation (application sandbox, runtime
# permissions from Android 6.0 in 2015, one time permissions in Android 11, approximate location in Android 12,
# network security configuration and user CAs from Android 7.0, APK signature schemes, Google Play Protect, Android
# Keystore and StrongBox, verified boot), the Apple Platform Security Guide (Secure Enclave, code signing, Data
# Protection, App Tracking Transparency in iOS 14.5, Lockdown Mode in iOS 16), the OWASP Mobile Top 10 (2024), OWASP
# MASVS and MASTG, Aviv et al. and Uellenbeck et al. on Android unlock patterns (389,112 patterns), Citizen Lab on
# Pegasus and FORCEDENTRY (2021), Zimperium on Stagefright (2015), public reports on Joker and Anatsa droppers on
# Google Play, and RBI and Google actions against predatory instant loan apps in India (2021 to 2023).
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow, show
from cykit import talk, attack, safe

chapter('cy-mobile')
K = Kit()

K.code('permission_audit', r'''
# Read an Android style manifest and flag permissions that do not fit what the app says it does
import xml.etree.ElementTree as ET          # fine for this fixed text. For files from strangers use defusedxml

MANIFEST = """
<manifest package="com.example.torch">
  <uses-permission name="android.permission.CAMERA"/>
  <uses-permission name="android.permission.READ_CONTACTS"/>
  <uses-permission name="android.permission.READ_SMS"/>
  <uses-permission name="android.permission.ACCESS_FINE_LOCATION"/>
  <uses-permission name="android.permission.INTERNET"/>
</manifest>
"""

DANGEROUS = {"CAMERA", "READ_CONTACTS", "READ_SMS", "RECEIVE_SMS", "ACCESS_FINE_LOCATION",
             "RECORD_AUDIO", "READ_CALL_LOG", "READ_MEDIA_IMAGES"}
NEEDED = {"torch": {"CAMERA"}, "maps": {"ACCESS_FINE_LOCATION", "INTERNET"}, "chat": {"INTERNET", "CAMERA", "RECORD_AUDIO", "READ_CONTACTS"}}

def audit(xml, purpose):
    root = ET.fromstring(xml)
    perms = {p.get("name").split(".")[-1] for p in root.iter("uses-permission")}
    extra = sorted(p for p in perms if p in DANGEROUS and p not in NEEDED[purpose])
    return root.get("package"), sorted(perms), extra

pkg, perms, extra = audit(MANIFEST, "torch")
print("package:", pkg)
print("asks for:", ", ".join(perms))
print("dangerous and unexplained for a torch:", ", ".join(extra) if extra else "none")
print("risk score:", len(extra), "of", len(DANGEROUS), "dangerous permissions beyond its purpose")
''')

K.code('apk_hash', r'''
# Why a repackaged app cannot pass as an update: the signature covers a hash of every byte
import hashlib
import hmac

def digest(app_bytes):
    return hashlib.sha256(app_bytes).hexdigest()

# a stand in for a real signature: only the holder of the key can produce the tag
DEV_KEY = b"developer signing key kept in a hardware module"
ATTACKER_KEY = b"some other key"

def sign(app_bytes, key):
    return hmac.new(key, app_bytes, hashlib.sha256).hexdigest()

def install_update(app_bytes, tag, installed_key):
    expected = sign(app_bytes, installed_key)
    return "installed" if hmac.compare_digest(expected, tag) else "REFUSED: not signed by the same key"

real = b"BrainyBank v2.1: login, balance, transfer"
evil = real + b", send_sms_to_attacker()"
print("real app hash :", digest(real)[:32])
print("evil app hash :", digest(evil)[:32])

print("genuine update           ->", install_update(real, sign(real, DEV_KEY), DEV_KEY))
print("evil app, old signature  ->", install_update(evil, sign(real, DEV_KEY), DEV_KEY))
print("evil app, attacker key   ->", install_update(evil, sign(evil, ATTACKER_KEY), DEV_KEY))
print("\nReal Android signing uses RSA, ECDSA or Ed25519 public key signatures (APK scheme v2 and later),")
print("so the phone needs only the public key. HMAC is used here to keep the example short.")
''')

K.code('lock_maths', r'''
# How strong is a phone lock? PINs, patterns, passwords and the lockout that saves weak ones
import math

def bits(n):
    return math.log2(n)

def count_patterns():
    # Android 3 x 3 pattern: 4 to 9 dots, no dot twice, cannot jump over an unused dot
    skip = {}
    for a, b, mid in [(1, 3, 2), (4, 6, 5), (7, 9, 8), (1, 7, 4), (2, 8, 5), (3, 9, 6), (1, 9, 5), (3, 7, 5)]:
        skip[(a, b)] = skip[(b, a)] = mid
    def walk(cur, used, length):
        if length == 1:
            return 1
        total = 0
        for nxt in range(1, 10):
            if nxt in used:
                continue
            mid = skip.get((cur, nxt))
            if mid and mid not in used:
                continue
            total += walk(nxt, used | {nxt}, length - 1)
        return total
    return sum(walk(s, {s}, L) for L in range(4, 10) for s in range(1, 10))

patterns = count_patterns()
for name, n in [("4 digit PIN", 10 ** 4), ("6 digit PIN", 10 ** 6), ("Android pattern", patterns),
                ("8 character password, 62 symbols", 62 ** 8)]:
    print(f"{name:34s} {n:>16,}  = {bits(n):5.1f} bits")

# with 10 tries before the phone wipes, the chance of guessing a random 6 digit PIN
print(f"\nchance to guess a random 6 digit PIN in 10 tries: {10 / 10 ** 6:.5%}")
# but people pick patterns: in studies, a large share start in the top left corner and use few dots
print("real choices are far from random, so avoid birthdays, 123456 and simple L or Z patterns")
''', long=True)

K.code('pin_check', r'''
# Certificate pinning: compare the hash of the server's public key with a value built into the app
import base64
import hashlib

def spki_pin(public_key_bytes):
    return base64.b64encode(hashlib.sha256(public_key_bytes).digest()).decode()

BANK_KEY = b"bank.example public key bytes (real apps hash the DER encoded SubjectPublicKeyInfo)"
BACKUP_KEY = b"bank.example backup key, kept offline for rotation"
PINS = {spki_pin(BANK_KEY), spki_pin(BACKUP_KEY)}      # always pin a backup key too

def connect(presented_key, chain_trusted):
    if not chain_trusted:
        return "refused: certificate chain not trusted"
    if spki_pin(presented_key) not in PINS:
        return "refused: public key does not match the pin"
    return "connected"

print("pin of the real key:", spki_pin(BANK_KEY)[:24], "...")
print("home Wi-Fi, real certificate        ->", connect(BANK_KEY, chain_trusted=True))
print("café Wi-Fi, fake cert, user CA      ->", connect(b"attacker key", chain_trusted=True))
print("after the bank rotates to backup key ->", connect(BACKUP_KEY, chain_trusted=True))
''')

K.code('storage_scan', r'''
# Insecure data storage: scan an app's files for secrets that should never sit in plain text
import re

app_files = {
    "shared_prefs/settings.xml": '<string name="theme">dark</string><string name="auth_token">eyJhbGciOiJIUzI1NiJ9.eyJ1c2VyIjoiYXNoYSJ9.x1</string>',
    "files/log.txt": "2026-11-22 10:01 login ok user=asha password=Summer@2026",
    "databases/cache.db": "card=4111111111111111 exp=12/29",
    "res/config.json": '{"api_key": "AKIAEXAMPLEKEY123456", "region": "ap-south-1"}',
}

RULES = [
    ("JSON web token", r"eyJ[\w-]+\.[\w-]+\.[\w-]+"),
    ("password in a log", r"password=\S+"),
    ("card number", r"\b(?:\d[ -]?){13,16}\b"),
    ("cloud access key", r"AKIA[0-9A-Z]{16}"),
]

for path, text in app_files.items():
    hits = [name for name, rx in RULES if re.search(rx, text)]
    print(f"{path:28s} {'; '.join(hits) if hits else 'clean'}")

print("\nFix: keep tokens in the Android Keystore or iOS Keychain, never log passwords,")
print("never store card numbers, and keep cloud keys on the server, not inside the app.")
''')

NSC = '''
<!-- res/xml/network_security_config.xml -->
<network-security-config>
  <base-config cleartextTrafficPermitted="false" />
  <domain-config>
    <domain includeSubdomains="true">bank.example</domain>
    <pin-set expiration="2027-06-01">
      <pin digest="SHA-256">7HIpactkIAq2Y49orFOOQKurWxmmSFZhBCoQYcRhJ3Y=</pin>
      <pin digest="SHA-256">fwza0LRMXouZHRC8Ei+4PyuldPDcf3UKgO/04cDM1oE=</pin>
    </pin-set>
  </domain-config>
</network-security-config>
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('idea', 'Why phones need their own security', f'''
<h3>The handbag</h3>
<p>Grandmother&rsquo;s handbag was legendary. Handkerchiefs, peppermints, the key to the cellar, a photo of grandpa, 50 in an envelope for emergencies, a bus timetable from 1994. If somebody had stolen this bag, it would have been a sad day. Then you would have changed the lock on the cellar.</p>
<p>Now empty out your phone in your thoughts. Every photo since 2015. Every conversation, including those with the doctor and those that you had at two in the morning. Where you were on every single day. Your bank. The keys to all your other accounts. And a microphone, a camera and a compass, which are switched on at the moment.</p>
<p>Nobody has ever carried a handbag like this. And you leave it lying on the table when you go to get a coffee.</p>
{wwh('<b>Mobile security</b> protects phones and tablets, the apps on them and the data they hold, from theft, malware, spying and fraud.',
     'Phones hold money, identity, OTPs, location and private conversations, are easy to lose, and connect to untrusted Wi-Fi every day.',
     'Sandboxing and permissions, signed apps from reviewed stores, hardware backed encryption and keys, a strong lock screen, fast updates, careful users, and app developers who follow the OWASP mobile guidance.')}
<p>The good news comes first. Phones were built after we had spent twenty years learning with ordinary computers what goes wrong. On an old PC any program could read all your files. On a phone every app lives in a locked room. It has to ask before it comes out. It has to be signed. And the memory is encrypted, from the first day.</p>
<p>That is why most attacks do not go through the wall. They ring at the door and ask nicely.</p>
{table(['Threat', 'Example', 'Main defence'], [
    ['Malicious or over curious apps', 'Torch apps reading SMS, predatory loan apps copying contacts', 'Permissions, store review, user care'],
    ['Fake apps and repackaged apps', 'Banking trojans installed from a link', 'App signing, official stores, Play Protect'],
    ['Lost or stolen phone', 'Thief opens the banking app', 'Lock screen, encryption, remote wipe'],
    ['Network interception', 'Fake café Wi-Fi', 'TLS, certificate pinning, no user installed profiles'],
    ['Advanced spyware', 'Pegasus zero click exploits', 'Fast updates, Lockdown Mode, reboots'],
    ['SIM swap', 'Attacker moves your number to their SIM', 'App based MFA or passkeys instead of SMS']])}
<p>Go through the middle column and count how often the owner has to do something: install, tap, connect, allow. In four of the six rows they do. This is the reason why you can do a lot for your phone yourself, without understanding a single line of program code. In this chapter we go from the inside to the outside, from the locked room to the network, and at the end we change sides and look at how to build an app so that it does not become a gap itself.</p>
{src('Android security documentation, Apple Platform Security Guide, OWASP Mobile Top 10 (2024), OWASP MASVS and MASTG, Uellenbeck et al. (2013), Citizen Lab (2021), Zimperium (2015), public reports on Joker, Anatsa and predatory loan apps, RBI advisories.')}
''', kw=['mobile security', 'Android', 'iOS', 'smartphone', 'sandbox', 'mobile threats', 'UPI', 'OTP', 'lost phone'])

K.lesson('sandbox', 'The sandbox and permissions: least privilege in your pocket', f'''
<h3>The piano tuner</h3>
<p>The piano tuner comes twice a year. You let him into the living room. He opens the piano, he works for an hour, he leaves. That is how it should be.</p>
<p>Now he says: &ldquo;Before I start, I would need the key to the bedroom. And could I have a quick look through your letters? It is so that the sound can develop better.&rdquo;</p>
<p>You would laugh, and then you would show him the door. With apps we tap &ldquo;Allow&rdquo;.</p>
<p>Every app has a room of its own, the sandbox. In it, it may do whatever it likes. Everything outside, the camera, contacts, messages, location, photos, is behind doors, and for each door it needs a permission.</p>
{viz('cysandbox')}
<p>A torch is installed. In step 2 it wants the camera. That makes sense, because the light belongs to the camera. Then it wants the contacts, &ldquo;to share with friends&rdquo;. The messages, &ldquo;to verify your number&rdquo;. The location, &ldquo;for the weather&rdquo;. The photos, &ldquo;for a background picture&rdquo;. Each request has a friendly little reason. In the end a torch can read your messages.</p>
<p>Set the selection to the old way from before 2015. Then there was one single tap at installation, for everything together, take it or leave it. And then to the last one: you refuse what makes no sense. The torch gets the camera. And imagine, it shines all the same.</p>
{run('permission_audit')}
<p>The program does the same with the list that every app has to carry with it, the manifest. Five permissions, three of them do not fit a torch. This is a question and not a proof. But it is the right question: what does it need this for?</p>
{table(['Permission change', 'When', 'What it gives users'], [
    ['Runtime permissions', 'Android 6.0 (2015), iOS from early versions', 'Ask at first use, allow or deny each one'],
    ['Background location asked separately', 'Android 10 (2019), iOS 13', 'Location only while the app is open'],
    ['One time permissions', 'Android 11 (2020)', 'Access ends when you leave the app'],
    ['Approximate location', 'iOS 14 (2020), Android 12 (2021)', 'A rough area instead of your exact spot'],
    ['App Tracking Transparency', 'iOS 14.5 (2021)', 'Apps must ask before tracking across other apps'],
    ['Photo picker', 'iOS 14, Android 13 and later', 'Share chosen photos, not the whole gallery']])}
<p>Read the table from top to bottom as a story. Every row takes away something that used to be given away as a matter of course. Today you can say: only once. Only roughly. Only these three photos. Use these small options, they were hard won.</p>
<h3>What happened with the loans</h3>
<p>In India there were apps that promised a small loan in five minutes. They wanted access to the contacts, &ldquo;to check creditworthiness&rdquo;. If somebody then paid a day late, or even if they had paid, messages went to everybody in the address book. To the mother, the boss, the neighbours. With insults, sometimes with faked photos. People took their own lives because of this. The central bank issued warnings, and Google threw out thousands of these apps.</p>
<p>Not a single lock was broken for it. Somebody had handed over the letters to the piano tuner.</p>
{note('Check your phone’s privacy dashboard (Android Settings, Security and privacy, or iOS Settings, Privacy and Security) once a month and remove permissions apps no longer need.')}
''', kw=['app sandbox', 'Linux user ID', 'container', 'permissions', 'runtime permissions', 'Android 6.0', 'one time permission', 'approximate location', 'App Tracking Transparency', 'photo picker', 'privacy dashboard', 'loan apps', 'least privilege'])

K.lesson('signing', 'App signing, app stores and fake apps', f'''
<h3>Aunt Hedwig&rsquo;s handwriting</h3>
<p>Every Christmas a letter arrives from Aunt Hedwig. You do not need an identity card from her. You recognise the handwriting. If one day a letter comes in which she asks you to send money to a new account, in a completely different handwriting, then you know straight away: that is not from her.</p>
<p>But what if somebody whom you do not know at all writes to you for the first time? Then the handwriting tells you nothing. You only notice whether it stays the same from now on.</p>
<p>This is how app signing works, with its strength and its weakness. The developer has a secret key and signs every byte of the app with it. When you install it for the first time, the phone remembers the handwriting. From then on it only accepts updates in the same one.</p>
{viz('cysigning')}
<p>Somebody has taken a real bank app, built something nasty into it and packed it up again. In step 2 the old signature no longer fits, because the content has changed. In step 3 he signs it himself. Now the signature is valid, but it is a different handwriting. In step 4 the phone refuses.</p>
<p>Then choose the third case: a completely new app from a link. The signature is valid. There is no old one to compare it with. This is Aunt Hedwig&rsquo;s first letter, only that it is not from Aunt Hedwig. Here the technology cannot help you. It can only warn you.</p>
{run('apk_hash')}
<p><code>73e241bd</code> and <code>55e8584b</code>, two fingerprints that have nothing in common, although only a little was changed. And then three attempts. The real update goes through. The two false ones do not, each for its own reason.</p>
<h3>The way past it</h3>
<p>Because the lock is so good, attackers go round it.</p>
{attack([
    ('Send a link to a fake bank or delivery app', 'Install only from the official store, never enable unknown sources for a link'),
    ('Repackage a real app with hidden code', 'Signature check: updates must come from the original signing key'),
    ('Publish a harmless dropper that downloads malware later', 'Store scanning, Play Protect, and apps that ask for accessibility access without reason are a red flag'),
    ('Abuse accessibility features to read the screen and tap buttons', 'Grant accessibility only to genuine assistive apps, recent Android versions restrict it for sideloaded apps'),
    ('Steal the developer’s signing key', 'Keep signing keys in hardware security modules or Play App Signing')])}
<p>Most of them use the first row. &ldquo;Your parcel is waiting. Install this to follow it.&rdquo; The third row is more patient: a harmless PDF reader is in the official store, works perfectly for three weeks, and then fetches something. And the fourth is the one with the most damage. The accessibility services are there so that blind people can use a phone. They may read the screen and tap for you. An app that has this permission can operate your bank app while the phone is lying on the bedside table. If a game or a parcel app asks for this, then delete it.</p>
<p>Android is making this harder at the moment. Since 30 September 2026, apps from the participating stores in Brazil, Indonesia, Singapore and Thailand have had to come from a developer whose identity is known, and in 2027 this is to spread to all countries. Whoever wants to install something from a stranger all the same has to switch it on, restart, and then wait for 24 hours. That sounds annoying, and it is meant to be. A scammer on the phone who says &ldquo;quickly, now, stay on the line&rdquo; cannot wait for a day.</p>
''', kw=['app signing', 'APK signature', 'signing key', 'repackaged app', 'sideloading', 'unknown sources', 'App Store review', 'Google Play Protect', 'Joker malware', 'Anatsa', 'dropper', 'accessibility abuse', 'Play App Signing'])

K.lesson('device', 'Locks, encryption and the hardware that guards keys', f'''
<h3>The doorkeeper who makes tea</h3>
<p>In front of a room stands a doorkeeper. You have to tell him a number with six digits. If it is wrong, he goes into the kitchen without a word and makes himself some tea. Then you may try again. After the fifth time he bakes a cake as well. After the tenth he burns everything that is in the room.</p>
<p>He does not have to be strong. He just has to be slow.</p>
<p>Six digits are not much. There are a million of them, and an ordinary computer tries that out before you have blinked. If a thief could copy the memory of your phone and guess at home, your PIN would be worth nothing. But he cannot. The key for the memory consists of your PIN and a second number that is burnt into a small chip and never leaves it. So every guess has to go past the doorkeeper. On iPhones he is called the Secure Enclave, and on many Android phones StrongBox.</p>
{run('lock_maths')}
<p>Compare the first three lines. A pattern sounds like a lot, with 389,112 possibilities, but it is less than six digits. And in the second to last line you see what the doorkeeper is worth: 10 attempts at a million, that is 0.001 percent.</p>
{fxs(fx('Choices for an n digit PIN', '10<sup>n</sup>', '6 digits: 1,000,000 = about 19.9 bits.', key=True),
     fx('Chance of guessing in k tries', 'k / N for a random choice', '10 tries on a random 6 digit PIN: 10 / 10<sup>6</sup> = 0.001%.', key=True),
     fx('Android unlock patterns', '389,112 patterns of 4 to 9 dots', 'About 18.6 bits, less than a random 6 digit PIN, and far less as people really choose them.'))}
<p>But only if you have rolled the dice for it. That is the last line. Nobody rolls dice. 1, 2, 3, 4, 5, 6. The birthday. The pattern in the form of the first letter of your name, starting top left like almost everybody&rsquo;s. Then ten attempts are quite a lot.</p>
{table(['Protection', 'Android', 'iPhone'], [
    ['Storage encryption', 'File based encryption, keys tied to the lock screen', 'Data Protection classes, keys tied to the passcode'],
    ['Key hardware', 'TEE and StrongBox, Android Keystore', 'Secure Enclave, Keychain'],
    ['Guess limits', 'Hardware enforced delays, optional wipe', 'Escalating delays, optional wipe after 10 tries'],
    ['Boot integrity', 'Verified Boot checks each stage', 'Secure boot chain from the Boot ROM'],
    ['Lost phone', 'Find My Device', 'Find My iPhone, Activation Lock']])}
<p>Your fingerprint and your face are convenient, and they are compared inside the chip, not in some cloud. But they are the side entrance. The PIN is the main door, and after a restart it is the only one. So make it a good one.</p>
<p>And do one thing today that you cannot make up for later: check whether &ldquo;Find&rdquo; is switched on. On the day on which the phone is lying in a taxi, it is too late.</p>
''', kw=['device encryption', 'file based encryption', 'Data Protection', 'Secure Enclave', 'TEE', 'StrongBox', 'Android Keystore', 'Keychain', 'lock screen', 'PIN', 'unlock pattern', '389,112', 'biometrics', 'verified boot', 'remote wipe', 'Find My'])

K.lesson('network', 'Phones on hostile networks: TLS and certificate pinning', f'''
<h3>The sign at the airport</h3>
<p>You land in a foreign city. A man is standing at the exit with a sign with your name on it. You get into his car. When you think about it, that is quite brave. Anybody can read your name off your luggage and write it on a sign.</p>
<p>Better: he shows a licence from the city. That is what TLS does, the lock in the browser. You do not trust the man but the office that has checked him. On your phone there is a list of around a hundred and fifty such offices.</p>
<p>And now somebody at the café says: &ldquo;For our free Wi-Fi you need to quickly install this certificate.&rdquo; What he is doing is this: he is adding an office to your list. His own. From then on every licence that he prints himself is genuine.</p>
<p>The very careful person has a photo in their pocket. &ldquo;The driver looks like this. If it is somebody else, I am not getting in, no matter what papers he has.&rdquo; This is called certificate pinning. The app carries the fingerprint of the one and only right key.</p>
{viz('cypinning')}
<p>In the café, an app that trusts every office. In step 2 the router shows its home made licence. In step 3 the app believes it. In step 4 the password is gone. Then set it to &ldquo;only system CAs&rdquo;. That is how it has been on Android since 2016, by default. And then to the photo in the pocket. Finally, with the photo at home, to see that everything still works in normal life.</p>
{run('pin_check')}
{show('Pinning in an Android network security configuration', NSC, {3: 'Refuse plain HTTP for the whole app.', 6: 'An expiry date stops the app breaking forever if the pins become out of date.', 7: 'The main key pin.', 8: 'A backup key pin, so the bank can rotate keys.'}, lang='xml')}
<p>This is what it looks like in a real app. Line 8 is the one that people forget. The bank changes its key every few years, that is good and right. If only the old photo is in the app, then on this day no customer gets in any more. That is why you always have a second one with you, of the replacement driver. And line 6 says from when on the photo no longer counts, in case everything goes wrong.</p>
<p>For you as a user there is one single rule from all this: never install a certificate or a &ldquo;profile&rdquo; because a Wi-Fi wants it. Then rather use the mobile network.</p>
''', kw=['public Wi-Fi', 'man in the middle', 'TLS', 'certificate authority', 'user installed CA', 'Wi-Fi profile', 'Android 7', 'network security configuration', 'certificate pinning', 'SPKI pin', 'backup pin', 'key rotation', 'cleartext traffic'])

K.lesson('advanced', 'Spyware, zero click attacks and SIM swaps', f'''
<h3>The marten in the attic</h3>
<p>You have a good door, a good lock, and you do not open to strangers. And yet at three in the morning there is something running around above the bedroom. It is a marten. It did not ring. There was a gap under a roof tile that nobody knew about, as wide as three fingers.</p>
<p>There are attacks for which you do nothing wrong. You tap on nothing. A message arrives, the phone looks at the picture in order to show you a small preview, and in this preview there is a mistake which is exactly three fingers wide. This is called zero click.</p>
{table(['Attack', 'Year', 'How it got in', 'Defence'], [
    ['Stagefright', '2015', 'Malformed video in an MMS, parsed automatically', 'Monthly patches, media code moved into tighter sandboxes'],
    ['Pegasus FORCEDENTRY', '2021', 'Zero click file over iMessage', 'Fast updates, BlastDoor sandbox, Lockdown Mode'],
    ['Coruna and DarkSword kits', '2026', 'A page or an advertisement opened on an iPhone with an old iOS version', 'Updates (Coruna stops at iOS 17.2.1, DarkSword at iOS 18.7), Lockdown Mode'],
    ['Stalkerware', 'Ongoing', 'Installed by someone with access to the phone', 'Lock screen, check device admin and accessibility apps'],
    ['SIM swap', 'Ongoing', 'Number moved to an attacker’s SIM', 'SIM PIN, carrier PIN, app based MFA or passkeys'],
    ['Juice jacking claims', 'Ongoing warnings', 'Data over public USB charging ports', 'Use your own charger, charge only cables, phones ask before data access']])}
<p>Pegasus is the best known. It was sold to governments, for a lot of money per phone, and it was aimed at journalists, lawyers and opposition politicians. For a long time you could therefore say with a clear conscience: this does not concern you.</p>
<p>Since 2026 this is no longer quite true. In March, researchers at Google and iVerify published something about a set of tools called Coruna. It worked against iPhones with older versions, up to iOS 17.2.1, and it was enough to open a page. At first it had been used by spies. Then a gang had it, and put it on fake pages for cryptocurrency. iVerify estimated that at least 42,000 phones had been affected. A second one, DarkSword, worked against some versions of iOS 18, and in autumn both were even hidden in advertisements.</p>
<p>All these gaps had been closed by the time you read about them. With every phone that had been updated. So the most important protection against the most expensive spyware in the world is the button which you have been pushing away with &ldquo;remind me tomorrow&rdquo; for a week.</p>
<p>For those who really are in the crosshairs there is Lockdown Mode, which switches off a lot of comfortable things. Coruna even stopped by itself when it saw this mode.</p>
{note('If you think a phone has spyware, do not try to investigate it yourself first. Back it up, update it, and contact a professional or a digital security helpline. Organisations such as Amnesty Tech and Access Now help people at risk.', 'warn')}
<h3>The form at the post office</h3>
<p>The other attack in the table needs no gap and no program. Imagine that somebody goes to the post office, fills in a form, &ldquo;I have moved&rdquo;, and signs with your name. From tomorrow your letters will arrive at his house. You only notice that it has gone quiet.</p>
<p>This is the SIM swap. Somebody convinces the phone shop that they are you and have lost their SIM card. Your phone suddenly shows &ldquo;No service&rdquo;. And at that moment your codes are arriving at his place.</p>
<p>So if your phone has no network for no reason, in a place where it always has some, then do not wait until tomorrow. Call your provider from another phone, and then the bank. And for the important accounts take something that does not come by text message: an authenticator app, or better still a passkey. In India the central bank has been steering in this direction since April 2026. Every digital payment needs two factors, and besides the code by text message, banks may now also offer other ways.</p>
''', kw=['Stagefright', 'Pegasus', 'NSO Group', 'FORCEDENTRY', 'zero click', 'Citizen Lab', 'Pegasus Project', 'Lockdown Mode', 'stalkerware', 'SIM swap', 'SIM PIN', 'juice jacking', 'security updates'])

K.lesson('owasp', 'Building safer apps: the OWASP Mobile Top 10', f'''
<h3>The recipe in the packet</h3>
<p>A company sells a cake mix. The recipe is secret. So they print it on the inside of the packet, where nobody looks.</p>
<p>Now we are on the other side: you are building an app. The first thing you have to understand is that you are sending your app to people whom you do not know. It is lying in their kitchen. They can cut it open, spread it out, hold it up to the light. Whatever is in there, they have.</p>
{run('storage_scan')}
<p>An app, four files, four finds. A token in the settings. A password in the log, which somebody had printed out while testing. A card number in the cache. And in <code>config.json</code> the key to the company&rsquo;s cloud. This is not an invented example of particularly bad work. It is what testers find in the first hour.</p>
<p>The last line of the output is therefore the answer. Things that belong to the user go into the safe of the phone, the Keystore or the Keychain. Things that belong to the company do not go into the app at all. They stay on the server, and the app gets a ticket that is only valid for a short time.</p>
{table(['OWASP Mobile Top 10 (2024)', 'What goes wrong', 'Fix'], [
    ['M1 Improper credential usage', 'Keys and passwords built into the app', 'Keep secrets on the server, short lived tokens'],
    ['M2 Inadequate supply chain security', 'Unsafe third party libraries and kits', 'Review and update dependencies, lock versions'],
    ['M3 Insecure authentication and authorisation', 'Checks done only in the app, not on the server', 'Enforce every check on the server'],
    ['M4 Insufficient input and output validation', 'Trusting deep links, intents and server data', 'Validate everything that crosses a boundary'],
    ['M5 Insecure communication', 'Plain HTTP, accepting any certificate', 'TLS everywhere, pinning for sensitive apps'],
    ['M6 Inadequate privacy controls', 'Collecting or leaking more personal data than needed', 'Collect less, ask clearly, follow the DPDP Act and GDPR'],
    ['M7 Insufficient binary protections', 'Easy to reverse engineer or tamper with', 'Obfuscation and integrity checks as extra layers'],
    ['M8 Security misconfiguration', 'Debug mode, exported components, backups on', 'Secure defaults, review the manifest'],
    ['M9 Insecure data storage', 'Secrets in plain files, logs or databases', 'Keystore, Keychain, encrypted storage, no secrets in logs'],
    ['M10 Insufficient cryptography', 'Old algorithms, hard coded keys, home made crypto', 'Platform crypto libraries, keys in hardware']])}
<p>The OWASP foundation keeps this list of ten. Look at row 3, that is the packet with the recipe once again, only with a door. If the app checks whether you are an administrator, then somebody can cut out this check. The server has to ask again. Every time. The app is only a polite suggestion.</p>
<p>And with row 7 people often think that it is the most important one: making it hard to read. It is useful, as a last layer. But a secret written in small letters is still printed on the packet.</p>
''', kw=['OWASP Mobile Top 10', 'MASVS', 'MASTG', 'insecure data storage', 'hard coded secrets', 'Keystore', 'Keychain', 'deep links', 'exported components', 'obfuscation', 'root detection', 'jailbreak', 'third party SDK', 'DPDP Act'])

K.lesson('versus', 'Android and iOS security compared', f'''
<h3>The market and the department store</h3>
<p>At the market there are three hundred stalls. You get everything, even things that you do not find anywhere else. Some traders have been there for thirty years, and some will be gone tomorrow. In the department store there is less, somebody has checked it beforehand, and it costs a bit more. You can shop safely at both. You just have to be careful about different things.</p>
{versus('Android and iOS security', ['', 'Android', 'iOS'], [
    ['App sources', 'Play Store plus optional sideloading, since autumn 2026 with a 24 hour wait for unverified developers', 'App Store (other stores in the European Union, Japan and Brazil)'],
    ['Sandbox', 'Per app Linux user ID, SELinux', 'Per app container, strict entitlements'],
    ['Key hardware', 'TEE, StrongBox on many phones', 'Secure Enclave on every recent iPhone'],
    ['Updates', 'Monthly bulletins, speed depends on the phone maker', 'Directly from Apple to all supported iPhones'],
    ['High risk users', 'Advanced Protection settings, Pixel hardware', 'Lockdown Mode'],
    ['Biggest real world risk', 'Old unpatched phones and sideloaded fake apps', 'Phishing and, rarely, targeted spyware']],
    'The phone that gets updates and whose owner refuses unknown apps and odd permissions is the secure one. Buy a phone with a long update promise and install updates promptly.')}
<p>For a long time the first row was the big difference. It is getting smaller from both sides. Apple has had to allow other stores in the European Union since 2024, and since then also in Japan and Brazil. And Google is starting to check who the traders at the market are.</p>
<p>But look at the last row and then at the sentence below it. The question &ldquo;Android or iPhone?&rdquo; is not the important one. A seven year old phone that gets no more updates is a house with a hole in the roof, no matter whose name is on it. So when buying, ask about something that is almost never on the price tag: until when will it get updates? With good manufacturers it is seven years by now.</p>
''', kw=['Android versus iOS', 'SELinux', 'entitlements', 'update policy', 'Advanced Protection'])

K.lesson('levels', 'From beginner to expert', f'''
<p>For a child the piano tuner is enough. &ldquo;What does it need this for?&rdquo; is a question that a seven year old can ask, and they ask it better than we do, because they do not feel embarrassed.</p>
{ladder(
    '<p>Lock your phone, update it, install apps only from the official store, deny permissions that make no sense, and never install profiles or apps that a message asks you to.</p>',
    '<p>Sandbox and per app IDs, runtime permissions, signing and update rules, file based encryption and hardware keys, PIN and pattern maths, TLS and pinning, OWASP Mobile Top 10.</p>',
    '<p>Test apps with MASTG, manage company phones with mobile device management, design pinning with backup keys, keep secrets on the server, and respond to lost devices.</p>',
    '<p>Research exploit chains and sandbox escapes, forensic detection of spyware (as Citizen Lab and Amnesty Tech do), and new platform defences such as memory tagging.</p>')}
{grow('Keep your own phone safe and spot fake apps.',
      'Explain how phones isolate apps and protect data.',
      'Build, test and manage mobile apps and fleets securely.')}
''', kw=['beginner', 'expert', 'mobile device management', 'MDM', 'memory tagging'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the tailor&rsquo;s shop in Hội An</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Hội An, on the coast of Vietnam, Mrs. Lành has a small tailor&rsquo;s shop. The customers are travellers. They choose their fabric today and collect the suit tomorrow. All the measurements are in her phone, the photos of the customers with the fabric at their shoulder, the conversations, and the bank.</p>
<p>One evening a message comes from a delivery service. The silk from Bảo Lộc cannot be delivered, the address is not clear. Please install the app to confirm it. She is in fact waiting for silk. She taps on it. The phone says that it does not know where this app comes from. There is a picture with arrows in the message explaining what you have to switch on.</p>
<p>Her grandson Khoa, 13, is doing his homework at the cutting table. &ldquo;Why is it explaining how to switch off the warning?&rdquo; he asks without looking up.</p>
<p>She looks at the arrows for a while. Then she rings the silk weaver, whom she has known for thirty years. The silk is on the bus. It will come tomorrow, as it always does, with the driver, who gets a coffee for it.</p>
<p>Khoa puts his maths book aside. They sit down with the phone and go through all the apps, one after another, and he reads out what each may do. A calculator that knows her location. A game that she has never played and that may listen to the microphone. An app for measuring tapes, which has the contacts. &ldquo;What does it need this for?&rdquo; he asks each time, in the same tone, and each time she has to laugh a bit more. In the end nineteen of forty four are left.</p>
<p>Then he finds the system update. It has been waiting since February. &ldquo;I did not want it to break anything,&rdquo; says Mrs. Lành. &ldquo;All the measurements are in there.&rdquo; So first they make a copy of the measurements. That takes until half past ten. Then they press the button and drink tea.</p>
<p>The next morning everything is still there. At noon a customer asks for the Wi-Fi password. Mrs. Lành gives it to him. It is a second network now, only for guests. Khoa had gone on reading.</p>
<p>On the wall above the cutting table there is now a sheet of paper, in his handwriting: &ldquo;1. What does it need this for? 2. Who says so? 3. Ring.&rdquo; The customers think that it is about sewing.</p>
<h3>A wrong belief: &ldquo;Nobody is interested in my phone&rdquo;</h3>
<p>That is true. Nobody is interested in you. They are interested in phones, all of them at the same time, and yours happened to have an old version when the advertisement loaded.</p>
<p>And even if there is nothing in yours: there are other people in it. The number of your sister. The photo of your friend&rsquo;s child. The address of the colleague who has moved because she did not want to be found. You are not only looking after your own handbag. Everybody has put something of theirs into it.</p>
<h3>What you should take with you</h3>
<ul><li>Ask with every permission: what does it need this for?</li><li>Do not install anything from a link. And if an app wants to operate your phone for you, get rid of it.</li><li>Six random digits plus a slow chip is good. Your birthday is not.</li><li>Never add an office to your phone&rsquo;s list for a free Wi-Fi.</li><li>Install updates on the same day. They close the holes that others already know about.</li><li>No network for no reason is an alarm.</li><li>Whoever builds apps: everything inside the packet can be read. Secrets stay on the server.</li></ul>
<p>Something for today: open the list of permissions in your settings and look at who may use your microphone. Only this one list. Most people find somebody there whom they had not invited.</p>
{recap([
    '<b>Why</b>: phones hold money, identity, OTPs and location, and join untrusted networks daily.',
    '<b>Sandbox and permissions</b>: per app isolation, runtime permissions (Android 6.0, 2015), one time and approximate access, App Tracking Transparency. Least privilege, loan app abuse.',
    '<b>Signing</b>: updates must match the installed app’s key, repackaged apps fail, new fake apps need user caution. Joker, Anatsa, Play Protect.',
    '<b>Device</b>: file based encryption, Secure Enclave, TEE and StrongBox, guess limits. 10<sup>n</sup> PINs, 389,112 patterns.',
    '<b>Network</b>: TLS, user CAs ignored since Android 7, certificate pinning with backup pins.',
    '<b>Advanced</b>: Stagefright 2015, Pegasus FORCEDENTRY 2021, Lockdown Mode, SIM swaps. Update promptly.',
    '<b>Apps</b>: OWASP Mobile Top 10 (2024), secrets in Keystore or Keychain, nothing secret inside the app.'],
    'Advanced 4.3: IoT and industrial control security, where the computers run cameras, factories and power grids.')}
{files('Three tasks: flag extra permissions, compare a certificate pin, and count PIN guesses.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A torch app asks to read your SMS messages. What should you do?', ['Allow it', 'Deny it, a torch has no reason to read messages', 'Uninstall your SMS app', 'Restart the phone'], 1, 'Least privilege.', 'Permissions should match what the app does.')
K.quiz('e', 'Where is the safest place to install apps from?', ['A link in a WhatsApp message', 'The official app store, checking the developer name', 'Any website', 'A Bluetooth file from a stranger'], 1, 'Reviewed and signed.', 'Fake apps mostly spread through links.')
K.quiz('e', 'Why should you install phone updates quickly?', ['They change the wallpaper', 'They fix security holes that attackers already know about', 'They free memory', 'They are optional'], 1, 'Patches.', 'Most attacks use bugs that already have fixes.')
K.quiz('e', 'A café Wi-Fi page asks you to install a security certificate to get online. You should', ['Install it', 'Refuse and use mobile data instead', 'Install it only once', 'Share it with friends'], 1, 'Trusted authorities.', 'A user installed CA can let the network read your traffic.')
K.quiz('m', 'What does the app sandbox do?', ['Speeds up apps', 'Keeps each app’s files and memory separate from other apps', 'Encrypts the network', 'Hides the app icon'], 1, 'A locked room.', 'On Android each app gets its own Linux user ID.')
K.quiz('m', 'Why can an attacker not ship a repackaged app as an update to your real app?', ['Stores do not allow updates', 'The update must be signed with the same key as the installed app', 'Apps cannot be changed', 'The phone checks the icon'], 1, 'Signing keys.', 'The attacker does not have the developer’s private key.')
K.quiz('m', 'Why is a 6 digit PIN reasonably strong on a phone but weak on a website without limits?', ['Phones use bigger digits', 'Hardware on the phone limits and delays guesses and can wipe after 10 tries', 'Websites store PINs in plain text', 'It is not'], 1, 'Guess limits.', 'Every guess must go through the secure chip.')
K.quiz('m', 'What does certificate pinning check?', ['The Wi-Fi password', 'That the server’s public key matches a value built into the app', 'The phone model', 'The app version'], 1, 'Public key hash.', 'Even a certificate from a trusted CA is refused if the key does not match.')
K.quiz('m', 'Which defence best protects against SIM swap attacks on your accounts?', ['A longer SMS', 'Using an authenticator app or passkeys instead of SMS codes', 'Turning off Wi-Fi', 'A new phone case'], 1, 'Do not depend on the number.', 'A SIM swap gives the attacker your SMS codes.')
K.quiz('h', 'What made the Pegasus FORCEDENTRY exploit "zero click"?', ['It needed one click', 'It infected the phone through a file sent over iMessage without any tap', 'It used Bluetooth', 'It required physical access'], 1, 'No interaction.', 'Citizen Lab found it in 2021.')
K.quiz('h', 'Since Android 7, which certificate authorities do apps trust by default?', ['All, including user installed ones', 'Only system CAs, unless the app opts in to user CAs', 'None', 'Only Google'], 1, 'Network security configuration.', 'This blocks the fake profile trick for most apps.')
K.quiz('h', 'Which OWASP Mobile risk covers a cloud access key found inside an app?', ['M5 Insecure communication', 'M1 Improper credential usage', 'M7 Binary protections', 'M4 Input validation'], 1, 'Credentials in the app.', 'Keep secrets on the server.')
K.quiz('h', 'Why should pinned apps include a backup pin?', ['To double the speed', 'So the server can change keys without breaking the app', 'Because one pin is illegal', 'To support Wi-Fi'], 1, 'Key rotation.', 'Without it, a key change locks every user out.')
K.quiz('x', 'In the style of a Stanford CS 155 question: how many bits of strength does a random 6 digit PIN have?', ['6', 'About 19.9', '24', '64'], 1, 'log<sub>2</sub> 10<sup>6</sup>.', '6 &times; 3.32 &asymp; 19.93.')
K.quiz('x', 'In the style of an IIIT Hyderabad mobile security exam: why are Android unlock patterns weaker in practice than their 389,112 count suggests?', ['The count is wrong', 'People choose a small set of common shapes and starting corners', 'Patterns are stored in plain text', 'Patterns cannot be locked'], 1, 'Human choice.', 'Real entropy is far below log<sub>2</sub> 389,112.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Choices for a 4 digit PIN?', '10000', '10<sup>4</sup>.', ['Each digit has 10 options.', '10 &times; 10 &times; 10 &times; 10.', eq('10,000')], check=10 ** 4)
K.calc('e', 'Chance to guess a random 4 digit PIN in 10 tries, as a percentage?', '0.1', '10 / 10,000.', ['10 / 10,000 = 0.001.', '&times; 100.', eq('0.1%')], check=10 / 10 ** 4 * 100)
K.calc('e', 'A torch app asks for 5 permissions and needs only 1. How many should you deny?', '4', '5 &minus; 1.', ['Keep the camera.', 'Deny the rest.', eq('4')], check=4)
K.calc('m', 'Bits of strength of a random 6 digit PIN? Round to 2 decimals.', '19.93', 'log<sub>2</sub> 10<sup>6</sup>.', ['6 &times; log<sub>2</sub> 10.', 'log<sub>2</sub> 10 &asymp; 3.3219.', eq('&asymp; 19.93')], check=round(math.log2(10 ** 6), 2))
K.calc('m', 'Bits for the 389,112 Android patterns? Round to 2 decimals.', '18.57', 'log<sub>2</sub>.', ['log<sub>2</sub> 389,112.', '2<sup>18</sup> = 262,144, 2<sup>19</sup> = 524,288.', eq('&asymp; 18.57')], check=round(math.log2(389112), 2))
K.calc('m', 'An 8 character password from 62 symbols. Bits? Round to 1 decimal.', '47.6', '8 &times; log<sub>2</sub> 62.', ['log<sub>2</sub> 62 &asymp; 5.954.', '&times; 8.', eq('&asymp; 47.6')], check=round(8 * math.log2(62), 1))
K.calc('m', 'A pin is SHA-256 of a public key. How many bits long is it?', '256', 'SHA-256 output.', ['32 bytes.', '&times; 8.', eq('256 bits')], check=256)
K.calc('h', 'Base64 length of a 32 byte pin, including padding?', '44', '4 &times; &lceil;n / 3&rceil;.', ['&lceil;32 / 3&rceil; = 11.', '4 &times; 11.', eq('44 characters')], check=4 * math.ceil(32 / 3))
K.calc('h', 'A phone delays guesses by 1 hour after the first 9. How many hours to try all 6 digit PINs at worst? (Ignore wipe)', '999991', 'Every guess after 9 costs an hour.', ['10<sup>6</sup> guesses in all.', 'The first 9 are free.', eq('999,991 hours, about 114 years')], check=10 ** 6 - 9)
K.calc('h', 'Stagefright put about 950 million phones at risk. Suppose 70% were patched within a year. How many million stay exposed?', '285', '30% of 950.', ['1 &minus; 0.7 = 0.3.', '0.3 &times; 950.', eq('285 million')], check=round(0.3 * 950))
K.calc('x', 'With a wipe after 10 tries, the chance an attacker opens a phone whose owner used one of the 20 most common 6 digit PINs (assume those 20 cover 10% of users, evenly). Round to 3 decimals.', '0.05', '10 of the 20 common PINs.', ['Each common PIN covers 0.1 / 20 = 0.005 of users.', 'Trying the top 10 covers 10 &times; 0.005.', eq('0.05, one phone in twenty')], check=round(10 * 0.1 / 20, 3))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('extra_perms', 'e', 'Flag unnecessary permissions',
         '<p>Write <code>extra(asked, needed)</code> that returns a sorted list of permissions in <code>asked</code> that are not in <code>needed</code>.</p>',
         '''
def extra(asked, needed):
    # your code here
    pass
''', [('extra(["CAMERA", "READ_SMS", "READ_CONTACTS"], ["CAMERA"])', ['READ_CONTACTS', 'READ_SMS']), ('extra(["CAMERA"], ["CAMERA"])', []), ('extra([], ["INTERNET"])', [])],
         '''
def extra(asked, needed):
    return sorted(set(asked) - set(needed))
''', 'A set difference does it in one line.', '<p>App review teams and tools like the permission audit program do this at scale, then ask developers to justify every extra permission.</p>')
K.assign('pin_match', 'm', 'Check a certificate pin',
         '<p>Write <code>pin_ok(key_bytes, pins)</code> that computes the base64 encoded SHA-256 of <code>key_bytes</code> and returns True if it is in the set <code>pins</code>.</p>',
         '''
import base64
import hashlib

def pin_ok(key_bytes, pins):
    # your code here
    pass
''', [('pin_ok(b"bank", {base64.b64encode(hashlib.sha256(b"bank").digest()).decode()})', True),
      ('pin_ok(b"attacker", {base64.b64encode(hashlib.sha256(b"bank").digest()).decode()})', False),
      ('pin_ok(b"backup", {base64.b64encode(hashlib.sha256(b"bank").digest()).decode(), base64.b64encode(hashlib.sha256(b"backup").digest()).decode()})', True)],
         '''
import base64
import hashlib

def pin_ok(key_bytes, pins):
    pin = base64.b64encode(hashlib.sha256(key_bytes).digest()).decode()
    return pin in pins
''', 'hashlib.sha256(...).digest() gives bytes. base64.b64encode(...).decode() gives the string form.', '<p>The third test is the backup pin at work: the bank rotated to its backup key and the app kept working.</p>')
K.assign('guess_hours', 'h', 'How long does a brute force take?',
         '<p>A phone allows <code>free</code> guesses with no delay, then makes every further guess wait <code>delay</code> seconds. Write <code>worst_hours(digits, free, delay)</code> that returns the worst case time in hours to try every PIN of that many digits, rounded to 1 decimal.</p>',
         '''
def worst_hours(digits, free, delay):
    # your code here
    pass
''', [('worst_hours(4, 5, 30)', 83.3), ('worst_hours(6, 9, 3600)', 999991.0), ('worst_hours(4, 10000, 30)', 0.0)],
         '''
def worst_hours(digits, free, delay):
    total = 10 ** digits
    slow = max(0, total - free)
    return round(slow * delay / 3600, 1)
''', 'Count all PINs, subtract the free guesses (not below zero), multiply by the delay and convert seconds to hours.', '<p>Even a 4 digit PIN takes days with a 30 second delay. Delays plus an optional wipe are what make short PINs workable on phones.</p>')

K.must('Why mobile is special', 'Phones hold money, OTPs, identity and location, are easily lost and join untrusted networks. Both Android and iOS were built with sandboxing, permissions, signing and hardware keys.')
K.must('Sandbox and permissions', 'Per app Linux user ID or container. Runtime permissions from Android 6.0 (2015), one time (Android 11), approximate location (iOS 14, Android 12), App Tracking Transparency (iOS 14.5). Deny what makes no sense.')
K.must('Signing and stores', 'Updates must be signed by the installed app’s key. Repackaged apps fail, brand new fake apps need user caution. Sideloading, Play Protect, Joker, Anatsa droppers, accessibility abuse.')
K.must('Device protection', 'File based encryption and Data Protection, Secure Enclave, TEE, StrongBox, Keystore, Keychain. Guess limits and wipe. PIN 10<sup>n</sup>, 389,112 patterns (18.6 bits), human choice is weaker. Find My.')
K.must('Network', 'TLS, user installed CAs ignored by default since Android 7, certificate pinning of the public key hash with a backup pin. Never install Wi-Fi profiles from a portal.')
K.must('Advanced threats', 'Stagefright (2015, about 950 million phones), Pegasus FORCEDENTRY zero click (2021), Lockdown Mode (iOS 16), stalkerware, SIM swaps. Update and reboot.')
K.must('OWASP Mobile Top 10 (2024)', 'M1 credentials, M2 supply chain, M3 authentication, M4 validation, M5 communication, M6 privacy, M7 binary protection, M8 misconfiguration, M9 data storage, M10 cryptography. MASVS and MASTG.')

T = K.topic(
    slug='cy-mobile', topic='cy-mobile', step=(4, 'Beyond the web', 'cy-a4', 'Security for people, phones, connected devices, industrial systems and the APIs that link them.', 'Advanced'),
    title='Mobile security: sandboxes, permissions, signing and the OWASP Mobile Top 10', short='Mobile security', badge='4.2', minutes=80,
    lead='How phones keep apps apart and data safe, and how attackers get around that: sandboxes and permissions, app signing and fake apps, lock screens, encryption and secure hardware, café Wi-Fi and certificate pinning, spyware and SIM swaps, and the OWASP Mobile Top 10 for app developers.',
    desc='mobile security, Android, iOS, app sandbox, permissions, runtime permissions, App Tracking Transparency, app signing, sideloading, Play Protect, fake apps, Joker, Anatsa, loan apps, device encryption, Secure Enclave, StrongBox, Keystore, Keychain, PIN, unlock pattern, biometrics, certificate pinning, network security configuration, user CA, Stagefright, Pegasus, zero click, Lockdown Mode, SIM swap, OWASP Mobile Top 10, MASVS, MASTG',
    summary='Sandboxes and permissions, signing and fake apps, device encryption and lock maths, TLS and pinning, spyware and SIM swaps, and the OWASP Mobile Top 10.',
    keywords=['mobile security', 'Android', 'iOS', 'permissions', 'app signing', 'certificate pinning', 'Secure Enclave', 'Pegasus', 'SIM swap', 'OWASP Mobile Top 10'],
    recap='<p>Update the phone, lock it well, install only from the official store, give apps only the permissions their job needs, and as a developer keep every secret off the device.</p>',
    added='2026-11-22')
