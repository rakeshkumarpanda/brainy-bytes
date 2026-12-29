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
<h3>The doorman at the concert</h3>
<p>In front of a concert hall there stands a doorman. He knows a few things that never belong in it, and he looks into bags. A bottle, a firework, a hammer. Whoever has something like this stays outside. He does his work well, and at the end of the evening he can also say what people tried to bring in.</p>
<p>What he does not know: whether the person with the ticket for row 12 sits down in row 3. Whether somebody backstage has forgotten to lock the dressing room. He stands at the door. He does not know the building.</p>
<p>A web application firewall, WAF for short, is this doorman. It stands in front of your app and looks at each request before the app sees it. It knows patterns. Everything that has to do with your rules it does not know, such as &ldquo;This order belongs to somebody else&rdquo;. For it both are completely ordinary requests.</p>
{risk('Without a WAF, rate limits and monitoring, a newly announced flaw stays exposed until the code is fixed, floods and automated probing go unchecked, and attacks are noticed late or not at all.')}
{wwh('A WAF inspects web requests and blocks or logs known attack patterns. Application monitoring watches health and security signals in production.',
     'They buy time when new flaws appear, slow automated abuse, and show defenders what is happening right now.',
     'Run the OWASP Core Rule Set in detection only mode, tune false positives, then block, add rate limits, and watch errors, latency and WAF events together.')}
<h3>What he is really good for</h3>
{versus('Where protection lives', ['', 'Secure code', 'WAF', 'Monitoring'], [
    ['Stops known attack patterns', 'Yes, at the source', 'Yes, at the edge', 'No, it notices'],
    ['Understands business rules', 'Yes', 'No', 'Partly, through metrics'],
    ['Protects before a fix exists', 'No', 'Yes, virtual patching', 'No'],
    ['Shows what attackers try', 'No', 'Yes', 'Yes']],
    'All three together. None replaces the others.')}
<p>The third line is the strongest argument. On a Thursday evening a hole becomes known in a program that you use. A repair is there, but it has to be tested, and this takes until Tuesday. In the meantime half of the world is trying it out. The doorman, however, can be told within an hour, &ldquo;Today, please watch out for this in particular.&rdquo; This is called virtual patching. It buys you the weekend.</p>
<p>Then comes the danger. On Tuesday everybody has got used to its working. The repair is postponed. After a year the slip is still hanging with the doorman, nobody knows any more what it is for, and somebody takes it down. So write on each of these emergency rules an expiry date and a name.</p>
''', kw=['WAF', 'web application firewall', 'virtual patching', 'defence in depth', 'monitoring', 'false positive', 'limitations of WAF'])

K.lesson('crs', 'The OWASP Core Rule Set: scoring and paranoia levels', f'''
<h3>Points and not a verdict</h3>
<p>At the airport somebody has a pair of nail scissors with them. One small point. Somebody else is wearing a thick coat in summer. A small point too. Someone else is nervous, has no luggage and has paid in cash. None of these things is forbidden. But if everything comes together, then one looks more closely.</p>
<p>The free rules of OWASP, the Core Rule Set, work like this. No single small rule decides. Each one gives points. Only from five onwards is the request considered an attack.</p>
{viz('ehwaf')}
<h3>Mr O&rsquo;Brien-Smith has bad luck again</h3>
<p>In the animation he wants to register, at level 3, the strict one. His name contains an apostrophe, three points. And with the hyphen there are two special characters, another two. Together five. Refused! An honest man with the name of his parents.</p>
<p>Now go to level 1. Zero points, he is a customer. Then choose the comment with bold type, and as the mode &ldquo;Detection only&rdquo;. It gets five points and is noted, but it is let through. It is a model with four rules, the real one has a few hundred. But the feeling is right.</p>
{run('anomaly')}
<h3>Three inputs, three levels</h3>
<p>Garden chairs always get zero, no matter how strict one is. O&rsquo;Brien-Smith gets 0, 3 and 5. This is the most instructive line. With the strictness it is not the attack that has changed but the number of people who are innocently stopped.</p>
<p>And the comment with the tag has five points already at level 1. For a name field that would be right. For a field in which people are allowed to use bold type it is wrong. The firewall cannot know this. It does not know what the field is for. You do.</p>
{table(['Paranoia level', 'What it means', 'Who uses it'], [
    ['1 (default)', 'Core rules, very few false positives', 'Almost every site, as the starting point'],
    ['2', 'Extra rules, some tuning needed', 'Sites with personal or payment data'],
    ['3', 'Strict, a lot of tuning needed', 'High security sites with dedicated staff'],
    ['4', 'Extremely strict', 'Very high security, heavy tuning']])}
<h3>Which level</h3>
<p>Begin with 1. This is not cowardly. A level 4 which after three days has annoyed so many customers that somebody switches off the whole thing protects less than a level 1 that is still running after three years. If you have an area with payments, then you may choose a higher one for this area alone.</p>
''', kw=['OWASP Core Rule Set', 'CRS', 'anomaly scoring', 'inbound threshold', 'paranoia level', 'ModSecurity', 'Coraza', 'false positives'])

K.lesson('tune', 'Rolling out and tuning a WAF', f'''
<h3>The new dog</h3>
<p>Somebody gets a watchdog. On the first day it barks at the postman, the neighbour, the cat and the refuse collection. One does not let it off the lead at once. For two weeks one stands beside it. &ldquo;This is the postman. He may.&rdquo; After that it knows who belongs here, and when it barks at night, one gets up.</p>
<p>A new firewall has to go through this as well. First it only watches and writes down whom it would have stopped. One reads this, and from this one learns two things.</p>
{run('waf_summary')}
<h3>Reading the summary</h3>
<p>At the top there are pairs. The rule with the apostrophe at <code>/signup</code>, three times, from three different customers. Three people who have nothing to do with each other all had an apostrophe. This is not an attack, these are three Irish people. The rule does not fit here.</p>
<p><code>sql_pattern</code> at <code>/search</code>, twice, both from one single client. And below there is this client again, <code>c9</code>, with three events. One single one that is conspicuous at several points. That is somebody who is knocking on walls.</p>
<p>So many people with one rule means that the rule is wrong. One person with many rules means that the person is conspicuous. With this one sentence you can sort 90 percent of the list.</p>
{run('exclusion')}
<h3>A small hole and not a large one</h3>
<p>O&rsquo;Brien-Smith gets 2 instead of 5 at the registration now. In the search field he still gets 5, there nothing was changed. One rule, one field, one page.</p>
{show('a narrow rule exclusion (ModSecurity syntax)', EXCL, {1: 'Narrow on purpose: one rule, one field, one path.', 3: 'Only for this path.', 4: 'Removes one rule from checking only the name field.'}, 'text')}
<p>Look at what the lines would have to look like if somebody were in a hurry. &ldquo;Switch the rule off.&rdquo; One line, everywhere. Or "Switch the firewall off for <code>/signup</code>." Both would have solved the problem of Mr O&rsquo;Brien, and both would have opened up something that nobody wanted to open. After two years with such shortcuts one has a doorman who is asleep.</p>
{steps('WAF rollout plan', ['Deploy the CRS at paranoia level 1 in detection only mode.',
       'Collect at least one to two weeks of normal traffic.',
       'Review rule and path pairs. Add narrow exclusions for real false positives.',
       'Switch to blocking with the default threshold of 5.',
       'Send WAF events to the SIEM and alert on spikes.',
       'Consider level 2 for sensitive areas, and repeat the tuning cycle.'])}
<h3>How long only watching</h3>
<p>At least until every kind of customer has come past once. If there is an invoice at the end of the month, then the two weeks have to include an end of the month. If you have a colleague who once a quarter uploads a huge table, then ask them about it. Otherwise the firewall will get to know them on the day on which it has been switched to blocking.</p>
''', kw=['detection only', 'DetectionOnly', 'tuning', 'rule exclusion', 'ruleRemoveTargetById', 'false positive', 'virtual patch', 'rollout'])

K.lesson('rate', 'Rate limits, bots and API protection', f'''
<h3>The bucket with the marbles</h3>
<p>A child gets a bucket with five marbles in it. Each time it wants a sweet, it gives one away. Every half second somebody puts one back in, but never more than five. Whoever is greedy gets five sweets at once and after that one every half second. Whoever comes only now and then never notices that there is a bucket.</p>
{run('bucket')}
<h3>Follow the marbles</h3>
<p>At time 0 there are seven requests. Five times ok, two times no. The bucket is empty. After half a second there is one marble, ok. At second 1 another one, ok, and then twice no. At second 3 there are enough again.</p>
<p>Why a bucket and not simply &ldquo;two per second&rdquo;? Because people do not come evenly. When you open a page, ten things are loaded at the same time, and after that you read for a minute. A strict limit would punish precisely this. The bucket allows the burst and stops the stream.</p>
{show('a sign in rate limit in Nginx', NGINX, {2: 'Track each client address, 5 requests per minute.', 6: 'Allow a small burst, refuse the rest straight away.', 7: '429 Too Many Requests is the right status code.'}, 'text')}
<h3>The right answer</h3>
<p>Line 7 sets the answer to 429, &ldquo;Too many requests&rdquo;. This matters. A well written program on the other side understands this and waits. If one sends 500 instead, &ldquo;Error on our side&rdquo;, then it tries again immediately, and somebody in your own team looks for a fault that does not exist.</p>
{table(['Path', 'Typical limit idea'], [
    ['Sign in', 'A few attempts per minute per address and per account'],
    ['Password reset', 'A few requests per hour per account'],
    ['Search and listing APIs', 'Higher limits, plus page size caps'],
    ['File upload', 'Low limits and size caps'],
    ['Whole site', 'A generous limit per address to stop floods']])}
<h3>Per what</h3>
<p>Whoever counts per address has a problem with a school. 600 pupils come out of one address. And somebody with 5,000 rented addresses sends one request from each. So at the login one counts twice, per address and per account. The school then has 600 accounts with one attempt each, everything is fine. The other one has an account with 5,000 attempts from 5,000 addresses, and this is noticed in the second count.</p>
''', kw=['rate limiting', 'token bucket', '429', 'Nginx limit_req', 'bot management', 'scraping', 'DDoS', 'CDN', 'OWASP API Security Top 10 2023', 'API inventory', 'unrestricted resource consumption'])

K.lesson('monitor', 'Application monitoring: health and security together', f'''
<h3>Four values on the bedside</h3>
<p>In the hospital there is a small screen beside the bed. Pulse, blood pressure, temperature, oxygen. A human being consists of a thousand things, but these four say most. If one of them suddenly goes off, then somebody comes, and only then does one look for the cause.</p>
<p>For an app there are four as well. How long does an answer take? How many come? How many go wrong? How full is the machine? They come from the book by Google&rsquo;s reliability engineers.</p>
{run('golden')}
<h3>What z means</h3>
<p>Normally 0.46 percent of requests go wrong. Now 5.73. And then there is <code>z = 74</code>. This number says how many usual fluctuations we are away from normal. If the rate normally moves up and down by a little, then a z of 1 is everyday, 3 is rare, and 74 does not happen.</p>
<p>Why does one not simply write, &ldquo;Alert above 5 percent&rdquo;? Because for each app something different is normal. The one with the old payment service is at 3 percent every day, there 5 is nothing. Another is at 0.01, there 1 percent would already be a catastrophe, and with the fixed limit nobody would notice. With z the app is compared with itself.</p>
{table(['Signal', 'Normal', 'Worth a look'], [
    ['5xx error rate', 'Under 1%', 'Sudden jump, especially with WAF events'],
    ['401 and 403 rate', 'Steady low level', 'Spikes from few clients'],
    ['Latency (p95)', 'Stable', 'Sharp rise with traffic, possible flood'],
    ['WAF blocks', 'Steady trickle', 'Spikes, or one client across many rules'],
    ['Log volume', 'Steady', 'Drop to zero: broken pipeline or tampering']])}
<h3>Health and safety on one screen</h3>
<p>In many companies there are two teams with two screens. One sees, &ldquo;The errors are going up.&rdquo; The other sees, &ldquo;Somebody is sending odd requests.&rdquo; Each of them thinks for half an hour about what the reason could be. If both curves lie on top of each other, then one sees in one second that they begin at the same minute. This is the cheapest improvement in the entire chapter. It costs a conversation.</p>
''', kw=['monitoring', 'four golden signals', 'latency', 'traffic', 'errors', 'saturation', 'SRE', 'p95', '5xx', '401', '403', 'dashboards', 'anomaly detection', 'z score'])

K.lesson('setup', 'Setting up a WAF in your home lab', f'''
<h3>A doorman in front of the training shop</h3>
<p>In your home laboratory there is already the Juice Shop. Now it gets a doorman.</p>
{setup('ModSecurity with the OWASP CRS in front of Juice Shop', [
    ['Create a network', '<code>docker network create lab</code>'],
    ['Start Juice Shop', '<code>docker run -d --name juice --network lab bkimminich/juice-shop</code>'],
    ['Start the WAF', '<code>docker run -d --name waf --network lab -p 127.0.0.1:8080:8080 -e BACKEND=http://juice:3000 -e MODSEC_RULE_ENGINE=DetectionOnly owasp/modsecurity-crs:nginx</code>'],
    ['Browse through the WAF', 'Open <code>http://localhost:8080</code> and use the shop normally'],
    ['Read the WAF log', '<code>docker logs -f waf</code> and look for rule matches and anomaly scores'],
    ['More settings', 'The image README lists variables such as PARANOIA and ANOMALY_INBOUND. Check it for the current names before changing them'],
    ['Alternative', 'OWASP Coraza, a WAF written in Go that runs the same CRS rules']])}
<h3>Three things that go wrong at first</h3>
<p>Look closely at the third line. <code>127.0.0.1:8080:8080</code> means that only your own computer can reach it. Without the first part the whole home network could, and the shop is full of holes on purpose.</p>
<p>If you see &ldquo;502 Bad Gateway&rdquo;, then the doorman is there, but he does not find the shop. Usually the two are not in the same network, or the shop is still starting. Wait ten seconds.</p>
<p>And if in the log there is nothing at all, then perhaps you are visiting the shop directly and going past the doorman. This is not a joke but the most frequent real problem with firewalls. Somewhere there is an old address that leads straight to the app. Everything is beautifully protected, except for whoever comes in through the garden.</p>
{note('Only ever point the WAF and your browser at your own lab containers. The 127.0.0.1 binding keeps the WAF reachable from your own machine only.', 'warn')}
''', kw=['setup', 'Docker', 'owasp/modsecurity-crs', 'BACKEND', 'MODSEC_RULE_ENGINE', 'DetectionOnly', 'Juice Shop', 'Coraza', 'docker network'])

K.lesson('detect', 'Turning WAF and monitoring data into detections', f'''
<h3>Reading two books side by side</h3>
{detect('Detections from the edge and the app', [
    ['One client triggers many different rules across many paths', 'WAF logs, SIEM', 'Likely automated probing, rate limit or block the client'],
    ['One rule fires for many clients on one field', 'WAF logs', 'Likely a false positive, tune with a narrow exclusion'],
    ['WAF blocks plus 5xx spike on the same path', 'WAF and app logs together', 'Possible exploit attempts, check the app and patch status'],
    ['Sudden traffic flood with rising latency', 'Metrics, CDN dashboards', 'Turn on stricter rate limits or DDoS protection'],
    ['New virtual patch rule firing', 'WAF logs', 'Someone is trying the known flaw. Speed up the real fix'],
    ['WAF stopped logging', 'SIEM heartbeat', 'Treat as an incident, restore visibility']])}
<p>Take the third line. In the firewall there are requests which it stopped. In the app there are errors on the same page at the same time. The app should never have seen the stopped ones. So something has got through. Perhaps a different spelling that the doorman did not know. Each of the two books on its own is harmless. Together they mean, &ldquo;Drop what you are doing and look at this.&rdquo;</p>
<p>The last line you know from the last chapter. If the doorman no longer writes anything, then he is not having a quiet evening.</p>
<h3>Blocking an address</h3>
<p>When somebody is knocking, one&rsquo;s finger itches towards &ldquo;block&rdquo;. That is fine, but think about it for three seconds. Is this address a school, a mobile network, a hotel? Then you are shutting out hundreds of others. And whoever means it seriously will be back in a minute with another one. So block for one hour and not for ever, and use the hour to look at which page they were interested in. That is where the real work is.</p>
{attck([
    ['Reconnaissance: active scanning, vulnerability scanning (T1595.002)', 'Detect: many rules and paths from one client. Respond: rate limit, block.'],
    ['Initial Access: exploit public facing application (T1190)', 'Prevent: virtual patching while fixing. Detect: rule matches with errors.'],
    ['Impact: network and endpoint denial of service (T1498, T1499)', 'Prevent: rate limits, CDN protection. Detect: traffic and latency spikes.']])}
''', kw=['detection', 'SIEM', 'T1595.002', 'T1190', 'T1498', 'T1499', 'probing', 'virtual patch'])

K.lesson('teams', 'Red, Blue and Purple on the WAF', f'''
<h3>What happens without the doorman</h3>
{teams('With written permission, checks that the WAF covers every public route, notes routes that bypass it, and reports where only the WAF stands between users and a code flaw.',
       'Runs the CRS, tunes false positives, applies virtual patches during emergencies, sets rate limits, and watches golden signals and WAF events in one place.',
       'Agrees harmless test requests, such as a comment with a bold tag, and checks the WAF scores and logs them as expected and that the SIEM shows them.')}
<p>The most useful sentence in Red&rsquo;s report is often this one. &ldquo;At three points it is only the firewall that stands between a stranger and a mistake in the code.&rdquo; Nothing happened at these points, the doorman was there. But one now knows where one would be standing without him, and repairs these three at one&rsquo;s leisure.</p>
<p>For Purple&rsquo;s test the comment with the bold tag is sufficient. Did it get points? Is it in the log? Did it arrive in the central place where the security team looks? And how long did it take? If the answer to the third is, &ldquo;Yes, after 40 minutes, because the files are collected once an hour,&rdquo; then this is a result with which one can do something.</p>
{lab('In your lab from the setup lesson, browse Juice Shop through the WAF in detection only mode for ten minutes. Then read the WAF log, count which rule groups fired, and decide for each whether it was a false positive. Write one narrow exclusion in a notes file, as practice, without enabling blocking.')}
''', kw=['red team', 'blue team', 'purple team', 'lab'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A WAF blocks known patterns and buys time. Code fixes are still needed.</p>',
    '<p>CRS anomaly scoring, paranoia levels, detection only mode, rate limits, golden signals.</p>',
    '<p>Tuning with narrow exclusions, virtual patching, SIEM integration, combined health and security dashboards.</p>',
    '<p>Global edge protection, bot management, adaptive rate limiting and observability at scale.</p>')}
{grow('Explain what a WAF can and cannot do.', 'Run and read the CRS in a lab.', 'Tune and operate edge protection in production.')}
<h3>How many honest people may one stop</h3>
<p>A shop has 200,000 requests a day. Of these 50 are really bad. The firewall recognises 90 percent of these, that is 45. And it errs on one in a thousand honest requests. This sounds excellent.</p>
<p>One in a thousand out of 200,000 are 200. So every day 245 requests are stopped, and 200 of these were customers. Out of five people who are standing in front of the closed door, four have done nothing.</p>
{f"Share of honest people among those stopped: {200/245*100:.0f} percent"}
<p>If somebody improves the error rate from one in a thousand to one in ten thousand by careful tuning, then it is 20 instead of 200. The attacks that are stopped remain the same, 45. This is why tuning is not a tiresome extra. It is the difference between a doorman that customers accept and one that they complain about until he is dismissed.</p>
<h3>A second example: the fish market in Busan</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Busan, in South Korea, the auction for the fish market begins at five in the morning. At the gate to the hall stands Mrs Seo Yeong-ja, 61, in a yellow jacket. She lets in the traders and the porters. She keeps out whatever has no business there.</p>
<p>When she began, she was given a list of 30 points. No open flames, no dogs, no boxes without a label, no persons without a badge. On the first morning she stopped 60 people. Among them were the ice supplier, the man who repairs the scales, and the owner of the hall in his slippers. Around six o&rsquo;clock there was a queue as far as the bridge, and the mackerel were getting warm.</p>
<p>Her predecessor stood beside her and laughed. &ldquo;Tomorrow you stop nobody,&rdquo; he said. &ldquo;You only write down whom you would have stopped.&rdquo; She did this for three weeks. Then they went through it. Boxes without a label came each day from the same six boats, small ones which had no printer. So there was an exception. For these six boats, for boxes, and only until six in the morning. Not &ldquo;boxes without a label are allowed&rdquo;. &ldquo;Your predecessor before me did that,&rdquo; said the old man. &ldquo;After a year half of the hall was without labels.&rdquo;</p>
<p>Today she counts in her head. A person without a badge, that may be. A person without a badge with an empty box, well. A person without a badge with an empty box who is looking at the ceiling where the cameras are. &ldquo;Then I ask whether I can help.&rdquo;</p>
<p>There was a time when young people used to come in groups of 30 to film. She had nothing against that. But when 30 of them are standing at the gate at once, nobody else gets in. Now she has five cardboard tokens on a hook. Whoever wants to look gets one and brings it back. If the hook is empty, then one waits. &ldquo;Most of them do not notice that there are only five,&rdquo; she says.</p>
<p>In the hall there is a board with four numbers that everybody can see. How many boxes per hour. How long one waits at the scales. How many boxes come back. How full the cold store is. One morning the third number doubled, and at the same time Mrs Seo had had three people at the gate with forged badges. Previously she would have told her boss, and the others theirs. Now she looked up at the board and went straight to the scales. Somebody was swapping labels there.</p>
<p>What annoys her is when people say that the hall is safe because she is standing at the gate. &ldquo;I can see what goes in,&rdquo; she says. &ldquo;Whether the cold store is locked I cannot see from here. Somebody else has to do that.&rdquo; And she points to the back, to a small door by the water that has been open since the summer. She has already reported it four times.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We have a firewall, so we have passed the audit and are finished.&rdquo; It is true that some rules demand one. But the firewall is the only part of this whole section that does not know what your app is supposed to do. The nine chapters before this one are about the inside of the house. If you had to choose what to do first, then these nine would come first, and the doorman after that. Fortunately one does not have to choose. One only has to know which is which.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Think of a doorman, a porter or a ticket collector whom you know. Which things do they check that really are important? Whom do they stop who has done nothing? And what could never catch their attention, although it is happening ten metres behind them?</p>
<p>Then look at a spam folder. There are the points again, the threshold, the false alarms. Look for one honest letter that has ended up in it by mistake, and think about which word gave it the points. If you move it back, then you are doing precisely what this chapter calls tuning, only for one single mailbox.</p>
<p>You have now reached the end of the section on web applications. Ten chapters, and through all of them ran the same question. Who decides here, and on the basis of what?</p>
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
