# Web 1.2: security misconfiguration and secure headers (OWASP A02:2025). Checked against the OWASP Top 10:2025
# list, the OWASP Secure Headers Project, MDN pages on Strict-Transport-Security (preload needs max-age of at least
# 31536000 with includeSubDomains), Content-Security-Policy, X-Content-Type-Options, Referrer-Policy and
# Permissions-Policy, RFC 6265bis cookie prefixes (__Host-), the MDN HTTP Observatory (which replaced Mozilla
# Observatory in 2024), CIS Benchmarks, UpGuard's report on Microsoft Power Apps portals (August 2021, 38 million
# records exposed by a default setting) and Toyota's statement of May 2023 (vehicle data of about 2.15 million
# customers in Japan reachable for about ten years because of a cloud setting).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-misconfig')
K = Kit()

K.code('header_audit', r'''
# Check one response's headers against a simple hardening list
headers = {
    "Server": "nginx/1.18.0",
    "Strict-Transport-Security": "max-age=86400",
    "X-Content-Type-Options": "nosniff",
    "Set-Cookie": "session=ab12; Path=/; HttpOnly",
}

def audit(h):
    found = []
    hsts = h.get("Strict-Transport-Security", "")
    if "max-age=" not in hsts:
        found.append("add Strict-Transport-Security")
    elif int(hsts.split("max-age=")[1].split(";")[0]) < 31536000:
        found.append("HSTS max-age should be at least 31536000")
    for need in ("Content-Security-Policy", "Referrer-Policy"):
        if need not in h:
            found.append("add " + need)
    if h.get("X-Content-Type-Options", "").lower() != "nosniff":
        found.append("add X-Content-Type-Options: nosniff")
    cookie = h.get("Set-Cookie", "")
    for flag in ("Secure", "HttpOnly", "SameSite"):
        if cookie and flag.lower() not in cookie.lower():
            found.append(f"cookie needs {flag}")
    if any(ch.isdigit() for ch in h.get("Server", "")):
        found.append("hide the server version (and keep it patched)")
    return found

for item in audit(headers):
    print("-", item)
''')

K.code('drift', r'''
# Configuration drift: compare the live settings with the approved baseline
baseline = {"debug": False, "directory_listing": False, "tls_min": "1.2", "admin_panel_public": False,
            "default_accounts": 0, "error_detail": "generic"}
live = {"debug": True, "directory_listing": False, "tls_min": "1.0", "admin_panel_public": False,
        "default_accounts": 1, "error_detail": "generic", "sample_app_installed": True}

for key in sorted(set(baseline) | set(live)):
    want, have = baseline.get(key, "(not in baseline)"), live.get(key, "(missing)")
    if want != have:
        print(f"DRIFT  {key:22s} baseline={want!s:18s} live={have}")
''')

K.code('error_page', r'''
# A safe error handler: a short message and a reference for the user, full details only in the server log
import traceback, uuid

def handle(func):
    try:
        return 200, func()
    except Exception:
        ref = uuid.uuid4().hex[:8]
        server_log = f"[{ref}] " + traceback.format_exc().splitlines()[-1]
        print("server log:", server_log)            # stays on the server
        return 500, f"Something went wrong. Please quote reference {ref}."

def broken():
    return {"total": 10 / 0}

status, body = handle(broken)
print("user sees :", status, body.split("reference")[0] + "reference ********")
''')

NGINX = '''server {
    listen 443 ssl;
    server_tokens off;
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
    add_header Content-Security-Policy "default-src 'self'; frame-ancestors 'none'; object-src 'none'" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
    autoindex off;
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'A02: when the settings are the weakness', f'''
{talk('Security misconfiguration means the software itself is fine, but it was set up in an unsafe way. A test page left on a live server, an admin panel open to the whole internet, a default password never changed, error pages that show the inside of the program, a cloud storage folder set to public by mistake. It rose to number two on the OWASP Top 10 for 2025 because modern apps have so many settings, across web servers, frameworks, containers and cloud services, and one wrong switch can expose everything. In August 2021 the security firm UpGuard reported that 38 million records, including vaccination data, were readable through Microsoft Power Apps portals, because a data feature was public by default and many organisations did not change it. In May 2023 Toyota said vehicle data of about 2.15 million customers in Japan had been reachable for about ten years because of a cloud setting. Nobody broke anything. The doors had simply been left open.')}
{risk('A single unsafe setting, such as a public storage bucket, a debug mode left on or a default admin password, can expose a whole system without any clever attack at all.')}
{wwh('Misconfiguration is any setting that makes a system less safe than it should be: defaults, extras, open access, chatty errors or missing hardening.',
     'Systems have thousands of settings across many layers, defaults favour ease of use over safety, and live settings drift from what was approved.',
     'Start from a hardened baseline, remove what you do not need, set security headers, keep errors generic, store configuration as code, and scan for drift continuously.')}
{table(['Common misconfiguration', 'Why it hurts'], [
    ['Default or shared admin passwords', 'Anyone who reads the manual can sign in'],
    ['Debug mode on in production', 'Shows code, settings and sometimes a live console'],
    ['Detailed error pages', 'Reveal file paths, versions and database names'],
    ['Directory listing', 'Lists every file in a folder, including backups'],
    ['Sample apps and unused features left installed', 'Extra code that nobody patches'],
    ['Public cloud storage or databases', 'Data readable by anyone who finds the address'],
    ['Missing security headers', 'Browsers do not get the extra protections they could apply'],
    ['Over wide CORS settings', 'Any website can read your API answers with the user’s cookies']])}
''', kw=['security misconfiguration', 'A02:2025', 'default password', 'debug mode', 'error pages', 'directory listing', 'public bucket', 'Power Apps 2021', 'Toyota 2023', 'CORS'])

K.lesson('headers', 'Security headers: free protection from the browser', f'''
{talk('When a server sends a web page, it also sends headers, short lines of instructions for the browser. Some of them switch on strong protections at no cost. Strict Transport Security tells the browser to use https only for this site, for as long as max-age says. Content Security Policy lists where scripts, styles and frames may come from, which blocks most injected scripts. The frame-ancestors part of it, or the older X-Frame-Options header, stops other sites from showing your page inside a hidden frame. X-Content-Type-Options set to nosniff stops the browser from guessing file types. Referrer-Policy limits how much of your address is shared with other sites. Permissions-Policy switches off features like the camera that the page does not need. Cookies have their own flags: Secure, HttpOnly and SameSite, and the __Host- name prefix that locks a cookie to one exact host. You can check any site you run with the free MDN HTTP Observatory.')}
{viz('ehheaders')}
{run('header_audit')}
{table(['Header', 'Good value', 'Protects against'], [
    ['Strict-Transport-Security', '<code>max-age=63072000; includeSubDomains</code>', 'Downgrade to http, cookie theft on public WiFi'],
    ['Content-Security-Policy', "<code>default-src 'self'; object-src 'none'</code>", 'Injected scripts (XSS), unwanted plugins'],
    ['CSP frame-ancestors or X-Frame-Options', "frame-ancestors 'none' or DENY", 'Clickjacking'],
    ['X-Content-Type-Options', 'nosniff', 'Files treated as a different type'],
    ['Referrer-Policy', 'strict-origin-when-cross-origin', 'Leaking full addresses with tokens in them'],
    ['Permissions-Policy', 'camera=(), microphone=()', 'Misuse of device features'],
    ['Set-Cookie flags', '__Host- prefix, Secure, HttpOnly, SameSite=Lax', 'Cookie theft and cross site requests']])}
''', kw=['security headers', 'HSTS', 'Strict-Transport-Security', 'Content-Security-Policy', 'CSP', 'frame-ancestors', 'X-Frame-Options', 'nosniff', 'Referrer-Policy', 'Permissions-Policy', 'cookie flags', '__Host-', 'HTTP Observatory'])

K.lesson('harden', 'Hardening a web server step by step', f'''
{talk('Hardening means starting from a safe baseline instead of the defaults. The Center for Internet Security publishes free CIS Benchmarks for web servers, operating systems, databases and cloud accounts, which list each recommended setting and why. A practical routine is: remove what you do not use, turn off version banners and directory listings, add the security headers, require modern TLS, set generic error pages, protect admin pages with network rules and multi factor sign in, and change every default password. Then write the settings down as code, so every new server gets the same safe setup automatically.')}
{show('nginx: a hardened site block (lab example)', NGINX, {3: 'Hides the nginx version number in headers and error pages.', 4: 'Browsers use https only for two years, including subdomains.', 5: 'Scripts only from this site, no plugins, no framing.', 10: 'No automatic file listings for folders without an index page.'}, 'nginx')}
{steps('A hardening routine', ['Start from the CIS Benchmark for your server and operating system.',
       'Remove sample apps, unused modules and unused accounts.',
       'Change every default password, and use unique strong ones.',
       'Turn off version banners, directory listing and debug modes.',
       'Add the security headers and require TLS 1.2 or newer.',
       'Put admin pages behind a VPN or allow list plus multi factor sign in.',
       'Keep the settings in version control and apply them automatically.'])}
{run('error_page')}
''', kw=['hardening', 'CIS Benchmarks', 'baseline', 'server_tokens', 'autoindex', 'TLS 1.2', 'admin panel', 'generic errors', 'configuration as code', 'nginx'])

K.lesson('drift', 'Configuration as code and drift detection', f'''
{talk('Servers change over time. Someone turns on debug mode to fix a problem and forgets to turn it off. A new feature arrives with a public setting. This slow movement away from the approved settings is called configuration drift. The defence is to keep the approved configuration as code, in a repository with reviews, apply it with automation tools such as Ansible or Terraform, and compare the live state with the code regularly. Cloud providers offer services that do this continuously and flag public buckets or open ports. Wazuh, from the home lab chapter, includes configuration assessment against CIS Benchmarks.')}
{run('drift')}
{detect('Signals of risky configuration', [
    ['Live setting differs from the baseline', 'Configuration scanners, Wazuh SCA, cloud posture tools', 'Revert through the code pipeline, find out who changed it'],
    ['Storage bucket or database made public', 'Cloud audit logs and posture alerts', 'Make it private at once, check access logs for downloads'],
    ['Debug or test endpoints answering', 'Scheduled scans of your own sites', 'Turn off, add a test to stop it returning'],
    ['Stack traces in responses', 'Web logs, response scanning', 'Switch to generic errors']])}
{note('Fixing a public bucket is not the end. Read its access logs to learn whether anyone downloaded the data, because that decides whether people must be told.', 'warn')}
''', kw=['configuration drift', 'configuration as code', 'Ansible', 'Terraform', 'Wazuh SCA', 'cloud posture', 'CSPM', 'baseline', 'audit logs'])

K.lesson('teams', 'Red, Blue and Purple on misconfiguration', f'''
{talk('Misconfiguration is one of the most common findings in authorised tests, because it is easy to spot from outside: a missing header, a version banner, an admin login page reachable from anywhere. The Blue team wins this one by automation: every change goes through code, every environment is scanned, and drift raises a ticket. A Purple exercise might deliberately switch on debug mode on a test server and time how long the scanners take to notice.')}
{teams('With permission, reviews the test copy of the site for exposed admin pages, missing headers, default accounts and chatty errors, and reports each with the exact setting.',
       'Keeps hardened baselines as code, scans every environment daily, and treats any drift as a ticket with an owner.',
       'Plants an agreed misconfiguration on a test server, such as debug mode on, and measures how long until it is detected and reverted.')}
{lab('Start your own Juice Shop or DVWA from the home lab chapter and check its headers in the browser’s developer tools (Network tab). Paste them into the animation above. Then put nginx in front of it with the hardened block from this chapter and check again.')}
''', kw=['red team', 'blue team', 'purple team', 'automation', 'scanning', 'drift ticket', 'Juice Shop', 'developer tools'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that defaults are often unsafe and that error pages should not show code. A student can add security headers and harden a server with a CIS Benchmark. A professional manages configuration as code across many systems and runs drift detection. An expert designs secure by default platforms, so that the safe setting is the one people get without trying.')}
{ladder(
    '<p>Change default passwords, hide errors, close what you do not use, and check your site’s headers.</p>',
    '<p>HSTS, CSP, frame-ancestors, nosniff, Referrer-Policy, cookie flags and prefixes, CIS Benchmarks, generic error handling.</p>',
    '<p>Configuration as code with reviews, drift detection, cloud posture management, scanning every environment, exceptions with owners and expiry dates.</p>',
    '<p>Secure by default platforms and paved roads, policy as code that blocks unsafe settings before deployment, and measuring configuration risk across an organisation.</p>')}
{grow('Spot unsafe defaults and missing headers.', 'Harden a server and its headers from a benchmark.', 'Run configuration as code with drift detection.')}
''', kw=['beginner', 'expert', 'hardening career'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>A02:2025</b>: misconfiguration is number two. Power Apps 2021 (38 million records), Toyota 2023 (about 2.15 million customers, about ten years).',
    '<b>Usual suspects</b>: default passwords, debug mode, chatty errors, directory listing, sample apps, public storage, wide CORS.',
    '<b>Headers</b>: HSTS (max-age at least 31536000), CSP, frame-ancestors, nosniff, Referrer-Policy, Permissions-Policy, cookie flags and __Host-.',
    '<b>Hardening</b>: CIS Benchmarks, remove extras, hide versions, generic errors, admin behind VPN and MFA.',
    '<b>Drift</b>: configuration as code, automated apply, continuous comparison, check access logs after any exposure.'],
    'Web 1.3: software supply chain defence (A03).')}
{files('Two tasks: a header grader and a cookie flag checker.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is security misconfiguration?', ['A bug in the CPU', 'Software set up in an unsafe way, such as defaults or open settings', 'A strong password', 'A firewall rule'], 1, 'Settings, not code.', 'The software may be fine, but its settings are not.')
K.quiz('e', 'Which header tells browsers to use https only for a site?', ['Referrer-Policy', 'Strict-Transport-Security', 'X-Powered-By', 'Server'], 1, 'HSTS.', 'max-age says for how long.')
K.quiz('e', 'What should a public error page show?', ['The full stack trace', 'A short message and a reference number', 'The database password', 'The source code'], 1, 'Details stay on the server.', 'Log details privately, show a generic message.')
K.quiz('e', 'What is the first thing to do with a default admin password?', ['Share it', 'Change it to a unique strong one', 'Write it on the server', 'Leave it'], 1, 'Defaults are public.', 'Manuals publish them.')
K.quiz('m', 'Which header part stops other sites from framing your page?', ['nosniff', "CSP frame-ancestors (or X-Frame-Options)", 'Referrer-Policy', 'Server'], 1, 'Clickjacking.', "frame-ancestors 'none' blocks every framer.")
K.quiz('m', 'Which three cookie flags should a session cookie usually have?', ['Path, Domain, Expires', 'Secure, HttpOnly, SameSite', 'Max-Age, Size, Name', 'Public, Open, Shared'], 1, 'Transport, script, cross site.', 'Plus the __Host- prefix where possible.')
K.quiz('m', 'What is configuration drift?', ['A slow network', 'Live settings moving away from the approved baseline over time', 'A cloud region', 'A type of malware'], 1, 'Slowly changing.', 'Detect it by comparing live state with code.')
K.quiz('m', 'Why hide version numbers in Server headers?', ['It makes pages faster', 'It gives attackers less help, though patching matters far more', 'Browsers need it', 'It is the law'], 1, 'Less information.', 'Hiding is a small extra. Patching is the real fix.')
K.quiz('m', 'Where do you find free, detailed hardening settings for servers and cloud accounts?', ['CIS Benchmarks', 'Social media', 'The app store', 'Spam folders'], 0, 'Center for Internet Security.', 'Each setting comes with the reason for it.')
K.quiz('h', 'A storage bucket was public for a week. It is private now. What must happen next?', ['Nothing', 'Read its access logs to learn whether data was downloaded', 'Delete the logs', 'Make it public again'], 1, 'Was it read?', 'That decides who must be told.')
K.quiz('h', 'What is the minimum HSTS max-age for the browser preload list?', ['86400', '31536000 (one year)', '60', '3600'], 1, 'One year in seconds.', 'Preload also needs includeSubDomains.')
K.quiz('h', "Why does 'unsafe-inline' weaken a Content Security Policy?", ['It is slow', 'It allows inline scripts, which is how most injected scripts run', 'It blocks fonts', 'It breaks https'], 1, 'Inline is the danger.', 'Use nonces or hashes instead.')
K.quiz('x', 'In the style of a cloud security exam: what turned the Power Apps case into a large exposure?', ['A new exploit', 'A data feature that was public by default and left unchanged', 'Weak encryption', 'A phishing email'], 1, 'Defaults.', 'Secure by default settings prevent this class of problem.')
K.quiz('x', 'Which tool family continuously finds public buckets and open ports in cloud accounts?', ['Compilers', 'Cloud security posture management (CSPM)', 'Spreadsheets', 'Debuggers'], 1, 'Posture.', 'CSPM compares cloud settings with policy all the time.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'How many seconds are in 365 days (the HSTS one year value)?', '31536000', '365 &times; 24 &times; 3600.', ['24 &times; 3600 = 86,400 s a day.', '&times; 365.', eq('31,536,000')], check=365 * 86400)
K.calc('e', 'max-age=63072000 is how many days?', '730', '/ 86,400.', ['One day = 86,400 s.', '63,072,000 / 86,400.', eq('730 days, two years')], check=63072000 / 86400)
K.calc('e', 'A grader gives 2 points per good header and 1 per weak one. 4 good, 2 weak, 1 missing. Score?', '10', '4 &times; 2 + 2 &times; 1.', ['Good: 8.', 'Weak: 2, missing: 0.', eq('10 of 14')], check=10)
K.calc('m', 'A scan finds 9 drifted settings across 3 servers, equally spread. How many per server?', '3', '9 / 3.', ['Equal spread.', '9 / 3.', eq('3')], check=3)
K.calc('m', 'Toyota’s exposure lasted about 10 years. Roughly how many days is that, ignoring leap days?', '3650', '10 &times; 365.', ['One year &asymp; 365 days.', '10 &times; 365.', eq('3,650 days')], check=3650)
K.calc('m', 'A team fixes 12 of 40 findings in week 1 and 60% of the rest in week 2. How many remain?', '11.2', '28 &times; 0.4.', ['Left after week 1: 28.', '40% of 28 remain.', eq('11.2, so about 11 findings')], check=round(28 * 0.4, 1))
K.calc('h', 'An organisation has 250 servers. Scans show 2% drift each week and fixing clears it within the week. How many drifted servers to fix in a 52 week year?', '260', '250 &times; 0.02 &times; 52.', ['Drift a week: 5 servers.', '&times; 52.', eq('260 fixes a year')], check=250 * 0.02 * 52)
K.calc('h', '38 million records exposed. If 0.5% were downloaded, how many records?', '190000', '0.005 &times; 38,000,000.', ['0.5% = 0.005.', '0.005 &times; 38,000,000.', eq('190,000')], check=0.005 * 38_000_000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('grade', 'e', 'Count missing headers',
         '<p>Write <code>missing(headers)</code>. headers is a dict whose keys may be in any letter case. Return the sorted list of these names that are absent (compare without case): <code>Strict-Transport-Security</code>, <code>Content-Security-Policy</code>, <code>X-Content-Type-Options</code>, <code>Referrer-Policy</code>.</p>',
         '''
NEED = ["Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options", "Referrer-Policy"]

def missing(headers):
    # your code here
    pass
''', [('missing({})', sorted(["Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options", "Referrer-Policy"])),
      ('missing({"strict-transport-security": "max-age=1", "content-security-policy": "x"})', ['Referrer-Policy', 'X-Content-Type-Options']),
      ('missing({"Strict-Transport-Security": "a", "Content-Security-Policy": "b", "X-Content-Type-Options": "c", "Referrer-Policy": "d"})', [])],
         '''
NEED = ["Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options", "Referrer-Policy"]

def missing(headers):
    have = {k.lower() for k in headers}
    return sorted(n for n in NEED if n.lower() not in have)
''', 'Lower case the keys you have, then test each needed name in lower case.', '<p>Header names are not case sensitive in HTTP, so a real checker must ignore case.</p>')
K.assign('cookie', 'm', 'Cookie flag checker',
         '<p>Write <code>cookie_issues(line)</code> for a Set-Cookie value such as <code>"sid=1; Path=/; Secure"</code>. Return the sorted list of flags missing among <code>Secure</code>, <code>HttpOnly</code> and <code>SameSite</code> (SameSite counts if any SameSite=... part is present). Ignore case.</p>',
         '''
def cookie_issues(line):
    # your code here
    pass
''', [('cookie_issues("sid=1; Path=/; Secure")', ['HttpOnly', 'SameSite']), ('cookie_issues("sid=1; secure; httponly; samesite=Lax")', []),
      ('cookie_issues("sid=1")', ['HttpOnly', 'SameSite', 'Secure'])],
         '''
def cookie_issues(line):
    parts = [p.strip().lower() for p in line.split(";")[1:]]
    out = []
    if "secure" not in parts:
        out.append("Secure")
    if "httponly" not in parts:
        out.append("HttpOnly")
    if not any(p.startswith("samesite=") for p in parts):
        out.append("SameSite")
    return sorted(out)
''', 'Split on the separator, skip the first part (the name and value), lower case the rest.', '<p>Browsers apply these flags only if the server sends them, so a quick check on every Set-Cookie is worth it.</p>')

K.must('A02:2025', 'Misconfiguration is number two. Defaults, debug mode, chatty errors, directory listing, sample apps, public storage, wide CORS. Power Apps 2021, Toyota 2023.')
K.must('Headers', 'HSTS max-age at least 31536000 (preload adds includeSubDomains), CSP without unsafe-inline, frame-ancestors, nosniff, Referrer-Policy, Permissions-Policy.')
K.must('Cookies', 'Secure, HttpOnly, SameSite=Lax or Strict, __Host- prefix. Check with the MDN HTTP Observatory.')
K.must('Hardening', 'CIS Benchmarks, remove extras, change defaults, hide versions, generic errors with a reference, admin pages behind VPN and MFA.')
K.must('Drift', 'Configuration as code, reviewed and applied automatically, compared with live state, cloud posture tools, read access logs after any exposure.')

T = K.topic(
    slug='eh-misconfig', topic='eh-misconfig', step=(1, 'Who may do what', 'eh-w1', 'Access control, configuration and the software supply chain: the top three risks of the OWASP Top 10:2025.', 'Defending web applications'),
    title='Security misconfiguration and secure headers (OWASP A02:2025)', short='Misconfiguration and headers', badge='1.2', minutes=70,
    lead='How defenders stop unsafe settings: the usual misconfigurations, security headers and cookie flags, hardening a web server with CIS Benchmarks, generic error pages, configuration as code and drift detection.',
    desc='security misconfiguration, A02:2025, default password, debug mode, error page, directory listing, security headers, HSTS, CSP, frame-ancestors, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, cookie flags, __Host-, CIS Benchmarks, nginx hardening, configuration drift, configuration as code, Power Apps, Toyota',
    summary='Common misconfigurations, security headers and cookie flags, server hardening, generic errors, configuration as code and drift detection.',
    keywords=['misconfiguration', 'security headers', 'HSTS', 'CSP', 'cookie flags', 'CIS Benchmarks', 'drift'],
    recap='<p>Start from a hardened baseline, send the security headers, keep errors generic, keep configuration as code and catch drift before anyone else does.</p>',
    added='2026-12-02')
