# The customer's environment 4.6: enterprise integrations. REST and GraphQL clients, pagination, rate limits and
# retries, idempotency keys, webhooks with signature checks, SFTP and file drops, legacy databases and mainframe
# exports, the anti-corruption layer and the strangler fig. API testing, requests and gRPC are taught in full in the
# Python, API Manual Testing, Cyber Security and Go subjects. Checked against RFC 6585 (429 Too Many Requests),
# RFC 9110 (Retry-After), the GraphQL cursor connections specification (pageInfo, endCursor, hasNextPage), the Stripe
# docs on idempotent requests (keys up to 255 characters, removed after at least 24 hours, parameters compared) and on
# webhook signatures (Stripe-Signature t= and v1=, the stripe-go DefaultTolerance of 300 seconds), the GitHub docs on
# X-Hub-Signature-256, the OWASP Webhook Security Cheat Sheet, the AWS Architecture Blog post "Exponential Backoff And
# Jitter", Martin Fowler on the strangler fig application, the Python codecs docs (cp037), the Salesforce Bulk API 2.0
# and ServiceNow import set docs, and the TSB independent review by Slaughter and May. December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-integrate')
K = Kit()

K.code('pager', r'''
# A paginated client against a local stand in API: cursor pages, a rate limit with 429 and Retry-After, a flaky 503,
# and retries with exponential backoff and full jitter. The clock is fake, so nothing really sleeps.
import random

class FakeAPI:
    def __init__(self, n, limit=5, window=10):
        self.items = [{"id": i, "name": f"order-{i}"} for i in range(1, n + 1)]
        self.limit, self.window, self.calls = limit, window, {}
        self.flaky = {3: 2}                       # page 3 fails twice with 503 before it works

    def get(self, now, cursor=0, size=10):
        w = int(now // self.window)
        self.calls[w] = self.calls.get(w, 0) + 1
        if self.calls[w] > self.limit:            # 5 calls per 10 seconds, then 429
            return 429, {"Retry-After": str((w + 1) * self.window - int(now))}, None
        page = cursor // size + 1
        if self.flaky.get(page, 0):
            self.flaky[page] -= 1
            return 503, {}, None
        chunk = [x for x in self.items if x["id"] > cursor][:size]
        nxt = chunk[-1]["id"] if len(chunk) == size else None
        return 200, {}, {"data": chunk, "next_cursor": nxt}

def fetch_all(api, size=10, tries=5):
    rng = random.Random(7)
    now, cursor, out, counts = 0.0, 0, [], {429: 0, 503: 0}
    while True:
        for attempt in range(tries):
            status, headers, body = api.get(now, cursor, size)
            now += 0.5                            # each call takes half a second
            if status == 200:
                break
            counts[status] += 1
            if status == 429:
                wait = float(headers["Retry-After"])                 # the server says how long
            else:
                wait = min(30, 2 ** attempt) * rng.random()          # backoff with full jitter
            print(f"t={now:5.1f}s  {status} on cursor {cursor}, wait {wait:.1f}s")
            now += wait
        else:
            raise RuntimeError("gave up on this page: alert and record where to resume")
        out.extend(body["data"])
        if body["next_cursor"] is None:
            return out, now, counts
        cursor = body["next_cursor"]

rows, took, counts = fetch_all(FakeAPI(73))
print(f"fetched {len(rows)} rows, {len({r['id'] for r in rows})} unique, in {took:.1f}s")
print(f"429 responses: {counts[429]}, 503 responses: {counts[503]}")
''', long=True)

K.code('graphql', r'''
# A GraphQL client that follows cursor connections and checks the errors list, against a stand in server
import base64, json

ORDERS = [{"id": i, "total": i * 10} for i in range(1, 8)]
QUERY = """query Orders($first: Int!, $after: String) {
  orders(first: $first, after: $after) {
    edges { cursor node { id total } }
    pageInfo { hasNextPage endCursor }
  }
}"""

def cursor_of(i):
    return base64.b64encode(f"order:{i}".encode()).decode()

def fake_server(query, variables):
    first, after = variables["first"], variables.get("after")
    if first > 3:   # many servers cap page size, and GraphQL reports it in errors with HTTP 200
        return 200, {"data": None, "errors": [{"message": "first must be at most 3"}]}
    start = int(base64.b64decode(after).decode().split(":")[1]) if after else 0
    page = [o for o in ORDERS if o["id"] > start][:first]
    edges = [{"cursor": cursor_of(o["id"]), "node": o} for o in page]
    more = bool(page) and page[-1]["id"] < ORDERS[-1]["id"]
    return 200, {"data": {"orders": {"edges": edges, "pageInfo": {"hasNextPage": more, "endCursor": edges[-1]["cursor"] if edges else None}}}}

def fetch_all(first):
    after, nodes = None, []
    while True:
        status, body = fake_server(QUERY, {"first": first, "after": after})
        if body.get("errors"):                    # status is 200 here, so always read the errors list
            raise RuntimeError(json.dumps(body["errors"]))
        conn = body["data"]["orders"]
        nodes += [e["node"] for e in conn["edges"]]
        if not conn["pageInfo"]["hasNextPage"]:
            return nodes
        after = conn["pageInfo"]["endCursor"]

try:
    fetch_all(first=10)
except RuntimeError as e:
    print("HTTP 200 but failed:", e)
got = fetch_all(first=3)
print("fetched", [n["id"] for n in got], "sum of totals", sum(n["total"] for n in got))
''')

K.code('hook', r'''
# A webhook receiver: check the signature, the age, the event id and the order version, then process or park it
import hmac, hashlib, json, sqlite3

SECRET = b"whsec_made_up_for_this_page"     # shared with the sender, stored in a secrets manager
TOLERANCE = 300                             # seconds, the same default the Stripe libraries use
VALID = {"created", "paid", "shipped"}
db = sqlite3.connect(":memory:")
db.executescript("""CREATE TABLE seen (event_id TEXT PRIMARY KEY);
CREATE TABLE orders (id TEXT PRIMARY KEY, status TEXT, version INTEGER);""")
dead_letters = []

def sign(t, body):
    return hmac.new(SECRET, f"{t}.{body}".encode(), hashlib.sha256).hexdigest()

def receive(t, sig, body, now):
    if not hmac.compare_digest(sign(t, body), sig):
        return 401, "bad signature, rejected"
    if abs(now - t) > TOLERANCE:
        return 400, "too old, a possible replay"
    ev = json.loads(body)
    try:
        db.execute("INSERT INTO seen VALUES (?)", (ev["id"],))
    except sqlite3.IntegrityError:
        return 200, "duplicate, already handled"
    if ev["status"] not in VALID:
        dead_letters.append(ev)
        return 200, "unknown status, parked in the dead letter queue"
    row = db.execute("SELECT version FROM orders WHERE id = ?", (ev["order"],)).fetchone()
    if row and row[0] >= ev["version"]:
        return 200, "older than what we hold, ignored"
    db.execute("INSERT INTO orders VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET status = excluded.status, "
               "version = excluded.version", (ev["order"], ev["status"], ev["version"]))
    return 200, f"processed: order {ev['order']} is now {ev['status']}"

def event(eid, status, version):
    return json.dumps({"id": eid, "order": "A1", "status": status, "version": version})

NOW = 1_800_000_000
deliveries = [
    ("paid",          NOW, event("evt_1", "paid", 2)),
    ("same again",    NOW, event("evt_1", "paid", 2)),
    ("shipped",       NOW, event("evt_3", "shipped", 3)),
    ("late created",  NOW, event("evt_0", "created", 1)),
    ("tampered",      NOW, None),
    ("ten min old",   NOW - 600, event("evt_4", "shipped", 4)),
    ("odd status",    NOW, event("evt_5", "refunded", 5)),
]
for label, t, body in deliveries:
    if body is None:     # signed for 2, then the amount was changed on the way
        body, sig = event("evt_6", "paid", 9), sign(t, event("evt_6", "paid", 2))
    else:
        sig = sign(t, body)
    code, what = receive(t, sig, body, NOW)
    print(f"{label:13s} {code}  {what}")
print("final:", db.execute("SELECT * FROM orders").fetchall(), "dead letters:", len(dead_letters))
''')

K.code('filedrop', r'''
# An SFTP drop folder: only take files that are complete, check each checksum, quarantine bad ones, alert on late ones
import hashlib, os, tempfile
from datetime import date, timedelta

root = tempfile.mkdtemp()
inbox, archive, quarantine = (os.path.join(root, d) for d in ("inbox", "archive", "quarantine"))
for d in (inbox, archive, quarantine):
    os.makedirs(d)

def partner_upload(name, data, finished=True, wrong_sum=False):
    open(os.path.join(inbox, name), "wb").write(data)
    if finished:                                   # the partner writes the checksum, then the .done marker last
        digest = hashlib.sha256(b"x" if wrong_sum else data).hexdigest()
        open(os.path.join(inbox, name + ".sha256"), "w").write(digest)
        open(os.path.join(inbox, name + ".done"), "w").write("")

partner_upload("claims_2026-03-16.csv", b"id,amount\n1,120\n2,80\n")
partner_upload("claims_2026-03-17.csv", b"id,amount\n3,45\n", wrong_sum=True)
partner_upload("claims_2026-03-18.csv", b"id,amount\n4,", finished=False)   # still uploading

def collect():
    for name in sorted(os.listdir(inbox)):
        if name.endswith((".done", ".sha256")):
            continue
        path = os.path.join(inbox, name)
        if not os.path.exists(path + ".done"):
            print(f"WAIT   {name}: no .done marker yet, still arriving")
            continue
        data = open(path, "rb").read()
        ok = hashlib.sha256(data).hexdigest() == open(path + ".sha256").read().strip()
        target = archive if ok else quarantine
        os.replace(path, os.path.join(target, name))     # a rename on the same disk is atomic
        for extra in (".done", ".sha256"):
            os.remove(path + extra)
        print(f"{'LOAD' if ok else 'BAD':6s} {name}: {len(data)} bytes, checksum {'matches' if ok else 'differs, quarantined'}")

collect()
expected = [date(2026, 3, 16) + timedelta(days=i) for i in range(4)]
arrived = {n[7:17] for n in os.listdir(archive) + os.listdir(quarantine) + os.listdir(inbox)}
for d in expected:
    if d.isoformat() not in arrived:
        print(f"ALERT  no file for {d}: ask the partner before the business notices")
''')

K.code('mainframe', r'''
# Read a mainframe export: fixed width records in EBCDIC (code page 037) with a packed decimal (COMP-3) balance
LAYOUT = [  # from the COBOL copybook: name, start, length, kind, decimals
    ("cust_id", 0, 6, "zoned", 0),     # PIC 9(6)
    ("name", 6, 12, "text", 0),        # PIC X(12)
    ("balance", 18, 4, "comp3", 2),    # PIC S9(5)V99 COMP-3, 7 digits and a sign in 4 bytes
    ("branch", 22, 3, "text", 0),      # PIC X(3)
]

def pack(value, decimals, length):     # only to make the sample export, the mainframe does this for real
    digits = str(abs(round(value * 10 ** decimals))).rjust(length * 2 - 1, "0")
    nibbles = [int(d) for d in digits] + [0xD if value < 0 else 0xC]
    return bytes(nibbles[i] << 4 | nibbles[i + 1] for i in range(0, len(nibbles), 2))

def unpack(raw, decimals):
    nibbles = [n for b in raw for n in (b >> 4, b & 0x0F)]
    sign = -1 if nibbles[-1] == 0xD else 1
    return sign * int("".join(map(str, nibbles[:-1]))) / 10 ** decimals

def record(cid, name, balance, branch):
    return (f"{cid:06d}".encode("cp037") + name.ljust(12).encode("cp037")
            + pack(balance, 2, 4) + branch.encode("cp037"))

export = record(1, "ANA SILVA", 1250.75, "N01") + record(2, "BEN OKAFOR", -42.10, "S07")
REC = 25
print("first record as bytes:", export[:REC].hex(" "))
for i in range(0, len(export), REC):
    raw, row = export[i:i + REC], {}
    for name, start, length, kind, dec in LAYOUT:
        part = raw[start:start + length]
        row[name] = unpack(part, dec) if kind == "comp3" else part.decode("cp037").strip()
    row["cust_id"] = int(row["cust_id"])
    print(row)
''')

PAGER_TS = '''// Page through a stand in API that answers 429 with Retry-After. The clock is fake, so nothing sleeps.
type Reply = { status: number; retryAfter?: number; data?: number[]; next?: number | null };

let calls = 0;
function fakeApi(now: number, cursor: number): Reply {
  calls += 1;
  if (calls % 4 === 0) return { status: 429, retryAfter: 2 };
  const data = [1, 2, 3].map((i) => cursor + i).filter((id) => id <= 12);
  const next = data.length === 3 ? data[2] : null;
  return { status: 200, data, next };
}

function fetchAll(): { ids: number[]; seconds: number } {
  let now = 0;
  let cursor = 0;
  const ids: number[] = [];
  for (let guard = 0; guard < 50; guard++) {
    const r = fakeApi(now, cursor);
    now += 0.5;
    if (r.status === 429) {
      console.log(`t=${now}s 429, waiting ${r.retryAfter}s as asked`);
      now += r.retryAfter ?? 1;
      continue;
    }
    ids.push(...(r.data ?? []));
    if (r.next === null || r.next === undefined) break;
    cursor = r.next;
  }
  return { ids, seconds: now };
}

const result = fetchAll();
console.log(`got ${result.ids.length} ids: ${result.ids.join(",")} in ${result.seconds}s`);'''

IDEM_HTTP = '''POST /v1/refunds HTTP/1.1
Host: api.example-payments.com
Authorization: Bearer <token from the secrets manager>
Idempotency-Key: 6f1c2b7e-1d1a-4c33-9a57-0c9b5e2f8a10
Content-Type: application/json

{"claim_id": "C-1001", "amount": 120.00}

HTTP/1.1 429 Too Many Requests
Retry-After: 8'''

GQL = '''query Orders($first: Int!, $after: String) {
  orders(first: $first, after: $after) {
    edges {
      cursor
      node { id total status }
    }
    pageInfo { hasNextPage endCursor }
  }
}'''

HOOK_JSON = '''{
  "id": "evt_1001",
  "type": "order.paid",
  "created": 1800000000,
  "data": {"order": "A1", "status": "paid", "version": 2, "amount": 120.0}
}'''

SFTP_SH = '''#!/usr/bin/env bash
# Collect today's file from the partner's SFTP drop with a key, check it, decrypt it, then load it
set -euo pipefail
DAY=$(date +%F)
sftp -i ~/.ssh/partner_drop -b - drop@sftp.partner.example <<EOF
get outbound/claims_${DAY}.csv.gpg
get outbound/claims_${DAY}.csv.gpg.sha256
EOF
sha256sum -c "claims_${DAY}.csv.gpg.sha256"
gpg --batch --decrypt --output "claims_${DAY}.csv" "claims_${DAY}.csv.gpg"
mv "claims_${DAY}.csv" /data/inbox/'''

COPYBOOK = '''       01  CUSTOMER-REC.
           05  CUST-ID       PIC 9(6).
           05  CUST-NAME     PIC X(12).
           05  CUST-BALANCE  PIC S9(5)V99 COMP-3.
           05  CUST-BRANCH   PIC X(3).'''

CONTRACT_TMPL = '''Integration contract: <our system> and <their system>

Direction and style: <we call their REST API / they send webhooks / nightly file drop>
Endpoints or files: <list, with the version, for example /v2/orders>
Auth: <OAuth client credentials / mTLS / SSH key>, owner of the credential: <name>
Volume: <records per day>, peak <per minute>. Their rate limit: <n per window>, bulk option: <yes or no>
Format: <JSON schema / CSV columns / copybook>, sample attached
Ordering and duplicates: <at least once, may arrive out of order, dedupe on event id and version>
Errors: <what a 4xx and a 5xx mean, retry policy, dead letter queue owner>
Change notice: <how many days before a breaking change, where it is announced>
Sandbox: <URL>, contract tests run <nightly> against it
Contacts: <their on call>, <our on call>. Escalation after <hours>'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('styles', 'Integration styles and the first rule: read before you write', f'''
<h3>How do you reach great-aunt Hedwig</h3>
<p>Great-aunt Hedwig is 84. One cousin calls her on the phone, but only between ten and eleven, as after that she is in the garden. Another one writes letters, which arrive, and she answers a week later. The neighbour simply looks over the fence and can see if the washing is hanging out. And once a year somebody drives there.</p>
<p>None of these ways is the right one. It depends on what you want to know and how quickly. And one thing is clear: Hedwig will not buy a smartphone because it would be more practical for you.</p>
<p>The customer&rsquo;s systems are Hedwig.</p>
{table(['Style', 'How it works', 'Good for', 'Watch out for'], [
    ['API call (REST, GraphQL, SOAP)', 'Your code asks their service, they answer', 'Fresh data, actions with clear rules', 'Rate limits, versions, auth that expires'],
    ['Webhook or event', 'They call you when something changes', 'Near real time updates', 'Duplicates, order, signature checks'],
    ['Messaging (Kafka, a queue)', 'Both sides read and write a shared log or queue', 'High volume, many consumers', 'Offsets, replays, schema changes'],
    ['File drop (SFTP, a bucket)', 'They leave a file, you collect it', 'Nightly batches, partners, finance and health', 'Half written files, late files, encryption'],
    ['Database (replica, view, CDC)', 'You read their tables directly', 'Legacy systems with no API', 'Coupling to their schema, load'],
    ['UI automation', 'A bot drives the screen like a person', 'The last resort when nothing else exists', 'Breaks when a button moves']])}
<h3>The gentlest one that works</h3>
<p>Read the last column first. Each way has something that breaks. A call to an interface: they let you in only so often. A file: one night it does not come. Looking directly into the database: it works wonderfully, up to the day on which they rename a column, and they do not even know that you are looking.</p>
<p>Take the one that disturbs the other side least and that still tells you what you need. If a list once a night is enough, do not build a line that is open around the clock.</p>
{steps('The read before write ladder', [
    '<b>Read only</b>: pull data, show it, compare it with what users see in the old system.',
    '<b>Shadow</b>: compute what you would write, store it on your side, and let users check it.',
    '<b>Write with a person</b>: a user approves each write from a screen you built.',
    '<b>Write on your own</b>: only for well tested cases, with idempotency keys, logs and a way to undo.'])}
<h3>First only look</h3>
<p>In the first week in a new kitchen one watches. Where are the pans, who is standing where, who shouts when. Only then does one touch something. At step two you say: &ldquo;I would now salt this. Would you do that too?&rdquo; At step three you salt while the cook watches. And only then alone.</p>
<p>With somebody else&rsquo;s system this order is not politeness, it is protection. If you read something wrongly, a number on your screen is wrong. If you write something wrongly, it is wrong in their books, and 40 people carry on working with it.</p>
{deep('The anti-corruption layer', '<p>Old systems carry odd names and rules, such as a status column where 7 means shipped, unless the branch is in Scotland. If those details leak into your code, every part of your system has to know them. An anti-corruption layer is one small module at the edge that translates the old model into your own clean one and back. When the old system changes, or is replaced, you change only that layer. Eric Evans named the pattern in his book on domain driven design.</p>')}
{deep('When the customer already has a bus', '<p>Many large companies already run an integration platform such as MuleSoft, Workato or Boomi, often called iPaaS, with a team that owns it. If the system you need is already connected there, ask that team for an endpoint or a flow instead of building your own connection. It is usually faster to approve, it is monitored, and it stays when you leave. Build your own connection only when the platform cannot do what you need, and say why in writing.</p>')}
{story('A big bang migration', 'April 2018', '<p>The UK bank TSB moved its customers from its old banking platform to a new one in one go over a weekend. Afterwards many customers could not get into their accounts or saw wrong balances, for days and in some cases weeks. An independent review by the law firm Slaughter and May criticised how the move was planned and tested. Moving one piece at a time, with a way back, is the safer pattern this chapter teaches.</p>', 'https://www.tsb.co.uk/news-releases/slaughter-and-may/')}
<h3>All in one weekend</h3>
<p>The people in this story had planned for a long time and worked very hard. What was missing was a way back and a way of doing it in small pieces. If one moves with the whole house in one night, and on the Monday the beds are missing, then everybody is missing their bed at once.</p>
<p>This is why this chapter ends with a tree that has been growing for years.</p>
''', kw=['integration styles', 'API', 'webhook', 'file drop', 'UI automation', 'read before write', 'anti-corruption layer', 'iPaaS', 'TSB'])

K.lesson('clients', 'REST and GraphQL clients, and pagination done right', f'''
<h3>The photo album at grandma&rsquo;s</h3>
<p>You want to look at all 300 photos with grandma. She does not put them all on the table at once. She opens the album, you look at two pages, then she turns over. If the phone rings, she puts a ribbon in. Afterwards you carry on at the ribbon.</p>
<p>The ribbon is the best invention in the whole album.</p>
{table(['Pagination style', 'What you send', 'Problem it has'], [
    ['Offset and limit', '?offset=40&limit=20', 'A record added or removed while you read shifts every page, so you skip or repeat rows. Slow on deep pages'],
    ['Page number', '?page=3&per_page=20', 'The same shifting problem as offset'],
    ['Cursor', '?after=eyJpZCI6NDB9', 'The cursor is opaque, so store it exactly as given. Usually the safest choice'],
    ['Keyset', '?since_id=40 or updated_after', 'Needs a stable sort on a unique key, often id or updated_at plus id'],
    ['Link header', 'Follow rel="next" in the Link response header', 'Read the header, do not build URLs yourself'],
    ['GraphQL connection', 'first and after, read pageInfo.hasNextPage and endCursor', 'Errors arrive in an errors list, often with HTTP 200']])}
<h3>Why counting goes wrong</h3>
<p>Without the ribbon you could say: &ldquo;We were at photo 40.&rdquo; Then in the meantime your aunt sticks in two new photos right at the front. Now number 40 is a different one, and you look at two of them once again. Or somebody takes two out, then you miss two and never find out.</p>
<p>If somebody says &ldquo;Give me rows 40 to 60&rdquo;, this is precisely what happens. It works in every test, as in a test nobody sticks anything in while you are reading. With a ribbon, that is, &ldquo;Carry on after this one&rdquo;, it does not matter what happens at the front.</p>
{cfg('A GraphQL query for one page of a connection', GQL, {1: 'Variables keep the query fixed, so it can be cached and reviewed.', 2: 'first is the page size, after is the cursor from the last page.', 5: 'Ask only for the fields you use. GraphQL lets you skip the rest.', 7: 'pageInfo says whether to ask again and with which cursor.'}, 'text')}
{run('graphql')}
<h3>200 and yet an error</h3>
<p>The first line of the output is the one that costs people hours. &ldquo;HTTP 200 but failed.&rdquo; The server says: everything is fine, and in the text it says: no, you asked for too many at once. It is like a waiter who says &ldquo;With pleasure!&rdquo; and then returns with an empty plate.</p>
<p>So with this kind of interface always read the list of errors, even if everything looks good at the top. After that it runs: three pages, numbers 1 to 7, sum 280. And the sum is not decoration. If somebody on the other side also has 280, you know that nothing is missing.</p>
{table(['A client checklist', 'Why'], [
    ['A timeout on every call', 'A hung connection would otherwise block the job forever'],
    ['Auth that refreshes itself', 'OAuth tokens expire, often within an hour'],
    ['A maximum page count', 'A server bug that always returns a next cursor must not loop for ever'],
    ['Log the request id the server returns', 'Their support team will ask for it'],
    ['Pin the API version', 'Send the version header or use the versioned path, so a new default does not change your data'],
    ['Count what you got', 'Compare with the total the server reports, or with a count from their side']])}
<h3>The last line in the list</h3>
<p>&ldquo;Count what you got.&rdquo; It is the check that most people leave out, since it seems so silly. You fetched 4,812 orders. Is this a lot? Is it all of them? Ask the customer to count on their side, on their screen, on the same day. If they say 4,812, you may celebrate. If they say 5,103, you have found out on a Tuesday what would otherwise have come up in the annual accounts.</p>
{note('In interviews at Palantir, candidates have reported a coding round that fetches every record from a paginated REST API and handles its edge cases. It is a good drill, because it is exactly the field skill.', 'tip')}
{see('python', 'py-requests', 'HTTP with requests', 'Sessions, timeouts, headers and JSON with the requests library.')}
{see('python', 'py-api-data', 'Working with API data', 'Turning JSON from APIs into clean Python data.')}
''', kw=['REST', 'GraphQL', 'pagination', 'cursor', 'offset', 'keyset', 'Link header', 'pageInfo', 'timeouts', 'API versioning'])

K.lesson('limits', 'Rate limits, retries, backoff and bulk APIs', f'''
<h3>The ferry with 40 places</h3>
<p>In front of a small ferry there are 60 people. The boatman lets 40 on and says to the others: &ldquo;In a quarter of an hour.&rdquo; Most sit down on the bench. One stands at the barrier and asks every ten seconds if he can come along now. He does not get across any sooner. He just makes sure that the boatman remembers him.</p>
<p>Servers do that too. And some of them then close the barrier for this one for the whole day.</p>
{viz('fdintpage')}
<h3>60 orders in 21.6 seconds</h3>
<p>In the animation the program fetches 60 orders, ten each time. Twice it goes well. Then the server fails: 503. Short wait, again: 503. Again: now it says 429, that was too much, come back in 8 seconds. It waits 8 seconds. Then it goes through.</p>
<p>At the end: eleven calls, 60 orders, each exactly once. And in the meantime a new order had come in at the top, and it was not counted twice.</p>
<p>Now switch off that it waits. It asks, asks, asks and gets the same answer. It is no faster by a single second. After that switch the ribbon to counting and look at the number of repeats at the end.</p>
{run('pager')}
{table(['Response', 'Meaning', 'What the client does'], [
    ['200, 201', 'Done', 'Move on'],
    ['400, 404, 422', 'Your request is wrong', 'Do not retry. Log it and fix the data or the code'],
    ['401, 403', 'Auth failed or not allowed', 'Refresh the token once, then stop and alert'],
    ['409', 'Conflict, often a duplicate', 'Read the current state, do not blindly retry'],
    ['429', 'Too many requests', 'Wait for Retry-After, then retry'],
    ['500, 502, 503, 504', 'The server had a problem', 'Retry with exponential backoff and jitter, a few times only'],
    ['Timeout, connection reset', 'Unknown: it may or may not have happened', 'Retry only if the call is idempotent or has an idempotency key']])}
<h3>Which errors one should repeat</h3>
<p>If you are told &ldquo;Closed today&rdquo;, you come back tomorrow. If you are told &ldquo;We do not sell shoes here&rdquo;, there is no point in coming back tomorrow. This distinction is the whole table.</p>
<p>The unpleasant one is the last line: no answer. The line dropped. Did they still hear what you said? You do not know. With a question it does not matter, you simply ask again. With &ldquo;Please transfer 500 euros&rdquo; it matters a great deal. The next section is about just this.</p>
{deep('Backoff with full jitter', '<p>Exponential backoff doubles the wait after each failure: 1, 2, 4, 8 seconds, up to a cap. If many clients fail at the same moment they still retry in step. The AWS Architecture Blog post on backoff and jitter compares variants and recommends full jitter, a wait chosen at random between zero and the backoff value, which spreads the retries out. Always set a maximum number of tries and a total time budget, then park the work with enough detail to resume it.</p>')}
<h3>The little bit of chance</h3>
<p>After a power cut 200 programs all ask at the same moment. The server falls over. All wait for one second. And all 200 ask again at the same moment. This can go on for a long time, always in step.</p>
<p>If each one rolls a dice on how long it waits, they spread out by themselves. In the output of the program you can see it at &ldquo;wait 0.3s&rdquo;: this number is random, and next time a different one.</p>
{deep('Bulk and async APIs', '<p>Enterprise systems often offer a separate path for large volumes. Salesforce Bulk API 2.0 takes a job with a CSV of records and processes it asynchronously, so you poll the job for its state and fetch the results. ServiceNow import sets load rows into a staging table, and a transform map moves them into the real tables. These paths have their own daily limits, separate from the normal API calls, and the customer\u2019s other integrations share them. Ask the system owner for the current limits and usage before you plan a backfill of millions of rows.</p>')}
{ts('pager.ts', PAGER_TS, {2: 'One type for every answer of the stand in API.', 7: 'Every fourth call is refused with 429 and a wait of 2 seconds.', 17: 'A guard on the loop, so a server bug cannot keep it running for ever.', 22: 'Wait exactly as long as the server asked.', 26: 'A null next cursor means this was the last page.'})}
{see('api-manual-testing', 'manual-api-testing', 'Manual API testing', 'Status codes, headers and how to test an API by hand before you automate it.')}
''', kw=['rate limit', '429', 'Retry-After', 'exponential backoff', 'jitter', 'retry policy', 'bulk API', 'Salesforce Bulk API', 'ServiceNow import set'])

K.lesson('idem', 'Idempotency keys: safe retries for writes', f'''
<h3>The button at the crossing</h3>
<p>You press the button at the pedestrian crossing. A boy comes and presses it too, eleven times. It turns green once. The box knows: somebody wants to cross, I have already noted this.</p>
<p>Now imagine that every press ordered a pizza.</p>
{cfg('A write with an idempotency key, and a rate limit answer', IDEM_HTTP, {3: 'Never paste the token itself into code or a ticket.', 4: 'A new random key per action. Reuse it only when you retry that same action.', 7: 'The body must be the same on a retry. Stripe, for example, returns an error if the parameters differ.', 9: 'The server asks you to slow down.', 10: 'Retry-After says how many seconds to wait.'}, 'http')}
<h3>A number on the slip</h3>
<p>You send: &ldquo;Refund 80 euros to Mrs Lind.&rdquo; No answer comes. If you send it again, she may get 160. If you do not send it again, perhaps nothing.</p>
<p>With a number on the slip it is easy. &ldquo;Slip 7f3a: refund 80 euros to Mrs Lind.&rdquo; You send it a second time, with the same number. On the other side somebody looks in their pile, finds 7f3a and says: &ldquo;I did that already, here is the receipt.&rdquo; They do not do it again.</p>
<p>And that is why the number has to be there before the first attempt. If you invent a new one each time, it is a new slip each time, and Mrs Lind is delighted.</p>
{table(['Rule', 'Why'], [
    ['Make the key once per business action, before the first try', 'A retry then carries the same key'],
    ['Store the key with the action in your own database', 'If your process crashes, the restart reuses it'],
    ['Use a random value such as a UUID, not an email or a name', 'Keys may be logged, so they must not carry personal data'],
    ['Know how long the server keeps keys', 'Stripe removes keys after they are at least 24 hours old, and a later retry counts as new'],
    ['GET and DELETE do not need a key', 'They are idempotent by design when the API follows HTTP rules'],
    ['No key support at all', 'Read before write: check whether the refund exists, then write, and keep your own record of the attempt']])}
<h3>If the other side does not know such numbers</h3>
<p>Old systems do not have this. Then look for a field in which you can write something, &ldquo;reference&rdquo; or &ldquo;comment&rdquo;. You write your number in there. And before you send something a second time, you look: is there already one with my number?</p>
<p>It is more work. But it is the same trick, only that you have to look through the pile yourself.</p>
{deep('When the other side has no idempotency', '<p>Many older systems have no idempotency keys. You then build the same protection yourself. Give each action a unique id on your side, write it into a field the other system keeps, such as an external reference, and search for that reference before you retry. If the write did happen, record it as done. Agents that act in real systems need this even more, because a model may call the same tool twice. Each write should also have a compensating action, such as a cancel or a reversal, so a mistake can be undone.</p>')}
{field('writes at a customer', [
    ['A timeout on a payment or refund call', 'Retry with the same idempotency key, never with a new one'],
    ['The ERP has no idempotency', 'Write your own reference id into it, and look it up before any retry'],
    ['An agent wants to send an email to a customer', 'Draft first, a person approves, the send carries a unique id'],
    ['A batch job is restarted halfway', 'Each row carries its key, so the rows already written are skipped']])}
<h3>For assistants all the more</h3>
<p>A model can decide on its own to do something twice. It got an unclear answer, thinks &ldquo;Perhaps it did not work&rdquo;, and repeats it, politely, as it was taught. For this reason every writing tool that you give it needs a number that is attached not by the model but by your code. It cannot forget something it does not know about.</p>
{see('fde', 'fd-agentint', 'Agents inside the company', 'Tools, approvals and compensating actions for agents that write to real systems.')}
''', kw=['idempotency key', 'Idempotency-Key', 'safe retries', 'duplicate writes', 'compensating action', 'external reference', 'Stripe'])

K.lesson('hooks', 'Webhooks: signatures, replays, duplicates and order', f'''
<h3>The call from the bank</h3>
<p>The phone rings. &ldquo;Good afternoon, this is your bank.&rdquo; Perhaps it is. A careful person does not begin by telling them the number of their account. They ask for something that only the real bank can know. They wonder whether this is about something from yesterday that has long been dealt with. And if somebody calls for the third time about the same thing, they say: &ldquo;We have already done that.&rdquo;</p>
<p>With a webhook the other system calls you. You did not dial. So it is up to you to check who is there.</p>
{viz('fdintwebhook')}
<h3>Four checks at the door</h3>
<p>In the animation a message arrives: order A1 is paid, 120. First the signature. Your side does the same calculation with the same secret, and the result is the same number: <code>732cb0787e16…</code>. Then the age: one minute, fine. The number of the message: never seen. The version: 2, we hold 1, so it is newer. Only now is it believed. It goes into a queue, and the answer &ldquo;Thank you&rdquo; goes out immediately.</p>
<p>Tick &ldquo;Someone changes the amount on the way&rdquo; and look at how the first check notices it straight away. Then set the age to ten minutes. The signature is still right! Somebody recorded a real message and is playing it again. Only the date gives it away.</p>
{cfg('A webhook event as JSON', HOOK_JSON, {2: 'The event id: store it to drop duplicates.', 4: 'When the sender made it. Signed together with the body, so it cannot be changed.', 5: 'A version or sequence number lets you ignore events older than what you hold.'}, 'json')}
{run('hook')}
<h3>Seven visitors</h3>
<p>Go through the list like a doorkeeper on a busy evening. The first: genuine, in. The same again: already here, but politely &ldquo;200&rdquo;, otherwise they keep coming back. The next: shipped. Then &ldquo;created&rdquo; arrives, which should have been first. It is genuine, but out of date, and if you believed it, the order would suddenly be back at the beginning. The next one has been changed on the way: 401. The next is ten minutes old: 400. And the last is genuine and new, but contains a word that nobody knows. It is not thrown away. It goes on a separate pile for a person.</p>
<p>In the end the order says &ldquo;shipped&rdquo;, and that is right, although the messages came in the wrong order.</p>
{table(['Check', 'What it stops', 'How'], [
    ['Signature', 'Forged or changed events', 'HMAC-SHA256 of the raw body (and timestamp) with the shared secret, compared in constant time'],
    ['Timestamp tolerance', 'Old events sent again by someone who copied them', 'Reject if older than a few minutes. Stripe\u2019s libraries default to 300 seconds'],
    ['Event id store', 'The same event processed twice', 'Delivery is at least once, so keep the ids you have handled'],
    ['Version or sequence', 'An old state overwriting a new one', 'Only apply an event that is newer than what you hold'],
    ['Fast 2xx, work later', 'Timeouts and repeated deliveries', 'Store the event, answer quickly, process from a queue'],
    ['Dead letter queue', 'Events that fail every time', 'Park them with the error, alert, and replay after a fix']])}
<h3>First say thank you, then unpack</h3>
<p>A courier at the door does not wait until you have unpacked the parcel, tried on the jacket and put it in the cupboard. If you do that, they think nobody is at home and come back tomorrow with the same one. Sign, put it in the hall, close the door. Unpack later.</p>
{deep('Raw bytes, not parsed JSON', '<p>The signature covers the exact bytes the sender sent. If your web framework parses the JSON and you sign the re-serialised text, spaces and key order change and every check fails. Read the raw body first, verify, then parse. GitHub sends the signature in the X-Hub-Signature-256 header as sha256= followed by the hex HMAC. Stripe sends a Stripe-Signature header with a timestamp t and a v1 signature over the timestamp, a dot and the body. Compare with a constant time function such as <code>hmac.compare_digest</code>, so the time taken does not hint at how many characters matched.</p>')}
{note('Webhooks miss events too: your endpoint was down, or the sender gave up. Run a regular reconcile job that lists recent changes through the API and fills gaps. The OWASP Webhook Security Cheat Sheet is a good review list.', 'tip')}
{see('cyber-security', 'cy-api', 'API security', 'Authentication, signatures and the common API weaknesses, from the defender\u2019s side.')}
''', kw=['webhook', 'HMAC', 'signature verification', 'timestamp tolerance', 'replay', 'at least once', 'out of order', 'dead letter queue', 'reconcile'])

K.lesson('files', 'SFTP drops and file feeds', f'''
<h3>The newspaper at the door</h3>
<p>Every morning at six the newspaper is on the mat. You do not see who brings it. You only notice them on the day on which it is not there. And if there are only eight pages, you know that something is wrong, although the eight pages themselves look quite all right.</p>
<p>A surprisingly large part of the economy still works like this. In the night somebody puts a file into a folder.</p>
{table(['Rule', 'Why', 'How'], [
    ['Only read finished files', 'A file being uploaded looks like a short, broken file', 'A .done marker written last, or an upload to a temp name then a rename'],
    ['Check a checksum', 'Files get cut or damaged in transfer', 'A SHA-256 file next to the data, or a count of rows in a trailer line'],
    ['Encrypt the file itself', 'The file may sit in many folders and backups', 'PGP or GPG encryption with the receiver\u2019s public key, on top of SFTP'],
    ['Keys, not passwords', 'Passwords get shared and never rotate', 'An SSH key per partner, with an owner and a rotation date'],
    ['Quarantine bad files', 'One bad file must not stop the rest or load bad data', 'Move it aside, alert, keep the good ones flowing'],
    ['Alert on late files', 'No file is a failure too, and often the first sign', 'Expect a file per day and alert when it is missing by a set hour'],
    ['Make loads repeatable', 'Partners resend files', 'Load by file name and date, so the same file twice changes nothing']])}
{run('filedrop')}
<h3>Four nights</h3>
<p>On the first night the file is there, the checksum matches: load it. On the second it is there, but the checksum is different, something got lost on the way: on the separate pile, and the others carry on. On the third it is there, but the sign that it is finished is missing. Somebody is still writing. If you took it now, you would have half of the orders and would not notice. So wait. And on the fourth night there is nothing.</p>
<p>The fourth is the most important one. Most programs do nothing if there is nothing to do, and are satisfied. &ldquo;No errors tonight!&rdquo; It is right, and nobody has any data. The program must know that there should have been a newspaper.</p>
{cfg('Collect, check and decrypt a daily file', SFTP_SH, {3: 'Stop at the first failing command.', 5: 'Log in with an SSH key, and run the commands from the here document.', 9: 'Check the checksum before doing anything else with the file.', 10: 'Decrypt with your private key, kept in the customer\u2019s key store.', 11: 'Move into the inbox only when everything passed.'}, 'bash')}
{field('file feeds', [
    ['The partner changes a column without telling anyone', 'Check the header row against the agreed layout and quarantine the file if it differs'],
    ['Files arrive with dates in two formats', 'Parse with an explicit format per partner, never by guessing'],
    ['A file is resent with corrections', 'Agree whether a new file replaces or adds to the old one, and write that down'],
    ['A spreadsheet arrives instead of a CSV', 'Ask for the agreed format. If you must read it, check the row count against the sender\u2019s total']])}
''', kw=['SFTP', 'file drop', 'done marker', 'checksum', 'PGP', 'GPG', 'quarantine', 'late file alert', 'atomic rename'])

K.lesson('legacy', 'Legacy databases, SOAP, mainframe exports and the strangler fig', f'''
<h3>The farmhouse of the grandparents</h3>
<p>You inherit a farmhouse. The light switches are upside down. If you flush in the bathroom, the shower turns cold. One must not close the door to the cellar completely, only grandpa knows why. You could tear it down. But 60 years of life are in it, and in winter it is warm, and it stands.</p>
<p>So you do it like everybody who has ever renovated a house and carried on living in it. One room after another.</p>
{table(['You meet', 'What it is', 'How to read it'], [
    ['A legacy database with no API', 'Tables written by an old app', 'A read replica or a view, never writes. Ask which columns the old app really fills'],
    ['SOAP and WSDL', 'XML requests in an envelope, described by a WSDL file', 'Generate a client from the WSDL, or send the XML template, and log the raw messages'],
    ['Fixed width files', 'Each field sits at fixed character positions', 'A layout table with start, length and type, checked on every record'],
    ['EBCDIC', 'The character code of IBM mainframes, such as code page 037', 'Decode with the right code page, never as ASCII'],
    ['COMP-3 packed decimal', 'Two digits per byte, the sign in the last half byte', 'Unpack with the copybook\u2019s digits and decimals'],
    ['A COBOL copybook', 'The record layout, written as PIC clauses', 'Turn it into your layout table and keep it in version control']])}
<h3>Reading other people&rsquo;s handwriting</h3>
<p>In the cellar of many banks there is a computer from a time in which every single character cost money. It writes numbers in a different way, and it packs two digits into the space of one. If you open such a file with a normal program, you see nonsense, and most people think it is broken.</p>
<p>It is not. It is just somebody else&rsquo;s handwriting, and there is a sheet on which it says how to read it.</p>
{cfg('A COBOL copybook for one customer record', COPYBOOK, {2: 'PIC 9(6): six digits, stored as text characters.', 3: 'PIC X(12): twelve characters of text.', 4: 'S9(5)V99 COMP-3: a signed number with 5 digits, 2 decimals after an implied point, packed into 4 bytes.', 5: 'Three more characters. The record is 25 bytes long.'}, 'text')}
{run('mainframe')}
<h3>From the numbers to Ana</h3>
<p>Look at the first line of the output. <code>f0 f0 f0 f0 f0 f1</code>: that is 000001, the customer number. In our world a zero would be called 30, there it is called f0. Then comes ANA SILVA. And then the beautiful part: <code>01 25 07 5c</code>. Read it aloud: 0 1 2 5 0 7 5, and at the end a c. It is 1250.75, packed into four characters, and the c means plus.</p>
<p>With Ben there is a d in this place, and so it says minus 42.10. If somebody overlooks this last letter, a debt becomes a credit balance. This is the kind of mistake for which one compares sums before one is happy.</p>
{steps('The strangler fig, one route at a time', [
    '<b>Put a router in front</b> of the old system, so every call goes through one place you control.',
    '<b>Build one piece new</b>, such as order lookups, behind the anti-corruption layer.',
    '<b>Shadow it</b>: send the same request to both, compare answers, and fix differences.',
    '<b>Switch that route</b> to the new piece for a small share of traffic, then all of it, with a switch to go back.',
    '<b>Repeat</b> for the next route, and retire the old system when nothing calls it.'])}
<h3>The fig tree</h3>
<p>There is a kind of fig that begins as a small plant in the branches of another tree. It lets its roots down around the trunk, for years. The old tree carries it. At some point the fig stands on its own, and nobody has noticed on which day that happened.</p>
<p>You put something in front of the old system that all questions pass through. At first it passes everything on. Then you answer one single kind of question yourself, while the old one answers too, and you compare. If they are the same for four weeks, you take over this one. Then the next.</p>
<p>It is slow and not very glorious. There is no big evening with champagne. But there is also no Monday on which nobody can get at their account.</p>
{deep('Versions, deprecations and contract tests', '<p>The customer\u2019s APIs change too. Ask how they announce breaking changes and how much notice they give, subscribe to that channel, and pin the version you call. Write contract tests: a small suite that calls their sandbox every night with the requests you depend on and checks the fields and types you read. When their change lands in the sandbox first, the test fails a week before production does. Keep one page per integration with the agreed contract, so the next engineer knows what was promised.</p>')}
{tmpl('integration contract', CONTRACT_TMPL)}
{see('golang', 'go-grpc', 'gRPC in Go', 'Typed service contracts with protocol buffers, the modern cousin of WSDL.')}
''', kw=['legacy', 'SOAP', 'WSDL', 'fixed width', 'EBCDIC', 'COMP-3', 'copybook', 'mainframe', 'strangler fig', 'contract tests', 'deprecation'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What double costs</h3>
<p>An example calculation. A program sends 2,000 refunds a day, on average 60 euros. With one in 200 the line drops. If it then simply tries again, and in half of these cases the first attempt had worked after all, this makes 5 double refunds a day, 300 euros, just under 110,000 in a year. Most people do not call to say that they have received too much.</p>
<p>A number on the slip costs one afternoon.</p>
<h3>A second example: the freight office in Lerwick</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Lerwick on the Shetland Islands everything arrives by ship. The freight office knew what was on board from a list which the ferry company left in a folder each night. The booking was done in a program from 1994. Whoever wanted to know where their washing machine was called Morag Leask, and Morag called three people.</p>
<p>Tunde Bakare was sent from Aberdeen for four months, to build a page on which people could look for themselves.</p>
<p>In the first two weeks he only read. He put what he read next to what Morag knew. On day three there were 212 pieces of freight with him and 219 with her. The seven were on a second sheet that had been stuck to the monitor for years: horses. The old program could not do horses.</p>
<p>On the 9th day the list was empty. No error, nothing. On the page it now said that no freight was coming. A fisherman turned round with his van. From then on the program knew that a list had to be there by four o&rsquo;clock, and if not, it did not say &ldquo;nothing&rdquo; but &ldquo;We do not know yet&rdquo;, and Morag got a message.</p>
<p>Twice in the first month half of the list was there. The ferry company&rsquo;s computer wrote slowly. Tunde asked if they could put an empty file next to it as soon as they were finished. A man called Sandy said that he could do it in ten minutes, and why nobody had ever asked for it.</p>
<p>In the third month people were supposed to be able to book. Now he would have to write into the old program for the first time. He did not do so. For two weeks the page only showed Morag what it would have written, and she typed it in herself. She found two mistakes. One concerned dangerous goods, a gas bottle that would have ended up next to the hay. After that she only pressed &ldquo;OK&rdquo;. And after another month she no longer had to do that with ordinary parcels, but still with gas and horses.</p>
<p>In a storm in November the line dropped 30 times in one night. In the morning there were 30 bookings that had been sent twice, and 30 in the system. He had written a number in the &ldquo;remarks&rdquo; field of the old program. Morag had always wondered what this field was for.</p>
<p>The program from 1994 is still running. It now does the invoices and the horses.</p>
<h3>A wrong belief: the old system has to go first</h3>
<p>&ldquo;With this old thing nothing can be done. First we need a new one.&rdquo; This sentence is very popular, and it has the advantage that nobody has to do anything for three years.</p>
<p>The old system works. It has been doing so for 30 years, every night. It knows about special cases that nobody remembers any more. What it cannot do is talk to others, and you can help it with that, from outside, in a few weeks.</p>
<p>Then the customer has something in their hands. And the question of whether the old thing has to go will be answered in a completely different mood.</p>
<h3>What you should take with you</h3>
<p>Take the gentlest way that works, and only read at first. A ribbon instead of counting. Wait as long as you were told, and a random bit longer. A number on every slip that changes something, given out before the first attempt. If somebody calls you, check who it is, how old it is, and whether you know it already. No newspaper is news. And renovate a house room by room.</p>
<p>Something for today: think of something that you get regularly without asking for it, a bill, a message, a delivery. How long would it take you to notice if it stopped coming?</p>
{recap([
    '<b>Styles</b>: API, webhook, messaging, file, database and UI automation. Pick the gentlest that works, read before you write, and use the customer\u2019s iPaaS if it already connects the system.',
    '<b>Clients</b>: timeouts, auth refresh, pinned versions, and pagination by cursor or keyset. GraphQL errors can come with HTTP 200.',
    '<b>Limits</b>: wait for Retry-After on 429, back off with jitter on 5xx, cap the tries, and use bulk APIs for big loads.',
    '<b>Idempotency</b>: one key per business action, reused on every retry, so a timeout never becomes a double refund.',
    '<b>Webhooks</b>: verify the HMAC on raw bytes, reject old timestamps, drop duplicate ids, ignore older versions, answer fast, park failures.',
    '<b>Files and legacy</b>: .done markers, checksums, PGP, late file alerts, copybooks, EBCDIC and COMP-3, an anti-corruption layer and the strangler fig.'],
    'The customer\u2019s environment 4.7: data pipelines with Kafka, dbt, star schemas, CDC and Airflow.')}
{ladder(
    '<p>Systems talk by calls, messages and files. Read first, and ask again politely when the other side is busy.</p>',
    '<p>Write a paginated client with retries and a webhook receiver that checks signatures and duplicates.</p>',
    '<p>Integrate files, SOAP and mainframe exports behind an anti-corruption layer, with contract tests and idempotent writes.</p>',
    '<p>Plan a strangler migration off a core legacy system, with shadow traffic, routing switches and a way back at every step.</p>')}
{grow('Explain idempotency with a lift button.', 'Write a webhook receiver with a signature check, an event id store and a dead letter queue.', 'Plan the integration of a legacy ERP: styles, contract, limits, writes and the strangler steps.')}
{lab('Break your own integration', 'Run the pager program with a limit of 2 calls per window and see how the time grows. Change the flaky page to fail six times and read the error. In the hook program, send the paid event with version 1 after the shipped event and check that the order stays shipped. Finally add a fourth day to the file drop and watch the late file alert go away.')}
{files('Two tasks: compute a capped backoff delay, and parse a fixed width record from a layout.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does HTTP status 429 mean?', ['Not found', 'Too many requests, slow down', 'Server error', 'Created'], 1, 'Rate limit.', 'It often comes with a Retry-After header.')
K.quiz('e', 'What is the first step of the read before write ladder?', ['Write directly to production', 'Read only, and compare with what users see', 'Delete old data', 'Automate the user interface'], 1, 'Read first.', 'Writes come later, after reading has proved right.')
K.quiz('e', 'Why does a webhook receiver check a signature?', ['To compress the body', 'To be sure the event came from the real sender and was not changed', 'To sort events', 'To save disk'], 1, 'The courier\u2019s badge.', 'An HMAC with the shared secret proves both.')
K.quiz('m', 'Why can offset pagination skip or repeat records?', ['Offsets are slow', 'A record added or removed while you read shifts every later page', 'Cursors are random', 'It never does'], 1, 'Moving targets.', 'Cursor or keyset pagination avoids the shift.')
K.quiz('m', 'A refund call times out. What is the safe retry?', ['Send it again with a new idempotency key', 'Send it again with the same idempotency key', 'Never retry', 'Call a different endpoint'], 1, 'Same action, same key.', 'The server then returns the first result instead of refunding twice.')
K.quiz('m', 'A GraphQL call returns HTTP 200. Is it safe to assume it worked?', ['Yes, 200 means success', 'No, read the errors list in the body', 'Only on weekends', 'Yes, if the body is JSON'], 1, 'Errors live in the body.', 'GraphQL servers often report errors with status 200.')
K.quiz('m', 'Why verify a webhook signature on the raw body bytes?', ['It is faster', 'Parsing and re-serialising JSON changes spaces and key order, so the HMAC no longer matches', 'Raw bytes are encrypted', 'Frameworks require it'], 1, 'Exact bytes.', 'Verify first, then parse.')
K.quiz('m', 'What does a .done marker file tell the collector?', ['The file is encrypted', 'The upload is finished, so the file is safe to read', 'The file was loaded', 'Delete the file'], 1, 'Written last.', 'Without it you may read a half written file.')
K.quiz('h', 'Events for one order arrive as shipped (version 3), then created (version 1). What should the receiver do with the second?', ['Apply it, the latest arrival wins', 'Ignore it, because it is older than the version held, and acknowledge it', 'Reject the whole order', 'Return 500 so it is resent'], 1, 'Compare versions.', 'Apply only events newer than the state you hold.')
K.quiz('h', 'What does full jitter do in exponential backoff?', ['Waits exactly 2 to the power n', 'Waits a random time between zero and the backoff value, so clients spread out', 'Retries at once', 'Doubles the timeout'], 1, 'Random wobble.', 'It stops many clients retrying in step.')
K.quiz('h', 'A mainframe field is PIC S9(5)V99 COMP-3. What is it?', ['Five characters of text', 'A signed packed decimal with 7 digits, 2 after an implied decimal point, in 4 bytes', 'A floating point number', 'A date'], 1, 'Packed, two digits per byte.', 'Seven digits and a sign nibble make 8 nibbles, so 4 bytes.')
K.quiz('h', 'The customer already runs MuleSoft with a flow to the ERP. What should you do first?', ['Build your own direct ERP connection', 'Ask the integration team for an endpoint on the existing flow', 'Scrape the ERP screens', 'Ask for database admin rights'], 1, 'Use what exists.', 'It is faster to approve, monitored, and stays when you leave.')
K.quiz('x', 'Interview: design a sync from a partner API that has a rate limit, flaky 503s and no webhooks.', ['Poll every second with no limits', 'Cursor or updated_after polling on a schedule, Retry-After on 429, capped backoff with jitter on 5xx, idempotent upserts by id, a stored resume point and alerts', 'Download everything every hour', 'Ask the partner to remove the limit'], 1, 'Polite, resumable, idempotent.', 'Interviewers look for pagination, retries, idempotent loads and a resume point.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An API returns 50 records per page. How many calls fetch 1,230 records?', '25', 'Round up.', ['1,230 / 50 = 24.6.', 'A part page still needs a call.', eq('25 calls')], check=25)
K.calc('e', 'Exponential backoff starts at 1 second and doubles. What is the wait before the 5th retry (attempt number 4, counting from 0)?', '16', '2 to the power of the attempt.', ['Attempt 0 waits 1, then 2, 4, 8.', '2 to the power 4.', eq('16 seconds')], check=16)
K.calc('m', 'A limit of 600 calls per minute and pages of 200 records. What is the most records per minute you can fetch?', '120000', 'Calls times page size.', ['Calls per minute: 600.', '600 &times; 200.', eq('120,000 records per minute')], check=120000)
K.calc('m', 'Backoff waits 1, 2, 4, 8 and 16 seconds, capped at 10. What is the total wait over these 5 retries?', '35', 'Cap each wait, then add.', ['Capped waits: 1, 2, 4, 8, 10.', '1 + 2 + 4 + 8 + 10.', eq('35 seconds')], check=35)
K.calc('m', 'A webhook tolerance is 300 seconds. An event signed at 1,000 arrives at 1,420. By how many seconds is it too old?', '120', 'Age minus tolerance.', ['Age: 1,420 &minus; 1,000 = 420 seconds.', '420 &minus; 300.', eq('120 seconds too old, reject it')], check=120)
K.calc('h', 'A COMP-3 field holds 7 digits and a sign. How many bytes does it take?', '4', 'Two nibbles per byte.', ['Nibbles: 7 digits + 1 sign = 8.', 'Each byte holds 2 nibbles.', eq('8 / 2 = 4 bytes')], check=4)
K.calc('h', 'A record has fields of 6, 12, 4 and 3 bytes. A file is 2,500 bytes. How many records does it hold?', '100', 'Record length first.', ['Record length: 6 + 12 + 4 + 3 = 25 bytes.', '2,500 / 25.', eq('100 records')], check=100)
K.calc('h', 'A bulk job loads 2,000,000 rows in batches of 10,000. A daily limit allows 150 batches. How many days does the backfill take?', '2', 'Batches first, then days, rounding up.', ['Batches: 2,000,000 / 10,000 = 200.', '200 / 150 = 1.33.', eq('2 days')], check=2)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('backoff', 'e', 'A capped backoff delay',
         '<p>Write <code>delay(attempt, base, cap)</code> that returns the wait in seconds before retry number <code>attempt</code> (counting from 0): <code>base</code> times 2 to the power <code>attempt</code>, but never more than <code>cap</code>. If the response was a 429 with a Retry-After value, the caller uses that instead, so you only handle the backoff here.</p>',
         '''
def delay(attempt, base, cap):
    # your code here
    pass
''', [('delay(0, 1, 30)', 1), ('delay(3, 1, 30)', 8), ('delay(6, 1, 30)', 30), ('delay(2, 0.5, 30)', 2.0), ('delay(4, 2, 20)', 20)],
         '''
def delay(attempt, base, cap):
    return min(cap, base * 2 ** attempt)
''', 'Use min with the cap.', '<p>A cap keeps a long outage from turning into waits of hours between tries.</p>')
K.assign('fixedw', 'm', 'Parse a fixed width record',
         '<p>Write <code>parse(line, layout)</code>. <code>layout</code> is a list of tuples <code>(name, start, length, kind)</code>. Cut <code>line[start:start + length]</code> for each field. For kind <code>"text"</code> strip the spaces. For <code>"int"</code> return an int. For <code>"cents"</code> return the int divided by 100 as a float. Return a dict of name to value. If the line is shorter than the end of the last field, return <code>None</code>.</p>',
         '''
def parse(line, layout):
    # your code here
    pass
''', [('parse("000042ANA SILVA   0012575N01", [("id", 0, 6, "int"), ("name", 6, 12, "text"), ("amount", 18, 7, "cents"), ("branch", 25, 3, "text")])', {'id': 42, 'name': 'ANA SILVA', 'amount': 125.75, 'branch': 'N01'}),
      ('parse("000001BEN", [("id", 0, 6, "int"), ("name", 6, 12, "text")])', None),
      ('parse("12  X", [("a", 0, 2, "int"), ("b", 2, 3, "text")])', {'a': 12, 'b': 'X'})],
         '''
def parse(line, layout):
    end = max(start + length for name, start, length, kind in layout)
    if len(line) < end:
        return None
    row = {}
    for name, start, length, kind in layout:
        part = line[start:start + length]
        if kind == "text":
            row[name] = part.strip()
        elif kind == "int":
            row[name] = int(part)
        else:
            row[name] = int(part) / 100
    return row
''', 'Check the length first, then loop over the layout.', '<p>A layout table checked on every record is how you read a partner\u2019s file without surprises.</p>')

K.must('Read first', 'Pick the gentlest integration style that works, read before you write, and use the customer\u2019s own integration platform if it already reaches the system.')
K.must('Pages and limits', 'Cursor or keyset pagination, a timeout on every call, Retry-After on 429, capped backoff with jitter on 5xx.')
K.must('Idempotency', 'One key per business action, reused on every retry, so a timeout never becomes a double write.')
K.must('Webhooks', 'Verify the HMAC on raw bytes, reject old timestamps, drop duplicate ids, ignore older versions, answer fast and park failures.')
K.must('Legacy', 'Files with .done markers and checksums, copybooks for mainframe exports, an anti-corruption layer and a strangler fig migration.')

T = K.topic(
    slug='fd-integrate', topic='fd-integrate', step=(2, 'Data and systems', 'fd-e2', 'Reach the data safely and connect to old and new systems with reliable pipelines.', 'Advanced'),
    title='Enterprise integrations: APIs, webhooks, files and legacy', short='Enterprise integrations', badge='4.6', minutes=60,
    lead='How to connect to the customer\u2019s systems without breaking them: integration styles and read before write, REST and GraphQL clients with safe pagination, rate limits, retries and bulk APIs, idempotency keys, webhooks with signature checks, SFTP file drops, and legacy databases, SOAP and mainframe exports replaced with the strangler fig.',
    desc='enterprise integration, REST client, GraphQL, pagination, cursor, keyset, rate limit, 429, Retry-After, exponential backoff, jitter, idempotency key, webhook, HMAC signature, replay, dead letter queue, SFTP, PGP, checksum, fixed width, EBCDIC, COMP-3, copybook, SOAP, anti-corruption layer, strangler fig, iPaaS, MuleSoft, Salesforce Bulk API, contract tests, TSB',
    summary='Pick the gentlest style, page safely, respect rate limits, make writes idempotent, verify webhooks, collect files carefully and wrap legacy systems before replacing them piece by piece.',
    keywords=['integration', 'pagination', 'idempotency', 'webhooks', 'legacy'],
    recap='<p>Read first, retry politely, make every write safe to repeat, and wrap the old system before you replace it.</p>',
    added='2026-12-19')
