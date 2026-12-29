# Web 3.2: insecure design, integrity, logging and exceptional conditions (OWASP A06, A08, A09 and A10 of 2025).
# Checked against the OWASP Top 10:2025 pages for A06 Insecure Design, A08 Software or Data Integrity Failures,
# A09 Security Logging and Alerting Failures and A10 Mishandling of Exceptional Conditions, CWE-636 (not failing
# securely), CWE-209 (error message with sensitive information) and CWE-502 (deserialisation of untrusted data),
# Microsoft's STRIDE threat model categories, the OWASP Threat Modeling Cheat Sheet and Threat Modeling Manifesto,
# OWASP SAMM, the OWASP Logging Cheat Sheet and Logging Vocabulary, NIST SP 800-92 on log management, the W3C
# Subresource Integrity recommendation, the Python pickle documentation warning about untrusted data, and reporting
# on the 2013 Target breach, where alerts from installed monitoring tools were raised but not acted on in time.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-design')
K = Kit()

K.code('stride', r'''
# A tiny STRIDE threat model for a money transfer feature: list each threat and the design answer
STRIDE = {
    "Spoofing":               ("Someone pretends to be the account owner", "MFA, step up check before transfers"),
    "Tampering":              ("The amount is changed on the way", "Server decides the amount from its own records, TLS"),
    "Repudiation":            ("Owner says they never sent it", "Signed audit log with who, what, when"),
    "Information disclosure": ("Other people's balances leak", "Owner check on every account id"),
    "Denial of service":      ("Endless transfer requests", "Rate limits, queue limits"),
    "Elevation of privilege": ("A customer reaches admin functions", "Deny by default, role checks on the server"),
}
for letter, (threat, answer) in STRIDE.items():
    print(f"{letter[0]}  {letter:23} threat: {threat}")
    print(f"   {'':23} design: {answer}")
''')

K.code('limits', r'''
# Business rules belong on the server: a gift card redemption with limits checked server side (made up data)
CARDS = {"GC-1001": 500, "GC-1002": 0}
REDEEMED = set()

def redeem(order_total, code, amount):
    if code in REDEEMED:
        return "refused: card already used"
    balance = CARDS.get(code)
    if balance is None:
        return "refused: unknown card"
    if amount <= 0:
        return "refused: amount must be positive"
    if amount > balance or amount > order_total:
        return "refused: more than the card or the order is worth"
    REDEEMED.add(code)
    return f"ok: {amount} taken off, order now {order_total - amount}"

print(redeem(800, "GC-1001", 500))
print(redeem(800, "GC-1001", 500))
print(redeem(300, "GC-1002", -50))
''')

K.code('hmac_sign', r'''
# Integrity for data that leaves your server and comes back (a cookie or a link): sign it with HMAC
import hmac, hashlib, base64, json

KEY = b"server-side-secret-from-a-vault"        # made up, real keys come from a secret store

def sign(data: dict) -> str:
    body = base64.urlsafe_b64encode(json.dumps(data, sort_keys=True).encode()).decode()
    tag = hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()
    return body + "." + tag

def verify(token: str):
    body, _, tag = token.rpartition(".")
    good = hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(good, tag):
        return None
    return json.loads(base64.urlsafe_b64decode(body))

t = sign({"user": "ravi", "plan": "basic"})
print("signed :", t[:40] + "...")
print("verify :", verify(t))
body = base64.urlsafe_b64encode(json.dumps({"plan": "gold", "user": "ravi"}, sort_keys=True).encode()).decode()
print("edited :", verify(body + "." + t.rpartition(".")[2]), "-> the plan was changed, so the old tag no longer fits")
''')

K.code('sri', r'''
# Subresource Integrity: pin the exact bytes of a script loaded from another server
import hashlib, base64

script = b"console.log('chart library v1.2.3');\n"     # pretend file content
digest = base64.b64encode(hashlib.sha384(script).digest()).decode()
print(f'<script src="https://cdn.example/chart.js" integrity="sha384-{digest}" crossorigin="anonymous"></script>')

changed = script + b"// one extra line added on the CDN\n"
digest2 = base64.b64encode(hashlib.sha384(changed).digest()).decode()
print("hash still matches after a change?", digest == digest2, "-> the browser refuses to run the changed file")
''')

K.code('fail_closed', r'''
# Fail closed: any error inside a security check means "no", and it is logged with context
import logging, json
logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("authz")

def ask_permission_service(user, doc):          # stands in for a network call that might fail
    if doc == 88:
        raise TimeoutError("permission service did not answer in 5 s")
    return doc in {10, 11}

def may_view(user, doc):
    try:
        return ask_permission_service(user, doc) is True     # only an explicit True allows
    except Exception as e:
        log.warning(json.dumps({"event": "authz_error", "user": user, "doc": doc, "error": type(e).__name__, "action": "deny"}))
        return False                                          # fail closed

for d in [10, 12, 88]:
    print(f"may ravi view {d}? {may_view('ravi', d)}")
''')

K.code('good_logs', r'''
# Security logging: structured events with who, what, when, where and outcome, and secrets removed
import json, re, datetime

SECRET_KEYS = {"password", "token", "card_number", "session"}

def redact(d):
    return {k: ("[removed]" if k in SECRET_KEYS else v) for k, v in d.items()}

def clean(text):
    return re.sub(r"[\r\n]", " ", str(text))        # stop fake extra lines in the log

def security_event(event, user, ip, outcome, **extra):
    rec = {"ts": datetime.datetime(2026, 12, 2, 9, 30, tzinfo=datetime.timezone.utc).isoformat(),
           "event": event, "user": clean(user), "ip": ip, "outcome": outcome}
    rec.update(redact(extra))
    return json.dumps(rec)

print(security_event("authn_login_fail", "asha", "198.51.100.4", "fail", password="hunter2", reason="bad_password"))
print(security_event("authz_fail", "ravi\nadmin login ok", "192.0.2.20", "deny", resource="/payslips/88"))
''')

DESER = '''# Python: parse untrusted data with a data only format, never with pickle
import json
data = json.loads(request_body)          # data only: lists, dicts, strings, numbers

# import pickle
# data = pickle.loads(request_body)      # NEVER on untrusted input: pickle can run code while loading
'''

JAVA_ERR = '''// Java (Spring): one place turns every unexpected error into a calm, generic answer
@RestControllerAdvice
class Errors {
  private static final Logger log = LoggerFactory.getLogger(Errors.class);

  @ExceptionHandler(Exception.class)
  ResponseEntity<Map<String, String>> any(Exception e, HttpServletRequest req) {
    String id = UUID.randomUUID().toString();
    log.error("unhandled error id={} path={}", id, req.getRequestURI(), e);   // full detail in the log
    return ResponseEntity.status(500).body(Map.of("error", "Something went wrong", "ref", id));  // nothing internal
  }
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Four risks about how software is planned and run', f'''
<h3>The house without a second staircase</h3>
<p>An architect draws a beautiful house, six floors and one staircase. The builders are excellent. Every wall is straight, every pipe is tight. Then there is a fire on the second floor, and the people from the upper four cannot get out. Which craftsman made the mistake? None. The second staircase was not badly built. It was not in the plan.</p>
<p>The chapters up to now were about badly built walls. This one is about the plan, and about three more questions that belong to it. Does one trust things that nobody has checked? Does anybody notice when something is happening? And what does the house do when the electricity fails?</p>
<p>OWASP has a category for each of these four. The fourth one, handling the unexpected, is new in the list of 2025.</p>
{risk('If security is not designed in, if code and data are trusted without checks, if attacks are not logged and alerted, or if errors make checks quietly pass, then attacks succeed and go unnoticed even when each line of code looks fine.')}
{table(['Category', 'In one line', 'Main defence'], [
    ['A06:2025 Insecure Design', 'The plan lacked a protection', 'Threat modelling, abuse cases, secure design patterns'],
    ['A08:2025 Software or Data Integrity Failures', 'Unchecked code or data was trusted', 'Signatures, HMAC, SRI, safe deserialisation'],
    ['A09:2025 Security Logging and Alerting Failures', 'Attacks not seen or not acted on', 'Structured security events, central logs, tuned alerts, response'],
    ['A10:2025 Mishandling of Exceptional Conditions', 'Errors handled unsafely', 'Fail closed, generic errors, limits, tested failure paths']])}
<h3>The alarm bell nobody heard</h3>
<p>In 2013 the American chain of shops Target lost the data of around 40 million payment cards. Afterwards it was reported that the monitoring had raised an alert. Several times. The messages had arrived, somebody had seen them, and it was decided that they were not important. So the technology did what one had paid for. The missing part was the sentence, &ldquo;If this comes, then Maria does this.&rdquo;</p>
<p>Keep this in mind for the whole chapter. It is about things which one cannot find in a single line of code. One finds them if one asks, &ldquo;And what then?&rdquo;</p>
''', kw=['A06:2025', 'A08:2025', 'A09:2025', 'A10:2025', 'insecure design', 'integrity failures', 'logging failures', 'exceptional conditions', 'Target 2013'])

K.lesson('design', 'A06: design security in with threat modelling', f'''
<h3>Four questions before the first line of code</h3>
<p>Before a family sets off on a hiking tour, they sit at the kitchen table for a moment. Where are we going? What could go wrong? What do we do about it? And in the evening, was that sensible? It is not a course for mountain guides. It takes ten minutes, and after that there is a rain jacket in the rucksack.</p>
<p>This is threat modelling, and these are literally its four questions. Many people are frightened of the word because it sounds like a department of its own. A sheet of paper and an hour are enough.</p>
{run('stride')}
<h3>Six letters for a transfer</h3>
<p>It helps if one does not simply stare at the wall for the second question. STRIDE is a list of six kinds of trouble. The program goes through them for the function &ldquo;transfer money&rdquo;.</p>
<p>Somebody pretends to be the owner. The amount is changed on the way. The owner says afterwards, &ldquo;That was not me.&rdquo; Others see the balance. Somebody sends endless requests. A customer reaches what is for the bank only. Beside each there is an answer. Read the second one again, &ldquo;Server decides the amount from its own records.&rdquo; This is a sentence for the plan. If it is not in it, then somebody will build it in such a way that the amount comes from the browser, and will do so perfectly cleanly.</p>
{run('limits')}
<h3>The voucher that worked twice</h3>
<p>Three attempts with a voucher over 500. The first works, the order goes down to 300. The second: already used. The third: a negative amount.</p>
<p>The third one makes people laugh, until they have seen it. Whoever orders minus two books gets money back in some shops. No scanner finds this. For the computer it is an ordinary subtraction. One only finds it if somebody asks at the kitchen table, &ldquo;And what if somebody orders minus two?&rdquo;</p>
<p>Such sentences are called abuse cases. Beside &ldquo;As a customer I want to redeem a voucher&rdquo; one writes, &ldquo;As a cheeky customer I want to redeem it twice, at the same time, in two windows.&rdquo; People enjoy doing this. It is the only hour in the project in which one may be mean.</p>
{steps('A one hour threat modelling session', ['Draw the feature: users, services, data stores and the arrows between them.',
       'Mark trust boundaries, where data crosses from less trusted to more trusted parts.',
       'For each element, walk through STRIDE and write down threats.',
       'For each threat, choose a design answer, an owner and a test.',
       'Write abuse cases next to use cases in the backlog.',
       'Revisit when the design changes.'])}
''', kw=['threat modelling', 'STRIDE', 'Threat Modeling Manifesto', 'data flow diagram', 'trust boundary', 'abuse case', 'business logic', 'server side validation', 'OWASP SAMM', 'secure design patterns'])

K.lesson('integrity', 'A08: check the integrity of code and data', f'''
<h3>The seal on the electricity meter</h3>
<p>On the electricity meter in the cellar there is a small lead seal. Everybody can get at the meter, it is in their own cellar. The seal does not prevent anybody from opening it. It only means that one sees it afterwards.</p>
<p>Integrity means precisely this. Not &ldquo;nobody can change it&rdquo;, but &ldquo;if somebody has changed it, then we notice before we believe it&rdquo;.</p>
{run('hmac_sign')}
<h3>Basic becomes something better</h3>
<p>The server gives Ravi a slip, &ldquo;User ravi, plan basic,&rdquo; and puts a seal under it. This was calculated from the text and a secret that only the server knows. Ravi carries the slip around with him and shows it the next day. Everything is right.</p>
<p>Then somebody changes &ldquo;basic&rdquo; on the slip into something better. The text is different, the old seal no longer fits. <code>None</code>. The server does not say which part is wrong, it simply does not believe the whole slip.</p>
<p>Notice that the slip is not secret. Everybody can read what is on it, it only looks odd because it has been packed for transport. If something is to be secret, then it does not belong on the slip but in your own drawer. Whoever remembers this makes one mistake fewer which one sees very often with JWT.</p>
{run('sri')}
<h3>The fingerprint on the foreign file</h3>
<p>The second program does the same thing for a file from another server. In the line there is the fingerprint. If somebody changes a single character in the file, then the browser calculates a different one and does not run it. In the chapter on suppliers you have seen what this would have saved in 2024.</p>
{show('data only parsing in Python', DESER, {3: 'JSON can only produce plain data.', 6: 'The Python documentation itself warns never to unpickle untrusted data.'}, 'python')}
<h3>The parcel that unpacks itself</h3>
<p>The worst mistake of this kind has a long name, unsafe deserialisation. When one program sends something to another, it packs it up, and the other one unpacks it. JSON is a list of contents. &ldquo;One table, four chairs.&rdquo; Whoever reads it gets words and numbers.</p>
<p>Other formats, <code>pickle</code> in Python for example, are more like a parcel with a pair of hands inside. When one opens it, they get to work and assemble the table. This is convenient between two programs that know each other. If the parcel comes from a stranger, then one has let a stranger&rsquo;s hands into the house. The documentation of Python itself has a red warning at the top that one should never do this with data one does not trust. So for everything from outside take JSON, and then check whether what is in it is what you expected.</p>
''', kw=['integrity', 'HMAC', 'signed cookie', 'Subresource Integrity', 'SRI', 'sha384', 'deserialisation', 'CWE-502', 'pickle', 'Java serialization', 'JSON', 'signed updates'])

K.lesson('errors', 'A10: handle the unexpected safely', f'''
<h3>The barrier when the power fails</h3>
<p>At a car park the power fails. What does the barrier do? If it goes up, then everybody drives out without paying. If it stays down, then 200 people are stuck. For a car park, up is probably right.</p>
<p>At a level crossing the power fails as well. There the barrier falls. Gravity pulls it down, without any power. Somebody thought about it 150 years ago: if we do not know whether a train is coming, then we act as if one were coming.</p>
<p>For each check in a program somebody has to have decided whether it is a car park or a level crossing. For everything that has to do with &ldquo;may this person?&rdquo; it is a level crossing. This is called failing closed.</p>
{viz('ehfail')}
<h3>Payslip 88</h3>
<p>In the animation Ravi wants to look at a payslip that does not belong to him. The app asks another service whether he may. The service does not answer. After five seconds the app gives up.</p>
<p>What happens now? With &ldquo;fail open&rdquo; somebody wrote, &ldquo;If there is an error, simply carry on.&rdquo; They probably meant well, the page was not to crash. Ravi sees somebody else&rsquo;s salary. And because the error was swallowed, there is nothing in the log. Nobody will ever find out.</p>
<p>Switch to &ldquo;fail closed&rdquo;. The same outage, but &ldquo;Please try again later.&rdquo; Then to the third possibility: try again briefly, then refuse, and wake somebody up. This is the best, since most outages last half a second.</p>
{run('fail_closed')}
<h3>Two times False</h3>
<p>Payslip 10: True, it is Ravi&rsquo;s own. 12: False, does not belong to him. 88: False as well, but for a different reason. There the service had failed. From the outside the two look the same, and that is good. In the log they are different, and this is important, because the second one is a fault that somebody has to repair.</p>
{show('one central error handler in Java (Spring)', JAVA_ERR, {6: 'Catches anything not handled elsewhere.', 8: 'Full detail, with a reference id, goes to the log.', 9: 'The user sees only a calm message and the reference.'}, 'java')}
{table(['Exceptional condition', 'Unsafe handling', 'Safe handling'], [
    ['Security check errors', 'Catch and continue (fail open)', 'Treat as deny, log, alert on repeats'],
    ['Unhandled exception', 'Stack trace shown to the user', 'Generic page with a reference id'],
    ['Huge or endless input', 'Read it all into memory', 'Size, time and count limits'],
    ['Failure halfway through a transfer', 'Money taken but not delivered', 'Database transaction, roll back'],
    ['Dependency down', 'Retry forever', 'Timeouts, limited retries, circuit breaker']])}
<h3>Halfway through</h3>
<p>The fourth line in the table is one that everybody knows from life. The machine has taken the money, and the chocolate bar is stuck. In programs there is a remedy for this, the transaction. Either both or neither. If something breaks in the middle, then everything goes back to how it was. Look for places at which two things have to happen together, and ask what happens if the lights go out between them.</p>
''', kw=['A10:2025', 'exceptional conditions', 'fail closed', 'fail open', 'CWE-636', 'CWE-209', 'stack trace', 'generic error', 'resource limits', 'transaction', 'rollback', 'circuit breaker', 'timeout'])

K.lesson('logging', 'A09: log security events and act on them', f'''
<h3>The diary of the night watchman</h3>
<p>&ldquo;Night quiet.&rdquo; This is written in the diary, 200 times one after the other. Then one night something was missing. &ldquo;Night quiet.&rdquo; The diary is worthless. Not because the man was lying, but because it never said what he had looked at.</p>
<p>A good one goes, &ldquo;02:10, door 4, locked. 02:25, door 7, open, closed it, informed Mr Berg.&rdquo; When, where, what, who, and what came out of it.</p>
{run('good_logs')}
<h3>Two lines, looked at closely</h3>
<p>In the first line there is a failed login. Everything is there. And <code>"password": "[removed]"</code>. The program had been given the password and threw it away before writing. This is necessary with wrong passwords as well! Whoever has mistyped has usually only one letter wrong. Or they have typed the password for their mailbox into the wrong field.</p>
<p>In the second there is something odd, the user is called <code>ravi admin login ok</code>. Somebody had put a line break in their name in order to fake a second entry, &ldquo;admin login ok&rdquo;. The line break was taken out. Now it is only a strange name in a single line, and strange names are conspicuous. The trick has turned into a clue.</p>
{table(['Log this', 'Never log this'], [
    ['Sign in success and failure, with user and address', 'Passwords, even wrong ones'],
    ['Access refused, with user, resource and rule', 'Session ids and tokens'],
    ['Admin actions and permission changes', 'Full card numbers or bank details'],
    ['MFA, password and recovery changes', 'Health or other sensitive personal data unless required'],
    ['Validation failures and unusual errors', 'Encryption keys and connection strings']])}
<h3>Somewhere else and with an alarm clock</h3>
<p>Two more things. The diary must not lie in the room that it is about. Whoever gets into the server first of all deletes the traces. So each line goes to another machine in the same second, one to which the app may only write and where it may not delete.</p>
<p>And somebody has to read it. Not everything, nobody can do that. But for five or six kinds of entry there should be an alarm clock, and beside it a sentence about what one does then.</p>
''', kw=['A09:2025', 'security logging', 'structured logging', 'JSON logs', 'OWASP Logging Vocabulary', 'authn_login_fail', 'log injection', 'redaction', 'UTC', 'retention', 'SIEM', 'NIST SP 800-92', 'alerting'])

K.lesson('setup', 'Setting it up', f'''
<h3>A small toolbox</h3>
{setup('Design, integrity and logging tools', [
    ['Threat modelling', 'OWASP Threat Dragon (free, runs in the browser or as a desktop app), or Microsoft Threat Modeling Tool on Windows'],
    ['Structured logs in Python', '<code>pip install structlog</code>, or the standard logging module with a JSON formatter'],
    ['Structured logs in Java', 'Logback with <code>logstash-logback-encoder</code> for JSON output'],
    ['Ship logs to a SIEM', 'Wazuh agent or Filebeat reading the JSON log file, covered in Section 5'],
    ['SRI hashes', '<code>openssl dgst -sha384 -binary chart.js | openssl base64 -A</code>'],
    ['Failure testing', 'Use a test environment and tools such as Toxiproxy to add delays and errors between services, then check that checks fail closed']])}
<h3>Breaking things on purpose</h3>
<p>The last line in the list is the one that is most often skipped. You have written that everything is refused if the permission service fails. Is this so? One only knows if one makes it fail.</p>
<p>It works on your own computer. Start the app and the service, and between them put a small program that causes trouble at the push of a button. Three seconds of delay. Then no answer at all. Then an answer that is cut off in the middle. Each time click on payslip 88 and look at what comes. Most apps pass the second and are astonishing in the third. A half answer is something that nobody thinks of. The program finds an empty field instead of a &ldquo;no&rdquo; and takes it for a &ldquo;yes&rdquo;.</p>
''', kw=['setup', 'OWASP Threat Dragon', 'Microsoft Threat Modeling Tool', 'structlog', 'logstash-logback-encoder', 'Filebeat', 'Wazuh agent', 'openssl dgst', 'Toxiproxy', 'chaos testing'])

K.lesson('detect', 'Detecting design, integrity and error problems', f'''
<h3>Six things that should make one prick up one&rsquo;s ears</h3>
{detect('Signals to watch', [
    ['Bursts of authz_error or other security check errors', 'Application logs, SIEM', 'Check the dependency, confirm checks failed closed'],
    ['Stack traces in responses', 'Web scanners, response monitoring', 'Fix the error handler, generic pages only'],
    ['HMAC or signature check failures', 'Application logs', 'Someone is changing signed data, review the client'],
    ['SRI failures reported in the browser', 'CSP and reporting endpoints', 'A third party file changed, investigate before updating the hash'],
    ['Business limit hits, such as repeated gift card refusals', 'Application logs', 'Possible abuse of a business rule'],
    ['Logging pipeline gaps', 'SIEM health checks, heartbeat events', 'Restore logging, treat silence as an incident']])}
<p>The fifth line belongs to the plan, not to the technology. If one customer tries the same voucher eleven times, then no wall has been attacked. Somebody is checking whether your rule holds. Whoever wrote the rule should also write the alert, on the same day.</p>
<h3>When it becomes quiet</h3>
<p>Parents know this. As long as there is noise in the children&rsquo;s room, everything is fine. If it becomes silent, one gets up.</p>
<p>An app that has 3,000 entries per hour and suddenly none is not having a quiet day. Either the line is broken or somebody has cut it. So a small heartbeat is sent every minute, &ldquo;I am still here.&rdquo; If it is missing three times, then somebody is called. This is one of the simplest rules in this whole subject, and it has already uncovered a lot, mostly full disks.</p>
{attck([
    ['Defense Impairment: impair defenses, disable or modify tools (T1562)', 'Detect: logging gaps and heartbeat alerts.'],
    ['Defense Impairment: indicator removal, clear logs (T1070)', 'Prevent: central logs the app cannot edit. Detect: log deletion events.'],
    ['Execution through unsafe deserialisation (via T1190)', 'Prevent: data only formats, no untrusted pickle or Java serialisation.']])}
''', kw=['detection', 'heartbeat', 'logging gaps', 'T1562', 'T1070', 'signature failure', 'stack trace', 'business rule abuse'])

K.lesson('teams', 'Red, Blue and Purple on design and resilience', f'''
<h3>The afternoon with the plug</h3>
{teams('Reviews designs for missing controls and business rule abuse, and with permission tests how the app behaves when dependencies fail, reporting any check that fails open.',
       'Runs threat modelling for new features, signs and checks code and data, logs security events in a standard vocabulary, and tunes alerts that people act on.',
       'Breaks a dependency on purpose in a test environment, checks the app fails closed, the error is logged and the alert reaches the on call engineer.')}
<p>Purple pulls the plug. In the test environment, announced to the leader and to nobody else, at 14:00 the permission service is switched off. Then one writes down what happens.</p>
<p>14:00, the app shows, &ldquo;Please try again later.&rdquo; Good. 14:02, in the log there are 40 entries with <code>authz_error</code>. Good. 14:05, no alert. 14:10, still none. 14:20, somebody rings up from the test team, &ldquo;Is something broken with you?&rdquo; So the alert was a human being with a telephone.</p>
<p>It turned out that the alert was set to &ldquo;more than 100 per minute&rdquo;. Somebody had once chosen this because it otherwise came too often. Now it is at 20, and in a second place it says, &ldquo;if more than half of all checks fail&rdquo;. 40 out of 40 is a lot, even if 40 is not a lot.</p>
{lab('Draw your home lab from chapter 2.2 in OWASP Threat Dragon and walk it through STRIDE. Then in Juice Shop, cause an ordinary error, such as visiting a page that does not exist, and look at what the response reveals. Compare it with the generic error pattern in this chapter.')}
''', kw=['red team', 'blue team', 'purple team', 'Threat Dragon', 'Juice Shop', 'resilience testing'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Errors mean no. Users see calm messages. Rules live on the server.</p>',
    '<p>STRIDE for each feature, HMAC on round trip data, SRI, JSON not pickle, structured security events.</p>',
    '<p>Team wide threat modelling, central logging with retention, alert tuning and runbooks, failure injection tests.</p>',
    '<p>Security architecture at organisation scale, resilience engineering, measured detection coverage.</p>')}
{grow('Spot fail open code and stack traces.', 'Threat model and log properly.', 'Run resilient, well watched systems.')}
<h3>An hour at the table against a week afterwards</h3>
<p>A team of five sits down for one hour. That is five working hours. They find eight threats, and three of them were not in the plan. To build these three in now costs perhaps two days altogether, since nothing is there yet.</p>
<p>If they are found after the launch, then the same three are a rebuilding. New columns in the database, old data that has to be converted, a second version of the interface because the first is already used by customers. Experience says that this is ten times as much. So 20 days instead of two. And this is the good case, in which somebody friendly found them.</p>
<p>Five hours that save 18 days. And it does not even have to work each time. If only one in four of these hours finds something, then it is still worth it.</p>
<h3>A second example: the cable car in La Paz</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In La Paz, in Bolivia, people go to work by cable car. The city lies in a deep valley, and the cabins float above the roofs, day after day, hundreds of thousands of people. Wara Condori has worked in the control room of one of the lines for nine years.</p>
<p>Before her line was opened, there was a week in which nobody was allowed to touch anything. Twelve people sat in a room with a plan on the wall, and one question went round. &ldquo;What could happen here?&rdquo; Wind. Lightning. A child that puts its hand in the door. Somebody who falls asleep and goes round in circles. &ldquo;I said, a llama,&rdquo; says Wara. Everybody laughed. In the second year there was a llama in the station. There was a page about it.</p>
<p>The most important decision from that week cannot be seen. In every cabin there is a sensor that says whether the door is closed. If the sensor says &ldquo;closed&rdquo;, then the cabin goes. If it says &ldquo;open&rdquo;, then it does not. &ldquo;And if it says nothing at all?&rdquo; somebody had asked. The young engineer had said, &ldquo;Then it will be broken, mostly the doors are closed.&rdquo; There was silence for a moment. Now the line stops if a sensor says nothing. It happens about twice a month. People grumble for four minutes. &ldquo;I would rather have them grumble,&rdquo; says Wara.</p>
<p>The spare parts come in crates with a seal. One morning the seal on one of them was torn. Inside there was a perfectly good clamp, precisely the right one. The mechanic wanted to fit it. Wara sent it back. &ldquo;It may be that it is a good one,&rdquo; she said. &ldquo;But I no longer know it. I only hope it.&rdquo;</p>
<p>In the control room there is a book, and beside it a machine that also writes everything down and sends it to a second station on the other side of the valley. That was a wish of the old boss. &ldquo;If something happens here, then the book is in the same place as the misfortune,&rdquo; he used to say.</p>
<p>And there is a small lamp that blinks once per second, green. It does not say that everything is all right. It says that the thing which would say something if something were not all right is still alive. New people always ask what it is for. In her fourth year it stopped blinking on a Sunday. All the displays were showing good values. They were the values from twenty minutes before. Wara stopped the line, and only then did she look for the fault.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We have tested everything, it works.&rdquo; This usually means that one has tested what is supposed to happen. The customer orders, pays and gets the goods. But nearly everything in this chapter lies in the cases that are not supposed to happen. The service does not reply. The amount is negative. The seal is missing. For each thing that your program is able to do, write one test for &ldquo;it works&rdquo; and one for &ldquo;it is not possible right now&rdquo;. The second one is the one that you will need at night.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through a building that you know and look for things that somebody has thought of beforehand. The emergency exit that opens outwards. The little hammer beside the window in the bus. The lamp above the door that lights up when the power fails. For each of them there was somebody who asked at a table, &ldquo;And what then?&rdquo;</p>
<p>Then look for one place where nobody asked. Perhaps the lift has an emergency button, but nobody at the other end speaks your language. Such a sentence, &ldquo;It has a button, but...&rdquo;, is a threat model. You have just made one.</p>
{recap([
    '<b>A06 design</b>: threat model with STRIDE and the four questions, abuse cases, server side business rules, OWASP SAMM.',
    '<b>A08 integrity</b>: signed code and updates, HMAC on round trip data, SRI on third party scripts, no untrusted pickle or Java serialisation (CWE-502).',
    '<b>A10 errors</b>: fail closed (CWE-636), generic errors with a reference (CWE-209), limits, rollbacks, tested failure paths.',
    '<b>A09 logging</b>: who, what, when, where, outcome as JSON, no secrets, central and tamper resistant, alerts people act on.',
    '<b>Target 2013</b>: alerts existed but were not acted on in time. Tools need process.',
    '<b>Detect</b>: security check errors, signature failures, SRI failures, logging silence.'],
    'Web 3.3: WAF and application monitoring in production.')}
{files('Two tasks: a fail closed wrapper and a log redactor.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does “fail closed” mean for a security check?', ['Close the browser', 'If the check cannot finish, the answer is no', 'Shut down the server', 'Ignore errors'], 1, 'Errors mean no.', 'Failing open lets errors become a yes.')
K.quiz('e', 'What should a user see when an unexpected error happens?', ['A full stack trace', 'A calm generic message with a reference number', 'The database password', 'Nothing at all'], 1, 'Detail goes to logs.', 'Stack traces reveal internals.')
K.quiz('e', 'Which should never be written to logs?', ['User name', 'Time', 'Password', 'Outcome'], 2, 'Secrets.', 'Remove passwords, tokens and card numbers.')
K.quiz('e', 'Which OWASP 2025 category is new and covers error handling?', ['A01', 'A05', 'A10', 'A03'], 2, 'Last on the list.', 'A10:2025 Mishandling of Exceptional Conditions.')
K.quiz('m', 'What does the S in STRIDE stand for?', ['Security', 'Spoofing', 'Session', 'Speed'], 1, 'Pretending to be someone.', 'Then Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege.')
K.quiz('m', 'Where must a discount limit be checked?', ['In the browser only', 'On the server', 'In the CSS', 'In the URL'], 1, 'Browsers can be changed.', 'Server side rules cannot be edited by users.')
K.quiz('m', 'What does Subresource Integrity protect against?', ['Slow pages', 'A third party script being changed', 'Weak passwords', 'SQL injection'], 1, 'Pinned hash.', 'The browser refuses files whose hash differs.')
K.quiz('m', 'Why is Python’s pickle unsafe for untrusted data?', ['It is slow', 'Loading it can run code', 'It is not standard', 'It only works on Windows'], 1, 'CWE-502.', 'Use JSON for data from outside.')
K.quiz('m', 'Why sign a cookie with an HMAC?', ['To make it shorter', 'So any change by the user is detected', 'To hide it', 'To speed it up'], 1, 'Integrity.', 'Without the key nobody can make a valid tag.')
K.quiz('h', 'What lesson does the 2013 Target breach teach about logging?', ['Logs are useless', 'Alerts must be acted on, not just raised', 'Never use monitoring tools', 'Only log errors'], 1, 'People and process.', 'Reports say alerts fired but were not acted on in time.')
K.quiz('h', 'Why remove new line characters from user text before logging?', ['To save space', 'So nobody can add fake log lines', 'For colour', 'For speed'], 1, 'Log injection.', 'One record should stay one line.')
K.quiz('h', 'A busy app suddenly logs nothing for an hour. Best response?', ['Enjoy the quiet', 'Treat the silence as a possible incident and check the pipeline', 'Delete old logs', 'Restart users’ computers'], 1, 'Silence is a signal.', 'It may be a broken pipeline or log tampering.')
K.quiz('x', 'Which CWE is “not failing securely”, also called failing open?', ['CWE-209', 'CWE-502', 'CWE-636', 'CWE-79'], 2, 'Six three six.', 'CWE-209 is sensitive error messages, CWE-502 is deserialisation.')
K.quiz('x', 'What are the four questions of the Threat Modeling Manifesto?', ['Who, what, when, where', 'What are we working on, what can go wrong, what are we going to do about it, did we do a good enough job', 'Plan, do, check, act', 'Detect, respond, recover, learn'], 1, 'A planned conversation.', 'They frame any threat modelling session.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'STRIDE has six letters. A feature has 4 data flow elements. How many element and letter pairs to walk through?', '24', '4 &times; 6.', ['Elements: 4.', 'Letters: 6.', eq('24')], check=24)
K.calc('e', 'An app logs 1,200 security events per hour. How many per day?', '28800', '1,200 &times; 24.', ['Hours: 24.', '1,200 &times; 24.', eq('28,800')], check=28800)
K.calc('e', 'A SHA-384 hash is how many bytes?', '48', '384 / 8.', ['Bits: 384.', '8 bits per byte.', eq('48 bytes')], check=48)
K.calc('m', 'Each log line is 400 bytes. At 28,800 lines a day, kept for 365 days, how many GB? Use 1 GB = 1,000,000,000 bytes, 2 decimals.', '4.2', '400 &times; 28,800 &times; 365.', ['Per day: 11,520,000 bytes.', '&times; 365 = 4,204,800,000.', eq('&asymp; 4.20 GB')], check=round(400 * 28800 * 365 / 1e9, 2))
K.calc('m', 'A permission service fails 0.2% of 50,000 calls a day. With fail open, how many unchecked allows per day?', '100', '50,000 &times; 0.002.', ['Failure rate: 0.2%.', '50,000 &times; 0.002.', eq('100')], check=100)
K.calc('m', 'A retry succeeds 90% of the time after a timeout. Of 100 timeouts, how many end in refusals?', '10', '100 &times; 0.1.', ['Retries that fail: 10%.', 'Those refuse.', eq('10')], check=10)
K.calc('h', 'An HMAC tag is 256 bits. Chance a random guess is a valid tag is 1 in 2^256. What is 256 &times; log10(2), to 1 decimal place, which gives the number of zeros?', '77.1', '256 &times; 0.30103.', ['log10(2) &asymp; 0.30103.', '256 &times; 0.30103 &asymp; 77.06.', eq('&asymp; 77.1')], check=77.1)
K.calc('h', 'An alert fires 50 times a week and 5 are real incidents. What is its precision as a percent?', '10', '5 / 50.', ['True alerts: 5.', 'All alerts: 50.', eq('10%')], check=10)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('closed', 'e', 'A fail closed wrapper',
         '<p>Write <code>safe_check(fn, *args)</code>. Call <code>fn(*args)</code>. Return True only if it returns exactly True. If it returns anything else, or raises any exception, return False.</p>',
         '''
def safe_check(fn, *args):
    # your code here
    pass
''', [('safe_check(lambda: True)', True), ('safe_check(lambda: "yes")', False), ('safe_check(lambda: 1/0)', False), ('safe_check(lambda x: x > 2, 5)', True)],
         '''
def safe_check(fn, *args):
    try:
        return fn(*args) is True
    except Exception:
        return False
''', 'Only an explicit True allows. Everything else, errors included, is a no.', '<p>In real code also log the error with context, as the fail_closed program shows.</p>')
K.assign('redact', 'm', 'A log redactor',
         '<p>Write <code>redact(event, secret_keys)</code>. event is a dict. Return a new dict where every key in secret_keys has the value <code>"[removed]"</code>, and every string value has <code>\\r</code> and <code>\\n</code> replaced by a space. Do not change the original dict.</p>',
         '''
def redact(event, secret_keys):
    # your code here
    pass
''', [('redact({"user": "a", "password": "x"}, {"password"})', {'user': 'a', 'password': '[removed]'}),
      ('redact({"user": "a\\nb"}, set())', {'user': 'a b'}), ('redact({}, {"token"})', {})],
         '''
def redact(event, secret_keys):
    out = {}
    for k, v in event.items():
        if k in secret_keys:
            out[k] = "[removed]"
        elif isinstance(v, str):
            out[k] = v.replace("\\r", " ").replace("\\n", " ")
        else:
            out[k] = v
    return out
''', 'Build a new dict, replacing secrets and cleaning new lines in strings.', '<p>This keeps logs useful without making them a second copy of your secrets.</p>')

K.must('A06 design', 'Threat model with the four questions and STRIDE, trust boundaries, abuse cases, business rules on the server, OWASP SAMM.')
K.must('A08 integrity', 'Signed code and updates, HMAC on round trip data, SRI with sha384 on third party scripts, never deserialise untrusted pickle or Java objects (CWE-502).')
K.must('A10 errors', 'Fail closed (CWE-636), generic errors with a reference id (CWE-209), size and time limits, transactions roll back, test failure paths.')
K.must('A09 logging', 'Who, what, when, where, outcome in JSON with UTC, no secrets, new lines removed, central and tamper resistant, retention, alerts that people act on.')
K.must('Detect', 'Security check error bursts, signature and SRI failures, stack traces in responses, logging silence (T1562, T1070). Target 2013: alerts need action.')

T = K.topic(
    slug='eh-design', topic='eh-design', step=(3, 'Logins, design and watching', 'eh-w3', 'Authentication, secure design, integrity, logging, error handling and watching applications in production.', 'Defending web applications'),
    title='Secure design, integrity, logging and safe error handling (OWASP A06, A08, A09, A10:2025)', short='Design, integrity, logging, errors', badge='3.2', minutes=85,
    lead='How defenders design security in and keep it working when things go wrong: threat modelling with STRIDE, integrity with signatures, HMAC and SRI, failing closed and generic errors, and security logging that leads to action.',
    desc='insecure design, A06:2025, threat modelling, STRIDE, abuse case, OWASP SAMM, integrity, A08:2025, HMAC, Subresource Integrity, SRI, deserialisation, CWE-502, pickle, A10:2025, exceptional conditions, fail closed, fail open, CWE-636, CWE-209, generic error, A09:2025, security logging, OWASP Logging Vocabulary, structured logging, redaction, Target 2013, Threat Dragon',
    summary='The four design and operations risks, threat modelling, integrity checks, safe error handling, security logging, setup, detection and team roles.',
    keywords=['threat modelling', 'STRIDE', 'fail closed', 'security logging', 'SRI', 'A10:2025'],
    recap='<p>Plan security with threat models, check the integrity of code and data, make every error a safe no, and log security events that lead to action.</p>',
    added='2026-12-02')
