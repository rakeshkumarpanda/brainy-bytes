# Cloud 2.1: mobile app defence. Checked against the OWASP Mobile Application Security Verification Standard (MASVS v2,
# control groups STORAGE, CRYPTO, AUTH, NETWORK, PLATFORM, CODE, RESILIENCE and PRIVACY), the OWASP MASTG testing guide,
# the OWASP Mobile Top 10 2024 (M1 Improper Credential Usage to M10 Insufficient Cryptography), Android documentation
# on the Keystore, the Network Security Config (cleartext traffic off by default from Android 9, API 28), allowBackup and
# exported components, Apple documentation on the Keychain, the Secure Enclave and App Transport Security, the Play
# Integrity API and App Attest, the open source MobSF scanner, and Check Point Research's May 2021 report that 23
# Android apps with misconfigured cloud services and keys inside the app exposed data of over 100 million users.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-mobile')
K = Kit()

K.code('secretscan', r'''
# Scan strings pulled from your own app build for secrets that should never ship (made up strings)
import re
PATTERNS = {"cloud access key id": r"AKIA[0-9A-Z]{16}", "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
            "generic api key": r"api[_-]?key\s*[:=]\s*\S{12,}", "database url with password": r"\w+://\w+:[^@\s]+@"}
strings = ["Welcome back!", "https://api.shop.example/v2", "AKIAEXAMPLE000000000",
           "api_key = sk_test_0000EXAMPLE0000", "postgres://app:Winter2026@db.shop.example/main",
           "-----BEGIN RSA PRIVATE KEY-----"]
for s in strings:
    hits = [name for name, rx in PATTERNS.items() if re.search(rx, s)]
    if hits:
        print("FOUND", ", ".join(hits), "->", s[:24] + "...")
print("Fix: keep secrets on the server, give the app short lived tokens, and rotate anything that already shipped.")
''')

K.code('manifest', r'''
# Review Android manifest settings that often cause trouble (made up app)
manifest = {"debuggable": True, "allowBackup": True, "usesCleartextTraffic": True,
            "components": [("MainActivity", True, None), ("PaymentActivity", True, None),
                           ("SyncService", False, None), ("ShareReceiver", True, "com.shop.permission.SHARE")]}
if manifest["debuggable"]: print("debuggable=true: never ship a debug build to the store")
if manifest["allowBackup"]: print("allowBackup=true: exclude tokens and private files from backups")
if manifest["usesCleartextTraffic"]: print("cleartext traffic allowed: remove it, use HTTPS only")
for name, exported, permission in manifest["components"]:
    if exported and name != "MainActivity" and not permission:
        print(f"{name}: exported with no permission, other apps can start it")
''')

K.code('storage', r'''
# Pick the right place for each kind of data (made up items)
items = [("sign in refresh token", "secret"), ("theme colour", "public"), ("cached account statement", "personal"),
         ("encryption key for the local database", "key"), ("crash log", "public")]
PLACE = {"secret": "Keystore or Keychain, or encrypted with a key held there",
         "key": "generated inside Keystore or Keychain, never written to a file",
         "personal": "app private storage, encrypted, excluded from backup, deleted on sign out",
         "public": "normal app private storage is fine"}
for item, kind in items:
    print(f"{item:38} -> {PLACE[kind]}")
''')

K.code('pinning', r'''
# Public key pinning with a backup pin, so certificate renewal does not break the app (made up hashes)
PINS = {"sha256/AAAAcurrentKEYhash=", "sha256/BBBBbackupKEYhash="}
servers = [("today", "sha256/AAAAcurrentKEYhash="), ("after planned key rotation", "sha256/BBBBbackupKEYhash="),
           ("network with a fake certificate", "sha256/ZZZZunknownKEYhash=")]
for when, presented in servers:
    print(f"{when:32}", "connect" if presented in PINS else "REFUSE: key not pinned")
print("Always ship at least two pins, and plan rotations, or a renewal can lock every user out.")
''')

K.code('perms', r'''
# Ask only for permissions the app really uses (made up app)
requested = ["CAMERA", "ACCESS_FINE_LOCATION", "READ_CONTACTS", "POST_NOTIFICATIONS", "READ_SMS"]
used_by_features = {"CAMERA": "scan cheque", "POST_NOTIFICATIONS": "payment alerts"}
for p in requested:
    if p in used_by_features:
        print(f"{p:22} keep, used for {used_by_features[p]}")
    else:
        print(f"{p:22} REMOVE, no feature uses it")
''')

NETCFG = '''<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
  <base-config cleartextTrafficPermitted="false" />
  <domain-config>
    <domain includeSubdomains="true">api.shop.example</domain>
    <pin-set expiration="2027-06-30">
      <pin digest="SHA-256">AAAAcurrentKEYhash=</pin>
      <pin digest="SHA-256">BBBBbackupKEYhash=</pin>
    </pin-set>
  </domain-config>
</network-security-config>'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why mobile apps need their own defences', f'''
{talk('Your phone app runs on a device you do not control, and anyone can download it and look inside. So a mobile app must assume three things: the code can be read, the phone may be lost or infected, and the network may be hostile. In May 2021, Check Point researchers looked at 23 Android apps and found cloud databases left open and keys written inside the apps, together exposing data of over 100 million users. OWASP keeps two free guides for this work: the Mobile Top 10, updated in 2024, lists the biggest risks, and MASVS lists what a secure app must do, with the MASTG explaining how to test each point.')}
{risk('Secrets inside the app, data stored in plain text, or traffic without proper TLS can expose every user at once, because every user runs the same code.')}
{wwh('Mobile app defence is building phone apps that keep secrets off the device, store data safely, talk only over strong TLS, ask for few permissions and resist tampering.',
     'Apps hold banking, health and personal data on devices that get lost, shared, rooted or infected, and their code is public.',
     'Keep secrets on the server, use the Keystore and Keychain, enforce HTTPS, review the manifest and permissions, scan builds with MobSF, and verify against MASVS.')}
{viz('ehmobile')}
''', kw=['mobile security', 'Android', 'iOS', 'OWASP Mobile Top 10 2024', 'MASVS', 'MASTG', 'Check Point 2021', 'hardcoded secrets'])

K.lesson('top10', 'The OWASP Mobile Top 10 (2024) and MASVS', f'''
{talk('The 2024 Mobile Top 10 moved credential mistakes and supply chain risks to the top, and added privacy as its own item. MASVS turns these risks into requirements grouped by area, so a team can say for example that the app meets MASVS-STORAGE and MASVS-NETWORK. Use the Top 10 to explain risk to people, and MASVS as the checklist for building and testing.')}
{table(['Mobile Top 10 2024', 'Plain meaning', 'MASVS area that helps'], [
    ['M1 Improper Credential Usage', 'Keys or passwords inside the app, or misused tokens', 'MASVS-AUTH, MASVS-STORAGE'],
    ['M2 Inadequate Supply Chain Security', 'Risky libraries and SDKs, or a weak build pipeline', 'MASVS-CODE'],
    ['M3 Insecure Authentication or Authorization', 'Checks done only in the app, not the server', 'MASVS-AUTH'],
    ['M4 Insufficient Input and Output Validation', 'Trusting data from links, other apps or the server', 'MASVS-CODE, MASVS-PLATFORM'],
    ['M5 Insecure Communication', 'Cleartext traffic or weak certificate checks', 'MASVS-NETWORK'],
    ['M6 Inadequate Privacy Controls', 'Collecting or leaking more personal data than needed', 'MASVS-PRIVACY'],
    ['M7 Insufficient Binary Protections', 'Easy to modify or copy the app', 'MASVS-RESILIENCE'],
    ['M8 Security Misconfiguration', 'Debug builds, open components, backups of secrets', 'MASVS-PLATFORM'],
    ['M9 Insecure Data Storage', 'Personal data in plain files or logs', 'MASVS-STORAGE'],
    ['M10 Insufficient Cryptography', 'Weak or home made encryption, keys in code', 'MASVS-CRYPTO']])}
''', kw=['OWASP Mobile Top 10 2024', 'M1 Improper Credential Usage', 'M2 supply chain', 'M5 Insecure Communication', 'M6 privacy', 'M9 Insecure Data Storage', 'MASVS-STORAGE', 'MASVS-NETWORK', 'MASVS-PRIVACY', 'MASVS-RESILIENCE'])

K.lesson('secrets', 'Keep secrets off the phone', f'''
{talk('Anything shipped inside an app can be found, however well it is hidden, because the app runs on the reader’s own device. So the app should never contain long lived secrets such as cloud access keys, database passwords or payment provider secret keys. Instead, the user signs in, the server gives the app a short lived token, and the server holds the real secrets and checks every request. Scan each build for secrets before release, and if one has already shipped, rotate it on the server, because removing it from the next version does not remove it from copies people already downloaded.')}
{run('secretscan')}
''', kw=['hardcoded secrets', 'API keys in apps', 'short lived tokens', 'server side checks', 'secret scanning', 'rotation', 'M1'])

K.lesson('storage', 'Storing data safely on the device', f'''
{talk('Both platforms give each app a private folder that other apps cannot read, and both provide a secure key store: the Android Keystore and the iOS Keychain, often backed by special hardware such as the Secure Enclave on iPhones. Keys created there cannot be copied out. Store tokens there, or encrypt data with a key that lives there. Keep personal data out of logs, screenshots in the app switcher and the clipboard. Exclude sensitive files from backups, and delete cached personal data when the user signs out.')}
{run('storage')}
{run('manifest')}
{note('Encryption with a key written in the code is not real protection. The key ships to everyone, so one person can decrypt every user’s data.', 'warn')}
''', kw=['Android Keystore', 'iOS Keychain', 'Secure Enclave', 'app sandbox', 'private storage', 'allowBackup', 'debuggable', 'exported components', 'logs', 'clipboard', 'M9'])

K.lesson('network', 'Network security: HTTPS, ATS and pinning', f'''
{talk('Every connection should use HTTPS with normal certificate checks. Android blocks cleartext HTTP by default for apps targeting Android 9 or later, and iOS App Transport Security does the same, so the safe step is simply not to switch those protections off. Some high risk apps, such as banking apps, add certificate or public key pinning, which means the app only trusts specific keys for its own server. Pinning blocks fake certificates on hostile networks, but it must include a backup pin and an expiry date, or a normal certificate renewal can break the app for everyone.')}
{show('Android Network Security Config with pinning', NETCFG, {2: 'No plain HTTP anywhere in the app.', 5: 'After this date the pins stop applying, so a forgotten config cannot lock users out forever.', 6: 'The key used today.', 7: 'A backup key, kept offline, ready for the next rotation.'}, 'xml')}
{run('pinning')}
''', kw=['HTTPS', 'TLS', 'cleartext traffic', 'Network Security Config', 'App Transport Security', 'certificate pinning', 'public key pinning', 'backup pin', 'pin expiration', 'M5'])

K.lesson('platform', 'Permissions, privacy, integrity and testing', f'''
{talk('Ask only for permissions a feature really uses, ask at the moment they are needed, and explain why. Fewer permissions means less damage if the app is ever misused, and it builds trust. For high value apps, the server can ask the platform whether the app and device look genuine, using the Play Integrity API on Android or App Attest on iOS, and treat failures as a risk signal rather than proof. Test every release: MobSF scans an app package for common issues, and the MASTG explains manual checks for each MASVS control.')}
{run('perms')}
{steps('A release checklist for a mobile team', ['Run a secret scan and MobSF on the release build.',
       'Confirm debuggable is false and cleartext traffic is off.',
       'Check exported components and requested permissions.',
       'Verify tokens are in the Keystore or Keychain and are short lived.',
       'Record which MASVS controls were tested and their results.'])}
''', kw=['permissions', 'least privilege', 'privacy', 'Play Integrity API', 'App Attest', 'MobSF', 'MASTG', 'release checklist', 'M6', 'M8'])

K.lesson('setup', 'Setting it up: test your own app safely', f'''
{setup('A mobile defence lab', [
    ['Emulator', 'Install Android Studio and create an emulator with a Google APIs image. On a Mac, Xcode includes the iOS Simulator.'],
    ['Sample app', 'Build a tiny app of your own, or use OWASP’s MASTG practice apps, which are made for learning.'],
    ['MobSF', 'Run MobSF in Docker: <code>docker run -it -p 8000:8000 opensecurity/mobile-security-framework-mobsf</code>, then upload your own APK.'],
    ['Secret scan', 'Run gitleaks or trufflehog on your app’s source before each release.'],
    ['Network check', 'Add a Network Security Config with cleartext off, and confirm an http:// call fails in the emulator.'],
    ['Rule', 'Only test apps you built or practice apps made for testing. Store apps belong to their owners.']])}
{lab('Build a small app that stores a fake token, first in plain settings and then in the Keystore or Keychain. Scan both builds with MobSF and write down what changed in the report.')}
''', kw=['setup', 'Android Studio', 'emulator', 'Xcode', 'iOS Simulator', 'MobSF', 'Docker', 'gitleaks', 'trufflehog', 'MASTG practice apps', 'lab'])

K.lesson('teams', 'Red, Blue and Purple for mobile', f'''
{teams('With written permission from the app owner, tests the app against MASVS using the MASTG, focusing on storage, network and server checks.',
       'Builds secure defaults into the app and its API, scans every release, watches API abuse and integrity signals, and rotates any leaked secret.',
       'Agrees a test plan with developers, runs MASVS checks together each release, and turns findings into automated pipeline checks.')}
{detect('Mobile warning signs', [
    ['Secret found in a release build', 'Secret scan, MobSF', 'Rotate the secret on the server at once'],
    ['Many API calls from failing integrity checks', 'API logs, Play Integrity or App Attest results', 'Add friction, rate limit, investigate'],
    ['App store review mentions data shown to others', 'User reports', 'Treat as an incident, check caching and authorization'],
    ['Cleartext requests from the app', 'Proxy logs in testing', 'Fix the network config before release'],
    ['New SDK sending data to unknown servers', 'Traffic review, privacy labels', 'Remove or replace the SDK']])}
''', kw=['red team', 'blue team', 'purple team', 'MASTG', 'integrity signals', 'SDK review'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner keeps phones updated and installs apps only from official stores. A student explains the Mobile Top 10 and stores a token in the Keystore. A professional builds and tests apps against MASVS. An expert designs mobile security programmes, API protection and anti tampering for large apps.')}
{ladder(
    '<p>Official stores, updates, careful permissions, screen lock.</p>',
    '<p>Mobile Top 10 2024, MASVS areas, Keystore and Keychain, HTTPS only.</p>',
    '<p>MobSF and MASTG testing, pinning with backups, integrity checks, release checklists.</p>',
    '<p>Mobile security programmes, API abuse defence, privacy engineering, resilience strategy.</p>')}
{grow('Explain why secrets must stay off the phone.', 'Test an app against MASVS.', 'Lead mobile security for a product.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: the code is public and the phone is not yours. Check Point 2021: 23 apps, over 100 million users exposed.',
    '<b>Guides</b>: OWASP Mobile Top 10 2024 for risks, MASVS for requirements, MASTG for tests.',
    '<b>Secrets</b>: never in the app. Server holds them, app gets short lived tokens. Rotate anything that shipped.',
    '<b>Storage</b>: Keystore and Keychain, private storage, no secrets in backups or logs, clear on sign out.',
    '<b>Network</b>: HTTPS only, keep ATS and cleartext blocks on, pin with a backup and expiry if you pin.',
    '<b>Platform</b>: few permissions, Play Integrity or App Attest as signals, MobSF and a release checklist.'],
    'Cloud 2.2: IoT and OT defence.')}
{files('Two tasks: a manifest reviewer and a pin checker.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Can people read the code of an app on their own phone?', ['No, never', 'Yes, apps can be unpacked and studied', 'Only Apple can', 'Only on Tuesdays'], 1, 'Yes.', 'So secrets must not be inside.')
K.quiz('e', 'Where should an Android app keep its encryption keys?', ['In the code', 'In the Android Keystore', 'In a text file', 'In the Downloads folder'], 1, 'Keystore.', 'Keys there cannot be copied out.')
K.quiz('e', 'Why ask for fewer permissions?', ['Apps run faster', 'Less damage if misused, and more user trust', 'Stores require none', 'It saves battery only'], 1, 'Least privilege.', 'Ask when the feature needs it.')
K.quiz('e', 'What is MobSF?', ['A game', 'An open source scanner for mobile app packages', 'A phone brand', 'A firewall'], 1, 'Scanner.', 'Use it on your own builds.')
K.quiz('m', 'Which item is M1 in the OWASP Mobile Top 10 2024?', ['Insecure Data Storage', 'Improper Credential Usage', 'Insufficient Cryptography', 'Security Misconfiguration'], 1, 'Credentials.', 'Keys and passwords in apps.')
K.quiz('m', 'What does MASVS provide?', ['Phone hardware', 'Security requirements for mobile apps, grouped by area', 'An app store', 'A programming language'], 1, 'Requirements.', 'MASTG explains how to test them.')
K.quiz('m', 'What should you do if a secret already shipped in an app?', ['Remove it in the next version only', 'Rotate it on the server, because old copies still contain it', 'Ignore it', 'Rename it'], 1, 'Rotate.', 'Downloaded apps keep the old secret.')
K.quiz('m', 'What does allowBackup=true risk?', ['Faster backups', 'Private files and tokens being copied into backups', 'App crashes', 'Nothing'], 1, 'Backups.', 'Exclude sensitive files.')
K.quiz('m', 'From which Android version is cleartext traffic blocked by default for apps targeting it?', ['Android 5', 'Android 7', 'Android 9', 'Android 14'], 2, 'API 28.', 'Do not switch it back on.')
K.quiz('h', 'Why must certificate pinning include a backup pin?', ['For speed', 'So a planned key change does not lock out every user', 'Stores require two', 'To save memory'], 1, 'Rotation.', 'Add an expiry date too.')
K.quiz('h', 'What do Play Integrity and App Attest give the server?', ['Free hosting', 'Signals about whether the app and device look genuine', 'User passwords', 'Proof of identity'], 1, 'Signals.', 'Treat them as risk input, not proof.')
K.quiz('h', 'Why is encrypting data with a key written in the code weak?', ['AES is broken', 'The key ships to everyone, so anyone can decrypt everyone’s data', 'It is too slow', 'It uses too much battery'], 1, 'Shared key.', 'Generate keys in the Keystore or Keychain.')
K.quiz('x', 'Which MASVS group was added for personal data handling?', ['MASVS-CODE', 'MASVS-PRIVACY', 'MASVS-NETWORK', 'MASVS-CRYPTO'], 1, 'Privacy.', 'Matches M6 in the 2024 Top 10.')
K.quiz('x', 'In the 2021 Check Point report, what exposed data of over 100 million users?', ['Lost phones', 'Misconfigured cloud services and keys inside 23 Android apps', 'A bug in Android', 'Fake app stores'], 1, 'Misconfiguration.', 'Secrets in apps and open cloud databases.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An app requests 5 permissions and features use 2. How many should be removed?', '3', '5 &minus; 2.', ['Requested 5.', 'Used 2.', eq('3')], check=3)
K.calc('e', 'How many items are in the OWASP Mobile Top 10?', '10', 'It is in the name.', ['M1 to M10.', 'Updated in 2024.', eq('10')], check=10)
K.calc('e', 'A token lives 15 minutes. How many seconds is that?', '900', '15 &times; 60.', ['One minute = 60 s.', '15 &times; 60.', eq('900 seconds')], check=900)
K.calc('m', '23 apps exposed data of 100 million users. Average users per app, in millions, to one decimal place?', '4.3', '100 / 23.', ['100 / 23 &asymp; 4.35.', 'Round to one decimal.', eq('about 4.3 million')], check=4.3)
K.calc('m', 'A pin set expires 2027-06-30 and today is 2026-12-30. How many months remain?', '6', 'December to June.', ['Dec 30 to Jun 30.', 'Count the months.', eq('6 months')], check=6)
K.calc('m', 'A refresh token is valid 30 days and the access token 15 minutes. How many access tokens could be issued in a day?', '96', '24 &times; 60 / 15.', ['1,440 minutes a day.', '/ 15.', eq('96')], check=96)
K.calc('h', 'MobSF reports 4 high, 9 medium and 12 info items. You fix all high and half the medium (round down). How many high and medium remain?', '5', '9 &minus; 4.', ['High left: 0.', 'Medium: 9 &minus; 4 = 5.', eq('5')], check=5)
K.calc('h', 'A leaked key was in 2.5 million downloaded copies. If 0.1 percent of copies are inspected by someone, how many is that?', '2500', '2,500,000 &times; 0.001.', ['0.1% = 0.001.', 'Multiply.', eq('2,500 copies, so assume the key is known')], check=2500)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('manifestcheck', 'e', 'A manifest reviewer',
         '<p>Write <code>issues(m)</code> where m is a dictionary with booleans debuggable, allowBackup and cleartext. Return a list with <code>"debuggable"</code>, <code>"backup"</code> and <code>"cleartext"</code> for each one that is True, in that order.</p>',
         '''
def issues(m):
    # your code here
    pass
''', [('issues({"debuggable": False, "allowBackup": False, "cleartext": False})', []),
      ('issues({"debuggable": True, "allowBackup": True, "cleartext": True})', ['debuggable', 'backup', 'cleartext']),
      ('issues({"debuggable": False, "allowBackup": True, "cleartext": False})', ['backup'])],
         '''
def issues(m):
    out = []
    if m["debuggable"]: out.append("debuggable")
    if m["allowBackup"]: out.append("backup")
    if m["cleartext"]: out.append("cleartext")
    return out
''', 'Three if statements in order.', '<p>Three settings, checked on every release, prevent a large share of mobile findings.</p>')
K.assign('pincheck', 'm', 'A pin checker',
         '<p>Write <code>allowed(pins, presented, today, expiry)</code>. Dates are strings like <code>"2026-12-02"</code>. If today is after expiry, return True (pins no longer apply, normal checks only). Otherwise return True only if presented is in pins.</p>',
         '''
def allowed(pins, presented, today, expiry):
    # your code here
    pass
''', [('allowed({"A", "B"}, "B", "2026-12-02", "2027-06-30")', True), ('allowed({"A", "B"}, "Z", "2026-12-02", "2027-06-30")', False), ('allowed({"A"}, "Z", "2027-07-01", "2027-06-30")', True)],
         '''
def allowed(pins, presented, today, expiry):
    if today > expiry:
        return True
    return presented in pins
''', 'ISO dates compare correctly as strings. Check expiry first.', '<p>The expiry stops an old app version from locking users out forever.</p>')

K.must('Why', 'App code is public and the phone is not yours. Check Point 2021: 23 apps exposed over 100 million users.')
K.must('Guides', 'OWASP Mobile Top 10 2024 (M1 credentials to M10 cryptography), MASVS requirements, MASTG tests.')
K.must('Secrets and storage', 'No secrets in apps, short lived tokens, Keystore and Keychain, no secrets in backups or logs.')
K.must('Network', 'HTTPS only, keep cleartext blocks and ATS on, pin with a backup pin and an expiry.')
K.must('Platform and testing', 'Few permissions, no debug builds, no open components, integrity signals, MobSF and a release checklist.')

T = K.topic(
    slug='eh-mobile', topic='eh-mobile', step=(2, 'Devices and data', 'eh-c2', 'Defending mobile apps, IoT and OT devices, and using cryptography correctly.', 'Cloud, devices and crypto'),
    title='Mobile app defence: MASVS, secrets, safe storage, network security and testing', short='Mobile app defence', badge='2.1', minutes=80,
    lead='How defenders build and test safe phone apps: the OWASP Mobile Top 10 2024 and MASVS, keeping secrets off the device, the Keystore and Keychain, HTTPS and pinning, permissions, integrity signals and release testing.',
    desc='mobile security, Android, iOS, OWASP Mobile Top 10 2024, MASVS, MASTG, hardcoded secrets, Android Keystore, iOS Keychain, allowBackup, exported components, Network Security Config, App Transport Security, certificate pinning, Play Integrity, App Attest, MobSF',
    summary='Why mobile apps need defences, the Mobile Top 10 and MASVS, secrets, storage, network security, permissions and testing, a lab and team roles.',
    keywords=['mobile security', 'MASVS', 'Keystore', 'Keychain', 'certificate pinning', 'MobSF'],
    recap='<p>Keep secrets on the server, store tokens in the Keystore or Keychain, use HTTPS only, ask for few permissions, and test every release against MASVS.</p>',
    added='2026-12-02')
