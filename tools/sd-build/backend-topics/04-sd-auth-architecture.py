# Backend engineering 6.4: authorization between services. Checked against the OWASP API Security Top 10 (API1:2023, broken
# object level authorization), RFC 8705 (certificate bound tokens), RFC 7662 (introspection) and RFC 7009 (revocation), NIST
# SP 800-162 (ABAC), the SPIFFE concepts page, "Zanzibar" (USENIX ATC 2019, abstract and the MIT 6.824 notes), "Edge
# Authentication and Token-Agnostic Identity Propagation" by Netflix (9 February 2021, read through a syndicated copy) and the
# report of Microsoft on Storm-0558 (6 September 2023). The programs ran on Postgres 16, redis-server 7.0.15 and cryptography
# 51.0.1. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-auth-architecture')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('places', r'''
# One request passes a gateway and a service. Which check catches which mistake?
orders = {1: {"owner": "asha", "sum": 40}, 2: {"owner": "ben", "sum": 900}}
sessions = {"s-asha": "asha", "s-ben": "ben"}

def service(user, method, number, checks_owner):
    order = orders.get(number)
    if checks_owner and (order is None or order["owner"] != user):
        return "404"                                          # the same answer for foreign and for missing orders
    return f"200 sum {order['sum']}" if order else "404"

def gateway(session, method, number, checks_owner):
    user = sessions.get(session)
    if user is None:
        return "401"                                          # we do not know you
    if method == "DELETE":
        return "403"                                          # we know you, and customers may not do this
    return service(user, method, number, checks_owner)

for text, session, method, number in (("no login", None, "GET", 1), ("asha deletes", "s-asha", "DELETE", 1),
                                      ("asha, her own", "s-asha", "GET", 1), ("asha, the order of ben", "s-asha", "GET", 2),
                                      ("asha, no such order", "s-asha", "GET", 9)):
    print(f"{text:23s} gateway only: {gateway(session, method, number, False):12s} with the owner check: {gateway(session, method, number, True)}")
print("somebody inside calls the service directly:", service("nobody", "GET", 2, False), "|", service("nobody", "GET", 2, True))
''')

MTLS = r'''
# Mutual TLS: both sides show a certificate, and the service lets in only the callers on its list. Certificates live one hour.
import datetime
import os
import socket
import ssl
import tempfile
import threading

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
NOW = datetime.datetime.now(datetime.timezone.utc)
box = tempfile.mkdtemp()


def name(text):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, text)])


class Authority:
    def __init__(self, title):
        self.key, self.title = ec.generate_private_key(ec.SECP256R1()), name(title)
        self.cert = self.sign(self.title, self.key.public_key(), x509.BasicConstraints(ca=True, path_length=0), None, 0, 24)
        self.file = self.save(title, [self.cert])

    def sign(self, subject, public, basic, uri, start, end):
        b = x509.CertificateBuilder().subject_name(subject).issuer_name(self.title).public_key(public)
        b = b.serial_number(x509.random_serial_number()).add_extension(basic, critical=True)
        b = b.add_extension(x509.SubjectKeyIdentifier.from_public_key(public), critical=False)
        b = b.add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(self.key.public_key()), critical=False)
        if basic.ca:
            b = b.add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
        b = b.not_valid_before(NOW + datetime.timedelta(hours=start, minutes=-1)).not_valid_after(NOW + datetime.timedelta(hours=end))
        if uri:
            b = b.add_extension(x509.SubjectAlternativeName([x509.UniformResourceIdentifier(uri), x509.DNSName(uri.rsplit("/")[-1])]), critical=False)
        return b.sign(self.key, hashes.SHA256())

    def save(self, title, certs, key=None):
        path = os.path.join(box, title.replace("/", "_"))
        with open(path, "wb") as f:
            for c in certs:
                f.write(c.public_bytes(serialization.Encoding.PEM))
            if key:
                f.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        return path

    def workload(self, who, start=0, end=1):                    # the name of a workload, in the form of SPIFFE
        key = ec.generate_private_key(ec.SECP256R1())
        cert = self.sign(name(who), key.public_key(), x509.BasicConstraints(ca=False, path_length=None), f"spiffe://shop.internal/{who}", start, end)
        return self.save(f"{self.title.rfc4514_string()}-{who}-{end}", [cert], key)


def payments(ca, mine, allowed):
    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH, cafile=ca)
    ctx.load_cert_chain(mine)
    ctx.verify_mode = ssl.CERT_REQUIRED                         # without this line only the server shows a certificate
    door = socket.create_server(("127.0.0.1", PORT))
    while True:
        raw, _ = door.accept()
        try:
            with ctx.wrap_socket(raw, server_side=True) as s:
                who = dict(s.getpeercert()["subjectAltName"])["URI"]
                s.sendall(b"200 paid" if who in allowed else b"403 " + who.encode() + b" may not call payments")
        except (ssl.SSLError, ConnectionError):
            raw.close()


def call(ca, mine=None):
    ctx = ssl.create_default_context(cafile=ca)
    if mine:
        ctx.load_cert_chain(mine)
    try:
        with ctx.wrap_socket(socket.create_connection(("127.0.0.1", PORT), timeout=3), server_hostname="payments") as s:
            answer = s.recv(200).decode()
            return answer or "the line was closed"
    except (ssl.SSLError, ConnectionError) as e:
        text = str(e).upper()
        return "no line: " + ("a certificate is required" if "REQUIRED" in text else "expired" if "EXPIRED" in text else "unknown authority" if "UNKNOWN" in text else "certificate refused")


ours, foreign = Authority("shop-ca"), Authority("other-ca")
threading.Thread(target=payments, args=(ours.file, ours.workload("payments"), {"spiffe://shop.internal/orders"}), daemon=True).start()
print("orders:                 ", call(ours.file, ours.workload("orders")))
print("newsletter:             ", call(ours.file, ours.workload("newsletter")))
print("without a certificate:  ", call(ours.file))
print("from another authority: ", call(ours.file, foreign.workload("orders")))
print("yesterday's certificate:", call(ours.file, ours.workload("orders", start=-25, end=-24)))
'''

K.code('passport', r'''
# Who is asking, on whose behalf, and for which service? A small letter that is rewritten at each step.
import hashlib
import hmac
import json

KEYS = {"gateway": b"g", "orders": b"o", "prices": b"p"}          # one key for each sender, toys here
CALLERS = {"orders": {"gateway"}, "prices": {"orders"}, "payments": {"orders"}}

def letter(sender, to, user, scope, now):
    body = json.dumps({"from": sender, "to": to, "user": user, "scope": scope, "exp": now + 60}, sort_keys=True)
    return body, hmac.new(KEYS[sender], body.encode(), hashlib.sha256).hexdigest()

def accept(me, needs, message, now):
    body, seal = message
    c = json.loads(body)
    if not hmac.compare_digest(seal, hmac.new(KEYS[c["from"]], body.encode(), hashlib.sha256).hexdigest()):
        return "refused: seal"
    if c["to"] != me:
        return "refused: written to " + c["to"]
    if c["from"] not in CALLERS[me]:
        return f"refused: {c['from']} may not call {me}"
    if now >= c["exp"]:
        return "refused: too old"
    if needs not in c["scope"]:
        return "refused: no right for " + needs
    return f"ok, {c['from']} asks for {c['user']}"

first = letter("gateway", "orders", "asha", ["orders.read", "pay"], 0)
print("orders:              ", accept("orders", "orders.read", first, 1))
second = letter("orders", "payments", "asha", ["pay"], 1)          # a new letter with fewer rights
print("payments:            ", accept("payments", "pay", second, 2))
print("the first one reused:", accept("payments", "pay", first, 2))
print("prices tries to pay: ", accept("payments", "pay", letter("prices", "payments", "asha", ["pay"], 2), 3))
print("a changed name:      ", accept("payments", "pay", (second[0].replace("asha", "ben"), second[1]), 3))
print("two minutes later:   ", accept("payments", "pay", second, 121))
''')

RIGHTS = r'''
-- Roles for the coarse question, a condition for the fine one, both answered by the query that fetches the data.
CREATE TABLE member  (person text, role text, branch text, PRIMARY KEY (person, role, branch));
CREATE TABLE allowed (role text, action text, PRIMARY KEY (role, action));
CREATE TABLE invoice (id int PRIMARY KEY, branch text, author text, amount int, state text);

INSERT INTO allowed VALUES ('clerk', 'invoice.read'), ('clerk', 'invoice.write'), ('manager', 'invoice.read'), ('manager', 'invoice.approve');
INSERT INTO member  VALUES ('asha', 'manager', 'pune'), ('asha', 'clerk', 'pune'), ('ben', 'clerk', 'pune'), ('carl', 'manager', 'delhi');
INSERT INTO invoice VALUES (1, 'pune', 'ben', 400, 'open'), (2, 'pune', 'asha', 700, 'open'), (3, 'pune', 'ben', 90000, 'open'), (4, 'delhi', 'dev', 300, 'open');

-- what may asha do, collected from all her roles
SELECT m.branch, string_agg(DISTINCT a.action, ', ' ORDER BY a.action) AS actions
FROM member m JOIN allowed a USING (role) WHERE m.person = 'asha' GROUP BY m.branch;

-- approve: the role says yes, and the conditions add: your branch, not your own invoice, at most 50,000
PREPARE approve(text, int) AS
UPDATE invoice i SET state = 'approved by ' || $1
WHERE i.id = $2 AND i.state = 'open' AND i.author <> $1 AND i.amount <= 50000
  AND EXISTS (SELECT FROM member m JOIN allowed a USING (role)
              WHERE m.person = $1 AND m.branch = i.branch AND a.action = 'invoice.approve')
RETURNING id, state;

EXECUTE approve('asha', 1);
EXECUTE approve('asha', 2);
EXECUTE approve('asha', 3);
EXECUTE approve('asha', 4);
EXECUTE approve('ben', 3);
'''

K.code('tuples', r'''
# Relations as facts, in the style of Zanzibar. Who can see a document?
facts = {("folder:tea", "viewer", "group:team#member"), ("group:team", "member", "asha"), ("group:team", "member", "group:leads#member"),
         ("group:leads", "member", "carl"), ("doc:plan", "parent", "folder:tea"), ("doc:plan", "owner", "ben"),
         ("doc:diary", "owner", "asha")}
# rules: an owner is an editor, an editor is a viewer, and who can view the folder can view its documents
stronger = {"viewer": ["editor"], "editor": ["owner"]}

asked = 0

def check(thing, relation, person, path=()):
    """Return the chain of facts that gives this person the relation, or None."""
    global asked
    asked += 1
    if len(path) > 8:                                         # groups may contain each other, so stop somewhere
        return None
    for t, r, who in sorted(facts):
        if t != thing or r != relation:
            continue
        step = path + (f"{t} {r} {who}",)
        if who == person:
            return step
        if "#" in who:                                        # a whole group: ask whether the person is in it
            found = check(*who.split("#"), person, step)
            if found:
                return found
    for better in stronger.get(relation, []):
        found = check(thing, better, person, path)
        if found:
            return found
    if relation == "viewer":
        for t, r, folder in sorted(facts):
            if t == thing and r == "parent":
                return check(folder, "viewer", person, path + (f"{t} parent {folder}",))
    return None

for thing, relation, person in (("doc:plan", "viewer", "carl"), ("doc:plan", "viewer", "ben"), ("doc:plan", "editor", "asha"), ("doc:diary", "viewer", "carl")):
    asked = 0
    chain = check(thing, relation, person)
    print(f"{person} {relation} of {thing}:", "yes" if chain else "no", f"({asked} checks)")
    for step in chain or ():
        print("     because", step)
facts.remove(("group:leads", "member", "carl"))
print("carl leaves the leads:", "yes" if check("doc:plan", "viewer", "carl") else "no")
''', long=True)

REVOKE = r'''
# Taking a right back: a version number for each user, pushed to every service, so that tokens stay checkable without questions.
import base64
import hashlib
import hmac
import json
import os
import threading
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
KEY, TTL = b"only for this example", 600


def token(user, now):                                           # made by the login server
    body = base64.urlsafe_b64encode(json.dumps({"sub": user, "ver": int(r.get(f"ver:{user}") or 1), "exp": now + TTL}).encode()).decode()
    return body + "." + hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()


def revoke(user, now):
    version = r.incr(f"ver:{user}") if r.exists(f"ver:{user}") else (r.set(f"ver:{user}", 2) and 2)
    r.zadd("revoked", {user: now + TTL})                        # after that time all old tokens are dead anyway
    r.publish("revoked", json.dumps({"user": user, "ver": version}))


class Service:
    def __init__(self, listens):
        self.least, self.questions = {}, 0
        if listens:
            self.bus = r.pubsub()
            self.bus.subscribe("revoked")                       # first listen, then load, so that nothing falls between
            threading.Thread(target=self.hear, daemon=True).start()
            for user in r.zrange("revoked", 0, -1):
                self.least[user] = int(r.get(f"ver:{user}"))

    def hear(self):
        for m in self.bus.listen():
            if m["type"] == "message":
                e = json.loads(m["data"])
                self.least[e["user"]] = max(e["ver"], self.least.get(e["user"], 0))

    def check(self, t, now):
        body, seal = t.rsplit(".", 1)
        if not hmac.compare_digest(seal, hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()):
            return "401 seal"
        c = json.loads(base64.urlsafe_b64decode(body))
        if now >= c["exp"]:
            return "401 too old"
        if c["ver"] < self.least.get(c["sub"], 0):              # a look into local memory, no question over the network
            return "401 taken back"
        return "200"


deaf, orders = Service(listens=False), Service(listens=True)
time.sleep(0.2)
asha, ben = token("asha", 0), token("ben", 0)
print("minute 0   deaf:", deaf.check(asha, 0), "| listening:", orders.check(asha, 0))
revoke("asha", 60)
time.sleep(0.2)
print("minute 1   Asha is dismissed. deaf:", deaf.check(asha, 61), "| listening:", orders.check(asha, 61), "| ben:", orders.check(ben, 61))
late = Service(listens=True)
print("a service that starts now:", late.check(asha, 62))
new = token("asha", 120)
print("minute 2   she is hired again, new token:", orders.check(new, 121), "| the old one:", orders.check(asha, 121))
print("minute 10  the old one is dead anyway. deaf:", deaf.check(asha, 600))
print("entries that can be forgotten at minute 12:", r.zremrangebyscore("revoked", "-inf", 720))
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('places', 'Three doors: where a check belongs', f'''
<h3>The office building and the drawer</h3>
<p>At the entrance of a large office building a receptionist looks at every badge. On the third floor is the accounts department, whose door opens only for people who work there. Inside stand cabinets, and each accountant has a key for the drawers of his own customers. Nobody would say that the drawers can stay open because there is a receptionist downstairs. She does not know what is in them. And nobody would ask the accountant to check the badges of all visitors to the building, since then every department would have to do it again.</p>
<p>A backend with many services has the same three doors. The entrance is the gateway, the machine through which all requests from outside come in. The door of the department is the edge of each service. The drawer is the single row in the database. The picture is weak at one point: in a building you see a stranger walking through the corridor, while in a network a request that has found a way around the entrance looks like every other request.</p>
<h3>Two words that are often mixed up</h3>
<p>The last chapter was about <b>authentication</b>, which asks who you are. This chapter is about <b>authorization</b>, which asks what you may do. The first question is asked once, and its answer is a name. The second is asked again and again, and its answer depends on the name, on the action and on the thing. HTTP has two status codes for them. The code 401 means that we do not know you, and logging in may help. The code 403 means that we know you and still say no.</p>
<p>The division of work follows from the question who knows what. The gateway can answer the first question for everybody, because it has the sessions and needs no knowledge about orders or invoices. It can also refuse coarse things, for example that customers call addresses for administrators. But whether order 2 belongs to Asha is known only to the service that keeps the orders.</p>
<h3>The mistake that logs do not show</h3>
<p>The program below has a gateway with sessions and a service with two orders. We send five requests, once with a check at the gateway only, and once with a second one in the service.</p>
{run('places')}
<p>Two requests are stopped at the gateway in both cases. The interesting line is the fourth. Asha is logged in, GET is allowed for customers, and only the number in the address is not hers. With the gateway alone she reads Ben's order of 900. With the owner check she gets 404. We chose 404 and not 403, because 403 would tell her that order 2 exists. In the last line somebody inside the network calls the service directly, without a gateway. The careless service hands out the order, and the careful one does not.</p>
<p>This fault has a long name, <b>broken object level authorization</b>, and it stands at the first place of the list that OWASP publishes about dangers for APIs. It is common because everything looks right. The code works in every test that a programmer writes with a single user. The status is 200. The only thing missing is a line that nobody misses. A random number in place of 2 makes guessing harder, and it is not a repair, because addresses with numbers are sent in mails and stay in logs.</p>
<p>In the player you can switch each question on and off. Begin with Asha and the order of Ben, and then send a request from a machine inside.</p>
{viz('sdhwhere')}
<p>With the gateway alone, two of the four requests end with data in the wrong hands. The question about the owner stops both of them. The question about the caller stops the machine inside, and it does so before any work reaches the database. Each door catches something that the others cannot see. This is the reason for having several, and not that one of them might fall over.</p>
<h3>How to make forgetting difficult</h3>
<p>A rule that every programmer has to remember in every place will be forgotten in one of them. So build it such that the short way is the safe way. Put the owner into the query, not behind it. If the function for reading an order needs the user as a parameter, then nobody can read one without him.</p>
{cfg('The owner belongs into the question', """
-- risky: fetch first, compare later, if somebody thinks of it
SELECT * FROM orders WHERE id = 2;

-- better: a foreign order is as good as no order
SELECT * FROM orders WHERE id = 2 AND owner = 'asha';

-- the same for a change, and the number of changed rows tells whether it was allowed
UPDATE orders SET town = 'Pune' WHERE id = 2 AND owner = 'asha';
""", {2: 'One forgotten comparison, and the row is out.', 5: 'No row means 404.', 8: 'Look and write in one step, so nothing can change in between.'}, lang='sql')}
<p>The next chapter goes one step further and lets the database add this condition by itself. Besides that, write one test that you can use for every address of your API: make a thing as Asha, ask for it as Ben, and expect 404. Run it over all addresses with a number in them. It costs an afternoon and finds the fault that costs companies their reputation.</p>
{steps('Four checks and what they cost, by hand', [
    'The gateway looks up the session in Redis: about 0.5 ms, once for each request from outside.',
    'The service checks the certificate of the caller when the line is opened: a few milliseconds, then nothing for the next thousand requests.',
    'The service looks at the role in the token: some microseconds.',
    'The query compares the owner: nothing you can measure, because the row is read in any case.',
    'So the check that prevents the most common fault is also the cheapest one.'])}
<h3>How you notice that a door is open</h3>
<p>Since the status is 200, you have to look at patterns. An honest customer opens a few orders, and nearly all of them are his own. Somebody who walks through the numbers asks for hundreds of different orders within minutes, and with a correct owner check nearly all answers are 404. So count, for each user, how many different things he asks for and how often the answer is 404, and raise an alarm when both rise together. If you see many different numbers and hardly any 404, look at this address at once, because then the last door is missing.</p>
<h3>When fewer doors are enough</h3>
<p>If your whole backend is one program with one database, two of the doors are the same place, and that is fine. Do not split a system so that it looks like a drawing in a book. But keep the last door in every case. And do not let the gateway grow into a place that knows all rules of the company. As soon as it has to ask the database of orders whose order this is, every team must wait for the team of the gateway.</p>
<p>A widespread thought is that the services are safe because they stand in a private network. This was the idea of a castle: hard walls and friendly people inside. But a single program with a hole, a stolen laptop or a wrong setting in the cloud puts a stranger inside, and from there every door is open. The newer idea, called zero trust, does not believe in a request because of the place it comes from. Ask at the entrance who somebody is, at the door who is calling, and at the drawer whose it is.</p>
''', kw=['authorization', 'authentication', '401', '403', '404', 'BOLA', 'IDOR', 'gateway', 'zero trust', 'object level', 'owner check'])

K.lesson('passport', 'Who asks, for whom, and to whom: passing identity along', f'''
<h3>The assistant with a note</h3>
<p>An assistant comes to the archive and asks for the file of a customer. If the archivist gives everything to anybody who says that the boss has sent them, one bold voice is enough. If he gives nothing without the boss in person, no work gets done. So the house uses notes. On the note stands: from the front office, to the archive, on behalf of Mrs Asha, for reading file 12, valid until noon, signed. The archivist can check all of it, and he can also check whether the front office may ask him at all.</p>
<p>In a backend one click runs through many services. The browser calls the gateway, the gateway calls the orders, the orders call the payments. Each of them has to decide something, so each needs to know the person at the beginning of the chain and the program just before it. These are two different names, and losing one of them causes trouble. The note in the story is for one file, though, while in a real system thousands of notes pass each second, so they must be small and be checked without asking anybody.</p>
<h3>Two simple ways, and what is wrong with them</h3>
<p>In the first way the gateway checks the login and then writes a header, <code>X-User: asha</code>. The services believe it. This works as long as nobody else can reach the services and as long as the gateway deletes such a header when it comes from outside. If either is forgotten once, anybody can be anybody.</p>
<p>In the second way everybody passes on the token of the browser. Now each service can check the seal by itself. But the token was made for the whole shop and has all rights of Asha, for hours. A small service for product pictures, written in a hurry, holds the same powerful token as the payments. Whoever breaks into it can order in the name of all customers who look at a picture. Such a service that is made to use its power for somebody else is called a <b>confused deputy</b>.</p>
<h3>A new note at every step</h3>
<p>The better way changes the outer token at the entrance into an inner one. The inner note names the person, the sender, the receiver and the rights that are needed for this step, and it lives for a minute. When the orders service calls the payments, it does not pass on its note but gets a new one with fewer rights, addressed to the payments. Large systems have a small service that makes these notes, called a token service. In the program each sender signs with a key of its own.</p>
{run('passport')}
<p>The orders service accepts the note of the gateway. For the payments a new one is written, which contains only the right to pay, and it is accepted as well. The third line shows why the receiver stands on the note: the first note is genuine, it even contains the right to pay, and it was written to the orders. In the fourth line the service for prices tries to pay for Asha. Its seal is right, but it is not on the list of callers of the payments. A changed name breaks the seal, and two minutes later the note is too old. If you remove the line that compares <code>to</code>, the third test still fails, because the gateway is not allowed to call the payments. Two checks stand behind each other, and that is intended.</p>
{steps('One click and its notes, by hand', [
    'Browser to gateway: a session cookie. The gateway finds asha.',
    'Gateway to orders: from gateway, to orders, user asha, rights orders.read and pay, 60 seconds.',
    'Orders to payments: from orders, to payments, user asha, right pay, 60 seconds.',
    'Payments writes into its book: 40 paid for asha, asked by orders.',
    'A nightly job that sends invoices has no person behind it. Its note says so, and the payments refuse everything that needs a customer.'])}
<p>The last step is more important than it looks. Some requests are made for a person, and others are made by a program for itself. If a job at night uses a magic user called admin, then nobody can find out later who has done what, and every service has to trust this name completely. Give programs identities of their own, with rights of their own.</p>
<h3>Under the surface</h3>
<p>Two designs are common for the inner note. It can be a signed text like a JWT, which each service checks by itself. Or it can be a structure that is only protected by a keyed seal, like in our program, when all receivers belong to one company. In both cases one library should do the checking in all services, and the services should only see the result, a small object with the person, the caller and the rights. If thirty teams write this check themselves, there are thirty versions of it, and one of them forgets the audience.</p>
{story('A passport for every request', '9 February 2021', '<p>Netflix described how it moved the checking of tokens to the edge of its system. Phones, televisions and browsers bring many kinds of tokens. In the past every service had to understand all of them. Now services at the edge check what the device sends and create one internal structure from it, called Passport. It contains the identity of the user and of the device, is protected by a keyed seal, lives only for the time of the request, and is passed from service to service. The outer tokens stay outside. The services behind became simpler, and new kinds of tokens can be added at one place.</p>', 'https://netflixtechblog.com/edge-authentication-and-token-agnostic-identity-propagation-514e47e0b602')}
<h3>What happens when nobody asks to whom</h3>
{story('One key for two houses', '6 September 2023', '<p>Microsoft reported how an attacker had read mails of companies with tokens that he had made himself. He had got hold of a signing key for private accounts. It should not have worked for the mail of companies. But since 2018 the public keys of both worlds stood at one common address, and the libraries did not check automatically whether a key belongs to the right world. In 2022 the mail systems began to use this address, and their developers believed that the library did the full check. So a token with a real signature from the wrong house was accepted. The mail systems were repaired, and the libraries now check the area of a key by themselves.</p>', 'https://www.microsoft.com/en-us/msrc/blog/2023/09/results-of-major-technical-investigations-for-storm-0558-key-acquisition')}
<p>The lesson is not that somebody was careless with mathematics. Every part did what its authors believed to be its job, and the gap was between them. So write down for each check who does it, and write a test that sends the wrong token: right seal and wrong issuer, right issuer and wrong receiver. If these tests do not exist, you do not know.</p>
<h3>Price and choice</h3>
<p>Exchanging the token at each step costs a signature or a call for each hop. For a chain of three services this is a small price. For a system with two services and one team, passing on a short lived token with a proper audience for both may be enough. Whatever you choose, write the person, the caller and the number of the request into every log line, because after an accident this is the first thing you will look for.</p>
<p>Many people believe that encryption between the services solves all this. It keeps strangers from reading along, and it says nothing about who is asking and for whom. So write both names on the note, address it to one receiver, give it only the rights for the next step, and let it end soon.</p>
''', kw=['identity propagation', 'confused deputy', 'token exchange', 'audience', 'internal token', 'Passport', 'least privilege', 'Storm-0558', 'X-User header'])

K.lesson('mtls', 'Machines with papers: mutual TLS and workload identity', f'''
<h3>Two diplomats at the border</h3>
<p>Two diplomats who have never met shall exchange documents. The first asks for the passport of the second, looks at the photo, checks that the passport office is one he trusts, and checks the date. Then the second does exactly the same. Only when both are satisfied, the bags are opened. Neither had to know a secret word beforehand, and no list of secret words could be stolen. They only had to agree on which passport offices they trust.</p>
<p>When your browser visits a shop, only the shop shows its papers. This is ordinary TLS, which we met in the chapter on networks. When both sides do it, it is called <b>mutual TLS</b>, short mTLS. The passport is a certificate, the office is a certificate authority, and the photo is a private key. This is where the picture has to be corrected, because a photo only looks like its owner, while the private key gives a real proof. The owner signs something new in each conversation, and somebody who has only copied the certificate cannot do this.</p>
<h3>What was there before</h3>
<p>The simplest way to prove that the orders service is calling is a shared password in a configuration file. It works, and then it begins to live. It is copied into the test system, into a chat, into the notes of a colleague who has left. Nobody dares to change it, because four other programs use it as well, and nobody knows which. It is valid for ever, and whoever has it, is the orders service. A password also travels along with each request, so the receiver could use it somewhere else.</p>
<p>A key pair behaves better. The private key is created on the machine and never leaves it. The other side sees only a signature that is good for this one conversation. There is nothing to copy from a log.</p>
<h3>How the papers are made</h3>
<p>A <b>certificate</b> is a small signed text. It says: this public key belongs to this name, valid from this hour to that hour, and it carries the signature of the authority. Your company runs an authority of its own for this purpose, since a public one has no business inside your system. The name should be the name of the program and not of the machine. Programs move from machine to machine, and an address such as 10.2.7.31 belongs to somebody else tomorrow. A standard called SPIFFE gives such names the form <code>spiffe://shop.internal/orders</code>: first the area of trust, then the program.</p>
<p>One question remains. How does a program that has just been started prove to the authority that it is the orders service? If it needs a password for that, we have won nothing. The answer is that somebody who has started it vouches for it. The platform, for example the cloud or Kubernetes, knows which program it has started on which machine. An agent on the machine asks the platform, and then hands out papers that live for an hour or a day. The program gets new ones long before the old ones end, and no person is involved. This is called <b>workload identity</b>.</p>
<p>The player shows the conversation. Look at the boxes on the right, which say what each side believes at this moment.</p>
{viz('sdhmtls')}
<p>With both papers the payments service knows the name of the caller before the first request arrives. The newsletter service has perfectly good papers, too, and still gets 403, because it is not on the list. This is the most important point of the lesson: a certificate says who somebody is, and the list says whether he may. In the one sided way a program without any papers was served. The line was encrypted, the server was genuine, and nobody had asked for the caller.</p>
<h3>Real certificates in sixty seconds</h3>
<p>The program creates two authorities and gives papers to several services. The payments service trusts only the first authority and lets in only the orders. The connections use the real TLS of your computer.</p>
{real('mtls', MTLS, at(MTLS, ('spiffe://shop.internal/{who}', 'The name of the program is written into the certificate as an address.'), ('ctx.verify_mode = ssl.CERT_REQUIRED', 'This one line makes TLS mutual. Without it, the caller stays unknown.'), ('who in allowed', 'After the papers have been checked, the list decides.'), ('orders", start=-25', 'A certificate whose hour was yesterday.'), ('foreign.workload', 'The same name, issued by an office that we do not trust.')), needs=('http',), why='It needs the package cryptography, and it opens encrypted lines between two sides.')}
<p>The orders service pays. The newsletter service gets a line and then a clear 403 with its own name in it. The caller without a certificate gets no line at all, and neither does the one whose papers come from another authority, although the name in them is right. The certificate of yesterday is refused because of its date. If you take out the line with <code>CERT_REQUIRED</code>, the program stops with an error, since there is no name to read. That is a good kind of error. A worse program would simply go on.</p>
{steps('How long can a stolen key be used, by hand', [
    'A certificate lives 1 hour and is renewed after half of its time.',
    'Somebody copies the key and the certificate at 10:10. The certificate was made at 10:00.',
    'He can use it until 11:00, that is 50 minutes, without anybody taking action.',
    'With a certificate for one year it would be up to 365 days, and somebody would have to notice it and put it on a list of invalid papers.',
    'Such lists are often not checked at all. A short life needs no list.'])}
<h3>Who does the work</h3>
<p>You can do all this in every program, as we did. With many services in five languages it is easier to let a helper do it. A <b>service mesh</b> puts a small proxy beside each program. The proxies fetch the certificates, open the encrypted lines to each other and read the lists of who may call whom, while the program itself speaks plain HTTP to its own proxy. The chapter on microservices comes back to its price. For a handful of services, the load balancer of your cloud or a library is enough.</p>
<h3>How it breaks</h3>
<p>The typical accident with certificates is not a break-in but a Sunday on which one of them ends. Suddenly no service can call any other, and the message in the logs speaks about TLS and not about a date. So renew automatically, watch the age of the oldest certificate as you watch the free space on a disk, and raise an alarm when a renewal fails once and not when the last hour has begun. Change the authority itself with an overlap: first let everybody trust the old and the new one, then issue from the new one, and only then remove the old one. The clocks matter as well, because a machine whose clock is five minutes behind finds that fresh papers are not yet valid.</p>
<p>What mTLS does not do is tell you which person is behind the call. It ends at the next program. The orders service calls the payments for Asha and for Ben over the same line, so the note from the last lesson is still needed. The certificate names the messenger, and the note names the person who sent him.</p>
<p>It is often believed that a service is safe once mTLS is switched on. If the list of callers says everybody with valid papers, then the service for pictures may call the payments, only now with excellent encryption. Give each program papers with its own name and a short life, let the platform renew them, and keep a list of callers for every service that matters.</p>
''', kw=['mTLS', 'mutual TLS', 'certificate', 'certificate authority', 'workload identity', 'SPIFFE', 'SVID', 'service mesh', 'rotation', 'private key'])

K.lesson('roles', 'Roles and conditions: RBAC and ABAC', f'''
<h3>The apron and the clock</h3>
<p>In a restaurant the aprons tell who may do what. A white one may enter the kitchen, a black one may take money, and the green one may do both and also open the store room. When a new cook begins, nobody writes a list for her. She gets a white apron. But some rules do not fit on an apron. Whoever takes money may not check the till in the evening, because nobody shall check himself. And wine may be served only after eleven, whatever the colour.</p>
<p>The aprons are <b>roles</b>, and giving rights through roles is called role based access control, <b>RBAC</b>. The rules about the till and the clock are conditions on who, what and when, and working with these is called attribute based access control, <b>ABAC</b>. In the restaurant the two live side by side, and in software they do as well. One thing is different. People see that somebody wears the wrong apron, while in software nobody notices that a person has collected five roles in three years.</p>
<h3>Why single rights do not work</h3>
<p>Assume 200 employees and 30 actions. If you store for each person which actions are allowed, there are 6,000 possible ticks. When somebody changes from sales to support, you have to change perhaps 20 of them, and one is forgotten. Nobody can say any more why Ben may delete invoices. With 8 roles there are only two short tables: which actions a role contains, and which roles a person has. The question why has an answer again: Ben is a manager.</p>
<p>In the code never ask for the role, always for the action. If a program says <code>if user.role == "manager"</code> in 80 places, then a new role called deputy means 80 changes. If it says <code>may(user, "invoice.approve")</code>, it is one new line in a table.</p>
<h3>Where roles end</h3>
<p>Now the real world comes in. Asha is a manager in Pune, not in Delhi. She may approve invoices up to 50,000. She may not approve one that she has written herself. If you press all this into roles, you need manager-pune-50000, and the next branch needs its own. With 40 branches, 5 levels and 3 amounts there are 600 roles. This is called role explosion, and the way out is to leave the coarse part to the roles and to write the rest as conditions on data that you already have: the branch of the invoice, its author, its amount.</p>
{steps('Three questions about one invoice, by hand', [
    'Asha wants to approve invoice 1: Pune, written by Ben, 400.',
    'Role: she is a manager in Pune, and managers may approve. Yes.',
    'Conditions: same branch, not her own, below 50,000. Yes, yes and yes.',
    'Invoice 2 is her own: the role says yes, the condition says no.',
    'One no is enough, and if nothing says yes, the answer is no as well.'])}
<p>The last step contains the most important habit of the whole field, which is called <b>default deny</b>. What is not allowed is forbidden. If you build it the other way round and list only what is forbidden, then every new action is open to everybody until somebody thinks of it.</p>
<h3>Let the database decide in one step</h3>
<p>The next program is SQL on a real Postgres. Three small tables hold the persons with their roles for each branch, the actions of each role, and the invoices. The approval is one single statement that changes the invoice only if role and conditions fit.</p>
{real('rights', RIGHTS, at(RIGHTS, ('PRIMARY KEY (person, role, branch)', 'A role is held in a branch and not in general. This saves many roles.'), ("('manager', 'invoice.approve')", 'What a role may do stands in a table and can be read by an auditor.'), ("i.author <> $1", 'Nobody approves an own invoice, whatever the role.'), ('EXISTS (SELECT FROM member', 'The coarse question: does any role of this person in this branch allow the action?'), ('RETURNING id, state', 'One row means that it was allowed and has been done. No row means that it was not.')), needs=('pg',), why='It needs a Postgres.', kind='sql')}
<p>Asha is clerk and manager, and the first query collects her actions: approve, read and write. Then only the first of five attempts returns a row. Invoice 2 is her own. Number 3 is above the limit. Number 4 belongs to Delhi, where she has no role. The last attempt is by Ben, who is only a clerk and is also the author. Because the check and the change are one statement, nothing can happen in between. If the program first asked and then changed, a second request could raise the amount in the gap. This is a race of the kind we saw in the chapter on transactions.</p>
<p>What you do not see is the reason for a refusal. For the person at the screen you should say it: you cannot approve your own invoice. So run a second query for the explanation, only for things the person may see at all.</p>
<h3>Rules as data: policy engines</h3>
<p>When twenty services all have such rules, it helps to write them in one language and to test them like code. A policy engine is a small program or library that receives a question, for example user, action, thing and time, and answers yes or no according to a file of rules. The rules live in version control, have reviews and tests, and are sent to all services. Decide where the data for the question comes from, because this is the hard part. A rule that needs the author of the invoice needs the invoice. If the engine has to fetch it over the network, every decision becomes slow and can fail.</p>
{cfg('A rule as text, in a made up but typical form', """
rule: approve-invoice
allow if:
  - role of user in invoice.branch contains: invoice.approve
  - invoice.author is not: user
  - invoice.amount at most: 50000
otherwise: deny
tests:
  - {{user: asha, invoice: 1, expect: allow}}
  - {{user: asha, invoice: 2, expect: deny}}
""", {3: 'The coarse part, from the roles.', 4: 'The conditions, from attributes of the thing.', 6: 'Default deny, written down.', 7: 'Rules without tests are opinions.'}, lang='text')}
<h3>What goes wrong over the years</h3>
<p>Rights only grow. Somebody gets a role for a project, the project ends, and the role stays. After a few years the oldest employee can do everything, and so can whoever gets his password. So give special rights an end date from the beginning, let each team look through its list twice a year, and compare the rights that people have with those they used in the last three months. For dangerous actions, such as reading customer data in production, give the right only for an hour, with a reason that is written down.</p>
{field('a system with roles', [
    ['Nobody knows what a role contains', 'Show the table to everybody inside the company. A secret list is never corrected.'],
    ['Support needs access to a customer account', 'A right for one account and one hour, with a ticket number, and the customer can see it.'],
    ['A new action works for nobody', 'That is default deny doing its job. Add it to the roles on purpose.'],
    ['Everybody is an administrator', 'The roles are too narrow for daily work. Ask what people need, and make a role for it.']])}
<p>You notice trouble by counting refusals for each action and role. A sudden rise after a release usually means that a new action was added without a role. No refusals at all over several weeks are suspicious as well, because in a living system people always click on something they may not do.</p>
<h3>Choosing between them</h3>
<p>Begin with roles, five to ten of them, with names from daily life. Add conditions where the data itself decides, above all for owner, branch and amount. Move to a policy engine when several services in several languages need the same rules, or when an auditor wants to read them. A small product with two kinds of users needs none of this, and a column is enough.</p>
<p>Some people think that ABAC is the modern replacement for RBAC. With conditions alone you can express everything, but nobody can answer the simple question who may approve invoices, because the answer depends on the day and on each invoice. With roles this is one query. So use roles to say what kind of work somebody does, use conditions for the thing in front of you, and let silence mean no.</p>
''', kw=['RBAC', 'ABAC', 'role', 'permission', 'role explosion', 'default deny', 'policy engine', 'separation of duties', 'least privilege', 'attribute'])

K.lesson('relations', 'Rights as relationships: ReBAC and Zanzibar', f'''
<h3>The family album</h3>
<p>Grandmother has a cupboard with photo albums. Nobody has written a list of who may look at them. If you ask her, she thinks in relationships: this one is the album of my daughter, so her children may see it, and the neighbour is a friend of the family, so he may see those on the lower shelf. When a grandchild is born, she changes nothing. The child is in the family, and that decides everything else.</p>
<p>Many products work like this. In a document service you share a folder with a team, the team contains other groups, the folder contains hundreds of documents. The question may Carl read the plan has no answer in any table of roles. The answer is a chain: Carl is in the leads, the leads are in the team, the team may read the folder, the plan lies in the folder. Working with such chains is called relationship based access control, <b>ReBAC</b>. Grandmother can say that she just knows. A program has to find the chain in a few milliseconds, among billions of facts, for each document that is shown.</p>
<h3>Why lists do not hold</h3>
<p>The obvious way is a list for each document with all people who may read it. Share a folder that contains 10,000 documents with a team of 500 people, and you write 5 million entries. When one person joins the team, 10,000 lists have to be changed, and in the seconds in which this runs, some are right and some are wrong. If the same person leaves and one change gets lost, he keeps a document for ever, and nobody finds it.</p>
<p>It is better to store only what people have really said, namely that the team may read the folder and that Carl is in the team. These are two facts. Everything else follows from them and is computed when somebody asks.</p>
<h3>Facts of three parts</h3>
<p>Each fact has the form thing, relation, who. In the notation that Google used in its paper about the system Zanzibar, <code>doc:plan#owner@ben</code> means that Ben is an owner of the plan. The third part can also be a whole group: <code>folder:tea#viewer@group:team#member</code> says that all members of the team are viewers of the folder. Besides the facts there are a few rules which hold for all documents: an owner may also edit, an editor may also read, and whoever may read a folder may read what is in it.</p>
<p>So a check is a search for a path in a graph, which is a picture of points and arrows. Ask for Carl and the plan in the player, and then remove one of the facts in the middle.</p>
{viz('sdhgraph')}
<p>With all facts, Carl reaches the plan in four steps. The search begins at the document, because a document has few facts about it, while a person may be in hundreds of groups. When the leads leave the team, the path is broken, and the plan is closed to Carl and to everybody else who came this way. One fact was removed, and nobody had to touch a list. Ben has a path of a single fact. The path is also the explanation that a user wants to see when he asks why somebody can read his document.</p>
<h3>The same as a program</h3>
<p>The check is a short function that calls itself. It returns the chain of facts and not only a yes. Follow the output for Carl from the bottom to the top.</p>
{run('tuples')}
<p>Carl's yes needed 6 checks and comes with four reasons. Ben is the owner, and through the rules he is an editor and thus a viewer, although no fact says this directly. Asha may not edit the plan. For the diary nothing connects Carl with it, so the answer is no without any fact that forbids it. After the one fact about Carl and the leads is gone, the same question gets a no. If you add the fact that the team is a member of the leads, the two groups contain each other, and the limit for the length of the path keeps the program from running in circles.</p>
{steps('Facts against lists, by hand', [
    'A folder with 10,000 documents, shared with a team of 500 people.',
    'Lists: 10,000 × 500 = 5,000,000 entries. Facts: 1 for the sharing, 500 for the members, 10,000 for the places of the documents.',
    'A new colleague: 10,000 new entries against 1 new fact.',
    'Reading one document: one look into the list against about 4 lookups along the chain.',
    'Lists make reading cheap and changing expensive. Facts do the opposite, and memory for frequent answers brings most of the speed back.'])}
<h3>Under the surface: the new enemy</h3>
<p>To be fast, such a system must keep copies and remember answers. Then a special danger appears, which the paper calls the new enemy problem. Asha removes Carl from the folder. A minute later she puts a secret plan into it. If the check for Carl uses a copy of the facts from two minutes ago, it still finds him in the folder and shows him the new plan. Each step was correct, but their order got lost.</p>
<p>The solution is a mark of time. When Asha saves the new document, the service receives a token from the rights system, in the paper it is called a zookie, and stores it with the document. When somebody later wants to read this document, the service sends the token along, which says: use facts that are at least as new as this. Everything older may come from a copy, and so most checks stay fast. You know this idea from the chapter on consistency, where a reader sends along what he has already seen.</p>
{story('One place for all rights', '2019', '<p>Google published a paper about Zanzibar, the system that answers questions about rights for hundreds of its products, among them Calendar, Drive, Maps and YouTube. It stores trillions of facts of the kind you have just seen and answers millions of checks in a second. According to the paper, 95 percent of the answers took less than 10 milliseconds, and over three years of use the system was available for more than 99.999 percent of the time. One reason for a common system was that products refer to each other. When a mail contains a link to a document, the mail program has to know whether the receiver may open it.</p>', 'https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/')}
<h3>The other question: what may I see at all</h3>
<p>A check answers yes or no for one document. A search page asks the other way round: show me the newest 20 documents that I may read. If you find 1,000 documents and check each one, the page is slow, and if you check only the first 20, perhaps two are left. There are two ways out. Either you compute for each person a list of the folders and groups he can reach, and give it to the search as a filter. Or you fetch more results than needed, check them all in one batch and go on until the page is full. Plan this from the beginning, because it is the point at which many projects with this method get stuck.</p>
<h3>Do you need it?</h3>
{versus('Three ways to decide', ['', 'Roles (RBAC)', 'Conditions (ABAC)', 'Relations (ReBAC)'], [
    ['The question', 'What kind of work do you do?', 'Do these facts about you and the thing fit?', 'Is there a path between you and the thing?'],
    ['Example', 'Managers approve', 'Own branch, below 50,000', 'Shared with my team'],
    ['Easy to answer', 'Who may do this?', 'May she do it now?', 'Why may he see it?'],
    ['Hard', 'Exceptions', 'A list of all who may', 'A list of all I may see']],
    'Most products need roles and an owner. Take relations when users share things with each other.')}
<p>In words: if your users share folders, teams and projects with each other, relations fit the way they think. If rights come from the job in a company, roles are better. Many systems use all three, and that is fine as long as one function, <code>may(person, action, thing)</code>, hides the mixture from the rest of the code. There are open source systems in the style of Zanzibar. Before you run one, try whether two tables and a recursive query in your own database are enough, since every additional system has to be there for each single request.</p>
<p>People sometimes think that with such a system the services no longer have to care about rights. The system knows the facts it has been told, and it answers the questions it is asked. If a service forgets to ask, or forgets to say that a document has moved to another folder, the best graph does not help. Store what people have said, find the path when somebody asks, and carry a mark of time where the order matters.</p>
''', kw=['ReBAC', 'Zanzibar', 'relation tuple', 'graph', 'group', 'folder', 'new enemy problem', 'zookie', 'check', 'consistency'])

K.lesson('revoke', 'Taking a right back', f'''
<h3>The hotel that gives out real keys</h3>
<p>A small hotel uses metal keys. A guest leaves without paying and keeps his key. The owner can change the lock, which costs money and disturbs everybody. A larger hotel uses cards that end at noon of the last day, so nobody has to act. If a guest must leave earlier, the reception sends a message to all doors: card 482 is no longer valid. And the safe in the cellar asks the reception on the telephone each time anybody wants to open it, because there nobody wants to be wrong even for a minute.</p>
<p>The cards are tokens, the doors are your services, and the telephone is a question to the login server. The hotel has found three answers for three kinds of doors, and this is the right way to think about the problem. The doors of a hotel, though, can all be reached by one cable, while a message to 200 services can get lost at one of them, and nobody hears about it.</p>
<h3>Every cache of rights has a window</h3>
<p>In this part of the course we have collected many copies of rights: in tokens, in sessions, in the memory of services, in open lines from the chapter on realtime. Each copy makes the system faster, and each stays true for some time after the truth has changed. The time between the decision and the last door that closes is the <b>window</b>. You cannot make it zero without asking the source at every request. But you can know it, choose it for each action, and write it down.</p>
<p>Four ways are common. You can wait until the token ends. You can ask at every request, which is called <b>introspection</b> and is written down in RFC 7662: the service sends the token to the login server and gets an answer that says active or not. You can ask and remember the answer for some seconds. Or the login server tells all services when something has changed. In the player you see the window of each way and its price in questions.</p>
{viz('sdhrevoke')}
<p>Waiting for the end costs nothing and leaves a window of 30 minutes. Asking each time closes the door at once and needs 100 questions a second, one for each request, and if the login server is down, everything is down. Remembering the answer for a minute brings 17 questions a second and a window of a minute. Telling everybody has a window of about a second and no questions at all. In the last setting the message is lost at one service, and there the window is as long as the token lives. This is why pushing and a short life belong together.</p>
<h3>A version number for each person</h3>
<p>A list of all invalid tokens would grow for ever and be hard to spread. A number is smaller. The login server keeps a version for each user and writes it into every token. When Asha is dismissed, or when she changes her password, her version goes from 1 to 2. All services hear that tokens of Asha must have at least version 2. They keep this in their own memory and need no network for the check. And as soon as the last token with version 1 has ended by itself, everybody can forget the entry. So the list stays as short as the number of people whose rights changed in the last ten minutes.</p>
{steps('How long is the list, by hand', [
    '1 million users, and tokens that live 10 minutes.',
    'Each user logs out everywhere or changes the password on average once in 100 days, which makes 10,000 events a day.',
    '10,000 ÷ 144 = about 70 events in ten minutes.',
    'An entry of 50 bytes makes 3.5 KB. This fits into the memory of every service without any thought.',
    'With tokens that live 30 days, the list would hold 300,000 entries. The short life keeps the list short, too.'])}
<h3>One deaf service and one that listens</h3>
<p>The program has a login server and services that check tokens by themselves, as in the chapter on login. One of them does not listen to messages. Asha is dismissed after one minute and hired again after two.</p>
{real('revoke', REVOKE, at(REVOKE, ('"ver": int(r.get', 'The present version goes into the token when it is made.'), ('r.zadd("revoked"', 'For services that start later. After the end of the last old token the entry is no longer needed.'), ('first listen, then load', 'The other way round, a message between loading and listening would be lost.'), ('max(e["ver"]', 'Messages can come twice or in the wrong order. The larger number wins.'), ('c["ver"] < self.least.get', 'The whole check: one look into a dictionary.')), needs=('redis',), why='It uses Redis to tell all services.')}
<p>At minute 1 the listening service refuses Asha's token and still accepts Ben's. The deaf one goes on letting her in. A service that starts just now knows it as well, because it loads the list at the start. When Asha is hired again, she gets a token with version 2, which works, and the old one stays refused. At minute 10 the deaf service closes the door as well, but only because the token has ended. At minute 12 the entry can be deleted. If you set <code>TTL</code> to 24 hours, everything in the listening service stays the same, and the deaf one is open for a day.</p>
<h3>What a message does not reach</h3>
<p>Closing the door for new requests is not the end of the work. A WebSocket that was opened this morning does not ask again, so the gateway must close it when the message arrives. A long export that is running has checked the right at the start and must check it again from time to time. A link to a file in the blob storage that was signed for an hour works for the whole hour. Go through your system and write down each place where a right is copied. For most of them an answer such as at most ten minutes is fine. But you should know it before somebody asks.</p>
<h3>Make a stolen copy useless</h3>
<p>So far a token was like cash, since whoever holds it can use it. It can also be tied to its owner. RFC 8705 describes how the login server writes a fingerprint of the certificate of the client into the token. A service then accepts the token only on a line on which this certificate was shown. A copy in a log or on another machine is worth nothing, since the private key is missing. There is a similar method for apps without certificates, in which the client signs each request with a key of its own. Both cost effort, and for access between companies and for payments they are worth it.</p>
<h3>Choosing the window</h3>
{table(['Action', 'Acceptable window', 'Way'], [
    ['Reading own orders', 'Up to 10 minutes', 'Short lived token'],
    ['Reading customer data as staff', 'Some seconds', 'Token and version numbers by message'],
    ['Paying out money, changing rights', 'None', 'Ask the source in the same transaction'],
    ['Files behind signed links', 'The life of the link', 'Links for a few minutes']])}
<p>In words, the more damage an action can do and the rarer it is, the more a question to the source is worth. Rare and dangerous actions fit together well here, because rare actions cost few questions. If the source is not reachable, a dangerous action must be refused. For harmless reading you may decide the other way and go on for some minutes with what you know. Decide this in advance and not during the outage.</p>
{field('taking rights back', [
    ['Somebody left the company and still had access', 'Look at tokens for programs, which people create for their scripts. They have no end and hang on no login.'],
    ['After a change of the password the thief is still inside', 'The change must end all sessions and refresh tokens and raise the version.'],
    ['You do not know the window', 'Measure it. Take a test user, remove a right every hour, and see how long each service still says yes.'],
    ['The login server falls over when everybody asks', 'Remember answers for some seconds, also the negative ones.']])}
<p>The belief to give up is that a logout or a dismissal is one event. It is a wave that runs through the system, and each copy of a right is an island that it reaches later. Give everything an end, tell the services when something changes earlier, ask the source where a mistake would be expensive, and measure how long your wave really takes.</p>
''', kw=['revocation', 'introspection', 'RFC 7662', 'deny list', 'token version', 'window', 'TTL', 'certificate bound token', 'RFC 8705', 'fail closed'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Places</b>: the gateway knows who you are, and only the service knows what is yours. Put the owner into the query.',
    '<b>Passing on</b>: a new note for each step with person, sender, receiver, few rights and a short life.',
    '<b>mTLS</b>: both sides show papers. The certificate says who, and the list says whether.',
    '<b>RBAC</b>: ask for the action and not for the role. What is not allowed is forbidden.',
    '<b>ABAC</b>: conditions on the thing itself, such as owner, branch and amount, checked in the same step as the change.',
    '<b>ReBAC</b>: store what people have said, and find a path when somebody asks. A mark of time protects the order.',
    '<b>Revocation</b>: every copy of a right has a window. Know it, and choose it for each action.'],
    'Next: many companies on one system, and none of them may ever see a row of another.')}
{ladder('The person at the entrance checks the badge, and the person at the cabinet checks whose drawer it is. You need both.',
        'Authentication at the edge, object level checks in every service, roles mapped to permissions, short lived tokens with an audience.',
        'Workload identity with automatic rotation, token exchange with reduced scope, relation graphs with consistency tokens, revocation by versions with a measured window.',
        'Open questions concern fast answers to which things may I see, policies that can be proven to agree with each other, and rights for software agents that act for a person over many steps.')}
{setup('the tools of this chapter', [
    ('Python packages', 'All systems: <code>python -m pip install cryptography redis</code>.'),
    ('Postgres 16', 'Windows: the installer from postgresql.org. macOS: <code>brew install postgresql@16</code>. Linux: <code>sudo apt install postgresql</code>. Run the SQL file with <code>psql -a -f rights.sql</code>.'),
    ('Redis', 'macOS: <code>brew install redis</code>. Linux: <code>sudo apt install redis-server</code>. Windows: inside WSL, or with Docker: <code>docker run -p 6379:6379 redis</code>.'),
    ('openssl', 'It is there on macOS and Linux and comes with Git for Windows. <code>openssl x509 -text -in file</code> shows a certificate in words.')])}
{lab('find the missing owner check', '<p>Take the shop API from the chapter on API styles, or any small API of your own. Give it two users with one order each. Then write one test that logs in as each user and asks for every order, with GET, with PATCH and with DELETE. Write down all answers in a table with users as rows and orders as columns. Every cell outside the diagonal must say 404. Add a new address to the API, forget the check on purpose, and see whether your test finds it. Do this only with systems that belong to you.</p>')}
{files('Two tasks: answer questions about rights along relations, and find the longest window in which a right survives.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the difference between 401 and 403?', ['401 is for reading, 403 for writing', '401: we do not know you. 403: we know you, and you may not do this', '401 comes from the gateway, 403 from the database', 'There is none'], 1, 'Would a login help?', 'After a 401 the client can log in and try again. After a 403 another try as the same person is useless. Both can come from any place in the system.')
K.quiz('e', 'Who can decide whether order 2 belongs to Asha?', ['The load balancer', 'The gateway', 'The service that keeps the orders', 'The browser'], 2, 'Who has the drawer?', 'Only this service has the data. The gateway knows who Asha is, and that is only half of the question.')
K.quiz('e', 'What is new in mutual TLS compared with ordinary TLS?', ['The caller also shows a certificate', 'The line is encrypted twice', 'It needs no certificates', 'The password is sent encrypted'], 0, 'Two diplomats.', 'In ordinary TLS only the server proves its name. The encryption is the same in both cases.')
K.quiz('e', 'What does default deny mean?', ['Every request is refused at first and then repeated', 'New users are blocked', 'What no rule allows is forbidden', 'Errors are answered with 403'], 2, 'What happens to an action that nobody thought of?', 'A new action stays closed until somebody opens it. The opposite, a list of forbidden things, leaves every forgotten thing open.')
K.quiz('m', 'A program asks in 80 places whether the role is manager. A deputy with almost the same rights is introduced. What would have avoided the work?', ['Longer role names', 'Asking for the action, such as invoice.approve', 'A second gateway', 'Storing the role in the token'], 1, 'What does the code really want to know?', 'The table that maps roles to actions is changed in one place. Moving the role into the token does not remove the 80 questions.')
K.quiz('m', 'The newsletter service has a valid certificate from your authority and calls the payments service. What must happen?', ['The line cannot be opened', 'It is served, because its papers are valid', 'It gets 403, because it is not on the list of callers', 'The certificate is deleted'], 2, 'Who, and whether.', 'The certificate only proves the name. If valid papers were enough, every service could call every other.')
K.quiz('m', 'Why does the orders service not simply pass on the note that it got from the gateway?', ['It would be too long', 'It is written to orders and has more rights than the next step needs', 'The gateway forbids it', 'The seal would be broken by the network'], 1, 'Look at the receiver and at the rights.', 'The payments should accept only notes addressed to them. And a service that holds less can do less damage. The seal survives any transport.')
K.quiz('m', 'A folder with 5,000 documents is shared with a group. One person joins the group. How many new facts does a system with relations store?', ['1', '2', '5,000', '5,001'], 0, 'What did somebody really say?', 'Only that this person is in the group. The rest follows from facts that are already there. With a list for each document it would be 5,000 entries.')
K.quiz('h', 'Asha removes Carl from a folder and then adds a secret file. Carl can open it for a few seconds. What went wrong?', ['The check used facts older than the file', 'The file had no owner', 'Carl had an administrator role', 'The removal was not saved'], 0, 'The new enemy.', 'The removal was stored, but the check read an older copy. If the file carries a mark of time and the check must use facts at least that new, the order is kept.')
K.quiz('h', 'A service first runs SELECT to see whether Asha may approve invoice 7 and then runs UPDATE. Which problem remains?', ['None, she was allowed', 'The amount or author can change between the two', 'UPDATE needs a stronger role', 'The SELECT locks the table'], 1, 'Look at the gap.', 'Between the two steps another request can raise the amount above the limit. Put the conditions into the WHERE of the UPDATE, or lock the row.')
K.quiz('h', 'Services learn about revoked users by a message on a bus. Why do tokens still need a short life?', ['Long tokens cannot be signed', 'The bus needs it', 'A message can be lost, and then the end of the token closes the door', 'It makes the tokens smaller'], 2, 'The deaf service.', 'The life of the token is the upper limit of the window if everything else fails. It also keeps the list of revoked users short.')
K.quiz('x', 'A service remembers yes and no from introspection for 60 s. A user is blocked by mistake, gets 403, and the block is removed after 5 s. What does the user see, and what would you change?', ['Everything works at once, nothing to change', 'He may be refused for up to 60 s more. Remember a no for a shorter time than a yes, or tell the services about changes', 'He is refused for ever. Delete the user', 'He is refused until the token ends. Use longer tokens'], 1, 'A no is also a copy.', 'Negative answers have a window, too. You should still remember them for some seconds, because otherwise invalid tokens hit the login server with every request.')

# ------------------------------------------------------------------------------------------------ calc
K.calc('e', '12 roles, 45 actions and 300 employees. Each employee has 2 roles, each role allows 15 actions. How many rows do the two tables (role to action, person to role) have together?', '780', 'Two separate products.', ['Role to action: 12 × 15 = 180 rows.', 'Person to role: 300 × 2 = 600 rows.', eq('180 + 600 = 780')], check=780)
K.calc('e', 'A certificate lives 24 hours and is renewed after half of its life. How many renewals does a system with 300 programs make in a day?', '600', 'How often does each program renew?', ['Every 12 hours, so 2 times a day.', '300 × 2.', eq('600 renewals a day')], check=600)
K.calc('m', 'A service with 800 active users asks the login server about each token and remembers the answer for 40 seconds. All users are busy. How many questions arrive in a second?', '20', 'One question for each user and period.', ['Each user causes one question in 40 s.', '800 ÷ 40.', eq('20 questions in each second')], check=20)
K.calc('m', 'A folder with 2,500 documents is shared with a group of 80 people. How many entries does a list for each document need, and how many facts does the other way need (sharing, members, places)? Give the difference.', '197419', 'Multiply for the lists, add for the facts.', ['Lists: 2,500 × 80 = 200,000 entries.', 'Facts: 1 + 80 + 2,500 = 2,581.', eq('200,000 − 2,581 = 197,419')], check=197419)
K.calc('m', '30 services, and each may be called by every other. How many pairs of caller and receiver are there? With lists only 4 callers are allowed for each service. How many pairs are closed?', '750', 'The order matters: A calls B is not B calls A.', ['30 × 29 = 870 pairs.', 'Allowed: 30 × 4 = 120.', eq('870 − 120 = 750 pairs are closed')], check=750)
K.calc('m', 'A token lives 15 minutes. Revocations are pushed and arrive everywhere after 2 seconds in 99 percent of the cases. In 1 percent a message is lost, and then the token lives on for 7.5 minutes on average. How many seconds is the average window? (one digit after the point)', '6.5', 'Weigh both cases.', ['99 percent: 0.99 × 2 = 1.98 s.', '1 percent: 0.01 × 450 = 4.5 s.', eq('1.98 + 4.5 = 6.48, about 6.5 s')], check=6.5, tol=0.05)
K.calc('h', 'A page shows 20 documents. A user may read 1 of 8 documents that a search finds. The service checks results in batches of 50. How many batches does it need on average to fill the page? (whole number)', '4', 'How many results have to be checked?', ['20 readable ones need 20 × 8 = 160 results.', '160 ÷ 50 = 3.2.', eq('4 batches')], check=4)
K.calc('h', 'A request passes the gateway and 4 services in a row. Each hop makes a new note in 0.15 ms and checks one in 0.1 ms. The gateway makes the first note, and the last service makes none. How many ms do the notes cost in total?', '1', 'Count notes and checks.', ['Notes: gateway and the first three services, so 4 × 0.15 = 0.6 ms.', 'Checks: 4 services × 0.1 = 0.4 ms.', eq('0.6 + 0.4 = 1 ms')], check=1.0, tol=0.001)

# ------------------------------------------------------------------------------------------------ tasks
K.assign('graph', 'm', 'Is there a path?',
         '<p>Write <code>may(facts, person, thing)</code>. <code>facts</code> is a list of pairs <code>(who, what)</code>, which mean that <code>who</code> is in, or has access to, <code>what</code>. A person may be in groups, groups in groups, groups may have access to folders, and folders contain documents, written as the pair <code>(folder, document)</code>. Return the shortest chain from the person to the thing as a list of names, both ends included, or <code>None</code> if there is none. If several chains are equally short, take the one that comes first in alphabetical order, compared name by name. Groups may contain each other.</p>',
         """
def may(facts, person, thing):
    # your code here
    return None
""", [('may([("carl", "leads"), ("leads", "team"), ("team", "tea"), ("tea", "plan")], "carl", "plan")', ['carl', 'leads', 'team', 'tea', 'plan']),
      ('may([("carl", "leads"), ("team", "tea"), ("tea", "plan")], "carl", "plan")', None),
      ('may([("a", "g"), ("g", "h"), ("h", "g"), ("h", "d")], "a", "d")', ['a', 'g', 'h', 'd']),
      ('may([("a", "z"), ("a", "b"), ("z", "d"), ("b", "d")], "a", "d")', ['a', 'b', 'd']),
      ('may([("a", "b"), ("b", "c"), ("c", "d"), ("a", "z"), ("z", "d")], "a", "d")', ['a', 'z', 'd']), ('may([("g", "h"), ("h", "g")], "a", "g")', None)],
         """
def may(facts, person, thing):
    chains, seen = [[person]], {person}
    while chains:
        longer = []
        for chain in sorted(chains):
            for who, what in sorted(facts):
                if who == chain[-1] and what not in seen:
                    if what == thing:
                        return chain + [what]
                    seen.add(what)
                    longer.append(chain + [what])
        chains = longer
    return None
""", 'Go through the graph level by level, and remember where you have been.', '<p>Going level by level finds the shortest chain first, and the set of visited names keeps groups that contain each other from sending you in circles. In the fifth test the alphabetical way over b and c is longer, so z wins. A real system walks from the document back to the person, because there are usually fewer facts on that side, and it stops at a maximum depth.</p>')
K.assign('window', 'm', 'How long does the right survive?',
         '<p>Write <code>windows(services, revoked_at)</code>. <code>services</code> maps a name to a dictionary. Each has <code>"exp"</code>, the second at which the token ends. It can also have <code>"push"</code>, the second at which the message about the revocation arrives, and <code>"cache"</code>, a pair <code>(asked_at, seconds)</code>, which means that the service asked the login server at <code>asked_at</code>, remembers the answer for <code>seconds</code> and then asks again. A service closes the door at the earliest of these moments, but never before <code>revoked_at</code>. An answer that was fetched at <code>revoked_at</code> or later is already a no. Return the list of pairs <code>(seconds after the revocation, name)</code>, the longest window first, and names in alphabetical order for equal windows.</p>',
         """
def windows(services, revoked_at):
    # your code here
    return []
""", [('windows({"orders": {"exp": 600}, "mail": {"exp": 600, "push": 102}}, 100)', [(500, 'orders'), (2, 'mail')]),
      ('windows({"a": {"exp": 600, "cache": (90, 30)}, "b": {"exp": 110, "cache": (90, 30)}}, 100)', [(20, 'a'), (10, 'b')]),
      ('windows({"a": {"exp": 600, "cache": (100, 30)}, "b": {"exp": 50}}, 100)', [(0, 'a'), (0, 'b')]),
      ('windows({"a": {"exp": 600, "cache": (20, 30)}}, 100)', [(0, 'a')]), ('windows({}, 5)', [])],
         """
def windows(services, revoked_at):
    out = []
    for name, s in services.items():
        ends = [s["exp"]]
        if "push" in s:
            ends.append(s["push"])
        if "cache" in s:
            asked, seconds = s["cache"]
            ends.append(revoked_at if asked >= revoked_at else asked + seconds)
        out.append((max(0, min(ends) - revoked_at), name))
    return sorted(out, key=lambda x: (-x[0], x[1]))
""", 'Collect all moments at which this door closes and take the earliest.', '<p>The fourth test has an answer that was remembered until second 50, long before the revocation. The next request asks again and gets a no, so the window is 0. When you do this exercise with a real system, the longest line at the top is nearly always a surprise: an export job, a signed link or a token for a script without an end.</p>')

K.must('Two questions', 'Authentication: who are you, once, at the edge. Authorization: may you do this to this thing, every time, at the data.')
K.must('Object level check', 'Put the owner into the WHERE. Foreign and missing things both give 404. Test it as a second user.')
K.must('Inner token', 'User, sender, receiver, few rights, about a minute. A new one for each hop, never the token of the browser.')
K.must('mTLS', 'Certificate with the name of the program, hours of life, automatic renewal, and a list of allowed callers.')
K.must('RBAC and ABAC', 'Roles map to actions, code asks for actions. Conditions on owner, branch and amount. Silence means no.')
K.must('ReBAC', 'Facts (thing, relation, who). A right is a path. Consistency token against the new enemy.')
K.must('Revocation', 'Window = longest life of any copy of the right. Short life plus version numbers by message. Ask the source for dangerous actions.')

T = K.topic(
    slug='sd-auth-architecture', topic='sd-auth-architecture', step=(1, 'Talking to clients and knowing them', 'sd-e1', 'The interfaces a backend offers, news that is pushed to clients, logins, rights between services, and many customers on one system.', 'Advanced'),
    title='Authorization in an architecture: gateways, mTLS, roles and relations', short='Auth architecture', badge='6.4', minutes=150,
    lead='The visitor is known, and now thirty services must agree on what he may do. You catch a foreign order at the last door, rewrite a note at every hop, let two programs show each other real certificates, decide with roles and conditions inside one SQL statement, search a path through groups and folders, and measure how long a dismissed person stays inside.',
    desc='authorization, BOLA, IDOR, gateway, zero trust, identity propagation, confused deputy, token exchange, mTLS, certificate, SPIFFE, workload identity, RBAC, ABAC, ReBAC, Zanzibar, policy engine, default deny, revocation, introspection, token version, certificate bound token',
    summary='Where checks belong between services, passing identity along, mutual TLS, roles, conditions and relations, and taking rights back.',
    keywords=['authorization', 'mTLS', 'RBAC', 'ABAC', 'ReBAC', 'Zanzibar', 'BOLA', 'zero trust', 'SPIFFE', 'revocation', 'workload identity'],
    recap='<p>Ask who at the entrance, who is calling at the door, and whose it is at the drawer. Give every right an end, and know how long it survives.</p>',
    added='2026-12-25')
