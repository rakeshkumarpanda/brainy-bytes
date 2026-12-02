# Web 3.3: WAF and application monitoring. Checked against the OWASP Core Rule Set (CRS) documentation on anomaly
# scoring, paranoia levels, rule exclusions and the default inbound threshold of 5, the coreruleset
# modsecurity-crs-docker README (image owasp/modsecurity-crs, BACKEND and related environment variables), OWASP's
# stewardship of ModSecurity from 2024, OWASP Coraza, the OWASP API Security Top 10 2023, the Nginx limit_req
# documentation, the Google SRE book chapter on monitoring (the four golden signals: latency, traffic, errors,
# saturation), and the general token bucket rate limiting algorithm.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-waf')
K = Kit()

K.code('anomaly', r'''
# A simplified model of WAF anomaly scoring with paranoia levels (rule names are made up groups, not real rule ids)
RULES = [  # (name, paranoia level where it starts, points, test)
    ("HTML tag in a field",          1, 5, lambda v: "<" in v and ">" in v),
    ("Quote character in a field",   2, 3, lambda v: "'" in v),
    ("Many special characters",      3, 2, lambda v: sum(not ch.isalnum() and ch != " " for ch in v) >= 2),
    ("Very long value",              1, 3, lambda v: len(v) > 200),
]
LIMIT = 5

def score(value, paranoia):
    total, hits = 0, []
    for name, level, pts, test in RULES:
        if paranoia >= level and test(value):
            total += pts; hits.append(name)
    return total, hits

for value in ["garden chairs", "O'Brien-Smith", "Fish <b>and</b> chips"]:
    for pl in (1, 2, 3):
        s, hits = score(value, pl)
        print(f"{value!r:24} PL{pl}: score {s} {'BLOCK' if s >= LIMIT else 'pass ':5} {hits}")
''')

K.code('exclusion', r'''
# Tuning: a narrow exclusion turns one rule off for one field on one path, instead of lowering protection everywhere
RULES = {"quote": 3, "special": 2}
EXCLUSIONS = {("/signup", "name"): {"quote"}}       # names like O'Brien are normal on this form

def score(path, field, matched_rules):
    skip = EXCLUSIONS.get((path, field), set())
    return sum(RULES[r] for r in matched_rules if r not in skip)

print("signup name O'Brien-Smith :", score("/signup", "name", ["quote", "special"]), "(was 5)")
print("search q O'Brien          :", score("/search", "q", ["quote", "special"]), "(no exclusion here)")
''')

K.code('bucket', r'''
# Token bucket rate limiting: steady refills, short bursts allowed, floods refused
class Bucket:
    def __init__(self, rate_per_s, burst):
        self.rate, self.cap, self.tokens, self.t = rate_per_s, burst, burst, 0.0
    def allow(self, now):
        self.tokens = min(self.cap, self.tokens + (now - self.t) * self.rate)
        self.t = now
        if self.tokens >= 1:
            self.tokens -= 1; return True
        return False

b = Bucket(rate_per_s=2, burst=5)
times = [0, 0, 0, 0, 0, 0, 0, 0.5, 1.0, 1.0, 1.0, 3.0]
print(" ".join(f"{t}:{'ok' if b.allow(t) else 'no'}" for t in times))
print("A real user rarely hits the limit. A script sending hundreds a second is slowed to 2 per second.")
''')

K.code('golden', r'''
# Watch the four golden signals and flag an error rate spike (made up minute by minute numbers)
from statistics import mean, pstdev

minutes = [  # (requests, errors_5xx, p95_latency_ms)
    (1200, 6, 180), (1180, 5, 175), (1250, 7, 190), (1220, 6, 185), (1210, 4, 182),
    (1190, 6, 178), (1230, 5, 188), (1240, 71, 640),
]
rates = [e / r for r, e, _ in minutes]
base, spread = mean(rates[:-1]), pstdev(rates[:-1])
now = rates[-1]
z = (now - base) / spread if spread else 0
print(f"normal 5xx rate {base:.2%}, now {now:.2%}, z = {z:.1f}")
print("ALERT: error spike with slower responses, check WAF and app logs together" if z > 4 else "normal")
''')

K.code('waf_summary', r'''
# Summarise a day of WAF events for review (made up events)
from collections import Counter

events = [  # (rule_group, path, client, action)
    ("quote", "/signup", "c1", "log"), ("quote", "/signup", "c2", "log"), ("quote", "/signup", "c3", "log"),
    ("html_tag", "/comment", "c4", "log"), ("sql_pattern", "/search", "c9", "log"),
    ("sql_pattern", "/search", "c9", "log"), ("sql_pattern", "/products", "c9", "log"),
]
by_rule_path = Counter((r, p) for r, p, _, _ in events)
by_client = Counter(c for _, _, c, _ in events)
print("Rule and path pairs (many different clients on one pair often means a false positive):")
for (r, p), n in by_rule_path.most_common():
    clients = {c for rr, pp, c, _ in events if (rr, pp) == (r, p)}
    print(f"  {r:12} {p:10} x{n}  from {len(clients)} clients")
print("Clients hitting many rules (one client, many hits, many paths often means probing):")
for c, n in by_client.most_common(2):
    print(f"  {c}: {n} events")
''')

NGINX = '''# Nginx: limit requests per client address on the sign in path
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;

server {
  location /login {
    limit_req zone=login burst=3 nodelay;
    limit_req_status 429;
    proxy_pass http://app:3000;
  }
}'''

EXCL = '''# CRS rule exclusion example (ModSecurity syntax): stop one rule from checking one field on one path.
# Find the real rule id in your own WAF log first. 942100 here is only a placeholder number.
SecRule REQUEST_FILENAME "@streq /signup" \\
    "id:1001,phase:1,pass,nolog,ctl:ruleRemoveTargetById=942100;ARGS:name"'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why a WAF, and what it can and cannot do', f'''
{talk('A web application firewall, or WAF, sits in front of a website and looks at each web request before the application sees it. It compares requests with rules that describe common attack patterns, and it can log or block matches. Good WAFs buy time. When a new flaw is announced in software you run, a WAF rule can block the known pattern within hours, while the real fix is tested, which is called virtual patching. A WAF also gives defenders a stream of evidence about who is probing what. But a WAF cannot understand your business rules, cannot see access control mistakes such as one customer reading another’s order, and can be bypassed by new tricks. Think of it as one layer. The code fixes from the earlier chapters remain the real protection.')}
{risk('Without a WAF, rate limits and monitoring, a newly announced flaw stays exposed until the code is fixed, floods and automated probing go unchecked, and attacks are noticed late or not at all.')}
{wwh('A WAF inspects web requests and blocks or logs known attack patterns. Application monitoring watches health and security signals in production.',
     'They buy time when new flaws appear, slow automated abuse, and show defenders what is happening right now.',
     'Run the OWASP Core Rule Set in detection only mode, tune false positives, then block, add rate limits, and watch errors, latency and WAF events together.')}
{versus('Where protection lives', ['', 'Secure code', 'WAF', 'Monitoring'], [
    ['Stops known attack patterns', 'Yes, at the source', 'Yes, at the edge', 'No, it notices'],
    ['Understands business rules', 'Yes', 'No', 'Partly, through metrics'],
    ['Protects before a fix exists', 'No', 'Yes, virtual patching', 'No'],
    ['Shows what attackers try', 'No', 'Yes', 'Yes']],
    'All three together. None replaces the others.')}
''', kw=['WAF', 'web application firewall', 'virtual patching', 'defence in depth', 'monitoring', 'false positive', 'limitations of WAF'])

K.lesson('crs', 'The OWASP Core Rule Set: scoring and paranoia levels', f'''
{talk('The OWASP Core Rule Set, CRS, is a free set of WAF rules used by ModSecurity, Coraza and many commercial WAFs. It works by anomaly scoring. Each rule that matches adds points to the request, more for serious patterns and fewer for small hints, and only when the total reaches a threshold, 5 by default for incoming requests, is the request treated as an attack. Paranoia levels decide how many rules run. Level 1 is the default and has very few false alarms. Levels 2 to 4 add stricter rules that catch more but also flag more normal traffic. The animation uses a simplified model of this. Notice how a perfectly ordinary name with an apostrophe can be blocked at a strict level, which is why tuning matters.')}
{viz('ehwaf')}
{run('anomaly')}
{table(['Paranoia level', 'What it means', 'Who uses it'], [
    ['1 (default)', 'Core rules, very few false positives', 'Almost every site, as the starting point'],
    ['2', 'Extra rules, some tuning needed', 'Sites with personal or payment data'],
    ['3', 'Strict, a lot of tuning needed', 'High security sites with dedicated staff'],
    ['4', 'Extremely strict', 'Very high security, heavy tuning']])}
''', kw=['OWASP Core Rule Set', 'CRS', 'anomaly scoring', 'inbound threshold', 'paranoia level', 'ModSecurity', 'Coraza', 'false positives'])

K.lesson('tune', 'Rolling out and tuning a WAF', f'''
{talk('Turning on blocking on day one usually blocks real customers. The safe path is gradual. Start in detection only mode, where the WAF logs what it would block. Review the logs: when one rule fires for many different customers on the same field, it is almost always a false positive. Fix it with a narrow exclusion, which switches off one rule for one field on one path, rather than lowering protection for the whole site. When the logs are quiet, switch to blocking, and keep watching. When a new flaw in your software is announced, add a temporary virtual patch rule and remove it when the code is fixed.')}
{run('exclusion')}
{run('waf_summary')}
{show('a narrow rule exclusion (ModSecurity syntax)', EXCL, {1: 'Narrow on purpose: one rule, one field, one path.', 3: 'Only for this path.', 4: 'Removes one rule from checking only the name field.'}, 'text')}
{steps('WAF rollout plan', ['Deploy the CRS at paranoia level 1 in detection only mode.',
       'Collect at least one to two weeks of normal traffic.',
       'Review rule and path pairs. Add narrow exclusions for real false positives.',
       'Switch to blocking with the default threshold of 5.',
       'Send WAF events to the SIEM and alert on spikes.',
       'Consider level 2 for sensitive areas, and repeat the tuning cycle.'])}
''', kw=['detection only', 'DetectionOnly', 'tuning', 'rule exclusion', 'ruleRemoveTargetById', 'false positive', 'virtual patch', 'rollout'])

K.lesson('rate', 'Rate limits, bots and API protection', f'''
{talk('Many attacks are about volume: stuffing passwords, scraping data, or flooding a page until it slows down. Rate limits cap how many requests a client may send in a period. The token bucket method below allows short bursts, which real people make, but slows long floods. Put tight limits on sensitive paths such as sign in, password reset and search. APIs need the same care. The OWASP API Security Top 10 2023 lists problems such as broken object level authorisation and unrestricted resource consumption, so keep an inventory of every API, require authentication, and limit sizes and rates. For larger sites, bot management and DDoS protection from a CDN provider filter floods before they reach you.')}
{run('bucket')}
{show('a sign in rate limit in Nginx', NGINX, {2: 'Track each client address, 5 requests per minute.', 6: 'Allow a small burst, refuse the rest straight away.', 7: '429 Too Many Requests is the right status code.'}, 'text')}
{table(['Path', 'Typical limit idea'], [
    ['Sign in', 'A few attempts per minute per address and per account'],
    ['Password reset', 'A few requests per hour per account'],
    ['Search and listing APIs', 'Higher limits, plus page size caps'],
    ['File upload', 'Low limits and size caps'],
    ['Whole site', 'A generous limit per address to stop floods']])}
''', kw=['rate limiting', 'token bucket', '429', 'Nginx limit_req', 'bot management', 'scraping', 'DDoS', 'CDN', 'OWASP API Security Top 10 2023', 'API inventory', 'unrestricted resource consumption'])

K.lesson('monitor', 'Application monitoring: health and security together', f'''
{talk('Monitoring tells you how the application is doing right now. Google’s SRE book suggests four golden signals: latency, how long requests take, traffic, how many there are, errors, how many fail, and saturation, how full the system is. Security events belong on the same screens. A sudden rise in server errors together with WAF events often means someone is probing. A rise in 401 and 403 answers can mean credential stuffing or access probing. A drop to zero traffic can mean an outage, or that logs stopped. Use simple statistics, such as comparing the current minute with the normal range, to raise alerts, and route them to a person who can act.')}
{run('golden')}
{table(['Signal', 'Normal', 'Worth a look'], [
    ['5xx error rate', 'Under 1%', 'Sudden jump, especially with WAF events'],
    ['401 and 403 rate', 'Steady low level', 'Spikes from few clients'],
    ['Latency (p95)', 'Stable', 'Sharp rise with traffic, possible flood'],
    ['WAF blocks', 'Steady trickle', 'Spikes, or one client across many rules'],
    ['Log volume', 'Steady', 'Drop to zero: broken pipeline or tampering']])}
''', kw=['monitoring', 'four golden signals', 'latency', 'traffic', 'errors', 'saturation', 'SRE', 'p95', '5xx', '401', '403', 'dashboards', 'anomaly detection', 'z score'])

K.lesson('setup', 'Setting up a WAF in your home lab', f'''
{talk('You can put a real WAF in front of Juice Shop in your own lab with Docker. Run everything only on your own machine. Keep it in detection only mode at first and read its logs while you browse the shop normally.')}
{setup('ModSecurity with the OWASP CRS in front of Juice Shop', [
    ['Create a network', '<code>docker network create lab</code>'],
    ['Start Juice Shop', '<code>docker run -d --name juice --network lab bkimminich/juice-shop</code>'],
    ['Start the WAF', '<code>docker run -d --name waf --network lab -p 127.0.0.1:8080:8080 -e BACKEND=http://juice:3000 -e MODSEC_RULE_ENGINE=DetectionOnly owasp/modsecurity-crs:nginx</code>'],
    ['Browse through the WAF', 'Open <code>http://localhost:8080</code> and use the shop normally'],
    ['Read the WAF log', '<code>docker logs -f waf</code> and look for rule matches and anomaly scores'],
    ['More settings', 'The image README lists variables such as PARANOIA and ANOMALY_INBOUND. Check it for the current names before changing them'],
    ['Alternative', 'OWASP Coraza, a WAF written in Go that runs the same CRS rules']])}
{note('Only ever point the WAF and your browser at your own lab containers. The 127.0.0.1 binding keeps the WAF reachable from your own machine only.', 'warn')}
''', kw=['setup', 'Docker', 'owasp/modsecurity-crs', 'BACKEND', 'MODSEC_RULE_ENGINE', 'DetectionOnly', 'Juice Shop', 'Coraza', 'docker network'])

K.lesson('detect', 'Turning WAF and monitoring data into detections', f'''
{detect('Detections from the edge and the app', [
    ['One client triggers many different rules across many paths', 'WAF logs, SIEM', 'Likely automated probing, rate limit or block the client'],
    ['One rule fires for many clients on one field', 'WAF logs', 'Likely a false positive, tune with a narrow exclusion'],
    ['WAF blocks plus 5xx spike on the same path', 'WAF and app logs together', 'Possible exploit attempts, check the app and patch status'],
    ['Sudden traffic flood with rising latency', 'Metrics, CDN dashboards', 'Turn on stricter rate limits or DDoS protection'],
    ['New virtual patch rule firing', 'WAF logs', 'Someone is trying the known flaw. Speed up the real fix'],
    ['WAF stopped logging', 'SIEM heartbeat', 'Treat as an incident, restore visibility']])}
{attck([
    ['Reconnaissance: active scanning, vulnerability scanning (T1595.002)', 'Detect: many rules and paths from one client. Respond: rate limit, block.'],
    ['Initial Access: exploit public facing application (T1190)', 'Prevent: virtual patching while fixing. Detect: rule matches with errors.'],
    ['Impact: network and endpoint denial of service (T1498, T1499)', 'Prevent: rate limits, CDN protection. Detect: traffic and latency spikes.']])}
''', kw=['detection', 'SIEM', 'T1595.002', 'T1190', 'T1498', 'T1499', 'probing', 'virtual patch'])

K.lesson('teams', 'Red, Blue and Purple on the WAF', f'''
{teams('With written permission, checks that the WAF covers every public route, notes routes that bypass it, and reports where only the WAF stands between users and a code flaw.',
       'Runs the CRS, tunes false positives, applies virtual patches during emergencies, sets rate limits, and watches golden signals and WAF events in one place.',
       'Agrees harmless test requests, such as a comment with a bold tag, and checks the WAF scores and logs them as expected and that the SIEM shows them.')}
{lab('In your lab from the setup lesson, browse Juice Shop through the WAF in detection only mode for ten minutes. Then read the WAF log, count which rule groups fired, and decide for each whether it was a false positive. Write one narrow exclusion in a notes file, as practice, without enabling blocking.')}
''', kw=['red team', 'blue team', 'purple team', 'lab'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a WAF is a helpful extra layer, not the fix. A student runs the CRS in a lab and reads its logs. A professional rolls out, tunes and monitors WAFs and rate limits in production. An expert designs edge protection and observability for large platforms.')}
{ladder(
    '<p>A WAF blocks known patterns and buys time. Code fixes are still needed.</p>',
    '<p>CRS anomaly scoring, paranoia levels, detection only mode, rate limits, golden signals.</p>',
    '<p>Tuning with narrow exclusions, virtual patching, SIEM integration, combined health and security dashboards.</p>',
    '<p>Global edge protection, bot management, adaptive rate limiting and observability at scale.</p>')}
{grow('Explain what a WAF can and cannot do.', 'Run and read the CRS in a lab.', 'Tune and operate edge protection in production.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>WAF</b>: inspects requests, logs or blocks known patterns, enables virtual patching. Not a replacement for secure code.',
    '<b>CRS</b>: anomaly scoring with an inbound threshold of 5 by default, paranoia levels 1 to 4. Runs on ModSecurity and Coraza.',
    '<b>Rollout</b>: detection only first, tune with narrow exclusions, then block, then watch.',
    '<b>Rate limits</b>: token bucket, tight on sign in and reset, 429 status, OWASP API Security Top 10 2023.',
    '<b>Monitoring</b>: latency, traffic, errors, saturation, with WAF and auth signals on the same screens.',
    '<b>Detect</b>: one client across many rules, rule spikes with errors, floods, and silence.'],
    'Section 3: network defence, starting with segmentation, firewalls and zero trust.')}
{files('Two tasks: an anomaly score calculator and a token bucket.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a WAF look at?', ['Hard disks', 'Web requests before the application sees them', 'Printers', 'Email only'], 1, 'Web traffic.', 'It sits in front of the website.')
K.quiz('e', 'Can a WAF replace secure code?', ['Yes', 'No, it is one extra layer', 'Only for small sites', 'Only at night'], 1, 'One layer.', 'It cannot see business rules or access control mistakes.')
K.quiz('e', 'Which status code means too many requests?', ['200', '404', '429', '500'], 2, 'Rate limited.', '429 Too Many Requests.')
K.quiz('e', 'What is virtual patching?', ['Updating Windows', 'A WAF rule that blocks a known flaw while the real fix is prepared', 'A software licence', 'A backup'], 1, 'Buys time.', 'Remove it once the code is fixed.')
K.quiz('m', 'How does CRS decide a request is an attack?', ['The first match blocks', 'Matches add points, and the total must reach a threshold', 'Random choice', 'Only by IP address'], 1, 'Anomaly scoring.', 'The default inbound threshold is 5.')
K.quiz('m', 'What does a higher paranoia level do?', ['Fewer rules', 'More and stricter rules, more false positives', 'Faster pages', 'Turns logging off'], 1, 'Stricter.', 'Level 1 is the default with few false alarms.')
K.quiz('m', 'Why start a WAF in detection only mode?', ['It is cheaper', 'To find and fix false positives before blocking real users', 'It blocks more', 'It is required'], 1, 'Tune first.', 'Blocking on day one often blocks customers.')
K.quiz('m', 'One rule fires for hundreds of different customers on the same form field. Most likely?', ['A huge attack', 'A false positive', 'A broken server', 'A DNS issue'], 1, 'Normal traffic matching.', 'Tune with a narrow exclusion.')
K.quiz('m', 'Which are Google SRE’s four golden signals?', ['CPU, RAM, disk, network', 'Latency, traffic, errors, saturation', 'Users, sales, clicks, views', 'Red, amber, green, blue'], 1, 'From the SRE book.', 'Security signals sit on the same screens.')
K.quiz('h', 'What is the best way to fix a false positive on one field?', ['Turn the WAF off', 'Lower paranoia for the whole site', 'A narrow exclusion for that rule, field and path', 'Ignore it'], 2, 'Narrow.', 'Protection stays on everywhere else.')
K.quiz('h', 'What does the token bucket method allow?', ['Unlimited requests', 'Short bursts, but a steady long term rate', 'Only one request ever', 'Requests only at night'], 1, 'Refill rate and capacity.', 'Real users burst a little, floods are slowed.')
K.quiz('h', 'A WAF suddenly logs nothing on a busy site. What should you assume?', ['A quiet day', 'A possible incident: broken pipeline or tampering', 'Customers left', 'The WAF is perfect'], 1, 'Silence is a signal.', 'Restore visibility first.')
K.quiz('x', 'Which list covers API specific risks such as broken object level authorisation?', ['OWASP Top 10:2025', 'OWASP API Security Top 10 2023', 'MITRE ATT&CK', 'CWE Top 25'], 1, 'API list.', 'It was last updated in 2023.')
K.quiz('x', 'Which open source WAF engine, written in Go, runs the CRS rules?', ['Snort', 'Coraza', 'Zeek', 'Suricata'], 1, 'OWASP project.', 'Snort, Zeek and Suricata are network tools.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Two rules match with 3 and 2 points. Threshold is 5. What is the total score?', '5', '3 + 2.', ['First: 3.', 'Second: 2.', eq('5, which reaches the threshold')], check=5)
K.calc('e', 'Nginx allows 5 requests per minute on sign in. How many per hour?', '300', '5 &times; 60.', ['Minutes per hour: 60.', '5 &times; 60.', eq('300')], check=300)
K.calc('e', 'Out of 20,000 requests, 30 were wrongly blocked. What percent is that?', '0.15', '30 / 20,000.', ['False blocks: 30.', '30 / 20,000 = 0.0015.', eq('0.15%')], check=0.15)
K.calc('m', 'A token bucket holds 5 tokens and refills 2 per second. A client sends 12 requests instantly at time 0. How many are allowed?', '5', 'Only the bucket.', ['Full bucket: 5.', 'No time passes, no refill.', eq('5 allowed')], check=5)
K.calc('m', 'Same bucket. After those, how many more can be sent at time 2 seconds?', '4', '2 &times; 2 refill.', ['Tokens at time 0 after use: 0.', 'Refill: 2 per second &times; 2.', eq('4')], check=4)
K.calc('m', 'Normal 5xx rate is 0.5%. A minute has 1,240 requests and 71 errors. Is the rate how many times normal? 1 decimal.', '11.5', '(71 / 1,240) / 0.005.', ['71 / 1,240 &asymp; 0.0573.', '/ 0.005 &asymp; 11.45.', eq('&asymp; 11.5 times')], check=round(71 / 1240 / 0.005, 1))
K.calc('h', 'Baseline error rates have mean 0.48% and standard deviation 0.06%. Now 5.73%. What is the z score, rounded to a whole number?', '88', '(5.73 &minus; 0.48) / 0.06.', ['Difference: 5.25.', '/ 0.06 = 87.5.', eq('&asymp; 88')], check=88)
K.calc('h', 'A WAF blocks 2,000 requests a day, 1.5% are false positives. Each costs a customer about 3 minutes. Customer minutes lost per day?', '90', '2,000 &times; 0.015 &times; 3.', ['False positives: 30.', '&times; 3 minutes.', eq('90 minutes')], check=90)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('score', 'e', 'Anomaly score calculator',
         '<p>Write <code>decide(matches, paranoia, limit=5)</code>. matches is a list of <code>(level, points)</code> for rules that matched. Add the points of rules whose level is at most paranoia. Return <code>"block"</code> if the total is at least limit, else <code>"pass"</code>.</p>',
         '''
def decide(matches, paranoia, limit=5):
    # your code here
    pass
''', [('decide([(1, 5)], 1)', 'block'), ('decide([(2, 3), (3, 2)], 2)', 'pass'), ('decide([(2, 3), (3, 2)], 3)', 'block'), ('decide([], 4)', 'pass')],
         '''
def decide(matches, paranoia, limit=5):
    total = sum(pts for level, pts in matches if level <= paranoia)
    return "block" if total >= limit else "pass"
''', 'Filter by level, sum the points, compare with the limit.', '<p>This is the heart of anomaly scoring.</p>')
K.assign('tbucket', 'm', 'A token bucket',
         '<p>Write <code>allowed(times, rate, burst)</code>. times is a sorted list of request times in seconds. The bucket starts full with burst tokens at time 0, refills rate tokens per second up to burst, and each allowed request uses one token. Return how many requests are allowed.</p>',
         '''
def allowed(times, rate, burst):
    # your code here
    pass
''', [('allowed([0, 0, 0], 1, 2)', 2), ('allowed([0, 0, 1, 2], 1, 1)', 3), ('allowed([], 5, 5)', 0)],
         '''
def allowed(times, rate, burst):
    tokens, last, ok = burst, 0.0, 0
    for t in times:
        tokens = min(burst, tokens + (t - last) * rate)
        last = t
        if tokens >= 1:
            tokens -= 1
            ok += 1
    return ok
''', 'Refill by elapsed time, cap at burst, spend one token per allowed request.', '<p>Nginx, API gateways and CDNs all use ideas like this.</p>')

K.must('WAF', 'Inspects requests, logs or blocks known patterns, virtual patching buys time. Cannot see business rules or access control. One layer, not the fix.')
K.must('CRS', 'OWASP Core Rule Set, anomaly scoring, inbound threshold 5 by default, paranoia levels 1 to 4. ModSecurity and Coraza.')
K.must('Rollout', 'Detection only first, review rule and path pairs, narrow exclusions, then block, then send events to the SIEM.')
K.must('Rate limits', 'Token bucket, 429, tight on sign in and reset, API inventory and limits (OWASP API Security Top 10 2023), CDN for floods.')
K.must('Monitoring', 'Latency, traffic, errors, saturation with WAF and auth signals together. Alert on spikes and on silence.')

T = K.topic(
    slug='eh-waf', topic='eh-waf', step=(3, 'Logins, design and watching', 'eh-w3', 'Authentication, secure design, integrity, logging, error handling and watching applications in production.', 'Defending web applications'),
    title='WAF, rate limits and application monitoring: the OWASP Core Rule Set in practice', short='WAF and monitoring', badge='3.3', minutes=75,
    lead='How defenders watch and shield applications in production: what a WAF can and cannot do, CRS anomaly scoring and paranoia levels, safe rollout and tuning, rate limits and API protection, the four golden signals, and a WAF lab in front of Juice Shop.',
    desc='WAF, web application firewall, OWASP Core Rule Set, CRS, ModSecurity, Coraza, anomaly scoring, paranoia level, detection only, rule exclusion, virtual patching, rate limiting, token bucket, 429, Nginx limit_req, bot management, DDoS, OWASP API Security Top 10, monitoring, four golden signals, latency, traffic, errors, saturation, Juice Shop lab',
    summary='What a WAF does, CRS scoring and paranoia levels, rollout and tuning, rate limits and APIs, monitoring signals, a lab setup, detection and team roles.',
    keywords=['WAF', 'CRS', 'anomaly scoring', 'rate limiting', 'monitoring', 'virtual patching'],
    recap='<p>Use a WAF with the CRS as a tuned extra layer, limit request rates, and watch golden signals and security events together so problems are seen fast.</p>',
    added='2026-12-02')
