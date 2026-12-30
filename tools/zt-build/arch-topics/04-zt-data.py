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
<h3>The diary goes on a journey</h3>
<p>You keep your diary in your room and lock the room. One day your sister borrows it for the train journey. From that moment your lock protects an empty room. The diary is lying on a seat in a train.</p>
{scene('the diary with a lock', '<p>You can lock your bedroom door, but if someone borrows your diary it goes wherever they go. A diary with its own small lock stays private even when it leaves the room. Labels and encryption are the diary’s own lock.</p>')}
<p>Data travel all the time. Somebody exports a list so as to look at it in a table. They send it to a colleague. The colleague saves it in their private storage in order to work on it at home. After a week there are five copies, and only the first is behind all the walls that you have built in the last chapters: identity, device, network, policy.</p>
<p>So the innermost ring of zero trust is the data itself. It asks: what if everything around it has failed, or the file is no longer there at all?</p>
<h3>The large warehouse with the simple key</h3>
{case('Snowflake customer accounts', 'April to June 2024, Mandiant report 10 June 2024', 'Old infostealer credentials, no MFA, no network allow lists, and bulk exports from data warehouses.', 'MFA and network policies on data platforms, alerts on unusual bulk queries and exports, and rotation of credentials found in infostealer logs.')}
<p>You already know this case from the chapter on passwords. Look at it this time from the point of view of the data. A data warehouse is a place where a company collects everything: orders, customers, telephone numbers. It was built so that analysts can ask large questions quickly. The same quality makes it ideal for a thief. One login, one command, and hundreds of millions of rows go out.</p>
<p>Think of three doors that would have been possible inside, even after the attacker was logged in. An alarm if somebody who usually fetches a thousand rows fetches a hundred million. A limit to known networks. And encryption of the especially sensitive columns with a separate key, so that the ordinary account sees only a jumble of letters. None of them was there.</p>
<h3>The journey of one table</h3>
<p>Let us follow a single file for a week. Monday: Ana exports the marks of a class from the system, since she wants to calculate an average. The file lies in the folder &ldquo;Downloads&rdquo; on her laptop. Tuesday: she sends it by e-mail to a colleague. Now it is in two mailboxes, and also in the backup of the mail system. Wednesday: the colleague opens it on their phone, and the phone puts a copy in the private cloud by itself. Thursday: somebody puts it into the team folder, to which 40 people have access. Friday: nobody remembers it.</p>
<p>There are at least six copies, and nobody did anything wicked. In three years the marks of these children will still be lying around in places that nobody can name.</p>
<p>From this follow two questions that belong before every protection. Did Ana need the file at all, or would a button &ldquo;average&rdquo; in the system have been enough? And does the copy have an end date? The best protected copy is the one that was never made.</p>
''', kw=['data security', 'data pillar', 'CISA ZTMM data', 'Snowflake 2024', 'UNC5537', 'bulk export', 'data exfiltration'])

K.lesson('label', 'Find, classify and label', f'''
<h3>You cannot guard what you do not know about</h3>
<p>Ask in any company: &ldquo;Where are our customers&rsquo; credit card numbers?&rdquo; You will hear: &ldquo;In the payment system.&rdquo; Then somebody searches and finds them in addition in an export from 2021, in the attachments of support e-mails, in a test database and in a table on the desktop of a colleague who left long ago.</p>
<p>So the first step is searching. Programs go through storage, databases and mailboxes and look for typical patterns.</p>
{run('classify')}
<p>The program is such a search in miniature. It knows three patterns: what an e-mail address looks like, what a card number looks like, and what an Indian PAN looks like. In the sentence it finds one of each and suggests the label &ldquo;Confidential&rdquo;.</p>
<p>Two kinds of mistake are possible here. An order number with 16 digits looks like a card number, although it is none: a false alarm. And a card number that somebody has written out in words is overlooked. Good programs therefore calculate a check digit as well and look at the words around it. In the end a person still confirms. The search gives a suggestion and not a judgement.</p>
<h3>Four stickers are enough</h3>
<p>Then each piece of data receives a label. Resist the temptation to invent twelve levels. People can tell apart four at most without looking them up.</p>
{table(['Label', 'Example', 'Typical rule'], [
    ['Public', 'Prospectus, website text', 'No restriction'],
    ['Internal', 'Staff handbook', 'Staff only, no external sharing'],
    ['Confidential', 'Customer lists, contracts', 'Encrypt, managed devices only, warn on sharing'],
    ['Highly confidential', 'Card data, health records, keys', 'Encrypt, named people only, block download to personal devices']])}
<p>If you hesitate between two, a simple question helps: what would happen if this were in the newspaper tomorrow? Nothing: public. It would be annoying: internal. We would have to write to customers: confidential. People would come to harm, or it would threaten the company&rsquo;s existence: highly confidential.</p>
<h3>The rules travel along</h3>
<p>A sticker on its own does not protect anything. The trick is that rules are attached to it, and that the file is encrypted. Whoever opens it has to ask for the key, and at this moment it is checked who is asking and from which device. It does not matter where the file is.</p>
{viz('ztlabel')}
<p>In the animation a teacher tries four things with the file grades.xlsx. On the school laptop it opens. On the private phone it does not. When sharing outside, a warning comes and a reason is asked for. When printing, there is a watermark. Change the label to &ldquo;Highly confidential&rdquo; and to &ldquo;Public&rdquo;, and look at how the same four actions get other answers.</p>
<p>Note the warning in the third step. It does not forbid. Many leaks are not malicious but mistakes: a wrong address, a forgotten attachment. A question at the right moment, &ldquo;This contains marks. Do you really want to send it outside?&rdquo;, prevents most of them, without anybody feeling that they are being treated like a child.</p>
''', kw=['data discovery', 'classification', 'sensitivity labels', 'Microsoft Purview', 'Sensitive Data Protection', 'DLP', 'watermark'])

K.lesson('keys', 'Encryption and keys', f'''
<h3>The safe with small boxes</h3>
<p>A bank has ten thousand small boxes, each with its own key. The ten thousand keys must not lie around, so they are locked away in one large safe. For the large safe there is one key, and the director wears it around their neck.</p>
<p>If you want to open a box, you go to the director. They open the safe, take out your little key, and you open the box. They themselves have never seen what is in the box. And if one day nobody is to get in any more, it is enough that the director throws away their one key. Nobody has to open and change ten thousand boxes.</p>
<p>This is called envelope encryption. Each file is encrypted with a key of its own, the data key. This data key is itself encrypted with the main key and stored next to the file. The main key is in a special service, a KMS, and never leaves it.</p>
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
<p>Follow the output. The stored file is a jumble. The stored key next to it is a jumble as well, for it is wrapped. A thief who steals the hard disk has both and can do nothing with them. Only when the service unwraps the data key does the text come back: &ldquo;grades: ana A, ben B&rdquo;. And if the main key is switched off, everything remains a jumble for ever.</p>
{note('Real systems use AES-256-GCM for data and a KMS for keys. XOR here only shows the shape of the idea.', 'warn')}
<h3>Why this construction and not a simpler one</h3>
<p>Why not encrypt everything with the main key directly? There are three reasons. Speed: a film with 4 gigabytes would have to be sent through the service, whereas a data key has only 32 bytes. Damage: if one data key is lost, one file is affected. Changing: if you change the main key every year, you only have to wrap the small keys anew and not encrypt the entire data anew.</p>
<h3>Who holds the key</h3>
<p>All large cloud providers encrypt stored data by themselves. This protects against somebody carrying a hard disk out of the building. It does not protect against somebody who logs in with a stolen account, since for them the provider decrypts obligingly.</p>
<p>With customer managed keys you hold the main key yourself, in the provider&rsquo;s KMS, but under your rules. You gain two things. In the log there is every use: who had which key unwrapped and when. And you have a switch. In an emergency you turn it off, and all data become unreadable, even for somebody who is already inside.</p>
<p>With this switch comes a responsibility. If you delete the key by mistake, then your data are gone. No provider can bring them back. That is why every KMS has a waiting period of days or weeks between &ldquo;delete&rdquo; and the actual deletion. Never set it to the shortest value.</p>
<h3>The day on which somebody turns off the key</h3>
<p>Let us play through an emergency. At 14:00 it is discovered that an account has been stolen that can read the customer data. Nobody knows yet how many further accounts are affected.</p>
<p>With keys held by the provider you now have to find every single account, one after another, while the copying continues. With a key of your own you have one more possibility: at 14:05 you disable the main key. From this second on nobody can unwrap a data key, neither the attacker nor your own application. The shop stands still. That is expensive, but it is a decision that you can make.</p>
<p>At 14:40 the stolen accounts have been found and blocked. You switch the key on again, and everything works as before, because disabling does not destroy anything. In the log of the key service you see precisely which files were opened between 13:20 and 14:05, and by whom. You do not have to write to all of your customers. You write to the 312 who are really affected.</p>
''', kw=['envelope encryption', 'data encryption key', 'key encryption key', 'KMS', 'HSM', 'customer managed keys', 'BYOK', 'AES-GCM'])

K.lesson('watch', 'Watching how data is used', f'''
<h3>The employee with the lorry</h3>
<p>In a warehouse an employee takes ten parcels off the shelf every day. They are allowed to do so, since it is their job. One day they come with a lorry and load ten thousand. Every single movement of the hand is permitted. No door has been broken open. And still any colleague would call the boss.</p>
<p>This is the last kind of protection. It does not ask &ldquo;may they?&rdquo; but &ldquo;is this normal?&rdquo;. For this one needs to know what is normal: how many records does this person usually fetch, at what time, with which program, to where?</p>
<p>There are four signs that are worth an alarm. The amount is far above the usual. The query comes from a program that nobody has used before. The export goes to a private storage. And somebody searches through many different areas with which they have nothing to do. Each on its own can be explained, and two together deserve a call.</p>
<h3>A word about DLP</h3>
<p>Data loss prevention, DLP for short, looks at the exits: e-mail, USB, uploads. If something with a label goes out there, it warns or blocks. It is good against mistakes. Against somebody who really wants to, it helps less, since they can photograph the screen. Do not promise more than that. A DLP that reports a thousand false alarms a day is worse than none, because nobody reads it any more. Begin with one label and one exit.</p>
<p>And give those who own the data a simple monthly page: &ldquo;These 14 people read your customer list last month. Two of them for the first time.&rdquo; The person in charge of the department sees at once whether something is wrong. No program knows that as well as they do.</p>
<h3>Calculating what is unusual</h3>
<p>How does a program know what is unusual? A simple way is astonishingly good. For each person it remembers how many records they fetched per day during the last 30 days.</p>
<p>Ana normally fetches between 20 and 60, on average 40. Today it is 75. That is almost double, but it happens, perhaps it is the end of term. Today Ben fetches 60,000 with an average of 40. That is 1,500 times as much. For this one does not need artificial intelligence.</p>
<p>Do not set the threshold at &ldquo;double&rdquo;, or else you will have 50 messages a day. Set it at &ldquo;twenty times as much and at least 10,000&rdquo;. The second part is important, because for somebody who normally fetches 2 records, 40 would be twenty times as much and still harmless.</p>
<p>And give people a way of announcing it: &ldquo;Tomorrow I am moving the archive, it will be a lot.&rdquo; Then the message comes all the same, but whoever reads it knows what it is.</p>
{ladder(
    '<p>The diary with its own lock.</p>',
    '<p>Discovery, labels, simple rules.</p>',
    '<p>Envelope encryption, customer managed keys, DLP.</p>',
    '<p>Data access governance, query anomaly detection, data platform hardening.</p>')}
<p>A wrong belief: &ldquo;Our data are encrypted, so a data leak cannot do us any harm.&rdquo; In nearly all large leaks the data were encrypted on the hard disk. The thieves did not come by way of the hard disk. They logged in. Encryption protects only against somebody who does not get the key, so everything depends on who gets it.</p>
{grow('Explain the diary lock.', 'Label and protect a file.', 'Design a data protection programme.')}
{see('zero-trust', 'zt-policy', 'The policy engine', 'Labels become signals for access decisions.')}
''', kw=['data loss prevention', 'DLP', 'exfiltration detection', 'query logs', 'data owner', 'data access governance'])

K.lesson('recap', 'Chapter summary', f'''
<p>Data leave the place that you guard, so they need protection that travels with them. First search for where they are, then give them one of four simple labels to which rules and encryption are attached. With envelope encryption each file has its own key, and the main key in the KMS wraps them all. If you hold it yourself, you can see every use and switch everything off. In addition watch for what is unusual: large amounts, new programs, unusual destinations. The Snowflake cases show that a single login without these layers can be enough for everything.</p>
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
