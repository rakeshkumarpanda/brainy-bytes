# Practice 1.1: device trust. Checked against NIST SP 800-207 (tenet: all owned devices are monitored and their
# security posture is checked), CISA Zero Trust Maturity Model 2.0 (Devices pillar, Apr 2023), Microsoft Intune
# compliance policies with Conditional Access, Apple and Android management features, TPM 2.0 and device health
# attestation, and LastPass incident updates (Dec 2022 and 1 Mar 2023: a DevOps engineer's home computer, exploited
# through a vulnerable third party media software package, keylogger captured the master password). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, setup

chapter('zt-device')
K = Kit()

K.code('signals', r'''
# Turn device signals into an access tier
def tier(d):
    if not d["managed"]:
        return "browser only, no downloads"
    missing = [k for k in ("os_patched", "disk_encrypted", "edr_running", "screen_lock") if not d[k]]
    if not missing:
        return "full access"
    if missing == ["os_patched"] and d["days_behind"] <= 7:
        return "full access, patch reminder"
    return "limited: fix " + ", ".join(missing)

devices = {
    "school laptop": {"managed": True, "os_patched": True, "disk_encrypted": True, "edr_running": True, "screen_lock": True, "days_behind": 0},
    "late patch": {"managed": True, "os_patched": False, "disk_encrypted": True, "edr_running": True, "screen_lock": True, "days_behind": 21},
    "home tablet": {"managed": False, "os_patched": True, "disk_encrypted": True, "edr_running": False, "screen_lock": True, "days_behind": 0},
}
for name, d in devices.items():
    print(f"{name:13} -> {tier(d)}")
''')

K.lesson('why', 'Why the device matters as much as the person', f'''
<h3>The right person in the wrong car</h3>
<p>At the border the officer checks a passport. The photograph matches, the passport is genuine, the traveller is exactly who they say they are. What the traveller does not know: during the last stop somebody hid a package under their car. The check of the person was perfect. The package comes across the border.</p>
<p>With a login the car is the device. A passkey proves that Ana is there. It does not say anything about what else is on her laptop. If there is a malicious program running, it sits quietly beside her, waits until she has logged in, and then sees everything that she sees.</p>
{scene('the visitor sticker and the health check', '<p>At a hospital, staff badges get you through the door, but before entering the clean room you must wash your hands and put on a gown. Your badge says who you are. The wash says you are safe to enter. Device checks are the hand wash.</p>')}
<h3>The engineer&rsquo;s home computer</h3>
<p>This is not an invented danger. In 2022 it happened to a company whose business is guarding passwords.</p>
{case('LastPass', 'Aug to Oct 2022, detailed 1 March 2023', 'A personal home computer used for work was compromised through vulnerable media software, and a keylogger took the master password.', 'Only managed, healthy devices for privileged work, separate admin workstations, and device posture checks in access policy.')}
<p>Look at the way the attackers went. They did not attack the company. They looked for one of the few people who had access to the most valuable keys. Then they looked at what this person had at home. On the private computer there was an old program for playing films, with a known gap that had been closed long ago in newer versions. Through it they installed a program that recorded every key that was pressed. After that they only had to wait.</p>
<p>The engineer used a second factor. They did nothing that would have looked careless to a colleague. The mistake lay in the arrangement: it was possible to get at the most valuable data of the company from a computer about which the company knew nothing.</p>
<h3>The second question</h3>
<p>So zero trust asks two questions with every access. Who are you? And: in what condition is the device that you are holding? Only if both answers are good does the door open. And because a healthy device can become ill at eleven o&rsquo;clock, the second question is asked again and again and not only in the morning.</p>
<p>This is not mistrust of people. Hardly anyone notices when their computer is infected. The check takes over something that a person cannot do at all.</p>
<h3>What a device check cannot do</h3>
<p>It is honest to name the limits as well. The check sees what the device management can see. A completely new malicious program that EDR does not recognise will not change a healthy device into an ill one in the report. A person who photographs the screen is not noticed. And a device that was healthy at nine o&rsquo;clock may have something on it at five past nine that is reported only at ten.</p>
<p>That is why the device is one signal among several and never the only one. The passkey protects against the stolen password. The device check protects against most infected computers. The narrow access limits what somebody can do who gets through both. And the detection notices when something odd is happening all the same. Each layer has holes, but the holes rarely lie one behind the other.</p>
''', kw=['device trust', 'device posture', 'LastPass 2022', 'keylogger', 'home computer', 'managed device', 'NIST SP 800-207 device'])

K.lesson('signals', 'Device signals and compliance', f'''
<h3>The health check in five questions</h3>
<p>How does a company find out how a laptop is doing? A small program from the company runs on it, the device management. The best known are Intune from Microsoft and Jamf for devices from Apple. When a new laptop is set up, it is registered there. This is called enrolment. From then on it reports a few facts regularly.</p>
<p>Is the operating system up to date? Is the hard disk encrypted, so that a finder cannot read anything? Does the screen lock itself after a few minutes? Is the protection program running that notices malicious behaviour? It is called EDR, endpoint detection and response, and it is the successor of the old virus scanner. An old scanner compares files with a list of known pests. EDR watches what programs do, and raises the alarm when a word processor suddenly begins to encrypt thousands of files.</p>
{table(['Signal', 'Why it matters'], [
    ['Managed or enrolled', 'The company can see and fix it'],
    ['OS patched', 'Known holes are closed'],
    ['Disk encrypted', 'A lost laptop does not leak data'],
    ['EDR running', 'Malware can be seen and stopped'],
    ['Screen lock', 'An open laptop on a train is not an open door'],
    ['Hardware attestation (TPM, Secure Enclave)', 'The report itself can be trusted']])}
<p>From these facts a rule makes one word: compliant or not compliant. The identity provider reads this word at every login.</p>
{viz('ztposture')}
<p>In the animation Ana begins with a healthy laptop. Five times yes, full access. Then switch off EDR. She still gets in but only in a limited way until it has been put right. With the third suggestion she comes with a private tablet that the company does not know. Then only the browser is left, without downloading.</p>
<h3>Not only yes or no</h3>
{run('signals')}
<p>The program makes the same graduation. The school laptop gets everything. The one with late updates is 21 days behind and gets limited access, together with the reason. The private tablet may only look.</p>
<p>Notice in the code the case with seven days. If the only fault is a missing update, and it is less than a week old, then full access remains, with a reminder. This is not generosity. If a company blocks everybody on the day on which an update appears, then on this morning 3,000 people cannot work, and in the afternoon the rule is switched off. A rule that people can live with protects more than a perfect one that nobody keeps.</p>
<p>And always say what is wrong. &ldquo;Limited: fix os_patched&rdquo; can be put right by the person themselves in ten minutes. &ldquo;Access denied&rdquo; is a call to the help desk.</p>
<h3>Can the laptop lie</h3>
<p>A malicious program could send the message &ldquo;All in order&rdquo;. Against this there is help from the hardware. In nearly every modern computer there is a small chip, the TPM, and with Apple it is the Secure Enclave. During start-up it notes the fingerprint of every program that is loaded, and later it signs this list with a key that never leaves the chip. The malicious program can say what it likes. It cannot forge the signature. This is called attestation. It is the same idea as with the passkey, only that here it is not the person who proves something but the machine.</p>
<h3>An afternoon with a real rule</h3>
<p>Let us write a rule for a company with 300 people. On paper it says: everything must be fulfilled, or there is no access. Before switching it on one looks at the numbers of a week.</p>
<p>Of 340 devices 290 are all right. For 28 an update is missing, 19 of them for less than a week. 11 have no encryption, nearly all of them old laptops from one department. 9 do not report at all. And 2 have switched off the protection program.</p>
<p>If the rule had been active on Monday, 50 people would have stood in front of a closed door. So one proceeds in steps. The updates get a period of grace of seven days, and 19 are out. For the old laptops a date is agreed by which they will be replaced. The 9 silent ones turn out to be devices that have been lying in a drawer, and they are removed from the list. And with the 2 with the protection switched off somebody goes and has a look the same day.</p>
<p>After three weeks 6 of 331 are left. Now the rule is switched on, and hardly anybody notices. That is the sign of a good introduction.</p>
''', kw=['device compliance', 'Intune', 'Jamf', 'MDM', 'UEM', 'EDR', 'disk encryption', 'TPM', 'device health attestation', 'jailbreak'])

K.lesson('byod', 'Personal devices and privileged access workstations', f'''
<h3>Your phone belongs to you</h3>
<p>Meera reads her work e-mails on her private phone. Now the company wants to manage this phone. &ldquo;Then you can see my photographs?&rdquo; No, but they could, for example, delete the entire phone. Meera does not want that, and she is right.</p>
<p>For private devices, bring your own device, BYOD for short, there is therefore a softer way. The company does not manage the phone, only the few apps with its data. In the mail app from the company a separate PIN applies. Text cannot be copied from it into a private app. If Meera leaves, only this app is emptied, and her photographs remain untouched. Another way is the browser only: she can read everything, and nothing is stored on the device.</p>
<p>Explain clearly what you can see and what you cannot. One page with two columns is enough. Without this page people will make up their own version, and it will be worse than the truth.</p>
<h3>The clean room for administrators</h3>
<p>At the other end of the scale are the administrators. For them the rule becomes stricter and not softer. The most powerful account in the company should never be used from the computer on which somebody also opens e-mail attachments.</p>
<p>They get a second computer, a privileged access workstation. On it there is only what is needed for administration. No mail program, no surfing, no private USB sticks. If you think this is exaggerated, think back to the engineer from the first lesson. With such a computer the old film program would have been a problem for their film evening and not for millions of customers.</p>
{poly('decide', 'Combine person, device and app into one decision', py=r"""
def decide(person_mfa, device, app):
    if not person_mfa:
        return "deny: sign in again"
    if app == "admin-portal":
        return "allow" if device == "paw" else "deny: admin only from a privileged workstation"
    if device in ("managed", "paw"):
        return "allow"
    if device == "personal":
        return "allow in browser, no downloads" if app != "payroll" else "deny: payroll needs a managed device"
    return "deny: unknown device"

for mfa, dev, app in [(True, "managed", "mail"), (True, "personal", "mail"), (True, "personal", "payroll"), (True, "managed", "admin-portal"), (True, "paw", "admin-portal")]:
    print(f"{dev:8} {app:12} -> {decide(mfa, dev, app)}")
""", js=r"""
function decide(personMfa, device, app) {
  if (!personMfa) return "deny: sign in again";
  if (app === "admin-portal") return device === "paw" ? "allow" : "deny: admin only from a privileged workstation";
  if (device === "managed" || device === "paw") return "allow";
  if (device === "personal") return app !== "payroll" ? "allow in browser, no downloads" : "deny: payroll needs a managed device";
  return "deny: unknown device";
}

for (const [mfa, dev, app] of [[true, "managed", "mail"], [true, "personal", "mail"], [true, "personal", "payroll"], [true, "managed", "admin-portal"], [true, "paw", "admin-portal"]]) {
  console.log(`${dev.padEnd(8)} ${app.padEnd(12)} -> ${decide(mfa, dev, app)}`);
}
""", ts=r"""
type Device = "managed" | "personal" | "paw" | "unknown";

function decide(personMfa: boolean, device: Device, app: string): string {
  if (!personMfa) return "deny: sign in again";
  if (app === "admin-portal") return device === "paw" ? "allow" : "deny: admin only from a privileged workstation";
  if (device === "managed" || device === "paw") return "allow";
  if (device === "personal") return app !== "payroll" ? "allow in browser, no downloads" : "deny: payroll needs a managed device";
  return "deny: unknown device";
}

const cases: [boolean, Device, string][] = [[true, "managed", "mail"], [true, "personal", "mail"], [true, "personal", "payroll"], [true, "managed", "admin-portal"], [true, "paw", "admin-portal"]];
for (const [mfa, dev, app] of cases) {
  console.log(`${dev.padEnd(8)} ${app.padEnd(12)} -> ${decide(mfa, dev, app)}`);
}
""")}
<p>The program connects three things: the person, the device and the destination. Go through the five lines. The same person with the same good login receives different answers. With the managed laptop they may read mail. With the private device they may do so in the browser. The payroll is closed to the private device. And look at the fourth line: even the good company laptop is not good enough for the administration page. Only the special workstation is.</p>
<h3>Where to begin</h3>
<p>First find out what is there at all. Most companies underestimate by a third how many devices access their data. Then only watch: let the rule run for a month without blocking anything, and look at whom it would affect. Then put things right, and only at the end switch it on, first for the administrators, then for the payroll, then for everyone.</p>
<h3>The conversation at the kitchen table</h3>
<p>Technology does not decide whether people accept such a rule. A conversation does. Here are three sentences that you will hear, and answers that are honest.</p>
<p>&ldquo;Then you can see where I am.&rdquo; With the gentle way for private phones: no. We see the model, the version of the system and whether a screen lock is set. Here is the page on which it says so.</p>
<p>&ldquo;What happens if I lose the phone?&rdquo; You call us, and we empty only the company&rsquo;s app. Your photographs stay as they are, and you will still have to look after those yourself.</p>
<p>&ldquo;And if I do not want it?&rdquo; Then you will get a device from the company, or you use the browser at your desk. Nobody has to put anything on their private phone.</p>
<p>The third answer is the most important. If there is no alternative, then all the other answers sound like an excuse.</p>
{ladder(
    '<p>The device must be healthy, not just the person.</p>',
    '<p>Signals, compliance policies, access tiers.</p>',
    '<p>BYOD paths, privileged access workstations, hardware attestation.</p>',
    '<p>Continuous posture, CISA ZTMM devices pillar at the optimal stage.</p>')}
<p>A wrong belief: &ldquo;Our people work with Apple devices, so we do not need this.&rdquo; An up to date, encrypted device from any manufacturer is good, and an outdated one from any manufacturer is not. The question is never the brand. The question is the condition.</p>
{grow('Explain the hospital hand wash.', 'Turn signals into an access tier.', 'Design device trust for a company.')}
''', kw=['BYOD', 'app protection policy', 'privileged access workstation', 'PAW', 'virtual desktop', 'browser only access'])

K.lesson('recap', 'Chapter summary', f'''
<p>A genuine person at an infected device is still a danger, as LastPass shows. Device management reports whether a device is known, up to date, encrypted, locked and watched, and a chip can prove that the report is honest. The identity provider uses this with every access and graduates between full, limited and browser only. Private phones get a gentle way in which only the company&rsquo;s apps are managed. Administrators work on a computer of their own that is used for nothing else.</p>
{recap([
    '<b>Why</b>: a healthy person on an unhealthy device is still a risk. LastPass 2022.',
    '<b>Signals</b>: managed, patched, encrypted, EDR, screen lock, hardware attestation.',
    '<b>Compliance</b> results feed the identity provider’s access policy.',
    '<b>Personal devices</b> get lighter paths. <b>Admins</b> use privileged access workstations.'],
    'Practice 1.2: replacing the VPN with zero trust network access.')}
{files('Two tasks: posture score and access tier.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why check the device as well as the person?', ['For fun', 'A healthy person on an infected laptop still lets an attacker ride along', 'It is faster', 'Law says so'], 1, 'Two checks.', 'LastPass 2022.')
K.quiz('e', 'Disk encryption protects against', ['Phishing', 'Data leaking from a lost or stolen laptop', 'Slow Wi-Fi', 'Spam'], 1, 'Lost device.', 'A common compliance signal.')
K.quiz('e', 'EDR stands for', ['Email Delivery Report', 'Endpoint Detection and Response', 'Easy Device Reset', 'Edge Data Router'], 1, 'Endpoint.', 'It spots and stops malware.')
K.quiz('m', 'A compliance policy turns signals into', ['A password', 'Compliant or not compliant', 'An IP address', 'A role'], 1, 'Yes or no.', 'Used by access policies.')
K.quiz('m', 'Hardware attestation helps because', ['It is faster', 'A TPM signed health report is hard for malware to fake', 'It removes MFA', 'It is cheaper'], 1, 'Trustworthy signals.', 'Malware can lie in software.')
K.quiz('m', 'A good path for a personal phone is', ['Full admin', 'App protection or browser only access', 'No checks', 'VPN to everything'], 1, 'Lighter path.', 'Keep work data in managed apps.')
K.quiz('m', 'A privileged access workstation is', ['A gaming PC', 'A dedicated locked down device used only for admin work', 'A server', 'A phone'], 1, 'Admin only.', 'No email or browsing.')
K.quiz('h', 'In the LastPass case the master password was captured by', ['Phishing', 'A keylogger on a compromised home computer', 'SIM swap', 'Guessing'], 1, 'Device.', 'MFA had already passed.')
K.quiz('h', 'Which CISA ZTMM pillar covers this chapter?', ['Identity', 'Devices', 'Data', 'Networks'], 1, 'Devices.', 'One of five pillars.')
K.quiz('h', 'A device is 21 days behind on patches. A sensible policy is', ['Full access', 'Limited access until patched', 'Delete the device', 'Ignore'], 1, 'Limit.', 'Grace periods are short.')
K.quiz('x', 'Interview: admins sign in to cloud consoles from personal laptops. Fix it.', ['Ask them to be careful', 'Require privileged access workstations through Conditional Access device filters, phishing resistant MFA, PIM activation, and block admin portals from unmanaged devices', 'Use a VPN', 'Ban admins'], 1, 'Device plus identity.', 'Admins are the top target.')

K.calc('e', 'A company has 800 laptops and 760 are compliant. How many are not?', '40', 'Subtract.', ['800 - 760.', 'Laptops.', eq('40')], check=40)
K.calc('e', 'What percent are compliant?', '95', '760 / 800.', ['0.95.', '&times; 100.', eq('95 percent')], check=95)
K.calc('m', 'Patches must be applied within 14 days. A laptop is 21 days behind. Days over?', '7', 'Subtract.', ['21 - 14.', 'Days.', eq('7')], check=7)
K.calc('m', '5 signals are checked, each passes with chance 0.98. Chance a device passes all, percent rounded?', '90', '0.98 to the 5.', ['0.98 to the 5 = 0.904.', '&times; 100.', eq('about 90 percent')], check=90)
K.calc('h', '30 admins need privileged workstations costing 1200 each. Total cost?', '36000', 'Multiply.', ['30 &times; 1200.', 'Cost.', eq('36000')], check=36000)
K.calc('h', 'A posture check runs every 4 hours. How many checks per device per week?', '42', '168 / 4.', ['24 &times; 7 = 168.', '168 / 4.', eq('42')], check=42)

K.assign('score', 'e', 'Posture score',
         '<p>Write <code>score(d)</code>. d is a dict of booleans for "os_patched", "disk_encrypted", "edr_running", "screen_lock". Return how many are True.</p>',
         '''
def score(d):
    # your code here
    pass
''', [('score({"os_patched": True, "disk_encrypted": True, "edr_running": True, "screen_lock": True})', 4), ('score({"os_patched": False, "disk_encrypted": True, "edr_running": False, "screen_lock": True})', 2)],
         '''
def score(d):
    return sum(1 for k in ("os_patched", "disk_encrypted", "edr_running", "screen_lock") if d[k])
''', 'Count Trues.', '<p>Real compliance is all or nothing per rule, but a score helps dashboards.</p>')
K.assign('tier', 'm', 'Access tier',
         '<p>Write <code>tier(managed, score)</code>. Unmanaged devices get "browser". Managed with score 4 get "full". Managed with score 3 get "limited". Otherwise "blocked".</p>',
         '''
def tier(managed, score):
    # your code here
    pass
''', [('tier(False, 4)', 'browser'), ('tier(True, 4)', 'full'), ('tier(True, 3)', 'limited'), ('tier(True, 1)', 'blocked')],
         '''
def tier(managed, score):
    if not managed:
        return "browser"
    if score == 4:
        return "full"
    if score == 3:
        return "limited"
    return "blocked"
''', 'Managed first.', '<p>Tiers keep people working while devices get fixed.</p>')

K.must('Why devices', 'Identity proves the person, posture proves the device. LastPass 2022: keylogger on a home computer took the master password after MFA.')
K.must('Signals', 'Managed, OS patched, disk encrypted, EDR running, screen lock, no jailbreak, hardware attestation via TPM or Secure Enclave.')
K.must('Compliance', 'MDM or UEM (Intune, Jamf) marks devices compliant. The identity provider uses that in access policy.')
K.must('Paths', 'Personal devices: app protection, browser only, virtual desktop. Admins: privileged access workstations.')
K.must('Frameworks', 'NIST SP 800-207 tenet on device posture. CISA ZTMM 2.0 Devices pillar.')

T = K.topic(
    slug='zt-device', topic='zt-device', step=(1, 'Devices and access', 'zt-z1', 'Healthy devices, and reaching apps without a VPN.', 'Zero trust in practice'),
    title='Device trust: posture signals, compliance, personal devices and admin workstations', short='Device trust', badge='1.1', minutes=40,
    lead='Why a healthy device matters as much as a strong sign in (LastPass, 2022), the signals device management collects, how compliance feeds access policy, and safe paths for personal phones and admin work.',
    desc='device trust, device posture, compliance policy, Intune, Jamf, MDM, UEM, EDR, disk encryption, TPM, attestation, BYOD, app protection, privileged access workstation, LastPass',
    summary='Device posture, compliance, BYOD and admin workstations.',
    keywords=['device trust', 'posture', 'compliance', 'BYOD', 'PAW'],
    recap='<p>Check the badge and the hand wash: the right person on a healthy device.</p>',
    added='2026-12-07')
