# Practice 2.2: protecting data. Checked against CISA Zero Trust Maturity Model 2.0 (Data pillar: inventory,
# categorisation, availability, access, encryption), NIST SP 800-207, Microsoft Purview sensitivity labels and DLP
# docs, cloud KMS documentation (envelope encryption, customer managed keys), and Mandiant's report on UNC5537 (10 June
# 2024: about 165 Snowflake customer organisations notified, credentials from infostealer malware, some from as early
# as 2020, accounts without MFA and without network allow lists). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-data')
K = Kit()

K.code('classify', r'''
# A first pass at finding sensitive data: simple patterns, then a person confirms
import re

PATTERNS = {
    "email": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "card (16 digits)": r"\b(?:\d{4}[ -]?){3}\d{4}\b",
    "india PAN": r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
}
doc = "Contact ana@school.example. Card 4111 1111 1111 1111 on file. PAN ABCDE1234F."

found = {name: re.findall(p, doc) for name, p in PATTERNS.items()}
for name, hits in found.items():
    print(f"{name:16} {len(hits)} found")
label = "Confidential" if found["card (16 digits)"] or found["india PAN"] else "Internal"
print("suggested label:", label)
''')

K.lesson('why', 'Why zero trust ends at the data', f'''
{talk('Every control so far protects the path to the data: the person, the device, the network, the app. But data gets copied, exported, emailed and synced. Zero trust treats the data itself as something that must protect itself, with labels that travel with it, encryption with keys you control, and rules about where it may go. In 2024, criminals logged in to about 165 organisations’ Snowflake data warehouses with passwords stolen years earlier by infostealer malware. The accounts had no MFA and no network allow lists, and huge amounts of customer data were taken, including at AT&T and Ticketmaster. Mandiant published the details on 10 June 2024.')}
{case('Snowflake customer accounts', 'April to June 2024, Mandiant report 10 June 2024', 'Old infostealer credentials, no MFA, no network allow lists, and bulk exports from data warehouses.', 'MFA and network policies on data platforms, alerts on unusual bulk queries and exports, and rotation of credentials found in infostealer logs.')}
{scene('the diary with a lock', '<p>You can lock your bedroom door, but if someone borrows your diary it goes wherever they go. A diary with its own small lock stays private even when it leaves the room. Labels and encryption are the diary’s own lock.</p>')}
''', kw=['data security', 'data pillar', 'CISA ZTMM data', 'Snowflake 2024', 'UNC5537', 'bulk export', 'data exfiltration'])

K.lesson('label', 'Find, classify and label', f'''
{talk('You cannot protect what you cannot find. Start with discovery: scan file shares, cloud storage, databases and SaaS apps for sensitive data, such as card numbers, government IDs and health data. Then classify it into a few simple labels, such as Public, Internal, Confidential and Highly confidential. Tools such as Microsoft Purview or Google Cloud Sensitive Data Protection can suggest labels automatically, and people confirm. A label can carry rules: encrypt, add a watermark, block external sharing. The program shows a very simple pattern scan, and the animation lets you try a label against different actions.')}
{run('classify')}
{viz('ztlabel')}
{table(['Label', 'Example', 'Typical rule'], [
    ['Public', 'Prospectus, website text', 'No restriction'],
    ['Internal', 'Staff handbook', 'Staff only, no external sharing'],
    ['Confidential', 'Customer lists, contracts', 'Encrypt, managed devices only, warn on sharing'],
    ['Highly confidential', 'Card data, health records, keys', 'Encrypt, named people only, block download to personal devices']])}
''', kw=['data discovery', 'classification', 'sensitivity labels', 'Microsoft Purview', 'Sensitive Data Protection', 'DLP', 'watermark'])

K.lesson('keys', 'Encryption and keys', f'''
{talk('Cloud services encrypt stored data by default, but who controls the keys matters. With envelope encryption, each piece of data is encrypted with its own data key, and that data key is encrypted with a key encryption key kept in a key management service, or KMS, often backed by a hardware security module. With customer managed keys, you can see every use of the key in logs and switch it off, which makes the data unreadable even to the provider. The program shows envelope encryption with a toy cipher so the idea is easy to see.')}
{poly('envelope', 'Envelope encryption, shown with a toy XOR cipher (never use XOR for real data)', py=r"""
def xor(data, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))

kek = b"KEK-in-the-KMS-0"                 # never leaves the key service
dek = b"data-key-1234567"                 # a fresh key for this one file
secret = b"grades: ana A, ben B"

ciphertext = xor(secret, dek)
wrapped_dek = xor(dek, kek)              # stored next to the file
print("stored file  :", ciphertext.hex()[:24] + "...")
print("stored key   :", wrapped_dek.hex()[:24] + "...")

unwrapped = xor(wrapped_dek, kek)        # only someone allowed to use the KEK can do this
print("decrypted    :", xor(ciphertext, unwrapped).decode())
print("KEK disabled :", "file cannot be read")
""", js=r"""
const enc = new TextEncoder();
const dec = new TextDecoder();
const hex = (b) => Array.from(b, x => x.toString(16).padStart(2, "0")).join("");

function xor(data, key) {
  return data.map((b, i) => b ^ key[i % key.length]);
}

const kek = enc.encode("KEK-in-the-KMS-0"); // never leaves the key service
const dek = enc.encode("data-key-1234567"); // a fresh key for this one file
const secret = enc.encode("grades: ana A, ben B");

const ciphertext = xor(secret, dek);
const wrappedDek = xor(dek, kek); // stored next to the file
console.log("stored file  :", hex(ciphertext).slice(0, 24) + "...");
console.log("stored key   :", hex(wrappedDek).slice(0, 24) + "...");

const unwrapped = xor(wrappedDek, kek); // only someone allowed to use the KEK can do this
console.log("decrypted    :", dec.decode(xor(ciphertext, unwrapped)));
console.log("KEK disabled :", "file cannot be read");
""", ts=r"""
const enc = new TextEncoder();
const dec = new TextDecoder();
const hex = (b: Uint8Array): string => Array.from(b, x => x.toString(16).padStart(2, "0")).join("");

function xor(data: Uint8Array, key: Uint8Array): Uint8Array {
  return data.map((b, i) => b ^ key[i % key.length]);
}

const kek = enc.encode("KEK-in-the-KMS-0"); // never leaves the key service
const dek = enc.encode("data-key-1234567"); // a fresh key for this one file
const secret = enc.encode("grades: ana A, ben B");

const ciphertext = xor(secret, dek);
const wrappedDek = xor(dek, kek); // stored next to the file
console.log("stored file  :", hex(ciphertext).slice(0, 24) + "...");
console.log("stored key   :", hex(wrappedDek).slice(0, 24) + "...");

const unwrapped = xor(wrappedDek, kek); // only someone allowed to use the KEK can do this
console.log("decrypted    :", dec.decode(xor(ciphertext, unwrapped)));
console.log("KEK disabled :", "file cannot be read");
""")}
{note('Real systems use AES-256-GCM for data and a KMS for keys. XOR here only shows the shape of the idea.', 'warn')}
''', kw=['envelope encryption', 'data encryption key', 'key encryption key', 'KMS', 'HSM', 'customer managed keys', 'BYOK', 'AES-GCM'])

K.lesson('watch', 'Watching how data is used', f'''
{talk('Even allowed users can take too much. Watch for unusual volume, such as a person who normally reads ten records exporting a million, queries from new locations or tools, and exports to personal storage. Data loss prevention can warn or block when labelled data heads to a personal email or USB drive. Data platforms such as Snowflake, BigQuery and Databricks have their own network policies, MFA and query logs, which should feed your detection system. Give data owners a monthly view of who accessed their data.')}
{ladder(
    '<p>The diary with its own lock.</p>',
    '<p>Discovery, labels, simple rules.</p>',
    '<p>Envelope encryption, customer managed keys, DLP.</p>',
    '<p>Data access governance, query anomaly detection, data platform hardening.</p>')}
{grow('Explain the diary lock.', 'Label and protect a file.', 'Design a data protection programme.')}
{see('zero-trust', 'zt-policy', 'The policy engine', 'Labels become signals for access decisions.')}
''', kw=['data loss prevention', 'DLP', 'exfiltration detection', 'query logs', 'data owner', 'data access governance'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: data travels. Snowflake customer accounts (2024): old infostealer passwords, no MFA, bulk exports.',
    '<b>Find and label</b>: discovery, a few clear labels, rules that travel with the data.',
    '<b>Keys</b>: envelope encryption, KMS and HSM, customer managed keys you can switch off.',
    '<b>Watch</b>: volume anomalies, DLP, data platform logs, owner reviews.'],
    'Practice 3.1: identities for AI agents.')}
{files('Two tasks: suggest a label and a DLP decision.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why protect the data itself?', ['It is easy', 'Data gets copied and moved beyond the original system', 'Law forbids networks', 'Networks are free'], 1, 'Data travels.', 'Labels and encryption go with it.')
K.quiz('e', 'The first step in data protection is', ['Buying tools', 'Finding where sensitive data is', 'Deleting everything', 'Encrypting the network'], 1, 'Discovery.', 'You cannot protect what you cannot find.')
K.quiz('e', 'A sensitivity label can', ['Change colours', 'Carry rules such as encrypt or block external sharing', 'Speed up Wi-Fi', 'Nothing'], 1, 'Rules travel.', 'Purview, for example.')
K.quiz('m', 'In envelope encryption, the data key is protected by', ['A password', 'A key encryption key in a KMS', 'Nothing', 'A watermark'], 1, 'Wrapped.', 'KEKs stay in the KMS or HSM.')
K.quiz('m', 'Customer managed keys let you', ['Skip encryption', 'See key use and switch the key off', 'Share passwords', 'Avoid logs'], 1, 'Control.', 'Disabled key, unreadable data.')
K.quiz('m', 'DLP is used to', ['Speed up', 'Warn or block when sensitive data goes where it should not', 'Encrypt disks', 'Sign tokens'], 1, 'Loss prevention.', 'Email, USB, personal cloud.')
K.quiz('m', 'Which CISA ZTMM pillar is this chapter?', ['Identity', 'Data', 'Networks', 'Devices'], 1, 'Data.', 'Inventory, categorise, encrypt, control access.')
K.quiz('h', 'The Snowflake customer attacks used', ['A Snowflake zero day', 'Old credentials from infostealer malware on accounts without MFA', 'SIM swap', 'Phone calls'], 1, 'Credentials.', 'Mandiant, 10 June 2024.')
K.quiz('h', 'A good signal of data theft is', ['A normal login', 'One user exporting far more rows than usual from a new tool', 'A password change', 'A holiday'], 1, 'Volume anomaly.', 'Feed query logs to detection.')
K.quiz('h', 'Why should real systems not use XOR as in the example?', ['It is too slow', 'XOR with a short repeating key is easy to break. Use AES-256-GCM', 'It is illegal', 'It uses too much memory'], 1, 'Toy cipher.', 'Only the shape of the idea.')
K.quiz('x', 'Interview: secure a cloud data warehouse after the Snowflake incidents.', ['Trust the vendor', 'SSO with phishing resistant MFA, no password only service users, network allow lists, least privilege roles, customer managed keys where offered, query and export monitoring, and rotation of leaked credentials', 'Turn off logging', 'Use a VPN only'], 1, 'Layers on data.', 'Identity plus data controls.')

K.calc('e', 'Mandiant said about 165 organisations were notified. If 20 percent confirmed data theft, how many?', '33', 'Percent.', ['165 &times; 0.2.', 'Organisations.', eq('33')], check=33)
K.calc('e', '4 labels. Each file gets exactly 1. A share has 2000 files. How many labels applied?', '2000', 'One each.', ['2000 files.', '1 label each.', eq('2000')], check=2000)
K.calc('m', 'A user normally reads 10 rows a day and today exports 1 million. How many times more?', '100000', 'Divide.', ['1000000 / 10.', 'Times.', eq('100000')], check=100000)
K.calc('m', 'AES-256 keys have how many bytes?', '32', '256 / 8.', ['256 bits.', '/ 8.', eq('32 bytes')], check=32)
K.calc('h', 'A scan finds 3 percent of 400000 files are confidential. How many?', '12000', 'Percent.', ['400000 &times; 0.03.', 'Files.', eq('12000')], check=12000)
K.calc('h', 'Data keys rotate every 30 days, key encryption keys every 365. How many data keys per KEK lifetime, rounded down?', '12', '365 / 30.', ['365 / 30 = 12.2.', 'Round down.', eq('12')], check=12)

K.assign('label', 'e', 'Suggest a label',
         '<p>Write <code>label(text)</code>. Return "Highly confidential" if the text contains a 16 digit run (digits possibly separated by single spaces or dashes in groups of 4), "Confidential" if it contains an email address, else "Internal".</p>',
         '''
import re

def label(text):
    # your code here
    pass
''', [('label("card 4111 1111 1111 1111")', 'Highly confidential'), ('label("write to ana@school.example")', 'Confidential'), ('label("lunch at noon")', 'Internal')],
         '''
import re

def label(text):
    if re.search(r"\\b(?:\\d{4}[ -]?){3}\\d{4}\\b", text):
        return "Highly confidential"
    if re.search(r"[\\w.+-]+@[\\w-]+\\.[\\w.]+", text):
        return "Confidential"
    return "Internal"
''', 'Two regular expressions.', '<p>Real classifiers also check card number checksums to cut false alarms.</p>')
K.assign('dlp', 'm', 'A DLP decision',
         '<p>Write <code>dlp(label, action, managed)</code>. Return "block" for "Highly confidential" with action "external_share" or "download" on an unmanaged device. Return "warn" for "Confidential" with "external_share". Otherwise "allow".</p>',
         '''
def dlp(label, action, managed):
    # your code here
    pass
''', [('dlp("Highly confidential", "external_share", True)', 'block'), ('dlp("Highly confidential", "download", False)', 'block'), ('dlp("Highly confidential", "download", True)', 'allow'), ('dlp("Confidential", "external_share", True)', 'warn'), ('dlp("Internal", "external_share", False)', 'allow')],
         '''
def dlp(label, action, managed):
    if label == "Highly confidential":
        if action == "external_share" or (action == "download" and not managed):
            return "block"
    if label == "Confidential" and action == "external_share":
        return "warn"
    return "allow"
''', 'Most sensitive first.', '<p>Warnings with a reason let people fix honest mistakes.</p>')

K.must('Why data', 'Data travels beyond systems. Snowflake customer accounts (Mandiant, 10 Jun 2024, about 165 organisations): infostealer credentials, no MFA, bulk exports.')
K.must('Labels', 'Discover, classify into a few labels, attach rules (encrypt, block external sharing, managed devices only).')
K.must('Keys', 'Envelope encryption: data keys wrapped by KEKs in a KMS or HSM. Customer managed keys can be audited and disabled.')
K.must('Watch', 'DLP on email, USB and personal cloud. Alerts on unusual query volume and exports. Owner reviews.')
K.must('Framework', 'CISA ZTMM 2.0 Data pillar: inventory, categorisation, availability, access, encryption.')

T = K.topic(
    slug='zt-data', topic='zt-data', step=(2, 'Policy and data', 'zt-z2', 'The engine that decides, and protecting the data itself.', 'Zero trust in practice'),
    title='Protecting data: discovery, labels, encryption keys and watching use', short='Data protection', badge='2.2', minutes=40,
    lead='Why zero trust ends at the data (Snowflake customer accounts, 2024), finding and labelling sensitive data, envelope encryption and customer managed keys, DLP, and watching for unusual exports.',
    desc='data security, data pillar, discovery, classification, sensitivity labels, Microsoft Purview, DLP, envelope encryption, KMS, HSM, customer managed keys, Snowflake 2024, UNC5537, exfiltration detection',
    summary='Data discovery, labels, encryption keys, DLP and monitoring.',
    keywords=['data protection', 'labels', 'DLP', 'KMS', 'Snowflake'],
    recap='<p>Give the data its own lock, keep the key yourself, and notice when too much leaves.</p>',
    added='2026-12-07')
