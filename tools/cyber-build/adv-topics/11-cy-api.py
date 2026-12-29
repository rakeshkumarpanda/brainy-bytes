# Advanced 4.4: API security. Checked against the OWASP API Security Top 10 (2023 edition), RFC 6585 (HTTP 429,
# 2012) and RFC 9110 (HTTP semantics, 2022), the OpenAPI Specification 3.1, the GraphQL specification (October 2021),
# Pen Test Partners on Peloton (May 2021), KrebsOnSecurity on the USPS Informed Visibility API (November 2018),
# Optus and Australian government statements on the September 2022 breach, T-Mobile's SEC filing of 19 January 2023,
# Twitter's August 2022 notice on the 5.4 million account API dataset, Facebook's "View As" token notices (September
# and October 2018), Egor Homakov's Rails mass assignment demonstration on GitHub (March 2012), and the US Department
# of Justice complaint on the Capital One breach (July 2019).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk, attack, safe

chapter('cy-api')
K = Kit()

K.code('bola_api', r'''
# A tiny orders API, first without and then with an owner check (all data made up)
ORDERS = {
    1001: {"owner": "mallory", "item": "2 phone cases"},
    1002: {"owner": "asha", "item": "laptop", "address": "14 Lake Rd"},
    1003: {"owner": "ravi", "item": "headphones", "address": "7 Hill St"},
}

def get_order_unsafe(caller, order_id):
    # checks only that the caller is logged in
    if caller is None:
        return 401, "log in first"
    order = ORDERS.get(order_id)
    return (200, order) if order else (404, "not found")

def get_order_safe(caller, order_id):
    if caller is None:
        return 401, "log in first"
    order = ORDERS.get(order_id)
    if order is None or order["owner"] != caller:
        # answer 404 for both cases so an attacker cannot even learn which IDs exist
        return 404, "not found"
    return 200, order

for fn in (get_order_unsafe, get_order_safe):
    print(fn.__name__)
    for oid in (1001, 1002, 1003):
        code, body = fn("mallory", oid)
        print(f"  mallory asks for {oid}: {code} {body}")
''')

K.code('token_bucket', long=True, src=r'''
# Token bucket rate limiting, the same numbers as the animation: a bot sends 10 login tries a second from 10 IPs
class TokenBucket:
    def __init__(self, capacity, refill_per_sec):
        self.capacity, self.rate, self.tokens = capacity, refill_per_sec, float(capacity)

    def refill(self, seconds):
        self.tokens = min(self.capacity, self.tokens + self.rate * seconds)

    def allow(self):
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False          # the API answers 429 Too Many Requests

def attack(mode, target=40, seconds=12, ips=10):
    if mode == "per IP":
        buckets = [TokenBucket(2, 0.5) for _ in range(ips)]
    elif mode == "per account":
        buckets = [TokenBucket(5, 0.2)]
    else:
        buckets = None
    tested = refused = 0
    for t in range(1, seconds + 1):
        if buckets and t > 1:
            for b in buckets:
                b.refill(1)
        for ip in range(ips):
            b = None if buckets is None else buckets[ip if mode == "per IP" else 0]
            if b is None or b.allow():
                tested += 1
                if tested == target:
                    return f"{mode:12s} broken in at second {t}, {refused} tries refused"
            else:
                refused += 1
    return f"{mode:12s} still out after {seconds} s: {tested} tested, {refused} refused"

for mode in ("no limit", "per IP", "per account"):
    print(attack(mode))
''')

K.code('mass_assign', r'''
# Mass assignment and excessive data exposure, and the two lists that fix them
user = {"id": 7, "name": "Ravee", "email": "r@old.example", "role": "user", "credits": 10,
        "password_hash": "$2b$12$QeX0..."}
body = {"name": "Ravi", "email": "ravi@example.com", "role": "admin", "credits": 9999}

def update_unsafe(user, body):
    user = dict(user)
    user.update(body)                     # trusts every field the client sent
    return user, user                     # and returns the whole record

WRITABLE = {"name", "email"}              # what a user may change
READABLE = {"id", "name", "email"}        # what a user may see

def update_safe(user, body):
    unknown = set(body) - WRITABLE
    user = dict(user)
    user.update({k: v for k, v in body.items() if k in WRITABLE})
    reply = {k: user[k] for k in READABLE}
    return user, reply, sorted(unknown)

stored, reply = update_unsafe(user, body)
print("unsafe stored:", {k: stored[k] for k in ("role", "credits")})
print("unsafe reply keys:", sorted(reply))
stored, reply, dropped = update_safe(user, body)
print("safe stored:  ", {k: stored[k] for k in ("role", "credits")})
print("safe reply:   ", reply)
print("ignored fields (log them, they are a sign of probing):", dropped)
''')

K.code('ssrf_guard', r'''
# A webhook API fetches a URL that the customer supplies. Refuse internal addresses (no network is used here).
import ipaddress
from urllib.parse import urlsplit

def parse_host(host):
    # also catch numeric forms such as 2852039166, which is 169.254.169.254 written as one number
    try:
        return ipaddress.ip_address(int(host)) if host.isdigit() else ipaddress.ip_address(host)
    except ValueError:
        return None

def check_webhook(url):
    parts = urlsplit(url)
    if parts.scheme != "https":
        return "refuse: https only"
    ip = parse_host(parts.hostname or "")
    if ip is None:
        return "resolve the name, then run this same check on every address it returns"
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
        return f"refuse: {ip} is an internal address"
    return "allow"

for url in ["https://hooks.example.com/in", "https://169.254.169.254/latest/meta-data/",
            "https://2852039166/", "https://127.0.0.1:8080/admin", "https://10.0.3.7/",
            "http://hooks.example.com/in", "https://93.184.215.14/hook"]:
    print(f"{url:45s} {check_webhook(url)}")
''')

K.code('api_inventory', r'''
# Find shadow and zombie APIs: compare what the documentation says with what the gateway logs show
documented = {("GET", "/v2/orders/{id}"), ("POST", "/v2/orders"), ("GET", "/v2/users/me"),
              ("PATCH", "/v2/users/me")}
retired = {("GET", "/v1/orders/{id}")}          # old version, meant to be switched off

log = ["GET /v2/orders/1001", "GET /v1/orders/1002", "GET /v1/orders/1003", "POST /v2/orders",
       "GET /v2/users/me", "GET /internal/debug/config", "GET /v2/orders/1004", "PATCH /v2/users/me"]

def to_route(line):
    method, path = line.split()
    parts = ["{id}" if p.isdigit() else p for p in path.split("/")]
    return method, "/".join(parts)

seen = {}
for line in log:
    r = to_route(line)
    seen[r] = seen.get(r, 0) + 1

for route, n in sorted(seen.items()):
    kind = "documented" if route in documented else "ZOMBIE (retired but still answering)" if route in retired else "SHADOW (nobody documented it)"
    print(f"{route[0]:6s} {route[1]:28s} {n} call{'s' if n != 1 else ' '}  {kind}")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'APIs: the doors behind every app', f'''
<h3>The hatch at the back of the kitchen</h3>
<p>A restaurant has a beautiful front. Carpet, candles, a menu with only the dishes that the cook would like to sell today. The waiter smiles and does not mention the soup, because it is burnt.</p>
<p>At the back, in the yard, there is a hatch. This is where the delivery drivers of the three apps get the food, the hotel next door rings for breakfast, and the cook&rsquo;s brother in law fetches his lunch. No carpet there. Somebody calls out an order, and something comes out. Whoever stands at the hatch can also order things that are not on the menu. &ldquo;One burnt soup, please.&rdquo; And out it comes.</p>
<p>This hatch is called an API. When you tap in an app, the app goes round to the back and calls out: &ldquo;Give me order 1001!&rdquo; The answer is a piece of text. The app then makes it pretty. The app is the carpet.</p>
{wwh('APIs are web endpoints that programs call to read and change data. Most modern apps are a thin screen on top of them.',
     'Every check that lives only in the app’s screen can be skipped, because attackers talk to the API directly. API flaws have exposed millions of records at Optus, T-Mobile, USPS and Peloton.',
     'Check who the caller is and what they may touch on every request, accept only the fields you expect, return only the fields they may see, limit how fast and how much they can ask for, and keep a list of every API you run.')}
<p>From this follows a sentence that you should write above your desk, if you ever build such things: everything that only the app prevents is not prevented. If a button is grey, then only the button is grey. Anybody can walk round the house.</p>
{scene('Around you', '<p>Open your browser’s developer tools (F12), choose the Network tab, and reload a site you use. Every row marked fetch or XHR is an API call. Click one and look at the Response tab. That raw JSON is exactly what an attacker sees, including any field the page chooses not to show you.</p>')}
<p>Do what it says there right now, it takes two minutes and changes the way you see the internet. On most pages you will find more in the answer than there is on the screen. That is the burnt soup.</p>
{table(['OWASP API Security Top 10 (2023)', 'In plain words'], [
    ['API1 Broken object level authorisation', 'Change an ID, get someone else’s data'],
    ['API2 Broken authentication', 'Weak logins, leaked keys, tokens not checked'],
    ['API3 Broken object property level authorisation', 'Set fields you should not set, see fields you should not see'],
    ['API4 Unrestricted resource consumption', 'No limits on rate, size or cost'],
    ['API5 Broken function level authorisation', 'A normal user calls an admin function'],
    ['API6 Unrestricted access to sensitive business flows', 'Bots buy all the tickets or create fake accounts'],
    ['API7 Server side request forgery', 'The API fetches a URL you choose, including internal ones'],
    ['API8 Security misconfiguration', 'Open CORS, verbose errors, missing TLS'],
    ['API9 Improper inventory management', 'Old or forgotten API versions still running'],
    ['API10 Unsafe consumption of APIs', 'Trusting data from a partner API without checking it']])}
<p>This is the list of the ten most common mistakes, from 2023, and it is still the current edition. Read only the right column. No word in it is technical. &ldquo;Change an ID, get someone else&rsquo;s data.&rdquo; &ldquo;A normal user calls an admin function.&rdquo; We are going to go through them one after another, and you will notice that almost all are a forgotten question.</p>
''', kw=['API', 'REST', 'JSON', 'HTTP methods', 'endpoint', 'OWASP API Security Top 10', 'API security', 'developer tools', 'client side checks'])

K.lesson('bola', 'Broken object level authorisation: change one number', f'''
<h3>The parcel shop and the number</h3>
<p>You collect a parcel from the shop on the corner. You say &ldquo;number 1001&rdquo;, show your identity card, the man looks at it, nods and gives you your parcel. The next day you say &ldquo;number 1002&rdquo; for fun. He looks at your card. It is a perfectly real card. He nods, and gives you somebody else&rsquo;s parcel.</p>
<p>What he checked is whether you are somebody. What he did not check is whether it is yours.</p>
<p>This is the most common serious mistake in all APIs. It is called BOLA, broken object level authorisation. In older books it says IDOR. You do not need a tool for it. You need a browser and the ability to count to 1002.</p>
{viz('cybola')}
<p>Mallory is a perfectly normal customer, with a real login. In step 2 she fetches her own order. In step 3 she changes one digit. The server checks: is the login valid? Yes. And out comes Asha&rsquo;s order, with her address. It goes on like this for four strangers.</p>
<p>Now choose &ldquo;Random looking IDs&rdquo;. The numbers are now long and wild. Counting no longer works. But watch what happens when such a number is in a shared link. The man in the shop still does not look. He just makes the numbers harder. Only with the third setting does he ask what he should have asked from the beginning.</p>
{run('bola_api')}
<p>Two functions with a difference of one line. In the first, Mallory asks for 1002 and gets a laptop and &ldquo;14 Lake Rd&rdquo;. In the second: <code>404 not found</code>. Notice that it does not say &ldquo;forbidden&rdquo;. If you say &ldquo;you may not see 1002&rdquo;, then she knows that there is a 1002. &ldquo;Never heard of it&rdquo; is the more polite and better answer.</p>
{note('Random IDs (UUIDs) are good practice because they stop counting through records, but they are not access control. IDs leak in shared links, logs, emails and other API responses.')}
{table(['Case', 'Year', 'What happened'], [
    ['USPS Informed Visibility', '2018', 'Any logged in user could query other users’ account details, about 60 million users exposed'],
    ['Peloton', '2021', 'API returned private profile data for any user ID, found by Pen Test Partners'],
    ['Optus', '2022', 'Reported to be an API with no login and sequential customer IDs, about 10 million customers affected']])}
<p>In all three cases, counting or guessing was enough. In the last one, according to reports, there was not even a login in front of it. Ten million people, a good third of Australia.</p>
{steps('Stopping BOLA and BFLA', ['On every endpoint that takes an ID, load the object, then check that its owner (or the caller’s role) allows this action.',
       'Put the check in one shared place, such as a policy function or middleware, so new endpoints cannot forget it.',
       'Deny by default: admin functions need an explicit role check, not a hidden URL.',
       'Return 404 rather than 403 if you do not want to confirm that an ID exists.',
       'Write tests with two users: user A must never read, change or delete user B’s objects.'])}
<p>The second and the fifth point belong together. If each developer has to remember the question in each function, then on some Friday one will forget. So the question goes into one place, through which everybody has to pass. And then you write a test with two people in it. Anna and Ben. Ben asks for Anna&rsquo;s things. If he ever gets anything, the build turns red. This is the cheapest and best test you can write for an API.</p>
''', kw=['BOLA', 'IDOR', 'insecure direct object reference', 'object level authorisation', 'BFLA', 'function level authorisation', 'owner check', 'UUID', 'Optus', 'Peloton', 'USPS', 'two user test'])

K.lesson('auth', 'Broken authentication: keys, tokens and logins', f'''
<h3>Three kinds of slips of paper</h3>
<p>In a hospital there are three ways to get into the store room. There is a key that hangs in the nurses&rsquo; room. Whoever has it gets in, and nobody knows afterwards who it was. There is a visitor&rsquo;s sticker with a name, valid today until six. And there is a slip from the doctor: &ldquo;This lady may fetch one box of plasters.&rdquo;</p>
<p>APIs know the same three.</p>
{table(['Credential', 'Identifies', 'Typical mistake', 'Better practice'], [
    ['API key', 'A program or customer account', 'Hard coded in an app or committed to Git', 'Keep keys on servers, scope them, rotate them, turn on secret scanning'],
    ['Session cookie', 'A browser session', 'Missing Secure, HttpOnly or SameSite flags', 'Set all three, expire idle sessions'],
    ['Bearer token (JWT or opaque)', 'A user, for a short time', 'Never expires, signature or audience not checked', 'Short lifetime, verify signature, issuer, audience and expiry'],
    ['OAuth access token', 'A user’s consent for one app', 'Scopes too wide', 'Ask for the smallest scopes, use PKCE in apps'],
    ['Mutual TLS', 'A server, by certificate', 'Certificates never rotated', 'Automate issuing and rotation']])}
<p>The first row is the key on the hook, the API key. It says &ldquo;somebody from our house&rdquo;. It does not say who, and it does not expire. That is why it is so bad when it lies around. And it lies around very often: in the app, where anybody can read it, or in the source code that somebody has uploaded publicly by mistake. There are programs that look for nothing else all day long. They usually find a fresh key within minutes.</p>
<p>The third row is the sticker, the bearer token. &ldquo;Bearer&rdquo; means: whoever is wearing it. If you lose it, somebody else is you until six o&rsquo;clock. That is why &ldquo;until six&rdquo; is so important. In 2018 a mistake at Facebook made it possible to get hold of such stickers from about 30 million accounts. No password was stolen. It was not needed.</p>
<p>And the fourth row is the slip from the doctor, OAuth. It is the best invention of the three, if you do not write &ldquo;may do everything&rdquo; on it out of convenience.</p>
{steps('An authentication checklist for an API', ['Require authentication on every endpoint by default, and mark the few public ones explicitly.',
       'Verify tokens fully: signature, expiry, issuer and audience.',
       'Keep tokens short lived and support revoking them.',
       'Rate limit login, password reset and one time code endpoints per account, not only per IP.',
       'Never put long lived secrets in mobile apps or front end code.'])}
<p>The first point is about the direction. You can lock every door and make a list of the few that should be open. Or you leave everything open and lock what you think of. With the first way you notice a mistake straight away, because somebody complains. With the second one nobody complains. Nobody rings up to say that they were able to see too much.</p>
''', kw=['broken authentication', 'API key', 'bearer token', 'JWT', 'session cookie', 'OAuth scopes', 'PKCE', 'mutual TLS', 'secret scanning', 'token expiry', 'Facebook View As', 'password reset'])

K.lesson('limits', 'Rate limits and resource consumption', f'''
<h3>The tasting stand</h3>
<p>In the supermarket there is a lady with cheese cubes. One per customer, she says, and smiles. A boy takes one, walks round the shelf, comes back with his hood up. She smiles again. The fourth time he has a hat on.</p>
<p>She counts faces with hoods. If she counted boys, he would be out after the first one.</p>
<p>Whoever leaves an API without a limit is putting the whole wheel of cheese there. A program tries out a thousand passwords while you are blinking. The answer to this is a rate limit, and the most common way to build one is a bucket. There are a few tokens in it. Each request takes one. Slowly, new ones drip in from above. If the bucket is empty: <code>429 Too Many Requests</code>, come back later.</p>
{viz('cyratelimit')}
<p>Without a limit the bot needs 4 seconds for 40 passwords. Then it is in. Now choose the limit per internet address. The bot has ten addresses, so it has ten buckets. It takes one second longer. Ten times the boy with a different hat.</p>
<p>Then the limit per account. No matter from where, all attempts at Anna&rsquo;s account take from Anna&rsquo;s bucket. After 12 seconds: 7 tried, 113 refused.</p>
{run('token_bucket')}
<p>The numbers are right next to each other. Second 4, second 5, &ldquo;still out&rdquo;. The second line is the dangerous one, because you would think that you had done something.</p>
{fxs(fx('Token bucket', 'tokens = min(capacity, tokens + rate &times; elapsed time), then spend 1 per request', 'Allows short bursts up to the capacity, then a steady rate.', key=True),
     fx('Requests allowed in time T', 'allowed &le; capacity + rate &times; T', 'Bucket 5, rate 0.2 per second, T = 12 s: at most 5 + 2.4 = 7 requests.', key=True),
     fx('Time to try a list', 'time &asymp; (list size &minus; capacity) / rate', '1,000 passwords at 0.2 per second: about 83 minutes.'))}
<p>Try the third card with a calculator. A thousand passwords at one every five seconds takes 83 minutes. That is no wall. It is a delay, and in 83 minutes an alarm should have gone off long ago. In addition comes the thing that really helps, a second factor.</p>
{table(['What to limit', 'Example', 'Why'], [
    ['Requests per account', '5 login tries, then 1 every 5 s', 'Stops guessing spread over many IPs'],
    ['Requests per IP and per API key', '100 a minute', 'Stops simple floods and scrapers'],
    ['Page size', 'limit at most 100', 'Stops "give me all 10 million users"'],
    ['Payload size', 'Body at most 1 MB', 'Stops memory exhaustion'],
    ['GraphQL depth and cost', 'Depth at most 7, cost budget per request', 'Stops nested queries and alias batching'],
    ['Paid actions', 'SMS or email sends per hour', 'Stops attackers running up your bill']])}
<p>It is not only about passwords. Read the last row. Somebody finds your function &ldquo;send code by text message&rdquo; and calls it a hundred thousand times. Nothing is stolen. You only get a bill. And in the row before last there is a language called GraphQL, in which one can pack very many questions into one request. The lady is then counting requests, while the boy has a tray with him.</p>
''', kw=['rate limiting', 'token bucket', 'leaky bucket', '429 Too Many Requests', 'Retry-After', 'credential stuffing', 'per account limit', 'resource consumption', 'pagination', 'GraphQL', 'query depth', 'alias batching', 'scraping'])

K.lesson('props', 'Mass assignment and excessive data exposure', f'''
<h3>The registration form for the sports club</h3>
<p>You are registering your son with the sports club. On the form there are fields for name and address. At the very bottom, very small, is written: &ldquo;To be filled in by the office: fee paid, coach&rdquo;. You take the pen and tick both.</p>
<p>At the counter the lady types everything that is on the sheet into the computer. Field by field. Now your six year old is a coach.</p>
<p>This is called mass assignment, and it happens because it is so convenient for the programmer: take everything that comes in, and write it into the record. One line. It works perfectly with the form that you built yourself.</p>
{viz('cymassassign')}
<p>Ravi&rsquo;s form has two fields. In step 2 he adds two more by hand, <code>role</code> and <code>credits</code>. In steps 3 and 4 name and email are copied, as they should be. In step 5 the role is copied, and in step 6 the credit. Now he is an admin with 9,999. And in step 7 comes the second mistake, in the opposite direction: the answer contains the whole record, including the stored form of his password.</p>
<p>Then choose the allow list. It contains two words. <code>name, email</code>. Everything else falls down next to it.</p>
{run('mass_assign')}
<p>Look at the last line of the output: <code>ignored fields (log them, they are a sign of probing)</code>. Nobody sends <code>role</code> by mistake. The form does not have it. So whoever does so has walked round the house. That is worth a note.</p>
<p>In 2012 a developer demonstrated exactly this at GitHub. He had reported the danger beforehand, and nobody had taken it seriously. So he entered himself into a project to which he did not belong, with one additional field. After that it was taken seriously.</p>
{versus('Trusting the body or using lists', ['', 'Copy everything', 'Allow lists and schemas'], [
    ['Incoming fields', 'Any field is saved', 'Only listed fields are saved, others ignored and logged'],
    ['Outgoing fields', 'Whole record returned', 'A response schema picks safe fields'],
    ['New database column', 'Becomes writable and visible by accident', 'Stays private until someone adds it on purpose'],
    ['Tools', 'user.update(request.body)', 'Data transfer objects, OpenAPI schemas, serializers with explicit fields']],
    'Decide on purpose which fields each role may write and read, and enforce it in code on the server, never in the app’s screen.')}
<p>The third row is the most convincing one. In a year from now somebody adds a column to the table, &ldquo;salary&rdquo; or &ldquo;health insurance number&rdquo;. With the left way it is visible to everybody on the same day, and nobody decided this. With the right way it is invisible until somebody allows it. Mistakes that happen by themselves are the worst ones. So arrange things so that by itself the right thing happens.</p>
''', kw=['mass assignment', 'auto binding', 'excessive data exposure', 'object property level authorisation', 'allow list', 'response schema', 'DTO', 'serializer', 'Rails 2012', 'Twitter 2022', 'OpenAPI'])

K.lesson('consume', 'Webhooks, SSRF and trusting other APIs', f'''
<h3>The errand boy</h3>
<p>A company has an errand boy. He is reliable and does not ask questions. Any customer may give him a slip: &ldquo;Please fetch this and bring it to me.&rdquo; Usually it says &ldquo;a picture from the photographer&rdquo;.</p>
<p>One day it says: &ldquo;The folder from the second drawer in your boss&rsquo;s office.&rdquo; The customer would never get in there himself. But the errand boy belongs to the house. He has a key. He goes, fetches it, and brings it out politely.</p>
<p>This is SSRF. Many APIs fetch something from an address that a customer types in. A profile picture. A document. And the server that fetches it is standing inside, behind all the walls. If somebody types in an address that exists only in there, then it goes there.</p>
{run('ssrf_guard')}
<p>Seven slips, one of which is unconditionally allowed. The address <code>169.254.169.254</code> is the drawer. It exists in many clouds, and temporary keys are in it. In the third line there is the same address again, written as one single large number. Whoever looks only for the dots does not see it. In 2019 it was a combination like this that led to the data of 106 million customers of an American bank.</p>
<p>And the first line has the best answer, because it does not say &ldquo;yes&rdquo; but: first look where this name leads, and then check that. A name can lead anywhere. Even to a different place on the second look than on the first.</p>
{steps('Safe outbound calls', ['Allow only https and, where possible, a fixed list of destination hosts.',
       'Resolve the host name and check every address it returns against private, loopback and link local ranges.',
       'Connect to the address you checked, so a second DNS answer cannot switch it (DNS rebinding).',
       'Turn off automatic redirects, or check each new location again.',
       'Use IMDSv2 in the cloud, and run the fetcher with no access to internal networks.',
       'Treat partner API responses as untrusted: validate their schema, set timeouts and size limits.'])}
<h3>And in the other direction</h3>
<p>Now you are the one who gets something delivered. Your shop asks a partner for the weather, the exchange rate, the shipping costs. You know the partner, it is a serious company. So you take what comes.</p>
<p>Until one day it comes from somebody else, or contains a mistake. An exchange rate of 0 perhaps. If your shop then sells everything for nothing, it is no comfort that the partner was serious. Check what comes from friends in the same way as what comes from strangers. Friends also have bad days.</p>
''', kw=['SSRF', 'server side request forgery', 'webhook', 'metadata service', '169.254.169.254', 'IMDSv2', 'Capital One 2019', 'DNS rebinding', 'redirects', 'unsafe consumption of APIs', 'third party API'])

K.lesson('inventory', 'Misconfiguration, forgotten APIs and business flows', f'''
<h3>The key under the third flower pot</h3>
<p>When you moved into the house, the previous owner gave you two keys. In the third summer you lift a flower pot and there is one lying underneath. You think: how many are there? And who knows about it?</p>
<p>In companies the flower pots are old versions. Version 2 of the API has been running for two years, with all the checks. Version 1 should have been switched off. But there was this one large customer. So it has been left on, &ldquo;just for a short while&rdquo;.</p>
{run('api_inventory')}
<p>The program compares two lists: what is written in the documentation, and what was really called. Four lines agree. One is a zombie, declared dead and still answering. One is a shadow, <code>/internal/debug/config</code>, about which nobody ever wrote anything down. Exactly one call. By whom?</p>
<p>That is the exciting question. Because somebody who comes to an address that is not written down anywhere has either built it or has been looking for it.</p>
{table(['Problem', 'Sign', 'Fix'], [
    ['Zombie API', 'Old version still answering', 'Switch it off on a set date, block it at the gateway'],
    ['Shadow API', 'Calls to paths not in the documentation', 'Generate an inventory from gateway logs and OpenAPI files'],
    ['Open CORS', 'Access-Control-Allow-Origin copies any origin with credentials allowed', 'Allow a fixed list of origins'],
    ['Verbose errors', 'Stack traces in responses', 'Generic errors to clients, details in server logs'],
    ['Business flow abuse', 'Thousands of sign ups or purchases from fresh accounts', 'Bot detection, per user limits, delays, human checks'],
    ['Slow detection', 'Abuse unnoticed for weeks', 'Alerts on unusual volume per token and per endpoint']])}
<p>The row &ldquo;Business flow abuse&rdquo; is the odd one out. There each individual request is perfectly all right. Buying a ticket is allowed. Only that somebody buys four thousand in eleven seconds. No check of a single request will find this. You have to take a step back and look at the pattern.</p>
<p>And in the last row there is the reason why this lesson exists. At the beginning of 2023 T-Mobile reported that somebody had fetched the data of around 37 million accounts through a single API. It had been going on for about six weeks. It was not hidden. It was only that nobody had been looking.</p>
''', kw=['improper inventory management', 'zombie API', 'shadow API', 'API versioning', 'CORS', 'security misconfiguration', 'verbose errors', 'business flow', 'bots', 'scalping', 'T-Mobile 2023', 'API gateway'])

K.lesson('defend', 'Building and testing secure APIs', f'''
<h3>The inspection of the lift</h3>
<p>A lift is not safe because somebody rides along and looks after it. It is safe because it was calculated beforehand, because it has a brake that works without electricity, and because somebody comes every year with a list and signs. The passengers think of none of this. That is how it should be.</p>
{steps('A secure API life cycle', ['Design: write the OpenAPI contract with authentication, roles and schemas for each endpoint.',
       'Build: one shared authorisation layer, allow lists for input, response schemas for output.',
       'Protect: gateway with token checks, rate limits per account and per key, size limits.',
       'Test: two user authorisation tests, schema tests and fuzzing in CI.',
       'Run: inventory from logs, alerts on unusual volume, switch off old versions on schedule.',
       'Learn: bug bounty or disclosure programme, and fix every class of bug, not just the one report.'])}
<p>The first step is a piece of paper, usually an OpenAPI file. It says which hatches there are, who may call out at which one, and what may come out. That sounds like bureaucracy. But without it nobody can answer the question from the last lesson, whether something is missing or superfluous.</p>
<p>In the third step a gateway stands in front of everything, one single entrance at which slips are checked and requests are counted. That is good, and it leads to a dangerous thought: &ldquo;Then the services behind it do not have to check anything any more.&rdquo; They do. The gateway knows that you are Ben. That parcel 1002 belongs to Anna is only known by the one who has the parcels.</p>
<p>And the last step is the difference between a repair and an improvement. Somebody reports that you can read other people&rsquo;s invoices. You can fix the invoice. Or you can ask: where else did we forget the same question? The first one takes an hour. The second one a week, and after that you are not going to be rung up at night because of the delivery notes.</p>
{safe('Only test APIs you own or are explicitly allowed to test, for example through a bug bounty programme’s published scope. Changing IDs to read other people’s data on a live service is unauthorised access even when the API makes it easy. Practise on deliberately vulnerable labs such as OWASP crAPI or OWASP Juice Shop running on your own computer.')}
<p>The box is meant seriously. Changing 1001 to 1002 is so easy that it does not feel like breaking in. In front of a court it does. If you notice something like this by chance, then stop, do not collect any evidence with other people&rsquo;s data, and report it.</p>
''', kw=['OpenAPI', 'API gateway', 'schema validation', 'authorisation tests', 'fuzzing', 'API scanner', 'CI', 'bug bounty', 'crAPI', 'Juice Shop', 'monitoring', 'secure design'])

K.lesson('levels', 'From beginner to expert', f'''
<p>A child can learn it with the shop on the corner. &ldquo;He checked who you are. What did he forget?&rdquo; After that they know more than some companies.</p>
{ladder(
    '<p>Apps are screens on top of APIs. Anyone can call an API directly, so the server must check who you are and what you may see on every request.</p>',
    '<p>OWASP API Top 10, BOLA and BFLA with owner checks, token buckets and 429, mass assignment and response schemas, SSRF guards for webhooks, zombie and shadow APIs.</p>',
    '<p>Design OpenAPI contracts with security, run gateways and per account limits, write two user authorisation tests, monitor per token behaviour and run disclosure programmes.</p>',
    '<p>Build policy engines for fine grained authorisation, research GraphQL and gRPC attack classes, detect business flow abuse with behaviour models, and lead API security programmes.</p>')}
{grow('Spot API calls in your browser and know what they reveal.',
      'Fix the common API bugs in your own code.',
      'Design, test and monitor secure APIs for a team.')}
''', kw=['beginner', 'expert', 'API security career'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the ferry tickets of Korčula</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the island of Korčula in Croatia, Ivana and her brother Luka run a small company that sells tickets for the boats to the neighbouring islands. For eleven years there was a kiosk. Now there is an app, and Luka built it himself in two winters.</p>
<p>In June a retired teacher from Norway, Solveig, writes to them. She does not want anything. She was only looking at her ticket in the browser and had noticed that there was a 4417 at the end of the address. And because she had taught mathematics for forty years, she had wondered what a 4418 would be. &ldquo;It is a family of five from Lyon,&rdquo; she writes. &ldquo;They are travelling on Thursday. I closed it straight away. I thought you would like to know.&rdquo;</p>
<p>Luka goes red. He sits down in the evening, and by midnight 4418 is fixed. He wants to go to bed. Ivana is still sitting there with a glass of wine and asks: &ldquo;And the invoices?&rdquo;</p>
<p>The invoices as well. And the bookings of the travel agencies. And the function with which one can cancel a trip. Luka had written &ldquo;logged in?&rdquo; everywhere. He had never written &ldquo;yours?&rdquo; anywhere. They count together. Nineteen places.</p>
<p>He does not repair nineteen places. He builds one, through which everything has to go, and it takes until Sunday. Then he writes a test. The two customers in it are called Solveig and Lyon. &ldquo;Lyon asks for Solveig&rsquo;s ticket.&rdquo; Red. Red. Red. Green. When all nineteen are green, he goes swimming.</p>
<p>In August somebody tries to log into the account of a travel agency, forty times a second, from ever different countries. After the fifth attempt the account answers only every few seconds. Ivana gets a message on her phone, right in the middle of a queue of people. She rings the agency. They have used the same password there since the kiosk.</p>
<p>And then in September Luka finds the old test address. <code>/v0/</code>. He had completely forgotten it. It is from the first winter, without any login at all, and it was still answering. He looks in the log. Nobody had ever called it. He sits there for a while. Then he switches it off and writes a list with everything that is switched on. It hangs in the kiosk, next to the timetable.</p>
<p>Solveig gets a ticket for all the lines, for life. She has to show it on the boat. It has the number 1.</p>
<h3>A wrong belief: &ldquo;Nobody knows this address&rdquo;</h3>
<p>It is in the app. It is in the browser history. It is in the logs of three companies in between. It is in a screenshot that somebody posted when they had a question. And if it is in none of these places, then somebody guesses it, because all the others are called <code>/api/v2/</code> too, and before 2 comes 1.</p>
<p>An address is not a secret. It is a place. What you find when you get there must be decided by a door, and not by the fact that the place is out of the way.</p>
<h3>What you should take with you</h3>
<ul><li>The app is the carpet. The hatch is at the back.</li><li>&ldquo;Who are you?&rdquo; and &ldquo;Is this yours?&rdquo; are two questions. You need both, every time.</li><li>Long numbers are not a lock.</li><li>Count the boy and not the hat.</li><li>Write down what may come in and what may go out. Everything else falls away.</li><li>An errand boy with a key needs a list of the places where he may go.</li><li>Keep a list of what is switched on, and compare it with what is being called.</li><li>Test with two people. Ben must never see Anna&rsquo;s things.</li></ul>
<p>Something for today: open the developer tools on a page where you have an account, look at an answer from the server, and find a field that is not visible on the page. Only look at your own data. And then ask yourself why they are sending it to you.</p>
{recap([
    '<b>APIs</b>: the real doors behind apps. Client side checks can always be skipped. OWASP API Security Top 10, 2023.',
    '<b>BOLA and BFLA</b>: check the object’s owner and the caller’s role on every request. Random IDs help but are not access control. USPS 2018, Peloton 2021, Optus 2022.',
    '<b>Authentication</b>: keys stay on servers, tokens short lived and fully verified, login and reset rate limited per account.',
    '<b>Limits</b>: token bucket, allowed &le; capacity + rate &times; T, 429 with Retry-After. Limit per account, page size, payload size and GraphQL cost.',
    '<b>Properties</b>: allow lists in, response schemas out. Mass assignment (Rails 2012), excessive data exposure (Twitter 2022).',
    '<b>Outbound</b>: SSRF guards on webhooks, block internal ranges, IMDSv2. Capital One 2019. Treat partner APIs as untrusted.',
    '<b>Operations</b>: inventory from logs, switch off zombie versions, strict CORS, generic errors, watch per token volume. T-Mobile 2023.'],
    'Advanced 5.1: certification revision, which ties every chapter of this subject to the exams you may sit.')}
{files('Three tasks: an owner check for orders, a token bucket limiter, and an allow list for writable fields.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why can an attacker skip checks that exist only in an app’s screen?', ['They cannot', 'They can send requests straight to the API without the app', 'Apps are encrypted', 'Screens run on the server'], 1, 'Talk to the door directly.', 'Every check must run on the server.')
K.quiz('e', 'A logged in user changes /orders/1001 to /orders/1002 and sees a stranger’s order. What is this bug called?', ['XSS', 'Broken object level authorisation (BOLA)', 'SQL injection', 'Phishing'], 1, 'API1.', 'The server checked the login but not the owner.')
K.quiz('e', 'Which HTTP status code means Too Many Requests?', ['200', '404', '429', '500'], 2, 'RFC 6585.', '429, often with a Retry-After header.')
K.quiz('e', 'Where should an API key for a paid service never be stored?', ['On the server', 'Inside a mobile app or public code', 'In a secrets manager', 'In an environment variable on the server'], 1, 'Anyone can unpack an app.', 'Keys in apps and public repositories are found quickly.')
K.quiz('m', 'Why are random UUIDs not enough to stop BOLA?', ['They are too long', 'IDs leak through links, logs and other responses, and the owner is still not checked', 'They are guessable', 'They break databases'], 1, 'Hiding is not checking.', 'Access control means checking ownership.')
K.quiz('m', 'A normal user sends DELETE /api/users/42 and it works. Which OWASP API risk is this?', ['API1 BOLA', 'API5 Broken function level authorisation', 'API4 Resource consumption', 'API9 Inventory'], 1, 'An admin function.', 'The role was not checked for the action.')
K.quiz('m', 'What is mass assignment?', ['Sending many requests', 'Copying every field from the request body into a record, including ones the user should not set', 'Assigning IDs in bulk', 'A kind of DDoS'], 1, 'user.update(body).', 'Use an allow list of writable fields.')
K.quiz('m', 'Why does a per IP rate limit fail against credential stuffing?', ['IPs are slow', 'Bots spread guesses over many IP addresses', 'It is too strict', 'It blocks real users only'], 1, 'Many buckets.', 'Count per account as well.')
K.quiz('m', 'What is a zombie API?', ['An API with no users', 'An old version that was meant to be retired but still answers', 'A fast API', 'A GraphQL API'], 1, 'v1 still running.', 'It often lacks newer checks.')
K.quiz('h', 'Why might an API return 404 instead of 403 for another user’s order?', ['404 is faster', 'So an attacker cannot learn which IDs exist', 'Browsers require it', '403 is deprecated'], 1, 'Do not confirm existence.', 'Both refuse, but 404 reveals less.')
K.quiz('h', 'A webhook API is asked to fetch https://2852039166/. What is the risk?', ['None, it is a number', 'It is 169.254.169.254 written as one integer, the cloud metadata service', 'It is a public site', 'It is a phone number'], 1, 'Convert to dotted form.', 'Guards must normalise addresses before checking.')
K.quiz('h', 'How can GraphQL aliases defeat a simple rate limit?', ['They cannot', 'One HTTP request can carry hundreds of login mutations under different aliases', 'They encrypt requests', 'They hide the IP'], 1, 'Many operations, one request.', 'Limit by operation cost, not only by request count.')
K.quiz('h', 'Which CORS setting is dangerous for an API that uses cookies?', ['A fixed list of origins', 'Copying any Origin header into Access-Control-Allow-Origin with credentials allowed', 'No CORS headers', 'Allowing GET only'], 1, 'Any site, with your cookies.', 'Then any website can read the user’s data.')
K.quiz('x', 'In the style of a CMU 18-631 question: a token bucket has capacity 5 and refills 0.2 tokens per second. Maximum requests accepted in 12 seconds from a full start?', ['5', '7', '12', '17'], 1, 'Capacity + rate &times; T.', '5 + 0.2 &times; 12 = 7.4, so 7 whole requests.')
K.quiz('x', 'In the style of an IIT Bombay web security exam: which pair of controls closes OWASP API3?', ['TLS and HSTS', 'An allow list for writable fields and a response schema for readable fields', 'A WAF and a CDN', 'Rate limits and CAPTCHAs'], 1, 'Properties in and out.', 'API3 covers both mass assignment and excessive exposure.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A bot tries 10 passwords a second with no limit. How many seconds to reach password 40?', '4', '40 / 10.', ['10 tries every second.', '40 / 10.', eq('4 s')], check=40 / 10)
K.calc('e', 'Bucket capacity 5, refill 0.2 per second. Most requests allowed in 12 s, as a decimal bound?', '7.4', 'capacity + rate &times; T.', ['0.2 &times; 12 = 2.4.', '5 + 2.4.', eq('7.4, so 7 whole requests')], check=5 + 0.2 * 12)
K.calc('e', 'Order IDs run from 1001 to 1500. How many requests to try every one?', '500', 'Count the range.', ['1500 &minus; 1001 + 1.', 'Inclusive count.', eq('500')], check=1500 - 1001 + 1)
K.calc('m', 'At 0.2 allowed tries per second after a bucket of 5, how many minutes to test 1,000 passwords? Round to 1 decimal.', '82.9', '(1000 &minus; 5) / 0.2 seconds.', ['995 / 0.2 = 4,975 s.', '/ 60.', eq('&asymp; 82.9 minutes')], check=round((1000 - 5) / 0.2 / 60, 1))
K.calc('m', 'A per IP bucket starts with 2 tokens and gains 0.5 at each of seconds 2 to 12. Total tokens one IP receives?', '7.5', '2 + 0.5 &times; 11.', ['11 refills of 0.5 = 5.5.', '2 + 5.5.', eq('7.5, so 7 whole tries per IP and 70 across 10 IPs')], check=2 + 0.5 * 11)
K.calc('m', 'A UUID version 4 has 122 random bits. Roughly how many guesses on average to hit one specific ID? Give the power of 2.', '121', 'Half the space.', ['Space = 2<sup>122</sup>.', 'Average = half = 2<sup>121</sup>.', eq('2<sup>121</sup>')], check=121)
K.calc('m', '169.254.169.254 as one 32 bit integer?', '2852039166', '169 &times; 2<sup>24</sup> + 254 &times; 2<sup>16</sup> + 169 &times; 2<sup>8</sup> + 254.', ['169 &times; 16,777,216 = 2,835,349,504.', '+ 254 &times; 65,536 + 169 &times; 256 + 254.', eq('2,852,039,166')], check=169 * 2**24 + 254 * 2**16 + 169 * 2**8 + 254)
K.calc('h', 'T-Mobile 2023: about 37 million accounts over about 42 days. Average accounts pulled per hour? Round to the nearest thousand.', '37000', '37,000,000 / (42 &times; 24).', ['42 &times; 24 = 1,008 hours.', '37,000,000 / 1,008 &asymp; 36,706.', eq('&asymp; 37,000 per hour')], check=round(37e6 / (42 * 24), -3))
K.calc('h', 'A GraphQL query nests friends 5 levels deep and each user has 20 friends. How many user objects at the deepest level?', '3200000', '20<sup>5</sup>.', ['20 &times; 20 = 400, 8,000, 160,000.', '&times; 20.', eq('3,200,000')], check=20 ** 5)
K.calc('h', 'An API gets 12 requests per second for 1 hour from one token, against a usual 0.5. How many times the usual volume?', '24', '12 / 0.5.', ['Ratio of rates.', '12 / 0.5.', eq('24 times')], check=12 / 0.5)
K.calc('x', 'An anomaly detector flags 95% of abusive tokens and 1% of normal ones. 1 token in 500 is abusive. P(abusive | flagged)? Round to 3 decimals.', '0.16', 'Bayes.', ['P(flag) = 0.002 &times; 0.95 + 0.998 &times; 0.01 = 0.01188.', '0.0019 / 0.01188.', eq('&asymp; 0.160')], check=round(0.002 * 0.95 / (0.002 * 0.95 + 0.998 * 0.01), 3))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('owner_check', 'e', 'Add an owner check',
         '<p>orders maps an order id to a dict with an "owner" key. Write <code>get_order(orders, caller, oid)</code> that returns <code>(200, order)</code> when the order exists and belongs to caller, and <code>(404, None)</code> otherwise, including when it belongs to someone else.</p>',
         '''
def get_order(orders, caller, oid):
    # your code here
    pass
''', [('get_order({1: {"owner": "a"}, 2: {"owner": "b"}}, "a", 1)', (200, {'owner': 'a'})),
      ('get_order({1: {"owner": "a"}, 2: {"owner": "b"}}, "a", 2)', (404, None)),
      ('get_order({}, "a", 9)', (404, None))],
         '''
def get_order(orders, caller, oid):
    order = orders.get(oid)
    if order is None or order["owner"] != caller:
        return 404, None
    return 200, order
''', 'Look up the order with .get, then compare its owner with caller.', '<p>Returning the same answer for "missing" and "not yours" stops attackers from mapping which IDs exist. The second test is the two user test every API should have.</p>')
K.assign('bucket', 'm', 'A token bucket limiter',
         '<p>Write <code>run_bucket(capacity, rate, times)</code>. The bucket starts full. times is a sorted list of request times in seconds. Before each request, add rate &times; (time since the last request) tokens, capped at capacity. If at least 1 token is left, spend it and record True, else record False. Return the list of results.</p>',
         '''
def run_bucket(capacity, rate, times):
    # your code here
    pass
''', [('run_bucket(2, 1.0, [0, 0, 0, 1, 1])', [True, True, False, True, False]),
      ('run_bucket(1, 0.5, [0, 1, 2, 3, 4])', [True, False, True, False, True]),
      ('run_bucket(3, 0, [])', [])],
         '''
def run_bucket(capacity, rate, times):
    tokens, last, out = float(capacity), None, []
    for t in times:
        if last is not None:
            tokens = min(capacity, tokens + rate * (t - last))
        last = t
        if tokens >= 1:
            tokens -= 1
            out.append(True)
        else:
            out.append(False)
    return out
''', 'Keep tokens and the last time. Refill by rate times the gap, cap it, then spend one if you can.', '<p>Real gateways keep one bucket per key in a fast store such as Redis, keyed by account, API key and IP, and answer 429 with a Retry-After header when a request is refused.</p>')
K.assign('allow_fields', 'h', 'Allow list for writable fields',
         '<p>Write <code>apply_patch(record, body, writable)</code> that returns a pair <code>(new_record, ignored)</code>. new_record is a copy of record with only the keys in writable updated from body. ignored is the sorted list of body keys that were not writable. Do not change record itself.</p>',
         '''
def apply_patch(record, body, writable):
    # your code here
    pass
''', [('apply_patch({"name": "a", "role": "user"}, {"name": "b", "role": "admin"}, {"name"})', ({'name': 'b', 'role': 'user'}, ['role'])),
      ('apply_patch({"x": 1}, {}, {"x"})', ({'x': 1}, [])),
      ('apply_patch({"e": "o"}, {"e": "n", "credits": 9, "admin": True}, {"e"})', ({'e': 'n'}, ['admin', 'credits']))],
         '''
def apply_patch(record, body, writable):
    new = dict(record)
    ignored = []
    for k, v in body.items():
        if k in writable:
            new[k] = v
        else:
            ignored.append(k)
    return new, sorted(ignored)
''', 'Copy with dict(record), loop over body, and split keys into written and ignored.', '<p>Logging the ignored keys is useful: a real user’s app never sends "role", so seeing it means someone is probing your API.</p>')

K.must('APIs', 'Web endpoints that apps call, usually JSON over HTTPS. Client side checks can be skipped. OWASP API Security Top 10 (2023): API1 BOLA to API10 unsafe consumption.')
K.must('BOLA and BFLA', 'Check object owner and caller role on every request. UUIDs are not access control. Return 404 for not yours. Two user tests. USPS 2018, Peloton 2021, Optus 2022.')
K.must('Authentication', 'Keys on servers only, scoped and rotated. Tokens short lived, verify signature, issuer, audience, expiry. Rate limit login and reset per account. Facebook 2018 token theft.')
K.must('Rate limits', 'Token bucket: allowed &le; capacity + rate &times; T. 429 Too Many Requests (RFC 6585) with Retry-After. Per account, per key, per IP. Page, payload and GraphQL cost limits.')
K.must('API3 properties', 'Mass assignment: allow list of writable fields. Excessive data exposure: response schema. Rails 2012, Twitter 2022 (5.4 million).')
K.must('Outbound and SSRF', 'Webhooks fetch user URLs. Block private, loopback, link local (169.254.169.254, also 2852039166). Check resolved IPs, no blind redirects, IMDSv2. Capital One 2019 (about 106 million).')
K.must('Operations', 'Inventory from logs and OpenAPI, retire zombie and shadow APIs, fixed CORS origins, generic errors, alerts per token. T-Mobile 2023 (about 37 million). Test only what you own.')

T = K.topic(
    slug='cy-api', topic='cy-api', step=(4, 'Beyond the web', 'cy-a4', 'Security for people, phones, connected devices, industrial systems and the APIs that link them.', 'Advanced'),
    title='API security: BOLA, rate limits, mass assignment and the OWASP API Top 10', short='API security', badge='4.4', minutes=80,
    lead='How the APIs behind every app are attacked and protected: changing one ID to read someone else’s data, weak keys and tokens, rate limits with token buckets, mass assignment and excessive data exposure, SSRF through webhooks, forgotten API versions, and how to build and test APIs safely.',
    desc='API security, OWASP API Security Top 10, BOLA, IDOR, broken object level authorisation, BFLA, broken authentication, API key, bearer token, JWT, rate limiting, token bucket, 429, credential stuffing, GraphQL, mass assignment, excessive data exposure, response schema, SSRF, webhook, metadata service, zombie API, shadow API, CORS, API gateway, OpenAPI, Optus, Peloton, USPS, T-Mobile, Capital One, Twitter',
    summary='The OWASP API Top 10, BOLA and BFLA with owner checks, API authentication, token bucket rate limits, mass assignment and response schemas, SSRF in webhooks, API inventory and misconfiguration, and a secure API life cycle.',
    keywords=['API', 'BOLA', 'IDOR', 'rate limit', 'token bucket', 'mass assignment', 'SSRF', 'GraphQL', 'OpenAPI', 'OWASP API Top 10'],
    recap='<p>Check the owner on every request, allow only the fields you expect in and out, limit per account as well as per IP, guard every outbound fetch, and keep a list of every API you run.</p>',
    added='2026-11-22')
