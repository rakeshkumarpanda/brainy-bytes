# Production 7.8: security and privacy architecture, defensive only. Read in December 2026: Microsoft's STRIDE page, the four questions of
# threat modeling (Shostack, threatmodelingmanifesto.org), the AWS manuals on KMS cryptography, on the deletion of keys (7 to
# 30 days) and on the instance metadata service version 2, OWASP Secrets Management Cheat Sheet, SLSA v1.2 build levels, the post of Andres Freund on
# oss-security (29 March 2024), the CISA alert of 23 September 2025 on the npm worm, Capital One's own page on the incident of
# 2019, GDPR articles 4, 5, 17, 33 and 34 and recital 26 (gdpr-info.eu), the decision on Meta (Irish DPC, 22 May 2023), EDPB
# Guidelines 02/2025 on blockchain, version 2.0 of 7 July 2026 (on deleting keys), NIST SP 800-88 (cryptographic erase), India's DPDP Act
# 2023 (indiacode.nic.in), the DPDP Rules 2025, and the notes of the Press Information Bureau of November 2025 and of 14 November 2026
# (consent managers from 13 November 2026, the main duties from 13 May 2027). This chapter is no legal advice, and it says so.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-security-privacy')
K = Kit()

K.code('threats', r'''
# From a drawing to a list of questions: every part, every kind of threat that fits it, the most exposed parts first.
KIND = {"person": "SR", "process": "STRIDE", "store": "TRID", "flow": "TID"}
NAME = {"S": "spoofing", "T": "tampering", "R": "repudiation", "I": "disclosure", "D": "denial", "E": "privilege"}

parts = [("customer", "person", 0, 2), ("customer to app", "flow", 1, 3), ("app", "process", 1, 3),
         ("app to database", "flow", 0, 3), ("database", "store", 0, 3), ("test copy of the data", "store", 1, 3)]
# name, kind, does it touch the outside world (0 or 1), how bad is a loss (1 to 3)

rows = []
for name, kind, outside, harm in parts:
    rows.append((harm * (1 + outside), name, KIND[kind]))
rows.sort(reverse=True)
print("questions in all:", sum([len(r[2]) for r in rows]))
for weight, name, letters in rows:
    print(f"{weight}  {name}: " + ", ".join([NAME[x] for x in letters]))
''')

K.code('dates', r'''
# Two calendars: which part of India's data law is in force on a day, and when a report after a leak is due.
from datetime import date, datetime, timedelta

PHASES = [(date(2026, 11, 13), "consent managers can register"),
          (date(2027, 5, 13), "duties of companies and rights of people")]
for today in (date(2026, 10, 1), date(2026, 12, 25), date(2027, 6, 1)):
    active = [text for start, text in PHASES if start <= today]
    waiting = [(start - today).days for start, _ in PHASES if start > today]
    print(today, "| in force:", "; ".join(active) or "only the first part", "| next part in", waiting[0] if waiting else 0, "days")

known = datetime(2027, 6, 4, 18, 30)                     # a Friday evening
due = known + timedelta(hours=72)
print("leak known:", known.strftime("%A %H:%M"), "| detailed report due:", due.strftime("%A %H:%M"))
asked = date(2027, 6, 4)
print("a request of a person, answered within 90 days: until", asked + timedelta(days=90))
''')

ENVELOPE = r'''
# Envelope encryption with real AES-256-GCM: a data key for each record, and a master key that stays in the safe.
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def lock(key, text, label):
    nonce = os.urandom(12)                                   # never the same number twice for one key
    return nonce + AESGCM(key).encrypt(nonce, text, label)

def unlock(key, box, label):
    return AESGCM(key).decrypt(box[:12], box[12:], label)

class Safe:
    """Stands for a key service. The master keys are never given out."""
    def __init__(self):
        self.masters, self.current, self.log = {1: AESGCM.generate_key(256)}, 1, []
    def new_data_key(self, label):
        key = AESGCM.generate_key(256)
        return key, (self.current, lock(self.masters[self.current], key, label))
    def open(self, wrapped, label, who):
        self.log.append((who, label.decode()))
        version, box = wrapped
        return unlock(self.masters[version], box, label)
    def rotate(self):
        self.current += 1
        self.masters[self.current] = AESGCM.generate_key(256)
    def rewrap(self, wrapped, label):
        version, box = wrapped
        return self.current, lock(self.masters[self.current], unlock(self.masters[version], box, label), label)

safe, table = Safe(), {}
def save(name, text):
    label = name.encode()                                    # ties the box to its place in the table
    key, wrapped = safe.new_data_key(label)
    table[name] = (wrapped, lock(key, text.encode(), label))
def read(name, who="shop"):
    wrapped, box = table[name]
    key = safe.open(wrapped, name.encode(), who)
    return unlock(key, box, name.encode()).decode()

save("asha", "12 Lake Road, Pune")
save("ben", "4 Hill Street, Leeds")
print("read by the app:   ", read("asha"))
print("seen by a thief:   ", "the address is visible" if b"Lake" in table["asha"][1] else "only noise", f"({len(table['asha'][1])} bytes)")

table["asha"], good = table["ben"], table["asha"]            # somebody with write access swaps two rows
try:
    print("after a swap:      ", read("asha"))
except InvalidTag:
    print("after a swap:       refused, the box does not belong to this row")
table["asha"] = good

for i in range(1000):
    save(f"customer {i}", "x" * 5000)
before = {n: box for n, (_, box) in table.items()}
safe.rotate()
for name, (wrapped, box) in table.items():
    table[name] = (safe.rewrap(wrapped, name.encode()), box)
del safe.masters[1]                                          # the old master key is gone
print("new master key:    ", len(table), "small keys wrapped again, data changed:", any(before[n] != table[n][1] for n in table))
print("still readable:    ", read("ben", "support desk"))
print("who opened what:   ", safe.log)
'''

ROTATE = r'''
# Changing a database login while three copies of a service keep working. The two logins share the same rights.
import os
import psycopg

DSN = os.environ["SD_PG_DSN"]
admin = psycopg.connect(DSN, autocommit=True)
admin.execute("CREATE TABLE orders (id int); INSERT INTO orders VALUES (1), (2)")
admin.execute("CREATE ROLE shop_rights NOLOGIN; GRANT SELECT ON orders TO shop_rights")
for name in ("shop_a", "shop_b"):
    admin.execute(f"CREATE ROLE {name} NOLOGIN IN ROLE shop_rights")

def login_allowed(name, yes):
    admin.execute(f"ALTER ROLE {name} {'LOGIN' if yes else 'NOLOGIN'}")

class Copy:
    def __init__(self, store):
        self.store = store
        self.reload()
    def reload(self):
        self.user = self.store["user"]                       # read the secret again
    def work(self):
        try:
            with psycopg.connect(DSN.replace("user=postgres", f"user={self.user}")) as c:
                return c.execute("SELECT count(*) FROM orders").fetchone()[0] == 2
        except psycopg.OperationalError:
            return False

def change(overlap):
    login_allowed("shop_a", True); login_allowed("shop_b", False)
    store = {"user": "shop_a"}
    copies = [Copy(store) for _ in range(3)]
    failed = 0
    login_allowed("shop_b", True)                            # 1. the new login works
    store["user"] = "shop_b"                                 # 2. the store hands it out
    if not overlap:
        login_allowed("shop_a", False)
    for copy in copies:                                      # 3. the copies notice one after another
        failed += sum(not c.work() for c in copies)
        copy.reload()
    if overlap:
        login_allowed("shop_a", False)                       # 4. only now the old login ends
    failed += sum(not c.work() for c in copies)
    return failed

print("old login ends at once:      failed requests:", change(False), "of 12")
print("old login ends when unused:  failed requests:", change(True), "of 12")

login_allowed("shop_a", True)
old = psycopg.connect(DSN.replace("user=postgres", "user=shop_a"), autocommit=True)
login_allowed("shop_a", False)
print("a connection that was open before still reads:", old.execute("SELECT count(*) FROM orders").fetchone()[0], "orders")
ended = admin.execute("SELECT count(pg_terminate_backend(pid, 5000)) FROM pg_stat_activity WHERE usename = 'shop_a'").fetchone()[0]
print("connections ended by the administrator:", ended)
try:
    old.execute("SELECT 1")
    print("the old connection still works")
except psycopg.OperationalError:
    print("now the old connection is closed, too")
admin.execute("DROP OWNED BY shop_rights; DROP ROLE shop_a, shop_b, shop_rights")
'''

CHAIN = r'''
# The live system accepts an image only with a signed note that names exactly this image, this source and our build server.
import hashlib, json
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def finger(data):
    return hashlib.sha256(data).hexdigest()

LOCK = {"tea-lib 2.1": finger(b"def brew(): return 'tea'")}          # written when we last read this library
build_key = Ed25519PrivateKey.generate()                             # only the build server has it
trusted = build_key.public_key()                                     # the live system knows this half

def build(source, libraries, key=build_key):
    for name, content in libraries.items():
        if LOCK.get(name) != finger(content):
            raise ValueError(f"library {name} has another fingerprint than the list")
    image = source + b"\n" + b"\n".join(libraries.values())
    note = json.dumps({"image": finger(image), "repository": "tea-shop", "branch": "main", "builder": "build-server"}).encode()
    return image, note, key.sign(note)

def admit(image, note, signature):
    try:
        trusted.verify(signature, note)
    except InvalidSignature:
        return "refused: the note was not signed by our build server"
    says = json.loads(note)
    if says["image"] != finger(image):
        return "refused: the note belongs to another image"
    if (says["repository"], says["branch"]) != ("tea-shop", "main"):
        return "refused: built from another source"
    return "started"

library = {"tea-lib 2.1": b"def brew(): return 'tea'"}
image, note, signature = build(b"print(brew())", library)
print("our image:              ", admit(image, note, signature))
print("changed in the registry:", admit(image + b"\nprint('hello')", note, signature))
laptop = Ed25519PrivateKey.generate()
print("built on a laptop:      ", admit(*build(b"print(brew())", library, laptop)))
print("note edited by hand:    ", admit(image + b"!", note.replace(finger(image).encode(), finger(image + b"!").encode()), signature))
try:
    build(b"print(brew())", {"tea-lib 2.1": b"def brew(): return 'tea with a surprise'"})
except ValueError as e:
    print("library replaced:        build stopped,", e)
'''

PSEUDO = r'''
# Is a hashed phone number still a phone number? And what does a secret key change?
import hashlib, hmac, os, re, time

def plain_hash(phone):
    return hashlib.sha256(phone.encode()).hexdigest()[:16]

KEY = os.urandom(32)                                       # kept in the key service, not beside the data
def token(phone, purpose):
    return hmac.new(KEY, f"{purpose}:{phone}".encode(), hashlib.sha256).hexdigest()[:16]

customer = "+91 98765 43210"
leaked = plain_hash(customer)
start = time.perf_counter()
found = next(n for n in (f"+91 98765 {i:05d}" for i in range(100_000)) if plain_hash(n) == leaked)
print("plain hash, last five digits unknown: found again:", found == customer, "| under one second:", time.perf_counter() - start < 1)
print("with a secret key, the same search finds it:", any(plain_hash(f"+91 98765 {i:05d}") == token(customer, "stats") for i in range(100_000)))
print("same person, same purpose, same token:", token(customer, "stats") == token(customer, "stats"))
print("same person, two purposes, same token:", token(customer, "stats") == token(customer, "support"))

RULES = [(re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "<email>"), (re.compile(r"\+\d[\d ]{8,}\d"), "<phone>")]
def clean(line):
    for pattern, name in RULES:
        line = pattern.sub(name, line)
    return line
for line in ("order 17 paid by asha@mail.example", "call +91 98765 43210 about order 17", "note: Asha lives above the bakery"):
    print("log:", clean(line))
'''

SHRED = r'''
# A log that nobody may change, a backup that nobody may change, and a customer who wants to be forgotten.
import json, os
import psycopg
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

db = psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True)
db.execute("""CREATE TABLE keys (customer int PRIMARY KEY, key bytea);
              CREATE TABLE events (id serial PRIMARY KEY, customer int, cents int, private bytea);
              CREATE FUNCTION no() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'events are never changed'; END $$;
              CREATE TRIGGER fixed BEFORE UPDATE OR DELETE ON events FOR EACH ROW EXECUTE FUNCTION no();""")

def buy(customer, name, street, cents):
    row = db.execute("SELECT key FROM keys WHERE customer = %s", (customer,)).fetchone()
    key = bytes(row[0]) if row else AESGCM.generate_key(256)
    if not row:
        db.execute("INSERT INTO keys VALUES (%s, %s)", (customer, key))
    nonce = os.urandom(12)
    private = nonce + AESGCM(key).encrypt(nonce, json.dumps([name, street]).encode(), str(customer).encode())
    db.execute("INSERT INTO events (customer, cents, private) VALUES (%s, %s, %s)", (customer, cents, private))

def show(events, keys):
    for customer, cents, private in events:
        try:
            box, key = bytes(private), bytes(keys[customer])
            who = json.loads(AESGCM(key).decrypt(box[:12], box[12:], str(customer).encode()))[0]
        except (KeyError, InvalidTag):
            who = "(forgotten)"
        print(f"   customer {customer}: {cents} cents, {who}")

def events(): return db.execute("SELECT customer, cents, private FROM events ORDER BY id").fetchall()
def keys(): return dict(db.execute("SELECT customer, key FROM keys").fetchall())

buy(1, "Asha", "Lake Road", 900); buy(2, "Ben", "Hill Street", 400); buy(2, "Ben", "Hill Street", 250)
backup, backup_with_keys = events(), keys()
try:
    db.execute("DELETE FROM events WHERE customer = 2")
except psycopg.Error as e:
    print("delete the rows:", e.diag.message_primary)

db.execute("DELETE FROM keys WHERE customer = 2")
print("the live system after the key of customer 2 is destroyed")
show(events(), keys())
print("   sales are still right:", db.execute("SELECT sum(cents) FROM events").fetchone()[0], "cents")
print("the old backup, opened with the keys of today")
show(backup, keys())
print("the old backup, if the keys were saved in it as well")
show(backup, backup_with_keys)
'''

THREATSHEET = '''System: ____________   Drawn on: ______   Who was in the room: ____________

1. What are we working on?     (drawing: parts, lines, trust boundary, which data)
2. What can go wrong?          (six questions at each part)
3. What do we do about it?     (remove / reduce / hand over / accept)
4. Did we do a good job?       (test, date of the next look)

No.  Part             Threat                     Measure                 Owner    Done on
1    ______________   ________________________   ___________________     ______   ______
2    ______________   ________________________   ___________________     ______   ______
Accepted on purpose, by whom, until when: ____________________________________________'''

DATAMAP = '''# data-map.yaml, kept beside the code and checked in the build
tables:
  customers:
    email:     {class: personal, purpose: login and invoices, keep: until account closed}
    phone:     {class: personal, purpose: delivery, keep: 90 days after last order}
    birthday:  {class: personal, purpose: none, keep: remove this column}
  orders:
    id:        {class: internal, purpose: sales, keep: 8 years}
    address:   {class: personal, purpose: delivery, keep: 90 days after delivery}
copies:
  - {from: customers, to: search index, fields: [email]}
  - {from: orders, to: analytics, fields: [id], personal: false}
  - {from: customers, to: mail provider, fields: [email], contract: signed 2026-03-01}'''

DEPS = '''# requirements.txt, written by a tool and never by hand:  uv pip compile --generate-hashes requirements.in
flask==3.1.2 \\
    --hash=sha256:<the fingerprint that the tool wrote here>
# in the Dockerfile
pip install --require-hashes --no-deps -r requirements.txt'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('threats', 'Finding the open window before somebody else does', f'''
<h3>A walk around the house</h3>
<p>A family goes on holiday. The careful father does not begin by buying a lock. He walks around the house once with a sheet of paper. At the front door he asks who has a key. At the cellar window he asks whether it closes. In the garden he sees a ladder, and above it an open window. The best lock at the front door would not have helped against the ladder. In the end he has a short list with the most important thing at the top, and he puts the ladder away. That costs nothing.</p>
<p>In engineering this walk is called <b>threat modeling</b>. The house is your system, the doors and windows are the places where data goes in and out, and the sheet is a list with threats and measures. One thing is different. A house stands still, while a system gets a new window every week. So the walk is short and is repeated, for each larger change.</p>
<h3>Why good ideas are not enough</h3>
<p>Without a method, people think of the attack that was in the news. They talk for an hour about secret services and forget that the test system with a copy of all customers has no password. A second way is to look for faults only at the end, with a scan before the release. A scan finds known mistakes in code. It does not find that a design trusts something it should not trust. And a change in the design costs an hour while it is a drawing. After the release it costs weeks.</p>
<h3>Four questions and a line</h3>
<p>The whole method fits into four questions, which go back to Adam Shostack. What are we working on. What can go wrong. What are we going to do about it. Did we do a good job. The first one needs a drawing, and you already know how to make it: boxes for programs, cylinders for stores, arrows for data, a figure for people.</p>
<p>Then you add one line that is missing in most drawings. The <b>trust boundary</b> separates what you control from what you do not. The browser of the customer is outside. The partner that sends you messages is outside. Every arrow that crosses the line brings data that you must not believe. Within a company there are such lines, too, for example between the shop and the system for salaries.</p>
{wwh('Threat modeling is a structured look at a design, with the aim of finding what can go wrong and deciding what to do about it.',
     'A mistake in the design is cheap to repair on paper. A method finds more than a clever idea, and it also shows where nothing needs to be done.',
     'Draw the system with its trust boundary, ask the same six questions at each part, rank the answers, and give each one a measure and an owner.')}
<h3>Six kinds of trouble</h3>
<p>For the second question there is a help from Microsoft, the word <b>STRIDE</b>. Each letter stands for one kind of threat, and each kind attacks one property that you want to have.</p>
{table(['Letter', 'Threat', 'In the shop', 'Property that is missing', 'Usual measure'], [
    ['S', 'Spoofing: pretending to be another', 'Somebody uses the password of Asha', 'Proof of identity', 'Second factor, mTLS'],
    ['T', 'Tampering: changing data', 'A price is changed on the way', 'Integrity', 'Signature, narrow write rights'],
    ['R', 'Repudiation: denying it', 'An employee says he never gave the refund', 'Proof', 'A log he cannot change'],
    ['I', 'Information disclosure', 'An address reaches a stranger', 'Confidentiality', 'Encryption, storing less'],
    ['D', 'Denial of service', 'The login is flooded', 'Availability', 'Limits, quotas'],
    ['E', 'Elevation of privilege', 'A customer can use the page for employees', 'Authorization', 'Check at the last door']])}
<p>You know most of the measures from earlier chapters: second factors from the chapter on logins, checks at each service from the one on authorization, limits from the one on rate limiting. What is new is only the order in which you look. And not every question fits every part. A line cannot deny anything, and a store cannot pretend to be somebody. In the animation, choose a part and predict which of the six will stay.</p>
{viz('sdrstride')}
<p>For the line between customer and app three questions stayed: it can be changed, read, or cut. For the app, all six stayed, because a running program acts, stores and has rights. For the database there were four. So a drawing with ten parts gives perhaps forty questions, and most of them are answered in one sentence. The work is in the few which make the room go quiet.</p>
<h3>From the drawing to a ranked list</h3>
<p>Forty questions need an order. The program takes a small drawing, sets up the questions that fit each part, and ranks the parts by two simple numbers: how bad a loss would be, and whether the part touches the outside.</p>
{run('threats')}
<p>There are 22 questions for six parts. On top, with a weight of 6, stand the app, the way to it, and something that was not on anybody's mind, the test copy of the data. It holds the same addresses as the real database, but it can be reached from outside. The real database has only a 3, because it lies behind the app. If you delete the test copy from the list <code>parts</code>, four questions disappear at once. That is the cheapest measure there is: remove the part.</p>
<h3>Four possible answers</h3>
<p>For each threat there are four answers. You can remove the cause, like the ladder. You can reduce it with a measure. You can hand it over, for example by letting a payment provider store the card numbers. Or you can accept it, knowingly, with a name and a date. Accepting is allowed. Forgetting is not, and from outside the two look the same, so write it down.</p>
{story('Four months unnoticed', '19 July 2019, Capital One', '<p>The bank found out that an outsider had read data from credit card applications in March of that year. About 100 million people in the United States and about 6 million in Canada were affected. The way in was a configuration mistake. It was not one of their own alarms that brought it to light. An outside researcher reported the mistake on 17 July through the program that the bank had set up for such reports.</p>', 'https://www.capitalone.com/digital/facts2019/')}
<p>Two questions of the walk would have been useful here. One is what a part can read if it is turned against you, and the other is who would notice. A part should be able to reach only what it needs for its own work. This is called <b>least privilege</b>, and it decides how large an accident becomes after the first lock has been opened. Reading 100 million records within two days is also a pattern that an alarm can see.</p>
<h3>What it costs, and how it goes wrong</h3>
<p>A round takes an hour with three to five people, one of whom should not have built the system. It goes wrong when it becomes a form of forty pages that is filled in once. It goes wrong when only the security department takes part, since only the builders know the real arrows. And it goes wrong when the list has no owners. You notice this at the next round, when the same lines stand there again.</p>
{tmpl('sheet for one round', THREATSHEET)}
<h3>We are too small to be interesting</h3>
<p>Small teams like to say this. But most trouble comes from programs that try every address on the internet, without knowing whose it is. For them a small shop with an open door is as good as a large one. Nobody has to choose you. It is enough that you are reachable.</p>
<p>So take a pencil before you take a tool. The list from one honest hour tells you what the rest of this chapter is needed for.</p>
''', kw=['threat modeling', 'STRIDE', 'trust boundary', 'spoofing', 'tampering', 'repudiation', 'information disclosure', 'least privilege', 'attack surface'])

K.lesson('envelope', 'Where the key goes: envelope encryption', f'''
<h3>The hotel with one safe</h3>
<p>A hotel has two hundred rooms, and each guest has a small locked box for his valuables. The keys of the boxes hang on a board in the office. A thief who gets into the office opens all of them. So the manager buys one very good safe. But the boxes do not fit into it, there are far too many and they are too large. What fits are the keys. He puts each key into a small capsule that only the safe can lock and open. Now the capsules can lie openly beside the boxes. Without the safe they are worthless.</p>
<p>The boxes are your data, encrypted with one <b>data key</b> each. The capsules are the locked data keys. The safe is a <b>key management service</b>, KMS for short, with a <b>master key</b> that never leaves it. The method is called envelope encryption: the letter lies in an envelope, and the key of the letter lies in a second one. The picture has a small gap. A key of iron exists once, and a digital one can be copied. For a moment the open data key is in the memory of your program, and this remains a place to look after.</p>
<h3>What encryption is good for, and what not</h3>
<p>To encrypt means to change data with a key so that it looks like noise to everybody without this key. For data on disks we use a method with one and the same key for both directions. The usual one is AES with 256 bits, in a mode called GCM. This mode adds a seal as well, so that a changed text is noticed when it is opened.</p>
<p>Encryption of the disk is easy, and most clouds switch it on without asking. It protects against somebody who carries the disk away. It does not protect against somebody who asks the running database a question, since the database opens everything for him. For that you encrypt single fields already in the app: the address, the bank account, the diary. Then the database itself, the backup and the person who looks after it see only noise.</p>
<h3>Why not simply one key</h3>
<p>Let us try the simple way first. One key for everything, in the settings of the app. The key can now be read by everybody who can read the settings. If it is stolen, all is lost at once. And if you want to change it, you must read and write everything again. For 60 TB at 200 MB per second that takes about 83 hours. So nobody ever changes it.</p>
<p>So we need many small keys, in order that each one opens little. But a million keys must be stored somewhere, and that place would need protection again. The way out is to lock the keys themselves with one more key. Now only that one has to be guarded very well. It is small, it is only used for other keys, and so it can live in a device that never gives it away.</p>
{viz('sdrenv')}
<p>In the end the database held three locked records and three locked keys, and no open key. A thief who takes the whole database takes noise. When the master key was replaced, only the three small keys had to pass through the safe once more. The 60 GB of data stayed as they were. In real numbers: a million data keys of 32 bytes are 32 MB, and this replaces the 83 hours by some minutes.</p>
<h3>The whole thing with real encryption</h3>
<p>The program uses a proven library, as you always should. Inventing your own encryption is the one thing in this chapter which you should never do. The class <code>Safe</code> plays the key service. Look at the word <code>label</code>: the name of the record goes into the seal, so that a box belongs to its place.</p>
{real('envelope', ENVELOPE, {7: 'A fresh random number for each locking. With GCM, using one twice under the same key destroys the protection.', 8: 'The label is not secret, but it is sealed with the text.', 19: 'The caller gets the key open for use at once, and locked for storing.', 21: 'Every opening is written down with the name of the caller.', 29: 'The small key is opened and locked again inside the safe.', 46: 'Two valid boxes change places.', 58: 'Only the small keys pass through the safe. The data is not touched.', 59: 'If anything still needed the old master key, it would now be lost.'},
      why='It needs the package cryptography: pip install cryptography.', needs=())}
<p>The app reads the address, and the thief sees noise. The 46 bytes are the 18 letters of the text, 12 bytes for the random number and 16 for the seal. After the swap the box of Ben lies in the row of Asha. It is a perfectly valid box, but the label is wrong and it stays shut. Without the label the shop would have sent the parcel of Asha to Ben, and no alarm would have rung.</p>
<p>Then 1,002 small keys are wrapped with the new master key, and no data has changed. In the last line stands the log of the safe. It is worth a lot, because it names everybody who opened something, also the support desk. If you leave out the loop that wraps again and still delete the old master key, the last reading fails, and nothing in the world can bring the text back.</p>
<h3>How it is done in a real cloud</h3>
<p>The key services of the clouds work in this way. The manual of AWS says that its master keys never leave the special devices unencrypted, and to use them you must call the service. This has three effects. The right to use a key can be given separately from the right to read the data, so a thief needs both. Each use leaves a trace. And if you are attacked, you can switch off one key and stop everything that depends on it.</p>
<p>The price is a call for each opening, some milliseconds and a small fee, and a new service without which nothing can be read. So programs keep an open data key in memory for some minutes and use it for several records. That is a compromise. The longer you keep it, the cheaper it is, and the longer a stolen key and a withdrawn right remain useful.</p>
{field('keys', [
    ['The key service cannot be reached, and the shop stands still', 'Keep open data keys in memory for a few minutes, and have copies of the service in a second region'],
    ['A search for the encrypted address finds nothing', 'That is how it must be. Store a keyed fingerprint beside it for an exact search, and accept that sorting is gone'],
    ['Somebody wants to delete an old master key', 'First look in the log whether it is still used. AWS waits 7 to 30 days before it deletes, because nothing can be undone after that'],
    ['The backup is restored, but nobody can read it', 'The key was in another account or is gone. Test the restore together with the keys']])}
<h3>Encrypted does not mean safe</h3>
<p>The sentence that all data is encrypted calms people too quickly. The question must be who can get the key. If each part of the system may ask the safe for every key, the encryption is only decoration. An attacker who has taken over the app then reads the data as the app does. So the rights at the safe are what matters, together with an alarm when somebody opens a thousand boxes in a minute, where usually ten are opened.</p>
<p>Take one image along: the data can lie anywhere, for all that counts is who may walk up to the safe.</p>
''', kw=['envelope encryption', 'KMS', 'data key', 'master key', 'AES-GCM', 'key rotation', 'additional authenticated data', 'encryption at rest', 'nonce', 'HSM'])

K.lesson('secrets', 'Passwords for programs, and how to change them', f'''
<h3>The key under the flowerpot</h3>
<p>The caretaker of a school has a key that opens everything. So that he always finds it, he puts it under the flowerpot by the door. The gardener knows about it, and so does the woman from the kitchen. One day the caretaker leaves, and with him leaves the knowledge of who has made copies. The locks would have to be changed. But then nobody gets in on Monday morning, and so they are not changed, for years.</p>
<p>Programs have such keys, too: the password of the database, the key for the payment provider, the key with which tokens are signed. We call all of them <b>secrets</b>. The flowerpot is a file in the source code or a message in the chat. The day on which the caretaker leaves is each day on which somebody changes the team, loses a laptop, or copies a log file. The picture is right in the most important point: the hard part is not the hiding. It is the changing.</p>
<h3>How secrets get out</h3>
<p>It nearly always happens without bad intent. Somebody writes a password into the code in order to test something, and it goes into the shared history. Even if it is deleted the next day, it stays in the history, as in the lower layer of an image in the chapter on containers. Others appear in an error message, in a log, in a screenshot for a colleague, or in the settings of the build server. Therefore you should plan for the case that a secret is lost, and not only for keeping it.</p>
<p>If a secret has been published, there is only one right reaction: it is burnt. Change it at once, and look afterwards who has used it. Deleting the file, or hoping that nobody has looked, is not a reaction. Programs read public code all day and search it for such keys.</p>
<h3>One place that hands them out</h3>
<p>The first step is a <b>secret store</b>. This is a service which keeps the secrets encrypted, gives them only to those with the right, and writes down each access. The program gets its secret when it starts, over a safe connection, and keeps it only in memory. In the code stands only the name of the secret.</p>
<p>Now a question arises that sounds like a joke. To ask the store, the program needs a password. Where does that one lie? The answer is that a program should not have to know something, it should be something. The cloud or the cluster knows which machine and which pod it has started, and it gives the program a short lived paper about this. You met this in the chapter on authorization as workload identity. So the chain of passwords ends at somebody who can see the program with his own eyes.</p>
<p>These papers are valuable, of course. On a machine at AWS they are given out by a local address that every program on the machine can ask. An older version of this service answered each simple request. The second version demands a special first step that sets up a session, and it refuses requests that were forwarded. So an attacker who can only trick your program into fetching an address gets nothing. Switch the old version off.</p>
<h3>Changing without a pause</h3>
<p>Secrets must be changed after a loss at once, and otherwise from time to time, so that the change is a habit and not an adventure. The naive way is to change the password in the database and then in the program. Between the two everything is broken. In the animation four copies of a service learn of the new password one after another. The first run has no overlap. Count how many are locked out.</p>
{viz('sdrrotate')}
<p>Without an overlap all four were locked out at first, then three, two and one, ten failed minutes in all. With two minutes of overlap there were still three. With four minutes nobody noticed anything. You know this pattern from the chapter on changing data without a pause: first add the new, then move everybody over, and only then remove the old. It is the same thought with keys in place of columns.</p>
<h3>The change on a real database</h3>
<p>Postgres knows only one password for each user. So that two are valid at the same time, we take two users with the same rights and switch between them. The program does this with three copies of a service, once in a hurry and once with patience. At the end it looks at something that is often forgotten: what happens to a connection that was opened with the old login.</p>
{real('rotate', ROTATE, {8: 'The rights belong to a role that nobody can log in with.', 10: 'Two logins get the same rights through it.', 13: 'In place of a new password we allow or forbid the login. The effect is the same.', 23: 'The test server asks for no password, but it does refuse a login that is not allowed.', 33: 'The new one is made valid first.', 36: 'In a hurry: the old one ends before the copies have looked.', 37: 'The copies notice at different times.', 41: 'With patience: it ends when nobody uses it.', 51: 'A login check happens only at the start of a connection.', 52: 'The administrator ends what is still open and waits up to 5 seconds for each.'},
      why='It needs Postgres.', needs=('pg',))}
<p>In a hurry 6 of 12 requests failed, first three, then two, then one. With patience none failed. The third line of the output is the surprise. The old login has been forbidden, and still a connection that was open before reads the orders without any trouble. A password is checked at the door and never again inside. So after a real theft, changing the password is only half of the work. The open connections must be ended as well, as the program does at the end. The same is true for sessions and tokens, as you know from the chapter on logins.</p>
<h3>Secrets that die by themselves</h3>
<p>The best secret is one that nobody needs to change. A store can make a new login for each program when it asks, valid for an hour. If it is stolen in the evening, it is worthless in the morning. If it appears in a log, you know from its name which program has lost it. This is called a dynamic secret. The price is one more service that must always be reachable, because without it no program can start or renew its paper.</p>
{table(['Way', 'What it costs', 'What a theft means'], [
    ['Password in the code', 'Nothing today', 'Valid until somebody notices, for everybody who has ever seen the code'],
    ['Secret store, changed by hand once a year', 'A service and some discipline', 'Valid for up to a year'],
    ['Secret store with automatic change', 'Two valid logins and a tested procedure', 'Valid for some days'],
    ['Login made for an hour', 'The store must always be there', 'Valid for an hour at most'],
    ['No secret at all, identity of the program', 'Works only where the platform supports it', 'Nothing to steal that lasts']])}
<p>Choose from the bottom of the table upwards. Take identity where the platform offers it, then short lived logins, and a changing password for old systems that know nothing else. The first line is not a choice.</p>
<h3>Catching them on the way out</h3>
<p>Put a guard at the exit. A small program searches each change for things that look like a key, before it leaves the laptop, and again on the server. Many providers give their keys a recognizable beginning for this reason. Do the same with keys that you hand out to customers. And clean the logs at the place where they are written, since a filter behind it always comes too late.</p>
<h3>Changing often is no aim in itself</h3>
<p>Some rules demand a new password every 30 days, and the teams answer with a list in a spreadsheet. Then the list is the new flowerpot. A rare change that runs by itself is better than a frequent one by hand. What you should measure is another thing: how many minutes it takes from the message that a key is lost to the moment in which it no longer opens anything.</p>
<p>If the answer is ten minutes, a lost key is a nuisance. If nobody knows the answer, find it out this month, on a quiet afternoon.</p>
''', kw=['secret', 'secret store', 'vault', 'key rotation', 'dynamic secret', 'workload identity', 'IMDSv2', 'secret scanning', 'leaked credential', 'overlap'])

K.lesson('chain', 'Who has touched this program: the supply chain', f'''
<h3>The sealed glass of jam</h3>
<p>When you open a new glass of jam, the lid makes a small noise. It tells you that nobody has opened the glass since it left the factory. On the label stands a number. With it the factory can say on which day the jam was cooked and from which farm the berries came. If a farm later reports a problem, all glasses with its berries can be found within an hour. The noise does not say that the jam is good. It says that it is the jam from this factory. For the berries you need the list.</p>
<p>A program is cooked as well. You write perhaps ten thousand lines yourself, and you take in a million lines from others, as libraries, as a base image, as tools of the build server. All stations from the first line to the running program are together called the <b>software supply chain</b>. The seal is a signature. The label with the origin is called <b>provenance</b>, and the list of the ingredients is the software bill of materials, SBOM for short. The comparison is weak in one place. Berries do not call other berries. A library brings its own libraries along, and those bring more, and you have never seen most of them.</p>
<h3>Why attackers like the kitchen</h3>
<p>A well guarded shop has a strong front door. But if somebody changes a library that ten thousand shops use, all of them open the door by themselves, with the next update. Two real events show how close this is.</p>
{story('Half a second too slow', '29 March 2024, Andres Freund', '<p>A developer noticed that logins to his test machines through SSH took more of the processor than they should, about 0.8 seconds in place of 0.3. He did not let go of it and found a hidden back door in xz, a small library for packing data that is part of nearly every Linux. It was in the versions 5.6.0 and 5.6.1. The decisive line was only in the packages that are handed out for building and not in the public source code. Those who only read the code could not see it. Because he found it early, it had hardly reached the stable versions of the large Linux distributions.</p>', 'https://openwall.com/lists/oss-security/2024/03/29/4')}
{story('A worm in the shelf', '23 September 2025, CISA', '<p>The American authority for cyber security warned of a program that spread by itself through npm, the largest collection of JavaScript libraries. More than 500 packages were affected. The program searched each computer for access keys of GitHub and of the large clouds. With the stolen login of a developer it published changed versions of his other packages, and so it moved on. The advice was to check the lock files, to pin versions from before 16 September 2025, and to change all keys of developers.</p>', 'https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem')}
<p>In the first case the code and the package were different things. In the second case each package was correctly published, with a stolen login. So we need two different checks: is this what I have already looked at, and does this come from where it claims to come.</p>
<h3>Check one: the list with fingerprints</h3>
<p>You write down for each library the exact version and the fingerprint of its content. This is the <b>lock file</b>. The build accepts only what fits it. If somebody replaces version 2.1 by another file with the same name, the fingerprint is another one and the build stops. In Python it looks like this.</p>
{cfg('requirements with fingerprints', DEPS, {1: 'You name the few libraries you want, and the tool writes down all that come with them.', 3: 'The number is computed from the content of the file.', 5: 'Without a matching fingerprint nothing is installed.'}, lang='text')}
<p>The list has a weakness that you should know. It protects against a later exchange. If you take in a new version which is already bad, you write down the fingerprint of the bad one. Against this only slowness and eyes help. Do not take a version on the day it appears, unless it closes a hole. Most of the bad packages are found within a few days. Look at what an update brings along. And use fewer libraries. One that you do not have cannot be attacked.</p>
<h3>Check two: the signed note</h3>
<p>The way from the source to the live system has several stations: source, build, registry, live. At each of them something can be exchanged. In the animation you choose what goes wrong and which checks are in place. Play the first example, in which the finished image is replaced in the registry, and then switch on the signed note.</p>
{viz('sdrchain')}
<p>Without a check the foreign image went live, because its name was right. With the note it was refused, since the note names the fingerprint of the image that was really built. In the third example a bad library went in, and the note was no help. It was genuine and told the truth: our build server has built this. A seal says who closed the glass and not whether the berries were good. Only the fourth example, with both checks, stopped it at the build.</p>
<h3>Signing and checking for real</h3>
<p>For the note we need a signature. The build server has a private key and the live system has the public half. With the private one you can sign, and with the public one you can only check. The program builds an image, writes the note, and then tries four ways around it.</p>
{real('chain', CHAIN, {9: 'The lock file: the content that we have once looked at.', 10: 'In real life this key lives in a key service, and nobody can read it, not even the build.', 14: 'Before anything is built, the ingredients are compared.', 18: 'What was built, from which source, by whom.', 23: 'First: is the note itself genuine.', 27: 'Then: does it belong to exactly this image.', 29: 'Last: do we want programs from this source.', 39: 'The changed note no longer fits the signature.'},
      why='It needs the package cryptography.', needs=())}
<p>Our own image starts. The changed one is refused, for the note belongs to another image. The one from the laptop is refused, although it has exactly the same content, because the signature comes from a key that the live system does not know. Correcting the note by hand does not help, since then the signature no longer fits. And the replaced library does not even reach the build. If you leave out the line that compares the fingerprint of the image, the second case is started, although the signature is checked. A signature alone, without the comparison, protects nothing. This mistake is made in real systems.</p>
<h3>Levels, so that you can start small</h3>
<p>There is a public ladder for this, called SLSA, spoken like salsa. In version 1.2 it has these steps for the build. At level 1 there is a note about how the program was built. It may be unsigned and it helps mostly against mistakes. At level 2 the build runs on a build service, and this service signs the note. So nobody can exchange the result afterwards without being noticed. At level 3 the service is so well separated that not even another build job or one of your own developers can forge the note.</p>
<p>For most teams level 2 is a good aim, and it often costs a day, since the large build services already offer it. Remember what the ladder does not measure: whether the code is good.</p>
{field('the supply chain', [
    ['A library has a serious hole. Are we affected', 'Ask the lists of ingredients of all images that run. Without them, people search for days'],
    ['The build server has keys for everything', 'Give each job only its own short lived rights. A build with a foreign library must not be able to publish'],
    ['Updates lie for months because each one is work', 'Let a tool suggest them in small steps, with tests. Old versions with known holes are the more common danger'],
    ['An image runs, and nobody knows from which code', 'Refuse images without a note, first with a warning only, then for real']])}
<h3>Open source is not the problem</h3>
<p>After such stories some people want to forbid foreign code. That would mean writing the login, the encryption and the database yourself, with far more mistakes. The back door in xz was found because everybody could look inside. The right conclusion is to know what you use, to pin it, and to help where you depend on somebody who works alone in the evening.</p>
<p>In one sentence: a seal for the way, a list for the content, and small rights for the kitchen in which both come together.</p>
''', kw=['supply chain', 'provenance', 'SLSA', 'SBOM', 'lock file', 'hash pinning', 'signature', 'xz backdoor', 'Shai-Hulud', 'admission control', 'dependency'])

K.lesson('pii', 'Knowing whose data lies where', f'''
<h3>The box in the attic</h3>
<p>A family moves out, and in the attic they find a box with letters. They are from people who rented a room thirty years ago. There are copies of passports, bank statements, a letter from a doctor. Nobody had wanted to keep them. Nobody had ever decided to throw them away. If a stranger had found the box, he would have known more about these people than their neighbours. The danger did not come from a bad intention. It came from the fact that nobody knew the box was there.</p>
<p>Every system has such attics. <b>Personal data</b> means all information that relates to a person who can be identified. That is more than a name. An email address belongs to it, a phone number, an address, a place, a customer number that leads to a person. In English texts you often read PII, personally identifiable information. An attic of paper burns once. Data is copied without a sound, and that is why the box in our case stands in twelve attics at once.</p>
<h3>Where a phone number travels</h3>
<p>Follow one phone number through a shop. The customer types it in. It goes into the database and from there to the replica. The search index gets a copy. The log contains it, because somebody logs each request. The queue holds the event, the warehouse of the analysts has all events since the beginning, the support tool shows it, the provider for text messages knows it, and each night all of it goes into the backup. The test system got a copy of the live data two years ago. That is ten places for one number, and the drawing on the wall shows one of them.</p>
<p>When this customer asks what you know about her, you should be able to answer. When a leak happens in the search index, you should know within an hour whose data was in it. Without a map both are impossible.</p>
<h3>A label on every field</h3>
<p>So make a map and keep it beside the code. For each field it says what class it is, for what purpose you have it, and how long you keep it. Three classes are enough for a start: public, internal, personal. Some data is more delicate than the rest, for example about health. Give it a class of its own with stricter rules.</p>
{cfg('data-map.yaml', DATAMAP, {4: 'Class, purpose and time for each field.', 6: 'A field without a purpose. The best protection is to delete it.', 9: 'The address is needed for delivery, and the sum of the sale is needed much longer.', 10: 'The list of copies, so that a deletion can follow them.', 13: 'Other companies belong to the map, too.'})}
<p>A map that is kept by hand is out of date after a month. So let the build compare it with the tables: a new column without a label stops the build. That takes the developer a minute, on the day on which he knows best what the column is for. The label then drives the machine. The log leaves out personal fields, the export for analysts leaves them out, and the job for deletion finds them.</p>
<h3>The best data is data you do not have</h3>
<p>For each personal field ask whether you need it at all. The European law calls this data minimisation, and the Indian one has the same thought. You ask for the birthday in order to check that somebody is over 18. Then store the word yes and not the date. You want to know in which city most orders are made. Then store the city and not the address. What you do not have cannot be stolen, need not be deleted, and stands in no report.</p>
<h3>Names behind masks</h3>
<p>Often you need to recognize a person again without knowing who it is, for example in statistics. Then you replace the name by a token. This is called <b>pseudonymisation</b>. The law is precise here: such data still counts as personal, because with some additional knowledge one can find the person again. Only data that can no longer be led back to anybody, by any reasonable means, is <b>anonymous</b>, and that is much harder than people think.</p>
<p>The favourite shortcut is to hash the phone number and to call the result anonymous. The program tests this. It takes a hash, assumes that somebody knows the beginning of the number, and tries all endings. Then it does the same with a token that was made with a secret key. At the end it cleans three log lines.</p>
{real('pseudo', PSEUDO, {5: 'A plain hash. Everybody can compute it.', 8: 'The key makes the difference. It must not lie in the same database.', 9: 'The purpose goes in as well, so each use gets its own tokens.', 14: 'All 100,000 possible endings are tried.', 16: 'The same search against a token with a key.', 20: 'Simple patterns for the log.'},
      why='It tries 100,000 numbers twice.', needs=())}
<p>The hashed number was found again in less than a second. There are simply too few phone numbers. A whole country has some billions, and a computer tries millions in a second. With the secret key the same search finds nothing, since the searcher cannot compute a single token. If the key is lost together with the data, the protection is gone. That is why it belongs into the safe from lesson two.</p>
<p>The next two lines show a fine tool. For the same purpose the same person always has the same token, so you can count returning customers. For another purpose the token is another one. So the lists of statistics and support cannot be laid side by side. The cleaned log shows the limit of patterns: email and phone are replaced, but the sentence about Asha who lives above the bakery goes through untouched. No pattern understands a sentence. It is better not to log free text at all.</p>
<h3>Who looks at it</h3>
<p>Most people in a company need no personal data for their work. Give them views with masks: the support desk sees the last three digits, the analysts see tokens. Whoever needs more gets it for an hour, with a reason that is written down. This protects the customers, and the employees as well, since nobody can suspect them later. For test systems, make up data. A copy of the live data in the test system is the ladder in the garden of lesson one.</p>
{versus('Two ways to hide a person', ['', 'Pseudonymous', 'Anonymous'], [
    ['Example', 'Token in place of the phone number', 'Orders per city and month'],
    ['Way back', 'Possible with the key or with other data', 'Not possible by reasonable means'],
    ['Same person recognizable', 'Yes', 'No'],
    ['Data law', 'Applies in full', 'Does not apply']],
    'Pseudonyms lower the damage of a leak. Only true anonymity frees you from the duties, and small groups are seldom anonymous.')}
<p>Choose according to the question you want to answer. If you must recognize the same person again, only a pseudonym works, and the duties remain. If sums are enough, count first and store only the sums. Be careful with small groups. The average wage of a department with one member is the wage of that member.</p>
<h3>The name is not the secret</h3>
<p>Many teams remove the name and believe that they are done. But a list with postcode, birthday and gender points to a single person surprisingly often, and three places with times are enough to recognize somebody. Ask of each table what somebody could learn who also has a second table. That is the question which an attacker asks as well.</p>
<p>Begin with the map. You cannot protect, show or delete what you do not know about, and the first honest map always contains a box that nobody expected.</p>
''', kw=['PII', 'personal data', 'data classification', 'data map', 'data minimisation', 'pseudonymisation', 'anonymisation', 'tokenization', 'HMAC', 'log redaction', 'masking'])

K.lesson('shred', 'Deleting what cannot be deleted', f'''
<h3>The diary with the lock</h3>
<p>A club keeps a chronicle, a thick book in which each event is written in ink. Tearing out pages is forbidden, since the book is their proof. One day a member says that his private entries shall disappear. The club has a problem. It may not tear anything out, and copies of the book lie in three other towns. But somebody was clever at the beginning. Private entries are written in a secret script, and for each member there is a small card with the code. They burn his card. The ink is still there in all four books, and nobody can read it any more.</p>
<p>This is <b>crypto shredding</b>. The book is a log that is only appended to, a backup, an archive. The secret script is encryption with a key for each person. Burning the card is the deletion of a key. Everything hangs on one condition, and the picture shows it well: there must not be a second card anywhere.</p>
<h3>Why a simple DELETE is not enough</h3>
<p>You know from several chapters that good systems keep things. The log of the events is not changed, because everybody can build his view from it. The backup is protected so that not even an administrator can delete it for 30 days. The database itself does not remove a deleted row at once, as you saw in the chapter on storage. All of this was right, and now a person wants to be forgotten.</p>
<p>The calculation by hand: a shop keeps nightly backups for 90 days. To take one person out, 90 files must be unpacked, changed and packed again. With 2 TB each that is 180 TB to read and to write, for one single request. With ten requests a day it is impossible. And a backup that can be changed no longer protects against blackmail.</p>
<p>There are two honest ways. In the first you delete in the live systems at once and let the backups grow old. After 90 days the last trace is gone. You must then write down who was deleted, and after a restore delete them again. In the second you destroy the key, and all copies become unreadable in the same second.</p>
{viz('sdrshred')}
<p>With the first method the rows vanished from the database and from the search copy. In the event log and in the backup the data stayed readable. With the second method one small deletion was enough for all four places. The third example shows the trap. The table with the keys had been saved into the same backup as the data, and so the code card was lying in the archive. The deletion was a show.</p>
<h3>A log, a backup and a forgotten customer</h3>
<p>We try it with a real Postgres. The table of events refuses each change and each deletion with a rule in the database. Name and street are encrypted with the key of the customer. The amount is not, because the bookkeeping needs it and it says nothing about the person alone. Then customer 2 wants to be forgotten.</p>
{real('shred', SHRED, {8: 'A small table with one key for each customer.', 10: 'The database itself forbids changes of events.', 19: 'Only the private part is encrypted.', 27: 'Without a key the event is still there, but the name is not.', 35: 'What the backup contains: the events, and in the bad case the keys as well.', 37: 'The simple way is closed.', 41: 'One row is deleted. The events are not touched.', 48: 'What happens if the keys were in the same backup.'},
      why='It needs Postgres and the package cryptography.', needs=('pg',))}
<p>The attempt to delete the rows is refused by the database, as it should be. After the key is gone, the events of customer 2 are still there with their amounts, and the name has become unreadable. The sum of the sales is still 1,550 cents, so the books are right. The old backup, opened with the keys of today, shows the same. Only in the last part, where the keys come from the backup as well, Ben is back. If you want to keep his order number for a complaint, write it into the open part of the event, and think first whether it leads to him.</p>
<h3>What this demands from the keys</h3>
<p>The keys are now the most important thing you have. If you lose the table by accident, all customers are forgotten at once. So it needs a backup, but one with other rules: stored apart, kept only for a short time, for example 7 days. Then a mistake can be repaired for a week, and a deletion is final after a week. Tell this time to the customer. In practice the keys of the customers are themselves locked by a master key, as in lesson two.</p>
<p>The American standards institute NIST describes the same idea for whole disks, and its conditions fit here, too. The data must have been encrypted from the very beginning, since old open copies are not helped by any key. All copies of the key must be known and destroyed. And the encryption must be strong, for the noise stays in the world and will be there in thirty years.</p>
<h3>Is that a deletion in the eyes of the law</h3>
<p>Be careful here. The European data protection board wrote in July 2026, in its guidelines on blockchains, that encrypted personal data is still personal data. If the key is deleted, the data becomes unintelligible, at least until the method is broken. It does not say that this always replaces erasure. So use crypto shredding for places where nothing else works, such as backups and append only logs, and really delete everywhere else. And ask the people in your company who know the law, before you promise anything.</p>
{steps('A request to be forgotten, from start to end', ['Check who is asking, so that nobody can delete another person.', 'Look into the data map: which tables, copies and partners hold data of this person.', 'Check what must be kept by law, for example invoices, and separate it from the rest.', 'Delete the rows in the live systems, and send the order to all copies and partners through a queue, with an answer from each.', 'Destroy the key, so that logs and backups become unreadable.', 'Write down that it was done, without writing down the deleted data itself.', 'After a restore, run the list of deletions again before the system goes live.'])}
<p>The order matters, and so does the fact that each step can be repeated. A deletion runs through ten systems, and one of them is always ill. This is a workflow like those from the chapter on long processes, with a state that is stored and with retries. When all have answered, you tell the customer, and not before.</p>
<h3>The price of a key for each person</h3>
<p>Each reading now needs a key. A report about a million customers needs a million keys, and this becomes slow. Search in the encrypted part is not possible. A search index needs the open text, so it must be treated as a normal copy, from which rows are really deleted. So encrypt only the few fields that point to the person, and keep in the open part what everybody needs.</p>
<h3>A flag is not a deletion</h3>
<p>Many systems delete by setting a column called <code>deleted</code> to true. The customer disappears from the screens, and all her data stays where it was. This is useful as protection against a slip, for some days. As an answer to a person who wants to be forgotten it is untrue. Put an end to it: a job that really removes after 30 days what carries the flag.</p>
<p>Plan the deletion on the day on which you plan the storing. Later it costs ten times as much, and somebody is waiting for it.</p>
''', kw=['crypto shredding', 'right to erasure', 'deletion', 'append only log', 'backup', 'retention', 'soft delete', 'cryptographic erase', 'per user key', 'GDPR'])

K.lesson('law', 'What the laws ask of a design', f'''
<h3>The rules of the library</h3>
<p>A library lends books to strangers and writes down who has which one. The reader expects something for it, although nobody says it aloud. The card is used for lending and not sold to a bookseller. It is thrown away when the last book is back. If the card box is stolen, somebody tells him. And if he asks what is written on his card, he may see it. No reader needs a law for that. It is simply decent.</p>
<p>The large data laws say these same few things in many pages. If you know the library, you can guess most of their content. What you cannot guess are the time limits and the exact words, and these you have to look up. This lesson is about what a design must be able to do. It is a guide for engineers and not legal advice. For decisions, ask somebody who does this for a living, and read the law in its newest form.</p>
<h3>Two laws with the same bones</h3>
<p>The General Data Protection Regulation, <b>GDPR</b>, applies in the European Union. It names the person the data subject. The one who decides about purpose and means is the controller, and the one who works on his behalf is the processor. The Digital Personal Data Protection Act of 2023, <b>DPDP Act</b>, is the law of India. There the person is called the Data Principal and the deciding company the Data Fiduciary, which contains the word for trust. Both laws also reach companies outside, if they offer goods or services to people inside.</p>
<p>Under the words lie the same bones. You need a reason, often a consent. You may use the data for the stated purpose only. You collect as little as possible and keep it no longer than needed. You protect it. You answer when somebody asks. You report when something has gone wrong. And you must be able to show all this.</p>
{table(['What the law asks', 'What the design needs', 'From which lesson or chapter'], [
    ['Use only for the stated purpose', 'A purpose for each field, consent stored with date and version', 'Data map'],
    ['Collect and keep little', 'Time limits that a job enforces', 'Data map, deletion'],
    ['Protect it', 'Encryption, narrow rights, logs, tested backups', 'Envelope, secrets, multi region'],
    ['Show, correct, erase on request', 'A workflow over all copies and partners', 'Crypto shredding, workflows'],
    ['Report a leak in time', 'Alarms, logs that tell whose data it was, prepared texts', 'Observability, incidents'],
    ['Be able to prove it', 'Written decisions with names and dates', 'Threat list']])}
<p>Read the middle column from top to bottom. It is a list of features, like search or payment. Whoever builds them early hardly notices them. Whoever adds them in the week before an audit remembers it for years.</p>
<h3>The timetable in India</h3>
<p>India brought its law into force in steps. The act was passed in August 2023. The rules that make it concrete were notified in November 2025. The first part, above all the set up of the Data Protection Board, began at once. According to the press office of the government, the second part took effect on 13 November 2026. It is about consent managers, registered companies through which people can give and withdraw their consent in one place. The large rest follows on 13 May 2027: the duties of companies, the rights of people, and the penalties.</p>
<p>The rules are unusually practical for engineers. They name encryption, masking and virtual tokens as measures of protection. They ask for control of access, for logs, for backups. Logs are to be kept for one year. After a leak the affected people and the Board must be told without delay, and the Board gets a detailed report within 72 hours. Requests of people are to be settled within 90 days. For missing protection the penalty can be up to 250 crore rupees, which is 2.5 billion.</p>
<h3>Seventy two hours</h3>
<p>The European law has the same number. The authority must be told within 72 hours after the company has become aware of the leak, unless a risk for people is unlikely. If it takes longer, the reasons must be given. If the risk for people is high, they must be told as well. Hours are meant, not working days. In the animation you see where they go.</p>
{viz('sdrclock')}
<p>In the first example the report was ready with 8 hours to spare. In the second one nobody had a map, the search for the affected people took 66 hours, and the report was 18 hours late. In the third one the same work took 8 hours, since the logs and the map could answer. Look at the purple part, too. The time in which nobody noticed does not count for the limit, but it counts for the people. An early report with gaps is better than a complete one that comes too late, and both laws expect that details can follow.</p>
{run('dates')}
<p>The program puts the dates of India into a calendar. On 25 December 2026 only the first two parts are in force, and 139 days remain until the large one. That is time enough for a map and a deletion workflow, if you begin now. The leak that becomes known on a Friday evening at 18:30 is due on Monday at 18:30, and the weekend lies in between. So the list of people to call must work on a Saturday. If you change the time in <code>known</code>, the limit moves by exactly as much.</p>
<h3>In which country does the data lie</h3>
<p>Many laws ask where data goes, since other rules apply there. This topic is called <b>data residency</b>. The GDPR allows a transfer to other countries only under conditions, for example when the level of protection there has been recognized, or with special contracts. The Indian act permits transfers in general, and the government can restrict them for certain countries. For some large companies it can also demand that certain data stays in India.</p>
{story('1.2 billion euros for a way across the ocean', '22 May 2023, Irish Data Protection Commission', '<p>The authority ended its inquiry into the transfer of data of European Facebook users to the United States. Meta had used the standard contracts and further measures, and the authority found that these did not remove the risks that the European Court had named. It imposed a fine of 1.2 billion euros. It also ordered the company to suspend future transfers within five months and to end the unlawful processing in the United States, including the storage there, within six months.</p>', 'https://dataprotection.ie/en/news-media/press-releases/Data-Protection-Commission-announces-conclusion-of-inquiry-into-Meta-Ireland')}
<p>The interesting part for a design is not the fine but the order. Bringing data back within six months is only possible if you know where it is. If all users of the world lie in one table, it is a project of years. The cells from the chapter on several regions are the answer: each customer has a home, a small directory says which one, and personal data stays there. Only sums and tokens leave the home. Do not forget the side doors, such as logs, backups, support staff in another country, and the tools of other companies.</p>
<h3>Consent is a piece of data</h3>
<p>Consent sounds like a tick in a form. For a system it is an event with a time, a purpose, the text the person has seen, and perhaps a withdrawal. Withdrawing must be as easy as giving. So store it like an order, as a list that is only appended to, and ask before each use what applies now. If the consent for the newsletter is withdrawn, the newsletter must stop, and the delivery of the order goes on, since it has another reason.</p>
{ladder(
    '<p>Data about people is borrowed. Use it for what was promised, guard it, give it back, and say so when something went wrong.</p>',
    '<p>Draw the system, ask six questions, encrypt with keys that live in a safe, change secrets with an overlap, pin and sign what you build, and keep a map of personal data.</p>',
    '<p>Rights at the key service decide more than the encryption. A signature proves origin and not quality. A plain hash of a phone number is no protection. A key destroyed everywhere makes every copy unreadable.</p>',
    '<p>Security and privacy are properties of the data flow. The best measures remove something: a part, a right, a field, a copy, a secret that lives too long.</p>')}
{setup('Tools for this chapter', [
    ('Windows, macOS and Linux', '<code>pip install cryptography "psycopg[binary]"</code>. The programs rotate.py and shred.py also need Postgres 16.'),
    ('Search for secrets', 'Install gitleaks from its official page and run it in one of your own projects. It reads the whole history.'),
    ('Drawings', 'OWASP Threat Dragon is free, runs in the browser and on the desktop, and knows the STRIDE questions.')])}
{lab('One afternoon for one system', 'Take a small project of your own. Draw it with its trust boundary and ask the six questions at each part. Write the three most important threats with a measure and a date. Then make a data map: every field about a person, its purpose, its time limit and all copies. Delete one field that you do not need. Search the history for secrets and change what you find. Finally play a leak: start a clock, and find out from your logs whose data was read. Write down how long it took.')}
{grow('Make a data map for one program and remove a field without a purpose.', 'Encrypt one delicate field with a key for each person and carry out a complete deletion.', 'Lead a threat round for a system of your team, and measure the time from a lost key to its end.')}
<h3>A tick on a list is no protection</h3>
<p>It is possible to fulfil each point of a list and still be careless, and many large leaks happened to companies with a certificate on the wall. The laws describe the least that must be done. The people behind the data do not ask about paragraphs. They ask whether you have treated their letters as if they were your own.</p>
<p>With this the part about production is complete. You can observe a system, keep it running, change it, move it, pay for it and protect it. What is left is to put everything together, and this is what the cases of the next part are for.</p>
''', kw=['GDPR', 'DPDP Act', 'DPDP Rules', 'data residency', 'breach notification', '72 hours', 'consent', 'consent manager', 'Data Fiduciary', 'Data Principal', 'cross border transfer'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Threat modeling</b>: draw, mark the trust boundary, ask six questions at each part, rank, and give each answer an owner.',
    '<b>Envelope encryption</b>: a data key for each record, a master key in the safe. A new master key only wraps small keys again.',
    '<b>Secrets</b>: identity before passwords, short lives, and two valid ones during a change. End open connections after a theft.',
    '<b>Supply chain</b>: fingerprints for what goes in, a signed note for what comes out, and small rights for the build.',
    '<b>Personal data</b>: a map with purpose and time. A plain hash is no mask. Data you do not have cannot be lost.',
    '<b>Crypto shredding</b>: destroy the key and every copy becomes unreadable, if no second key exists.',
    '<b>Laws</b>: purpose, little data, protection, answers, and a report within 72 hours. India applies the main part from 13 May 2027.'],
    'Next: interview cases, in which all parts of this subject come together.')}
{files('Two tasks: find what a stolen part can reach, and plan the deletion of one person over all copies.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a trust boundary in a drawing?', ['The line between two teams', 'The line between what you control and what you do not', 'The wall of the data centre', 'The end of the encrypted part'], 1, 'Whom must you not believe?', 'Data that crosses this line must be checked. It can run between teams as well, but only if one does not control the other. The wall of the building says little, since the browser of the customer reaches far inside.')
K.quiz('e', 'Which letter of STRIDE fits this: an employee gave a refund and says it was somebody else, and nothing can be proven?', ['Spoofing', 'Tampering', 'Repudiation', 'Elevation of privilege'], 2, 'What is missing is a proof.', 'Repudiation means denying. Spoofing is the tempting answer, and it would be right if somebody else had really used his login. What the design lacks here is a log that he cannot change.')
K.quiz('e', 'In envelope encryption, what is stored beside the encrypted record?', ['The open data key', 'The data key, encrypted with the master key', 'The master key', 'Nothing'], 1, 'The capsule beside the box.', 'The locked key is worthless without the safe, so it may lie there. The master key never leaves the key service. If nothing were stored, nobody could read the record again.')
K.quiz('e', 'A password was put into the public source code and deleted an hour later. What is the right reaction?', ['Nothing, it was only an hour', 'Change the password at once', 'Rename the file', 'Make the project private and wait'], 1, 'It is burnt.', 'The history still contains it, and automatic searches are quick. Making the project private does not call back copies. Only a password that opens nothing is harmless.')
K.quiz('m', 'The master key is replaced. The database has 5 TB. What has to be encrypted again?', ['All 5 TB', 'The data keys', 'Nothing, the old one stays valid for ever', 'Only the newest records'], 1, 'What did the master key lock?', 'The master key has only ever locked data keys. They are small and pass through the safe once more. All 5 TB would be needed if there were one key for everything, and this is the reason for the second layer.')
K.quiz('m', 'You forbid the login of a stolen database user. What else is needed?', ['Nothing', 'End the connections that are already open', 'Make a new database', 'Restart the clients'], 1, 'The check is at the door.', 'A login is checked when a connection begins. The thief who is already inside stays inside, as the program showed. Restarting your own clients does not touch his connection.')
K.quiz('m', 'An image has a valid signature of your build server and contains a bad library. How is this possible?', ['The signature was forged', 'The signature proves who built it, not that the ingredients are good', 'The live system did not check', 'That is not possible'], 1, 'The seal and the berries.', 'The build server took in the bad library and signed honestly. Against this helps the lock file with fingerprints and care with new versions. A forged signature is what people think of first, and it is far harder.')
K.quiz('m', 'A table contains SHA-256 hashes of phone numbers in place of the numbers. How is it to be judged?', ['Anonymous, since a hash cannot be reversed', 'Still personal data, since all possible numbers can be tried', 'Public data', 'Encrypted data'], 1, 'How many phone numbers are there?', 'It is true that a hash cannot be calculated backwards, and this is the trap. It is not needed. One hashes every possible number and compares. A secret key prevents this, and even then the data stays pseudonymous.')
K.quiz('h', 'Crypto shredding was used, and a month later the deleted person can be read again after a restore. What is the most likely reason?', ['AES was broken', 'The table with the keys was in the same backup', 'The nonce was too short', 'The person has registered again'], 1, 'A second card.', 'The restore brought the key back together with the data. Keys need a separate backup that is kept only for a short time, and a list of deletions that is run again after each restore.')
K.quiz('h', 'A thief has a full copy of the database with field encryption, but no access to the key service. What has he won?', ['Everything, after some hours of computing', 'The open fields, and noise in the encrypted ones', 'The data keys', 'Only the names of the tables'], 1, 'What lies there openly?', 'The encrypted fields and the locked data keys are useless to him. But amounts, times and customer numbers in open columns are readable, and they can tell a lot. AES-256 cannot be broken by trying.')
K.quiz('h', 'A leak became known on Saturday at 10:00. On Monday the team still does not know how many people are affected. What is right under the GDPR?', ['Wait until everything is known', 'Report by Tuesday at 10:00 with what is known, and add the rest later', 'Report within 72 working hours', 'Tell only the press'], 1, 'Hours, and in parts if needed.', 'The limit is 72 hours after becoming aware, and the weekend counts. Information may follow in steps. Waiting for certainty is human, and it is the usual way to miss the limit.')
K.quiz('x', 'In the same rows an old service stores addresses in the open, and a new one stores them encrypted with a key for each person. Backups are kept for a year. From when on does destroying a key make a person unreadable everywhere?', ['At once', 'As soon as the last backup with open addresses has expired', 'After 72 hours', 'Never'], 1, 'NIST: encrypted from the very beginning.', 'A key helps only for copies that were encrypted with it. First the old rows must be changed, and then up to a year must pass until the last backup with open text is gone. Until then you delete and wait.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A drawing has 2 people, 3 programs, 2 stores and 4 lines. For people 2 questions fit, for programs 6, for stores 4 and for lines 3. How many questions are there?', '42', 'Multiply and add.', ['People: 2 × 2 = 4, programs: 3 × 6 = 18.', 'Stores: 2 × 4 = 8, lines: 4 × 3 = 12.', eq('4 + 18 + 8 + 12 = 42')], check=42)
K.calc('e', 'A company becomes aware of a leak at hour 30 after it happened. The search for the affected people takes 45 hours and the report 12. How many hours are left before the limit of 72?', '15', 'The clock starts at the moment of knowing.', ['Used: 45 + 12 = 57 hours.', 'The 30 hours before do not count.', eq('72 − 57 = 15 hours')], check=15)
K.calc('m', 'With one single key, 36 TB must be encrypted again at 250 MB per second. How many hours does it take? (1 TB = 1,000,000 MB)', '40', 'Amount ÷ speed.', ['36 TB = 36,000,000 MB.', '36,000,000 ÷ 250 = 144,000 seconds.', eq('144,000 ÷ 3,600 = 40 hours')], check=40)
K.calc('m', '3 million records have data keys of 32 bytes. Each locked key also has 12 bytes for the nonce and 16 for the seal. How many MB of locked keys are there? (1 MB = 1,000,000 bytes)', '180', 'Bytes for one key first.', ['32 + 12 + 16 = 60 bytes.', '3,000,000 keys.', eq('3,000,000 × 60 = 180 MB')], check=180)
K.calc('m', 'Eight copies of a service read a new secret one after another, one each minute, beginning at minute 1. The old secret ends right after minute 5. How many copies are locked out at that moment?', '3', 'Who has not read it yet?', ['After minute 5, five copies have the new secret.', 'Eight copies in all.', eq('8 − 5 = 3')], check=3)
K.calc('h', 'A phone number has 7 unknown digits. A computer tries 20 million hashes per second. After how many seconds at the latest has it found the number of a plain hash?', '0.5', 'How many possibilities are there?', ['7 digits: 10<sup>7</sup> = 10,000,000 possibilities.', '20,000,000 tries per second.', eq('10,000,000 ÷ 20,000,000 = 0.5 seconds')], check=0.5)
K.calc('h', 'Data is deleted in the live system after 30 days with a flag. Backups are kept for 90 days. The last backup with this data is made on the day before the real deletion, so count 30 days and then 90. After how many days is the last copy gone?', '120', 'The backup starts to age when it is made.', ['30 days until the row is really removed.', 'Up to then each backup contains it, and the last one lives for 90 more days.', eq('30 + 90 = 120 days')], check=120)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('reach', 'm', 'What can a stolen part reach',
         '<p>Write <code>reach(rights, start)</code>. rights is a dictionary. For each part of a system it holds a list of the parts it may use. If a part is taken over, the attacker can use everything that this part may use, and go on from there. Return a sorted list of all parts that he can reach from <code>start</code>, without start itself. The rights may form circles.</p>',
         '''
def reach(rights, start):
    # your code here
    return []
''', [('reach({"web": ["orders"], "orders": ["db", "queue"], "queue": [], "db": [], "salaries": ["db"]}, "web")', ['db', 'orders', 'queue']), ('reach({"web": [], "orders": ["db"], "db": []}, "web")', []), ('reach({"a": ["b"], "b": ["c"], "c": ["a"]}, "a")', ['b', 'c']), ('reach({"build": ["registry", "secrets"], "secrets": ["db", "payments"]}, "build")', ['db', 'payments', 'registry', 'secrets'])],
         '''
def reach(rights, start):
    seen, todo = {start}, [start]
    while todo:
        for part in rights.get(todo.pop(), []):
            if part not in seen:
                seen.add(part)
                todo.append(part)
    return sorted(seen - {start})
''', 'Remember what you have already seen, or a circle never ends.', '<p>The size of this list is the size of the accident. The last test is the build server with a right to all secrets, and through it an attacker reaches the payments. Take one right away in the dictionary and look at how the list shrinks. This is least privilege as a number.</p>')
K.assign('forget', 'm', 'Plan the deletion of one person',
         '<p>Write <code>plan(places, key_backup_days)</code>. places is a list of triples: name, whether it can be changed, and whether the data in it is encrypted with a key for each person. Places that can be changed get the action "delete". Places that cannot be changed but are encrypted get "shred". The others get "wait". Return a pair: a list of (name, action) in the given order, and the number of days until nobody can read the shredded data. This is key_backup_days if at least one place is shredded, otherwise 0.</p>',
         '''
def plan(places, key_backup_days):
    # your code here
    return ([], 0)
''', [('plan([("database", True, True), ("event log", False, True), ("search", True, False), ("old archive", False, False)], 7)', ([('database', 'delete'), ('event log', 'shred'), ('search', 'delete'), ('old archive', 'wait')], 7)), ('plan([("database", True, False)], 7)', ([('database', 'delete')], 0)), ('plan([], 7)', ([], 0)), ('plan([("backup", False, True)], 0)', ([('backup', 'shred')], 0))],
         '''
def plan(places, key_backup_days):
    actions = []
    for name, can_change, encrypted in places:
        action = "delete" if can_change else "shred" if encrypted else "wait"
        actions.append((name, action))
    shredded = any(action == "shred" for _, action in actions)
    return (actions, key_backup_days if shredded else 0)
''', 'Real deletion comes first, also for places that are encrypted.', '<p>The old archive in the first test is the honest problem of most companies. It is neither changeable nor encrypted, so only its end date helps. The seven days come from the backup of the keys. Before they have passed, you should not tell the customer that all is done.</p>')

K.must('STRIDE', 'Spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege. Ask at each part of the drawing.')
K.must('Envelope', 'Data key locks the record, master key locks the data key. The rights at the key service are the real protection.')
K.must('Rotation', 'Add the new secret, wait until all use it, remove the old one, end open connections.')
K.must('Supply chain', 'Fingerprint of each library, signed note for each image, and compare the note with the image itself.')
K.must('Forgetting', 'Really delete where you can. Destroy the key for logs and backups. No copy of the key in the same backup.')
K.must('72 hours', 'From knowing, weekends count, GDPR and DPDP Rules. India: main duties from 13 May 2027.')

T = K.topic(
    slug='sd-security-privacy', topic='sd-security-privacy', step=(2, 'Where it runs and how it is protected', 'sd-p2', 'Second regions and tested restores, containers and Kubernetes from zero, what computing really costs, and how data and people are protected.', 'Advanced'),
    title='Security and privacy architecture', short='Security and privacy', badge='7.8', minutes=150,
    lead='You walk around your own system with six questions, lock records with keys that live in a safe, change a database login while the shop is open, stop an image that nobody has signed, find a hashed phone number again in under a second, and make a person unreadable in a log that nobody may change. Then you see what the laws of Europe and India ask of a design.',
    desc='threat modeling, STRIDE, trust boundary, least privilege, envelope encryption, KMS, data key, AES-GCM, key rotation, secrets management, workload identity, supply chain, SLSA, provenance, SBOM, personal data, pseudonymisation, tokenization, crypto shredding, right to erasure, GDPR, DPDP Act, data residency, breach notification',
    summary='Threat modeling with STRIDE, envelope encryption, rotating secrets, a signed supply chain, a map of personal data, crypto shredding, and what GDPR and India\u2019s DPDP Act ask of a design.',
    keywords=['threat modeling', 'STRIDE', 'envelope encryption', 'KMS', 'secrets', 'supply chain', 'SLSA', 'PII', 'crypto shredding', 'GDPR', 'DPDP'],
    recap='<p>Know the parts, the keys, the ingredients and the people behind the data. The best measures remove something.</p>',
    added='2026-12-25')
