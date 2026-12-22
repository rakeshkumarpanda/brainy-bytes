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
{talk('Think of all the ways a message can reach a family. You can phone them, which is fast but needs both of you at the same time. You can leave a note on the fridge, which they read when they get home. You can post a letter. Or you can read their calendar yourself, if they let you. Company systems talk in the same handful of ways: a call to an API, a shared database, a file dropped in a folder, a message on a queue, or in the worst case a robot that clicks through a screen. A good FDE picks the gentlest way that works, starts by only reading, and adds writing back only when reading has been right for a while.')}
{table(['Style', 'How it works', 'Good for', 'Watch out for'], [
    ['API call (REST, GraphQL, SOAP)', 'Your code asks their service, they answer', 'Fresh data, actions with clear rules', 'Rate limits, versions, auth that expires'],
    ['Webhook or event', 'They call you when something changes', 'Near real time updates', 'Duplicates, order, signature checks'],
    ['Messaging (Kafka, a queue)', 'Both sides read and write a shared log or queue', 'High volume, many consumers', 'Offsets, replays, schema changes'],
    ['File drop (SFTP, a bucket)', 'They leave a file, you collect it', 'Nightly batches, partners, finance and health', 'Half written files, late files, encryption'],
    ['Database (replica, view, CDC)', 'You read their tables directly', 'Legacy systems with no API', 'Coupling to their schema, load'],
    ['UI automation', 'A bot drives the screen like a person', 'The last resort when nothing else exists', 'Breaks when a button moves']])}
{steps('The read before write ladder', [
    '<b>Read only</b>: pull data, show it, compare it with what users see in the old system.',
    '<b>Shadow</b>: compute what you would write, store it on your side, and let users check it.',
    '<b>Write with a person</b>: a user approves each write from a screen you built.',
    '<b>Write on your own</b>: only for well tested cases, with idempotency keys, logs and a way to undo.'])}
{deep('The anti-corruption layer', '<p>Old systems carry odd names and rules, such as a status column where 7 means shipped, unless the branch is in Scotland. If those details leak into your code, every part of your system has to know them. An anti-corruption layer is one small module at the edge that translates the old model into your own clean one and back. When the old system changes, or is replaced, you change only that layer. Eric Evans named the pattern in his book on domain driven design.</p>')}
{deep('When the customer already has a bus', '<p>Many large companies already run an integration platform such as MuleSoft, Workato or Boomi, often called iPaaS, with a team that owns it. If the system you need is already connected there, ask that team for an endpoint or a flow instead of building your own connection. It is usually faster to approve, it is monitored, and it stays when you leave. Build your own connection only when the platform cannot do what you need, and say why in writing.</p>')}
{story('A big bang migration', 'April 2018', '<p>The UK bank TSB moved its customers from its old banking platform to a new one in one go over a weekend. Afterwards many customers could not get into their accounts or saw wrong balances, for days and in some cases weeks. An independent review by the law firm Slaughter and May criticised how the move was planned and tested. Moving one piece at a time, with a way back, is the safer pattern this chapter teaches.</p>', 'https://www.tsb.co.uk/news-releases/slaughter-and-may/')}
''', kw=['integration styles', 'API', 'webhook', 'file drop', 'UI automation', 'read before write', 'anti-corruption layer', 'iPaaS', 'TSB'])

K.lesson('clients', 'REST and GraphQL clients, and pagination done right', f'''
{talk('When you ask a librarian for every book on birds, they do not carry all three thousand to your desk at once. They bring twenty, and a slip that says where to continue. APIs work the same way. Each answer is one page of results with a marker for the next page. Your client keeps asking with that marker until there are no more pages. It sounds simple, but most bugs in integrations hide here: skipped pages, repeated records, and a loop that never ends.')}
{table(['Pagination style', 'What you send', 'Problem it has'], [
    ['Offset and limit', '?offset=40&limit=20', 'A record added or removed while you read shifts every page, so you skip or repeat rows. Slow on deep pages'],
    ['Page number', '?page=3&per_page=20', 'The same shifting problem as offset'],
    ['Cursor', '?after=eyJpZCI6NDB9', 'The cursor is opaque, so store it exactly as given. Usually the safest choice'],
    ['Keyset', '?since_id=40 or updated_after', 'Needs a stable sort on a unique key, often id or updated_at plus id'],
    ['Link header', 'Follow rel="next" in the Link response header', 'Read the header, do not build URLs yourself'],
    ['GraphQL connection', 'first and after, read pageInfo.hasNextPage and endCursor', 'Errors arrive in an errors list, often with HTTP 200']])}
{cfg('A GraphQL query for one page of a connection', GQL, {1: 'Variables keep the query fixed, so it can be cached and reviewed.', 2: 'first is the page size, after is the cursor from the last page.', 5: 'Ask only for the fields you use. GraphQL lets you skip the rest.', 7: 'pageInfo says whether to ask again and with which cursor.'}, 'text')}
{run('graphql')}
{table(['A client checklist', 'Why'], [
    ['A timeout on every call', 'A hung connection would otherwise block the job forever'],
    ['Auth that refreshes itself', 'OAuth tokens expire, often within an hour'],
    ['A maximum page count', 'A server bug that always returns a next cursor must not loop for ever'],
    ['Log the request id the server returns', 'Their support team will ask for it'],
    ['Pin the API version', 'Send the version header or use the versioned path, so a new default does not change your data'],
    ['Count what you got', 'Compare with the total the server reports, or with a count from their side']])}
{note('In interviews at Palantir, candidates have reported a coding round that fetches every record from a paginated REST API and handles its edge cases. It is a good drill, because it is exactly the field skill.', 'tip')}
{see('python', 'py-requests', 'HTTP with requests', 'Sessions, timeouts, headers and JSON with the requests library.')}
{see('python', 'py-api-data', 'Working with API data', 'Turning JSON from APIs into clean Python data.')}
''', kw=['REST', 'GraphQL', 'pagination', 'cursor', 'offset', 'keyset', 'Link header', 'pageInfo', 'timeouts', 'API versioning'])

K.lesson('limits', 'Rate limits, retries, backoff and bulk APIs', f'''
{talk('A shop that lets only ten people in at a time puts a guard at the door. If you push in, the guard says come back in five minutes. If a hundred people all come back at exactly five minutes, the crowd is back. Busy APIs do the same. They send the answer 429, too many requests, often with a Retry-After header that says how long to wait. When a server is briefly broken it sends a 5xx error. A polite client waits as told, waits a little longer after each failure, adds a random wobble so clients do not all return at once, and gives up after a few tries with a clear alert.')}
{viz('fdintpage')}
{run('pager')}
{table(['Response', 'Meaning', 'What the client does'], [
    ['200, 201', 'Done', 'Move on'],
    ['400, 404, 422', 'Your request is wrong', 'Do not retry. Log it and fix the data or the code'],
    ['401, 403', 'Auth failed or not allowed', 'Refresh the token once, then stop and alert'],
    ['409', 'Conflict, often a duplicate', 'Read the current state, do not blindly retry'],
    ['429', 'Too many requests', 'Wait for Retry-After, then retry'],
    ['500, 502, 503, 504', 'The server had a problem', 'Retry with exponential backoff and jitter, a few times only'],
    ['Timeout, connection reset', 'Unknown: it may or may not have happened', 'Retry only if the call is idempotent or has an idempotency key']])}
{deep('Backoff with full jitter', '<p>Exponential backoff doubles the wait after each failure: 1, 2, 4, 8 seconds, up to a cap. If many clients fail at the same moment they still retry in step. The AWS Architecture Blog post on backoff and jitter compares variants and recommends full jitter, a wait chosen at random between zero and the backoff value, which spreads the retries out. Always set a maximum number of tries and a total time budget, then park the work with enough detail to resume it.</p>')}
{deep('Bulk and async APIs', '<p>Enterprise systems often offer a separate path for large volumes. Salesforce Bulk API 2.0 takes a job with a CSV of records and processes it asynchronously, so you poll the job for its state and fetch the results. ServiceNow import sets load rows into a staging table, and a transform map moves them into the real tables. These paths have their own daily limits, separate from the normal API calls, and the customer\u2019s other integrations share them. Ask the system owner for the current limits and usage before you plan a backfill of millions of rows.</p>')}
{ts('pager.ts', PAGER_TS, {2: 'One type for every answer of the stand in API.', 7: 'Every fourth call is refused with 429 and a wait of 2 seconds.', 17: 'A guard on the loop, so a server bug cannot keep it running for ever.', 22: 'Wait exactly as long as the server asked.', 26: 'A null next cursor means this was the last page.'})}
{see('api-manual-testing', 'manual-api-testing', 'Manual API testing', 'Status codes, headers and how to test an API by hand before you automate it.')}
''', kw=['rate limit', '429', 'Retry-After', 'exponential backoff', 'jitter', 'retry policy', 'bulk API', 'Salesforce Bulk API', 'ServiceNow import set'])

K.lesson('idem', 'Idempotency keys: safe retries for writes', f'''
{talk('Pressing a lift button five times does not call five lifts. The lift knows it has already been asked. A refund API should behave the same way. If your request to refund a claim times out, you cannot tell whether the refund happened. If you simply try again, the customer might be refunded twice. An idempotency key fixes this. You make up a unique key for the action and send it with the request. If the same key arrives again, the server does not do the work again, it returns the answer it gave the first time.')}
{cfg('A write with an idempotency key, and a rate limit answer', IDEM_HTTP, {3: 'Never paste the token itself into code or a ticket.', 4: 'A new random key per action. Reuse it only when you retry that same action.', 7: 'The body must be the same on a retry. Stripe, for example, returns an error if the parameters differ.', 9: 'The server asks you to slow down.', 10: 'Retry-After says how many seconds to wait.'}, 'http')}
{table(['Rule', 'Why'], [
    ['Make the key once per business action, before the first try', 'A retry then carries the same key'],
    ['Store the key with the action in your own database', 'If your process crashes, the restart reuses it'],
    ['Use a random value such as a UUID, not an email or a name', 'Keys may be logged, so they must not carry personal data'],
    ['Know how long the server keeps keys', 'Stripe removes keys after they are at least 24 hours old, and a later retry counts as new'],
    ['GET and DELETE do not need a key', 'They are idempotent by design when the API follows HTTP rules'],
    ['No key support at all', 'Read before write: check whether the refund exists, then write, and keep your own record of the attempt']])}
{deep('When the other side has no idempotency', '<p>Many older systems have no idempotency keys. You then build the same protection yourself. Give each action a unique id on your side, write it into a field the other system keeps, such as an external reference, and search for that reference before you retry. If the write did happen, record it as done. Agents that act in real systems need this even more, because a model may call the same tool twice. Each write should also have a compensating action, such as a cancel or a reversal, so a mistake can be undone.</p>')}
{field('writes at a customer', [
    ['A timeout on a payment or refund call', 'Retry with the same idempotency key, never with a new one'],
    ['The ERP has no idempotency', 'Write your own reference id into it, and look it up before any retry'],
    ['An agent wants to send an email to a customer', 'Draft first, a person approves, the send carries a unique id'],
    ['A batch job is restarted halfway', 'Each row carries its key, so the rows already written are skipped']])}
{see('fde', 'fd-agentint', 'Agents inside the company', 'Tools, approvals and compensating actions for agents that write to real systems.')}
''', kw=['idempotency key', 'Idempotency-Key', 'safe retries', 'duplicate writes', 'compensating action', 'external reference', 'Stripe'])

K.lesson('hooks', 'Webhooks: signatures, replays, duplicates and order', f'''
{talk('A webhook is like a courier who rings your bell whenever something happens, such as an order being paid. Before you open the door you check the courier\u2019s badge, which is the signature. You check the date on the parcel, so nobody can bring back an old parcel and pretend it is new. You check your list, so a parcel delivered twice is not unpacked twice. And you check the order number, because parcels can arrive out of order. Then you sign for it quickly and unpack it later, so the courier is not kept waiting at the door.')}
{viz('fdintwebhook')}
{cfg('A webhook event as JSON', HOOK_JSON, {2: 'The event id: store it to drop duplicates.', 4: 'When the sender made it. Signed together with the body, so it cannot be changed.', 5: 'A version or sequence number lets you ignore events older than what you hold.'}, 'json')}
{run('hook')}
{table(['Check', 'What it stops', 'How'], [
    ['Signature', 'Forged or changed events', 'HMAC-SHA256 of the raw body (and timestamp) with the shared secret, compared in constant time'],
    ['Timestamp tolerance', 'Old events sent again by someone who copied them', 'Reject if older than a few minutes. Stripe\u2019s libraries default to 300 seconds'],
    ['Event id store', 'The same event processed twice', 'Delivery is at least once, so keep the ids you have handled'],
    ['Version or sequence', 'An old state overwriting a new one', 'Only apply an event that is newer than what you hold'],
    ['Fast 2xx, work later', 'Timeouts and repeated deliveries', 'Store the event, answer quickly, process from a queue'],
    ['Dead letter queue', 'Events that fail every time', 'Park them with the error, alert, and replay after a fix']])}
{deep('Raw bytes, not parsed JSON', '<p>The signature covers the exact bytes the sender sent. If your web framework parses the JSON and you sign the re-serialised text, spaces and key order change and every check fails. Read the raw body first, verify, then parse. GitHub sends the signature in the X-Hub-Signature-256 header as sha256= followed by the hex HMAC. Stripe sends a Stripe-Signature header with a timestamp t and a v1 signature over the timestamp, a dot and the body. Compare with a constant time function such as <code>hmac.compare_digest</code>, so the time taken does not hint at how many characters matched.</p>')}
{note('Webhooks miss events too: your endpoint was down, or the sender gave up. Run a regular reconcile job that lists recent changes through the API and fills gaps. The OWASP Webhook Security Cheat Sheet is a good review list.', 'tip')}
{see('cyber-security', 'cy-api', 'API security', 'Authentication, signatures and the common API weaknesses, from the defender\u2019s side.')}
''', kw=['webhook', 'HMAC', 'signature verification', 'timestamp tolerance', 'replay', 'at least once', 'out of order', 'dead letter queue', 'reconcile'])

K.lesson('files', 'SFTP drops and file feeds', f'''
{talk('Many banks, insurers and hospitals still swap data by leaving files in a shared folder overnight, like a milkman leaving bottles on the doorstep. The milkman needs rules: you only take a bottle when the delivery is complete, you check none are broken, you put broken ones aside and tell the dairy, and if no milk arrives at all you call them before breakfast. File feeds need the same rules, plus locks on the doorstep, which here means encryption and keys.')}
{table(['Rule', 'Why', 'How'], [
    ['Only read finished files', 'A file being uploaded looks like a short, broken file', 'A .done marker written last, or an upload to a temp name then a rename'],
    ['Check a checksum', 'Files get cut or damaged in transfer', 'A SHA-256 file next to the data, or a count of rows in a trailer line'],
    ['Encrypt the file itself', 'The file may sit in many folders and backups', 'PGP or GPG encryption with the receiver\u2019s public key, on top of SFTP'],
    ['Keys, not passwords', 'Passwords get shared and never rotate', 'An SSH key per partner, with an owner and a rotation date'],
    ['Quarantine bad files', 'One bad file must not stop the rest or load bad data', 'Move it aside, alert, keep the good ones flowing'],
    ['Alert on late files', 'No file is a failure too, and often the first sign', 'Expect a file per day and alert when it is missing by a set hour'],
    ['Make loads repeatable', 'Partners resend files', 'Load by file name and date, so the same file twice changes nothing']])}
{run('filedrop')}
{cfg('Collect, check and decrypt a daily file', SFTP_SH, {3: 'Stop at the first failing command.', 5: 'Log in with an SSH key, and run the commands from the here document.', 9: 'Check the checksum before doing anything else with the file.', 10: 'Decrypt with your private key, kept in the customer\u2019s key store.', 11: 'Move into the inbox only when everything passed.'}, 'bash')}
{field('file feeds', [
    ['The partner changes a column without telling anyone', 'Check the header row against the agreed layout and quarantine the file if it differs'],
    ['Files arrive with dates in two formats', 'Parse with an explicit format per partner, never by guessing'],
    ['A file is resent with corrections', 'Agree whether a new file replaces or adds to the old one, and write that down'],
    ['A spreadsheet arrives instead of a CSV', 'Ask for the agreed format. If you must read it, check the row count against the sender\u2019s total']])}
''', kw=['SFTP', 'file drop', 'done marker', 'checksum', 'PGP', 'GPG', 'quarantine', 'late file alert', 'atomic rename'])

K.lesson('legacy', 'Legacy databases, SOAP, mainframe exports and the strangler fig', f'''
{talk('Some of the most important systems in a bank or an airline are older than the people who run them. They may only speak SOAP, an older style of web service that sends XML envelopes, or only export fixed width files from a mainframe, written in a text code called EBCDIC with numbers packed two digits to a byte. You do not rip these systems out. You learn to read them carefully, wrap them so the rest of your code never sees their quirks, and replace them one piece at a time, the way a fig vine slowly grows around a tree.')}
{table(['You meet', 'What it is', 'How to read it'], [
    ['A legacy database with no API', 'Tables written by an old app', 'A read replica or a view, never writes. Ask which columns the old app really fills'],
    ['SOAP and WSDL', 'XML requests in an envelope, described by a WSDL file', 'Generate a client from the WSDL, or send the XML template, and log the raw messages'],
    ['Fixed width files', 'Each field sits at fixed character positions', 'A layout table with start, length and type, checked on every record'],
    ['EBCDIC', 'The character code of IBM mainframes, such as code page 037', 'Decode with the right code page, never as ASCII'],
    ['COMP-3 packed decimal', 'Two digits per byte, the sign in the last half byte', 'Unpack with the copybook\u2019s digits and decimals'],
    ['A COBOL copybook', 'The record layout, written as PIC clauses', 'Turn it into your layout table and keep it in version control']])}
{cfg('A COBOL copybook for one customer record', COPYBOOK, {2: 'PIC 9(6): six digits, stored as text characters.', 3: 'PIC X(12): twelve characters of text.', 4: 'S9(5)V99 COMP-3: a signed number with 5 digits, 2 decimals after an implied point, packed into 4 bytes.', 5: 'Three more characters. The record is 25 bytes long.'}, 'text')}
{run('mainframe')}
{steps('The strangler fig, one route at a time', [
    '<b>Put a router in front</b> of the old system, so every call goes through one place you control.',
    '<b>Build one piece new</b>, such as order lookups, behind the anti-corruption layer.',
    '<b>Shadow it</b>: send the same request to both, compare answers, and fix differences.',
    '<b>Switch that route</b> to the new piece for a small share of traffic, then all of it, with a switch to go back.',
    '<b>Repeat</b> for the next route, and retire the old system when nothing calls it.'])}
{deep('Versions, deprecations and contract tests', '<p>The customer\u2019s APIs change too. Ask how they announce breaking changes and how much notice they give, subscribe to that channel, and pin the version you call. Write contract tests: a small suite that calls their sandbox every night with the requests you depend on and checks the fields and types you read. When their change lands in the sandbox first, the test fails a week before production does. Keep one page per integration with the agreed contract, so the next engineer knows what was promised.</p>')}
{tmpl('integration contract', CONTRACT_TMPL)}
{see('golang', 'go-grpc', 'gRPC in Go', 'Typed service contracts with protocol buffers, the modern cousin of WSDL.')}
''', kw=['legacy', 'SOAP', 'WSDL', 'fixed width', 'EBCDIC', 'COMP-3', 'copybook', 'mainframe', 'strangler fig', 'contract tests', 'deprecation'])

K.lesson('recap', 'Chapter summary', f'''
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
