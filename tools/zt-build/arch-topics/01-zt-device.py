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
{talk('A strong passkey proves the right person is signing in. It does not prove their computer is healthy. If the laptop runs old software with a known hole, or a keylogger is hidden on it, the attacker rides along on a perfectly good sign in. In 2022, attackers broke into the home computer of a LastPass DevOps engineer through an outdated third party media program, installed a keylogger, captured the engineer’s master password after they had signed in with MFA, and reached encrypted customer vault backups. LastPass described this in its March 2023 update. Zero trust therefore checks the device, every time, as well as the person.')}
{case('LastPass', 'Aug to Oct 2022, detailed 1 March 2023', 'A personal home computer used for work was compromised through vulnerable media software, and a keylogger took the master password.', 'Only managed, healthy devices for privileged work, separate admin workstations, and device posture checks in access policy.')}
{scene('the visitor sticker and the health check', '<p>At a hospital, staff badges get you through the door, but before entering the clean room you must wash your hands and put on a gown. Your badge says who you are. The wash says you are safe to enter. Device checks are the hand wash.</p>')}
''', kw=['device trust', 'device posture', 'LastPass 2022', 'keylogger', 'home computer', 'managed device', 'NIST SP 800-207 device'])

K.lesson('signals', 'Device signals and compliance', f'''
{talk('Device management tools, such as Microsoft Intune, Jamf for Apple devices, or Google endpoint management, enrol devices and report signals: is the operating system up to date, is the disk encrypted, is a screen lock set, is the endpoint detection and response agent running, is the device jailbroken. A compliance policy turns those signals into compliant or not. The identity provider reads that result in its access policy, so a sign in from a non compliant laptop can be refused or limited. Hardware helps prove the signals are honest: a TPM chip can sign a health report that malware cannot fake. The animation lets you change the signals.')}
{viz('ztposture')}
{run('signals')}
{table(['Signal', 'Why it matters'], [
    ['Managed or enrolled', 'The company can see and fix it'],
    ['OS patched', 'Known holes are closed'],
    ['Disk encrypted', 'A lost laptop does not leak data'],
    ['EDR running', 'Malware can be seen and stopped'],
    ['Screen lock', 'An open laptop on a train is not an open door'],
    ['Hardware attestation (TPM, Secure Enclave)', 'The report itself can be trusted']])}
''', kw=['device compliance', 'Intune', 'Jamf', 'MDM', 'UEM', 'EDR', 'disk encryption', 'TPM', 'device health attestation', 'jailbreak'])

K.lesson('byod', 'Personal devices and privileged access workstations', f'''
{talk('Many people use their own phones and tablets for work, called bring your own device. You cannot fully manage someone’s personal phone, so give it a lighter path: app protection policies that keep work data inside managed apps, browser only access, or a virtual desktop. For the most powerful accounts, go the other way: a privileged access workstation, a dedicated, locked down device used only for admin work, with no email or web browsing. The program shows a policy that combines person, device and app.')}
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
{ladder(
    '<p>The device must be healthy, not just the person.</p>',
    '<p>Signals, compliance policies, access tiers.</p>',
    '<p>BYOD paths, privileged access workstations, hardware attestation.</p>',
    '<p>Continuous posture, CISA ZTMM devices pillar at the optimal stage.</p>')}
{grow('Explain the hospital hand wash.', 'Turn signals into an access tier.', 'Design device trust for a company.')}
''', kw=['BYOD', 'app protection policy', 'privileged access workstation', 'PAW', 'virtual desktop', 'browser only access'])

K.lesson('recap', 'Chapter summary', f'''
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
