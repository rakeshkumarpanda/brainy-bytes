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
{talk('The first chapters of this section were about specific coding mistakes. This chapter covers four OWASP Top 10:2025 categories that are about how software is designed, trusted, watched and how it behaves when things go wrong. A06 Insecure Design means the plan itself was missing a protection, so perfect code cannot fix it. A08 Software or Data Integrity Failures means trusting code or data that nobody checked, such as unsigned updates or data that comes back from users. A09 Security Logging and Alerting Failures means not noticing an attack, or noticing and not acting. A10 Mishandling of Exceptional Conditions is new in 2025 and covers what software does when something unexpected happens, such as a timeout, and especially when it fails open. A famous logging lesson comes from the 2013 Target breach, where reports say the monitoring tools did raise alerts, but they were not acted on in time. Tools only help if people and processes respond.')}
{risk('If security is not designed in, if code and data are trusted without checks, if attacks are not logged and alerted, or if errors make checks quietly pass, then attacks succeed and go unnoticed even when each line of code looks fine.')}
{table(['Category', 'In one line', 'Main defence'], [
    ['A06:2025 Insecure Design', 'The plan lacked a protection', 'Threat modelling, abuse cases, secure design patterns'],
    ['A08:2025 Software or Data Integrity Failures', 'Unchecked code or data was trusted', 'Signatures, HMAC, SRI, safe deserialisation'],
    ['A09:2025 Security Logging and Alerting Failures', 'Attacks not seen or not acted on', 'Structured security events, central logs, tuned alerts, response'],
    ['A10:2025 Mishandling of Exceptional Conditions', 'Errors handled unsafely', 'Fail closed, generic errors, limits, tested failure paths']])}
''', kw=['A06:2025', 'A08:2025', 'A09:2025', 'A10:2025', 'insecure design', 'integrity failures', 'logging failures', 'exceptional conditions', 'Target 2013'])

K.lesson('design', 'A06: design security in with threat modelling', f'''
{talk('Threat modelling is a planned conversation before building: what are we making, what can go wrong, what will we do about it, and did we do a good job. Those four questions come from the Threat Modeling Manifesto. A popular way to find what can go wrong is STRIDE, from Microsoft, which stands for Spoofing, Tampering, Repudiation, Information disclosure, Denial of service and Elevation of privilege. Draw how data flows, then walk each part through the six letters. Write abuse cases next to use cases, for example “a customer applies the same gift card twice”, and design limits for them. Business rules such as prices, discounts and limits must always be checked on the server, because anything in the browser can be changed. OWASP SAMM helps teams measure and grow these habits over time.')}
{run('stride')}
{run('limits')}
{steps('A one hour threat modelling session', ['Draw the feature: users, services, data stores and the arrows between them.',
       'Mark trust boundaries, where data crosses from less trusted to more trusted parts.',
       'For each element, walk through STRIDE and write down threats.',
       'For each threat, choose a design answer, an owner and a test.',
       'Write abuse cases next to use cases in the backlog.',
       'Revisit when the design changes.'])}
''', kw=['threat modelling', 'STRIDE', 'Threat Modeling Manifesto', 'data flow diagram', 'trust boundary', 'abuse case', 'business logic', 'server side validation', 'OWASP SAMM', 'secure design patterns'])

K.lesson('integrity', 'A08: check the integrity of code and data', f'''
{talk('Integrity means being sure something has not been changed by anyone who should not change it. For code, that means updates and packages are signed and checked, which chapter 1.3 covered, and scripts loaded from other servers are pinned with Subresource Integrity, so the browser refuses a changed file. For data, anything that leaves your server and comes back, such as a cookie or a hidden form field, must be signed with an HMAC or kept on the server, so changes are detected. The most serious integrity bug is unsafe deserialisation, CWE-502. Some formats, such as Python’s pickle and Java’s native serialisation, can run code while loading. Never load them from untrusted sources. Use data only formats such as JSON, and validate the result.')}
{run('hmac_sign')}
{run('sri')}
{show('data only parsing in Python', DESER, {3: 'JSON can only produce plain data.', 6: 'The Python documentation itself warns never to unpickle untrusted data.'}, 'python')}
''', kw=['integrity', 'HMAC', 'signed cookie', 'Subresource Integrity', 'SRI', 'sha384', 'deserialisation', 'CWE-502', 'pickle', 'Java serialization', 'JSON', 'signed updates'])

K.lesson('errors', 'A10: handle the unexpected safely', f'''
{talk('Software meets the unexpected all the time: services time out, disks fill up, data arrives broken. A10, new in the 2025 list, is about handling those moments safely. The most important rule is to fail closed. If a security check cannot finish, the answer is no, never yes. The animation shows what happens otherwise. Second, error messages shown to users must be generic, with a reference number, while full detail goes to the log, because stack traces reveal internals, which is CWE-209. Third, put limits on everything, such as request size, time and number of items, so unusual input cannot exhaust resources. Fourth, if a multi step action fails halfway, roll it back, so no half finished state is left behind. Finally, test these paths on purpose.')}
{viz('ehfail')}
{run('fail_closed')}
{show('one central error handler in Java (Spring)', JAVA_ERR, {6: 'Catches anything not handled elsewhere.', 8: 'Full detail, with a reference id, goes to the log.', 9: 'The user sees only a calm message and the reference.'}, 'java')}
{table(['Exceptional condition', 'Unsafe handling', 'Safe handling'], [
    ['Security check errors', 'Catch and continue (fail open)', 'Treat as deny, log, alert on repeats'],
    ['Unhandled exception', 'Stack trace shown to the user', 'Generic page with a reference id'],
    ['Huge or endless input', 'Read it all into memory', 'Size, time and count limits'],
    ['Failure halfway through a transfer', 'Money taken but not delivered', 'Database transaction, roll back'],
    ['Dependency down', 'Retry forever', 'Timeouts, limited retries, circuit breaker']])}
''', kw=['A10:2025', 'exceptional conditions', 'fail closed', 'fail open', 'CWE-636', 'CWE-209', 'stack trace', 'generic error', 'resource limits', 'transaction', 'rollback', 'circuit breaker', 'timeout'])

K.lesson('logging', 'A09: log security events and act on them', f'''
{talk('Logs are how defenders see. Log the events that matter for security: sign ins and failures, access refused, admin actions, changes to permissions, MFA and passwords, input validation failures and high value transactions. Each event should say who, what, when, where and the outcome, in a structured format such as JSON, with times in UTC. Never log secrets such as passwords, tokens or full card numbers, and remove new lines from user text so nobody can add fake log lines. Send logs to a central place the application cannot edit, such as a SIEM, and keep them long enough to investigate, often a year or more. Most important, logs must lead to alerts, and alerts must lead to people acting. OWASP’s Logging Vocabulary suggests standard event names such as authn_login_fail, which makes alert rules easier to share.')}
{run('good_logs')}
{table(['Log this', 'Never log this'], [
    ['Sign in success and failure, with user and address', 'Passwords, even wrong ones'],
    ['Access refused, with user, resource and rule', 'Session ids and tokens'],
    ['Admin actions and permission changes', 'Full card numbers or bank details'],
    ['MFA, password and recovery changes', 'Health or other sensitive personal data unless required'],
    ['Validation failures and unusual errors', 'Encryption keys and connection strings']])}
''', kw=['A09:2025', 'security logging', 'structured logging', 'JSON logs', 'OWASP Logging Vocabulary', 'authn_login_fail', 'log injection', 'redaction', 'UTC', 'retention', 'SIEM', 'NIST SP 800-92', 'alerting'])

K.lesson('setup', 'Setting it up', f'''
{talk('These tools make the habits in this chapter practical.')}
{setup('Design, integrity and logging tools', [
    ['Threat modelling', 'OWASP Threat Dragon (free, runs in the browser or as a desktop app), or Microsoft Threat Modeling Tool on Windows'],
    ['Structured logs in Python', '<code>pip install structlog</code>, or the standard logging module with a JSON formatter'],
    ['Structured logs in Java', 'Logback with <code>logstash-logback-encoder</code> for JSON output'],
    ['Ship logs to a SIEM', 'Wazuh agent or Filebeat reading the JSON log file, covered in Section 5'],
    ['SRI hashes', '<code>openssl dgst -sha384 -binary chart.js | openssl base64 -A</code>'],
    ['Failure testing', 'Use a test environment and tools such as Toxiproxy to add delays and errors between services, then check that checks fail closed']])}
''', kw=['setup', 'OWASP Threat Dragon', 'Microsoft Threat Modeling Tool', 'structlog', 'logstash-logback-encoder', 'Filebeat', 'Wazuh agent', 'openssl dgst', 'Toxiproxy', 'chaos testing'])

K.lesson('detect', 'Detecting design, integrity and error problems', f'''
{detect('Signals to watch', [
    ['Bursts of authz_error or other security check errors', 'Application logs, SIEM', 'Check the dependency, confirm checks failed closed'],
    ['Stack traces in responses', 'Web scanners, response monitoring', 'Fix the error handler, generic pages only'],
    ['HMAC or signature check failures', 'Application logs', 'Someone is changing signed data, review the client'],
    ['SRI failures reported in the browser', 'CSP and reporting endpoints', 'A third party file changed, investigate before updating the hash'],
    ['Business limit hits, such as repeated gift card refusals', 'Application logs', 'Possible abuse of a business rule'],
    ['Logging pipeline gaps', 'SIEM health checks, heartbeat events', 'Restore logging, treat silence as an incident']])}
{talk('One more signal deserves its own line: silence. If a busy application suddenly logs nothing, that is not a quiet day, it is a broken pipeline or someone hiding their tracks. Many SIEMs can alert when an expected source goes quiet.')}
{attck([
    ['Defense Impairment: impair defenses, disable or modify tools (T1562)', 'Detect: logging gaps and heartbeat alerts.'],
    ['Defense Impairment: indicator removal, clear logs (T1070)', 'Prevent: central logs the app cannot edit. Detect: log deletion events.'],
    ['Execution through unsafe deserialisation (via T1190)', 'Prevent: data only formats, no untrusted pickle or Java serialisation.']])}
''', kw=['detection', 'heartbeat', 'logging gaps', 'T1562', 'T1070', 'signature failure', 'stack trace', 'business rule abuse'])

K.lesson('teams', 'Red, Blue and Purple on design and resilience', f'''
{teams('Reviews designs for missing controls and business rule abuse, and with permission tests how the app behaves when dependencies fail, reporting any check that fails open.',
       'Runs threat modelling for new features, signs and checks code and data, logs security events in a standard vocabulary, and tunes alerts that people act on.',
       'Breaks a dependency on purpose in a test environment, checks the app fails closed, the error is logged and the alert reaches the on call engineer.')}
{lab('Draw your home lab from chapter 2.2 in OWASP Threat Dragon and walk it through STRIDE. Then in Juice Shop, cause an ordinary error, such as visiting a page that does not exist, and look at what the response reveals. Compare it with the generic error pattern in this chapter.')}
''', kw=['red team', 'blue team', 'purple team', 'Threat Dragon', 'Juice Shop', 'resilience testing'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that errors should never make a check pass. A student threat models a feature, signs data and writes structured logs. A professional runs threat modelling across teams and builds alerting people trust. An expert designs systems that stay safe under failure and measures it.')}
{ladder(
    '<p>Errors mean no. Users see calm messages. Rules live on the server.</p>',
    '<p>STRIDE for each feature, HMAC on round trip data, SRI, JSON not pickle, structured security events.</p>',
    '<p>Team wide threat modelling, central logging with retention, alert tuning and runbooks, failure injection tests.</p>',
    '<p>Security architecture at organisation scale, resilience engineering, measured detection coverage.</p>')}
{grow('Spot fail open code and stack traces.', 'Threat model and log properly.', 'Run resilient, well watched systems.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
