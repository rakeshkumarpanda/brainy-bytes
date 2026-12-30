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
<h3>A letter to every household</h3>
<p>A shop has a leaflet printed and puts it into every letter box in the town. On the back, in very small, pale grey letters, there stands the code of the alarm system. &ldquo;Nobody will notice,&rdquo; says the printer. &ldquo;One would need a magnifying glass.&rdquo;</p>
<p>But 40,000 households have the leaflet. It only takes one person with a magnifying glass and a boring Sunday. And after that it does not help to print a new one without the code, since the old ones are lying in 40,000 kitchens.</p>
<p>An app is such a leaflet. As soon as it is in the store, it lies on the devices of strangers. Anybody can take it apart in peace, at home, for weeks, without your noticing. That is the big difference compared with a website, where the important part runs on your own server. And there is a second one: the telephone on which your app runs may be lost on a bus, or belong to a child who installs everything that glitters.</p>
{risk('Secrets inside the app, data stored in plain text, or traffic without proper TLS can expose every user at once, because every user runs the same code.')}
{wwh('Mobile app defence is building phone apps that keep secrets off the device, store data safely, talk only over strong TLS, ask for few permissions and resist tampering.',
     'Apps hold banking, health and personal data on devices that get lost, shared, rooted or infected, and their code is public.',
     'Keep secrets on the server, use the Keystore and Keychain, enforce HTTPS, review the manifest and permissions, scan builds with MobSF, and verify against MASVS.')}
<h3>23 apps</h3>
<p>In May 2021 researchers took a close look at 23 Android apps. Together they had many millions of users, among them were an app for taxis and one for horoscopes. In several of them keys were lying in the package, for storage and for sending messages, and several databases behind them were open. Altogether data of more than 100 million people could be reached.</p>
<p>Nobody had to overcome any protection for this. The code of the alarm system was on the back of the leaflet.</p>
<p>So an app that is well built assumes three things from the start. Whoever has it can read it. The telephone can be in strange hands. And the network through which it talks can belong to somebody who is listening. If all three are true and nevertheless nothing happens, then it is a good app.</p>
{viz('ehmobile')}
<h3>Where does the key go</h3>
<p>In the animation an app has to remember that you are logged in. Where does it put the pass? Begin with the first choice, encrypted, but with the key written in the program. That sounds good. Encrypted! Then look at the third threat. Somebody takes the app apart, finds the key, and now it is broken for all users at the same time, since all have the same app.</p>
<p>Now choose the plain text in the private folder. It is simple and more honest, but a backup of the telephone carries it out. And finally the Keystore or the Keychain. Here the key is created on the device itself, each device has a different one, and it cannot be taken out, not even by the app. That is the difference between a hiding place and a safe.</p>
''', kw=['mobile security', 'Android', 'iOS', 'OWASP Mobile Top 10 2024', 'MASVS', 'MASTG', 'Check Point 2021', 'hardcoded secrets'])

K.lesson('top10', 'The OWASP Mobile Top 10 (2024) and MASVS', f'''
<h3>Ten ways to go wrong</h3>
<p>You know the list of the ten most frequent risks for web applications. For apps there is a separate one, last renewed in 2024. It overlaps with the other one, but some things only exist here.</p>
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
<h3>Which of them belong to the telephone only</h3>
<p>Go through the list and ask with each line, &ldquo;Would this also exist with a website?&rdquo;</p>
<p>Risky building blocks, yes, there too. Checking the input, yes. But M7, that somebody takes the program itself apart and changes it, this hardly exists with a website. M9, that personal data is lying on the device, is a typical telephone question. And M8 contains the switches that were still set to &ldquo;workshop&rdquo; when the app went out into the world.</p>
<p>M3 deserves your special attention, since it is the most expensive one. Somebody builds a rule into the app, &ldquo;Only administrators see this button.&rdquo; But the app is on somebody else&rsquo;s device. They can change it so that the button appears. If the server then does not ask once more itself whether this person is allowed to, then the rule was only decoration. Each check that counts takes place on the server. The one in the app is a kindness to the user, so that they do not have to wait for an error message.</p>
<h3>A book for each point</h3>
<p>Behind the third column there is a second piece of work, MASVS. It says what a good app has to be able to do, sorted into areas, storage, network, logging in and so on. And a third, the MASTG, describes how one tests each of the points. One can compare it with driving. The top ten say what most accidents are caused by. The MASVS is the road traffic act. And the MASTG is the book for the examiner.</p>
''', kw=['OWASP Mobile Top 10 2024', 'M1 Improper Credential Usage', 'M2 supply chain', 'M5 Insecure Communication', 'M6 privacy', 'M9 Insecure Data Storage', 'MASVS-STORAGE', 'MASVS-NETWORK', 'MASVS-PRIVACY', 'MASVS-RESILIENCE'])

K.lesson('secrets', 'Keep secrets off the phone', f'''
<h3>The PIN on the back of the card</h3>
<p>Some people write the PIN on their bank card. They know that one should not do that, so they write it backwards. Or they add 1 to each digit. They feel clever while doing so.</p>
<p>For an app many teams do the same thing. The key for the payment service has to be in there somehow, they think, since the app has to pay. So they take it apart into three pieces, turn it round, put it together again when it is running. But the app has to be able to put it together, and everything that the app can do, somebody who is watching it can do as well.</p>
<p>The mistake is not in the hiding place. It is in the sentence, &ldquo;The app has to pay.&rdquo; The app does not have to pay. It says to your server, &ldquo;This person would like to pay,&rdquo; and the server, which is standing in your building, does it with the key that never leaves the building.</p>
{run('secretscan')}
<h3>Four finds in one package</h3>
<p>Look at the four lines. A key for the cloud, a general interface key, the address of a database together with its password, and a private key. The program found all of them without understanding anything about the app. It only knows what such things look like. Certain keys always begin with the same letters, a private key even has a heading.</p>
<p>What can be found by a search program of thirty lines can be found by everybody. So run it yourself, before each release, and stop the release if there is a hit.</p>
<h3>If it has already gone out</h3>
<p>&ldquo;Then we will remove it in the next version.&rdquo; This is the most natural reaction, and it does not help. The old version is on the telephones, and there are websites that collect all of the old versions of all apps. So the key itself has to become worthless. One creates a new one on the server, switches over, and declares the old one invalid. Only after that does one tidy up the app.</p>
<p>This may mean that old versions of your app stop working. That is unpleasant. It is a further reason for never putting a long-lived key into it in the first place, but instead a pass that everybody gets when they log in, and that expires by itself.</p>
''', kw=['hardcoded secrets', 'API keys in apps', 'short lived tokens', 'server side checks', 'secret scanning', 'rotation', 'M1'])

K.lesson('storage', 'Storing data safely on the device', f'''
<h3>Valuables at the beach</h3>
<p>At the beach most people put their wallet into their shoe. In the shoe! Everybody knows this, including the thieves. Some bury it. At the entrance there are lockers, but one has to walk there.</p>
<p>On a telephone there are three places as well. The private folder of the app is the shoe. Other apps cannot get at it, but a backup, or somebody with the unlocked device in their hand, can. An open folder that everybody may read is the towel. And the safe is the Keystore on Android and the Keychain on iPhones. Behind it on many devices there is a small chip of its own. The key is created there and stays there. The app cannot say, &ldquo;Give me the key.&rdquo; It can only say, &ldquo;Please unlock this for me.&rdquo;</p>
{run('storage')}
<h3>What goes where</h3>
<p>The program sorts five things. The colour of the design goes into the shoe, nobody wants to steal it. The pass for logging in goes into the safe. The key for the local database is even created in there. The statement of account that is only stored temporarily is a special case: private folder, encrypted, not in the backup, and gone as soon as the person logs out.</p>
<p>The last addition is often forgotten. Somebody sells their telephone, logs out of the app beforehand, and believes that everything has gone with this. Make sure that it is true.</p>
<p>And what about the crash report? It may stay in the ordinary folder. But look at what is in it. In many apps the entire request is written into the log for the search for faults, together with name, account number and pass. Then the safe was a waste of effort, since the same thing is also lying on the towel.</p>
{run('manifest')}
<h3>Four switches</h3>
<p>Every Android app has a data sheet, the manifest. <code>debuggable=true</code> means that one can look inside it while it is running. Wonderful in the workshop, a disaster in the shop. <code>allowBackup=true</code> means that everything goes along into the backup. Unencrypted traffic is permitted, line three. And in the fourth a page called <code>PaymentActivity</code> can be opened by other apps, without anybody asking.</p>
<p>Imagine the last one as a side door to the counter hall that opens directly behind the counter. The app shows the login page at the front, but somebody has gone in at the side.</p>
<p>None of these four lines is a programming mistake. They are switches that were useful at some time. So let a program look at them before each release, since a human being will overlook them at the hundredth time.</p>
{note('Encryption with a key written in the code is not real protection. The key ships to everyone, so one person can decrypt every user’s data.', 'warn')}
''', kw=['Android Keystore', 'iOS Keychain', 'Secure Enclave', 'app sandbox', 'private storage', 'allowBackup', 'debuggable', 'exported components', 'logs', 'clipboard', 'M9'])

K.lesson('network', 'Network security: HTTPS, ATS and pinning', f'''
<h3>The café with the free Wi-Fi</h3>
<p>You are sitting in a café and are looking at your account balance. Between you and the bank there is the café&rsquo;s router, the provider&rsquo;s, and a dozen more. With each of them somebody could be reading along. This is why everything is in an envelope, HTTPS, and on the envelope there is a seal that proves that the bank is on the other side.</p>
<p>Both telephone systems insist on this today. Unencrypted connections are blocked by themselves, unless the developer switches the protection off. So the most important advice for this lesson is a rare one: do nothing. Most gaps come about because somebody had a problem during testing, looked on the internet, and found the line that switches everything off. It then stayed in.</p>
<h3>Recognising by the voice</h3>
<p>The seal is confirmed by one of over a hundred offices all around the world. For most purposes that is good enough. A bank might say, &ldquo;I am going to be stricter. I will not accept any confirmed seal. I only accept these two particular ones, which I know by heart.&rdquo; This is called pinning. It is like your own mother on the telephone. She does not have to show an identity card, you know her voice, and nobody with a perfect card could replace her.</p>
{show('Android Network Security Config with pinning', NETCFG, {2: 'No plain HTTP anywhere in the app.', 5: 'After this date the pins stop applying, so a forgotten config cannot lock users out forever.', 6: 'The key used today.', 7: 'A backup key, kept offline, ready for the next rotation.'}, 'xml')}
<h3>Why there are always two</h3>
<p>Line 6 is the key of today. Line 7 is a second one that is lying in a safe and has never been used. Why? Because one day the first one has to be exchanged. If only one were in the app, then on this day your app would refuse to talk to your own server. On all telephones. And you cannot even send an update to people through the app.</p>
{run('pinning')}
<p>This is what the output shows. Today it connects. After the planned exchange it connects as well, since the second key was already known. With a false certificate it refuses. And line 5 in the box is the emergency exit, a date from which on the whole thing no longer applies, in case everybody has forgotten about it.</p>
<p>Pinning is a sharp knife. More apps have locked out their own users with it than attackers. For a recipe app one should leave it alone.</p>
''', kw=['HTTPS', 'TLS', 'cleartext traffic', 'Network Security Config', 'App Transport Security', 'certificate pinning', 'public key pinning', 'backup pin', 'pin expiration', 'M5'])

K.lesson('platform', 'Permissions, privacy, integrity and testing', f'''
<h3>The plumber and the bedroom</h3>
<p>A plumber comes to repair the tap in the kitchen. He asks for the key to the bedroom. Perhaps the pipe runs through there. Perhaps he explains it to you, and then it is all right. If he only says, &ldquo;I always need all the keys,&rdquo; then you become suspicious, and rightly so.</p>
{run('perms')}
<h3>Three keys that nobody needs</h3>
<p>Camera, needed for photographing cheques, stays. Messages on the screen, needed for payment notices, stays. Location, address book, text messages: no function in the app uses them. How do they get in there?</p>
<p>Usually through a building block. One takes a finished component for the statistics, and it brings its own wishes along. The user, however, does not see any component. They see that their bank wants to read their text messages. Many then press &ldquo;Do not install&rdquo;, and they are right to.</p>
<p>Ask for a permission at the moment in which it is needed. If somebody presses &ldquo;Photograph cheque&rdquo; and then the question about the camera comes, then it explains itself. If five questions come the first time that the app is opened, then nobody reads them. Some press yes to everything and others press no to everything, and neither of the two helps you.</p>
<h3>Is this even my app</h3>
<p>The server cannot see who it is talking to. Is it the real app on a normal telephone, or a changed one, or a program that is only pretending to be an app? For this both manufacturers offer a sort of certificate, Play Integrity and App Attest. &ldquo;I, the manufacturer, confirm that this is a genuine app on a genuine device.&rdquo;</p>
<p>Treat it like a reference for a job. It is an indication and not proof. If it is missing, then ask for more, for example for a second factor, instead of throwing somebody out who simply has an unusual telephone.</p>
{steps('A release checklist for a mobile team', ['Run a secret scan and MobSF on the release build.',
       'Confirm debuggable is false and cleartext traffic is off.',
       'Check exported components and requested permissions.',
       'Verify tokens are in the Keystore or Keychain and are short lived.',
       'Record which MASVS controls were tested and their results.'])}
''', kw=['permissions', 'least privilege', 'privacy', 'Play Integrity API', 'App Attest', 'MobSF', 'MASTG', 'release checklist', 'M6', 'M8'])

K.lesson('setup', 'Setting it up: test your own app safely', f'''
<h3>Your own app on the workbench</h3>
{setup('A mobile defence lab', [
    ['Emulator', 'Install Android Studio and create an emulator with a Google APIs image. On a Mac, Xcode includes the iOS Simulator.'],
    ['Sample app', 'Build a tiny app of your own, or use OWASP’s MASTG practice apps, which are made for learning.'],
    ['MobSF', 'Run MobSF in Docker: <code>docker run -it -p 8000:8000 opensecurity/mobile-security-framework-mobsf</code>, then upload your own APK.'],
    ['Secret scan', 'Run gitleaks or trufflehog on your app’s source before each release.'],
    ['Network check', 'Add a Network Security Config with cleartext off, and confirm an http:// call fails in the emulator.'],
    ['Rule', 'Only test apps you built or practice apps made for testing. Store apps belong to their owners.']])}
<p>You do not have to be able to build a large app. One with a single button is enough. And the last line in the list is meant seriously. Apps from the store belong to somebody. Taking them apart in order to look for gaps is not allowed in many countries without permission. For practising there are apps that were built precisely for this and are full of mistakes on purpose.</p>
{lab('Build a small app that stores a fake token, first in plain settings and then in the Keystore or Keychain. Scan both builds with MobSF and write down what changed in the report.')}
<h3>Looking for a word</h3>
<p>One small experiment brings everything together. Build your practice app with the text <code>my-secret-123</code> in the program. Build the finished package. A package is nothing other than a ZIP archive, so unpack it and search for this text. It takes one minute. After that nobody has to explain to you any more why a key does not belong in it.</p>
''', kw=['setup', 'Android Studio', 'emulator', 'Xcode', 'iOS Simulator', 'MobSF', 'Docker', 'gitleaks', 'trufflehog', 'MASTG practice apps', 'lab'])

K.lesson('teams', 'Red, Blue and Purple for mobile', f'''
<h3>One hour before each release</h3>
{teams('With written permission from the app owner, tests the app against MASVS using the MASTG, focusing on storage, network and server checks.',
       'Builds secure defaults into the app and its API, scans every release, watches API abuse and integrity signals, and rotates any leaked secret.',
       'Agrees a test plan with developers, runs MASVS checks together each release, and turns findings into automated pipeline checks.')}
<p>A team brings out a new version every two weeks. In the past there was a big test once a year by a company from outside. The report had 60 pages, and by the time it arrived, there had been 26 new versions.</p>
<p>Now they sit down for one hour before every release, two developers and somebody from security. They take five points from the MASVS, different ones each time. For each one they ask, &ldquo;How would we notice if this were wrong?&rdquo; If the answer is a program, then it goes into the pipeline and never has to be asked again. After half a year eleven checks were running by themselves, and the hour had become a rather relaxed one.</p>
<p>The big test from outside still exists. The last report had seven pages.</p>
{detect('Mobile warning signs', [
    ['Secret found in a release build', 'Secret scan, MobSF', 'Rotate the secret on the server at once'],
    ['Many API calls from failing integrity checks', 'API logs, Play Integrity or App Attest results', 'Add friction, rate limit, investigate'],
    ['App store review mentions data shown to others', 'User reports', 'Treat as an incident, check caching and authorization'],
    ['Cleartext requests from the app', 'Proxy logs in testing', 'Fix the network config before release'],
    ['New SDK sending data to unknown servers', 'Traffic review, privacy labels', 'Remove or replace the SDK']])}
''', kw=['red team', 'blue team', 'purple team', 'MASTG', 'integrity signals', 'SDK review'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Official stores, updates, careful permissions, screen lock.</p>',
    '<p>Mobile Top 10 2024, MASVS areas, Keystore and Keychain, HTTPS only.</p>',
    '<p>MobSF and MASTG testing, pinning with backups, integrity checks, release checklists.</p>',
    '<p>Mobile security programmes, API abuse defence, privacy engineering, resilience strategy.</p>')}
{grow('Explain why secrets must stay off the phone.', 'Test an app against MASVS.', 'Lead mobile security for a product.')}
<h3>How long does a mistake live</h3>
<p>A website is repaired within minutes. With an app it is different, since the users have to fetch the new version. Suppose that every week a third of those who still have the old one update it. Of 900,000 users, how many still have the old version after four weeks?</p>
{f"After 4 weeks: {900000*(2/3)**4:,.0f}. After 8 weeks: {900000*(2/3)**8:,.0f}. After 12 weeks: {900000*(2/3)**12:,.0f}"}
<p>After four weeks there are still almost 178,000, and a few thousand will never do it. This is the calculation that you should have in your head with every decision. Whatever is in the app stays out there for months. Whatever is on the server can be changed tonight. So put everything that could be wrong onto the server.</p>
<p>And build in a possibility from the very beginning of saying to an old version, &ldquo;Please update, you can no longer log in with this one.&rdquo; Whoever only thinks of this when it is burning has 178,000 telephones that they cannot reach.</p>
<h3>A second example: the savings collector of Kumasi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Ghana there is an old custom that is called susu. A collector goes round the market every day, from stall to stall. Each trader gives a small, fixed amount. At the end of the month they get back what they have put in, minus one day&rsquo;s amount for the collector. For many it is the easiest way to save something.</p>
<p>Akosua Boateng has been doing this at the large market in Kumasi for 17 years. She has 230 customers. She walks about in a crowd in which one is jostled constantly, with money and a notebook. &ldquo;I am a walking bank,&rdquo; she says. &ldquo;So I must be a bank in which there is nothing to be found.&rdquo;</p>
<p>Her aunt, from whom she learned it, had one big book. In it there was everything, names, amounts, who lives where, and on the inside of the cover the number of the safe, &ldquo;in case I forget it&rdquo;. One day it was gone, left on a bench or stolen. For weeks there were quarrels, and the safe had to be opened by a locksmith.</p>
<p>Akosua has a thin booklet for each day. In it there are only numbers, customer 41, tick, customer 42, tick. No names. Which name belongs to 41 stands in the big book, and this has never left her office. The number of the safe is known only to her brother and to her. &ldquo;If somebody takes the booklet away from me, then they know that number 41 paid today. Let them have it.&rdquo;</p>
<p>Every hour a boy comes and takes the money to the office. So she never has more than one hour on her. In the evening the ticks and the money are compared, there, in the office and not at the market.</p>
<p>Each customer has a card of their own. When Akosua makes a tick, she makes it on both. One year there was a man at the market in a similar waistcoat, with a similar booklet. &ldquo;I am Akosua&rsquo;s new helper.&rdquo; Eleven people gave him something. After that she introduced something new. Each month there is a small stamp with a different animal. Whoever comes without the animal is not from her. &ldquo;In March it was a tortoise. The women liked the tortoise best.&rdquo;</p>
<p>But she always tells the customers at the beginning of a month what next month&rsquo;s animal is going to be, so already the one after. Once the stamp for May broke, on the first of May, at seven in the morning. She took the one for June, and nobody was surprised, because they knew it already.</p>
<p>Somebody has suggested to her that she should do it all with an app. She thought about it for a long time and then asked just one question, &ldquo;And if somebody steals the telephone, what is then in it?&rdquo; The young man said that everything was well encrypted. &ldquo;And where is the key?&rdquo; asked Akosua.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Nobody can read our app, it was obfuscated.&rdquo; This makes the names inside unreadable, and it is quite sensible, since it takes the curious longer. But it is pale grey printing on the back of the leaflet. It buys you days and not safety. Ask the question that Akosua asked. If somebody has the whole device and the whole app and a great deal of time, what do they then have? If the answer is, &ldquo;The tick of customer 41,&rdquo; then you may sleep.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go to the settings of your telephone, to the permissions, and look at who is allowed to use your location and your microphone. With each app ask the question about the plumber: does it need this key for its work? Take away at least three. If something then no longer works, the app will ask again, at the right moment.</p>
<p>Then choose one app that is important to you, that of your bank, for example, and imagine that your telephone is lying on a bus right now. What does the finder see? What could you do about it from another device, and do you know how? This is exactly the way in which the people who build it should think.</p>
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
