# Web 2.3: CSRF and clickjacking defence. Checked against the OWASP Cross-Site Request Forgery Prevention Cheat Sheet,
# the OWASP Clickjacking Defense Cheat Sheet, MDN pages on SameSite cookies, Sec-Fetch-Site, the Origin header,
# X-Frame-Options and the CSP frame-ancestors directive, web.dev "Protect your resources from web attacks with Fetch
# Metadata", the Chromium SameSite=Lax by default rollout (starting with Chrome 80 in February 2020), CWE-352 and its
# mapping to OWASP A01 Broken Access Control, Python's secrets and hmac documentation, the Gmail filter CSRF case of
# December 2007 that cost web designer David Airey his domain, the naming of clickjacking by Jeremiah Grossman and
# Robert Hansen in 2008, and the Twitter "Don't Click" clickjacking worm of February 2009.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-csrf')
K = Kit()

K.code('csrf_token', r'''
# Synchroniser token pattern: a secret random token per session, checked on every state changing request
import secrets, hmac

sessions = {}                                     # session id -> token (made up server memory)

def new_session(sid):
    sessions[sid] = secrets.token_urlsafe(32)     # 32 random bytes, unguessable
    return sessions[sid]

def check(sid, sent_token):
    real = sessions.get(sid)
    if real is None or sent_token is None:
        return False
    return hmac.compare_digest(real, sent_token)  # constant time comparison

token = new_session("asha-session")
print("token placed in Asha's form:", token[:12] + "...")
print("real form post        ->", check("asha-session", token))
print("post with no token    ->", check("asha-session", None))
print("post with a guess     ->", check("asha-session", "guess123"))
''')

K.code('fetch_meta', r'''
# Resource isolation policy with Fetch Metadata headers (based on the web.dev guidance)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

def allow(method, sec_fetch_site, sec_fetch_mode=None, sec_fetch_dest=None):
    if sec_fetch_site is None:                   # old browser or non browser client: fall back to other checks
        return True
    if sec_fetch_site in ("same-origin", "same-site", "none"):
        return True                              # "none" means the user typed the address or used a bookmark
    if method == "GET" and sec_fetch_mode == "navigate" and sec_fetch_dest not in ("object", "embed"):
        return True                              # plain links from other sites still work
    return False

tests = [("POST", "same-origin"), ("POST", "cross-site"), ("GET", "cross-site", "navigate", "document"),
         ("GET", "cross-site", "no-cors", "image"), ("POST", None)]
for t in tests:
    print(f"{str(t):52} -> {'allow' if allow(*t) else 'refuse'}")
''')

K.code('samesite', r'''
# When does the browser attach a cookie? A simplified model of the SameSite rules
def sends_cookie(samesite, cross_site, method, top_level_navigation):
    if not cross_site:
        return True
    if samesite == "Strict":
        return False
    if samesite == "Lax":
        return method == "GET" and top_level_navigation   # only safe top level link clicks
    return True                                           # None (must also be Secure)

cases = [("None", True, "POST", False), ("Lax", True, "POST", False), ("Lax", True, "GET", True),
         ("Strict", True, "GET", True), ("Lax", False, "POST", False)]
print(f"{'SameSite':8} {'cross':6} {'method':6} {'top nav':7} -> cookie sent?")
for c in cases:
    print(f"{c[0]:8} {str(c[1]):6} {c[2]:6} {str(c[3]):7} -> {sends_cookie(*c)}")
''')

K.code('frame_check', r'''
# Check whether a response protects itself against being framed by other sites (clickjacking)
def frame_protection(headers):
    csp = headers.get("Content-Security-Policy", "")
    for part in csp.split(";"):
        part = part.strip()
        if part.startswith("frame-ancestors"):
            return "protected by CSP: " + part
    xfo = headers.get("X-Frame-Options", "").upper()
    if xfo in ("DENY", "SAMEORIGIN"):
        return "protected by X-Frame-Options: " + xfo
    return "NOT protected: any site can frame this page"

pages = {
    "/login":    {"Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'"},
    "/settings": {"X-Frame-Options": "SAMEORIGIN"},
    "/delete":   {"Content-Type": "text/html"},
}
for page, h in pages.items():
    print(f"{page:10} {frame_protection(h)}")
''')

K.code('origin_log', r'''
# Spot cross site attempts on state changing endpoints in the application log (made up log)
from collections import Counter

log = [  # (endpoint, method, origin, result)
    ("/settings/email", "POST", "https://shop.example", "ok"),
    ("/settings/email", "POST", "https://other.example", "refused"),
    ("/settings/email", "POST", "https://other.example", "refused"),
    ("/cart/add", "POST", "https://shop.example", "ok"),
    ("/settings/email", "POST", "https://other.example", "refused"),
    ("/settings/password", "POST", "null", "refused"),
]
OWN = "https://shop.example"
bad = Counter((ep, o) for ep, m, o, r in log if m == "POST" and o != OWN)
for (ep, origin), n in bad.most_common():
    print(f"{ep:20} from {origin:24} x{n}", "-> look for the page sending these" if n >= 3 else "")
''')

DJANGO = '''<!-- Django template: the framework adds and checks the token for you -->
<form method="post" action="/settings/email">
  {% csrf_token %}
  <input name="email" type="email">
  <button>Save settings</button>
</form>'''

EXPRESS = '''// Express: refuse cross site state changes using Fetch Metadata, plus cookie flags
app.use((req, res, next) => {
  const site = req.get("Sec-Fetch-Site");
  const unsafe = !["GET", "HEAD", "OPTIONS"].includes(req.method);
  if (unsafe && site && !["same-origin", "same-site", "none"].includes(site)) {
    return res.status(403).send("Cross site request refused");
  }
  next();
});
res.cookie("session", id, { httpOnly: true, secure: true, sameSite: "lax" });'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'CSRF: requests the user never meant to send', f'''
{talk('Browsers attach a site’s cookies to every request sent to that site, no matter which page started the request. For years that meant a page on one website could make your browser send a request to another website where you were signed in, and that site would think you sent it yourself. This is cross site request forgery, CSRF. The other page cannot read the answer, but it does not need to: changing an email address or a setting is enough to cause harm. A famous case from December 2007 showed the cost. Gmail then had a CSRF weakness in its filter settings. A web designer named David Airey had a filter silently added to his account that forwarded his mail, and his domain name was then transferred away using those forwarded emails. OWASP has mapped CSRF, known as CWE-352, to A01 Broken Access Control since 2021. The good news is that modern defences are strong and mostly built into frameworks and browsers.')}
{risk('If a site accepts a state changing request based only on the session cookie, a page on another website can make a signed in user’s browser send that request, and the site will act as if the user asked.')}
{wwh('CSRF is when another website makes your browser send a request to a site where you are signed in, and that site trusts it because your cookie came along.',
     'It can change settings, emails or passwords, or make purchases, without the user meaning to, and the user often never notices.',
     'Use SameSite cookies, check Fetch Metadata or the Origin header, use framework CSRF tokens on every state changing form, and never change state with GET.')}
{viz('ehcsrf')}
''', kw=['CSRF', 'cross site request forgery', 'CWE-352', 'A01:2025', 'session cookie', 'state changing request', 'Gmail filter', 'David Airey'])

K.lesson('samesite', 'Layer one: SameSite cookies', f'''
{talk('The SameSite cookie attribute tells the browser when to leave a cookie at home. With SameSite=Strict, the cookie is sent only when the request starts on the same site. With SameSite=Lax, it is also sent when a user clicks an ordinary link from another site to yours, but not with form posts, images or scripts from other sites. With SameSite=None, it is always sent, and the cookie must also be marked Secure. Since 2020, starting with Chrome 80, Chromium based browsers treat cookies with no SameSite attribute as Lax, which removed a lot of CSRF risk across the web. Still, set the attribute yourself, every time, because browsers differ and because Lax does not protect actions that wrongly use GET. A useful extra is the __Host- name prefix, which forces the cookie to be Secure, host only and with Path=/.')}
{run('samesite')}
{table(['SameSite value', 'Sent on cross site form post', 'Sent on cross site link click', 'Use it for'], [
    ['Strict', 'No', 'No', 'Banking style apps where users rarely arrive from links'],
    ['Lax', 'No', 'Yes', 'Most session cookies, the sensible default'],
    ['None (with Secure)', 'Yes', 'Yes', 'Only cookies that truly must work inside other sites, such as embedded widgets']])}
{note('SameSite works per site, not per origin. Two subdomains of the same registered domain count as the same site, so a weak subdomain can still send same site requests. Tokens and Origin checks cover that gap.', 'warn')}
''', kw=['SameSite', 'Lax', 'Strict', 'None', 'Secure', 'Chrome 80', '__Host- prefix', 'cookie attributes', 'same site', 'subdomain'])

K.lesson('token', 'Layer two: CSRF tokens done by the framework', f'''
{talk('The classic defence is a CSRF token, also called the synchroniser token pattern. The server makes a long random secret for each session and puts it in every form it serves, usually as a hidden field, or in a header for JavaScript apps. When a form comes back, the server checks the token matches. Another website cannot read your pages, so it cannot learn the token, and its forged request fails. You rarely need to write this yourself. Django, Rails, Laravel, Spring Security, ASP.NET Core and many others do it automatically. The common real world mistakes are switching it off for one endpoint to fix a bug, forgetting it on JSON endpoints, and comparing tokens in a way that leaks timing.')}
{run('csrf_token')}
{show('the framework does the work, in a Django template', DJANGO, {3: 'This tag adds the hidden token field.', 1: 'Django’s CSRF middleware checks every POST automatically.'}, 'html')}
{table(['Framework', 'Built in CSRF protection', 'Common way it gets weakened'], [
    ['Django', 'CsrfViewMiddleware and the csrf_token tag', '@csrf_exempt on a view'],
    ['Ruby on Rails', 'protect_from_forgery, on by default', 'skip_forgery_protection'],
    ['Spring Security', 'CSRF protection on by default', 'http.csrf().disable() for convenience'],
    ['ASP.NET Core', 'Antiforgery tokens with ValidateAntiForgeryToken', 'IgnoreAntiforgeryToken'],
    ['Laravel', 'VerifyCsrfToken middleware and @csrf', 'Adding routes to the except list']])}
''', kw=['CSRF token', 'synchroniser token', 'hidden field', 'double submit cookie', 'Django', 'Rails', 'Spring Security', 'ASP.NET Core', 'Laravel', 'csrf_exempt', 'hmac.compare_digest'])

K.lesson('fetchmeta', 'Layer three: Fetch Metadata and Origin checks', f'''
{talk('Modern browsers add Fetch Metadata headers to every request, and the most useful one is Sec-Fetch-Site. It says whether the request came from the same origin, the same site, another site, or straight from the user, for example by typing the address. A server can refuse any state changing request marked cross-site, while still allowing normal links from other sites. This is called a resource isolation policy, and Google’s web.dev guide describes it. The older Origin header gives similar information for POST requests. Both are cheap to check, need no changes to forms, and make a strong extra layer next to SameSite and tokens.')}
{run('fetch_meta')}
{show('a resource isolation check in Express', EXPRESS, {3: 'The browser sets this header. Pages cannot fake it.', 5: 'Refuse unsafe methods that came from other sites.', 10: 'Cookie flags as a second layer.'}, 'javascript')}
{steps('A complete CSRF defence plan', ['Never change anything with GET. Use POST, PUT, PATCH or DELETE.',
       'Session cookies with SameSite=Lax (or Strict), Secure and HttpOnly.',
       'Keep the framework’s CSRF token protection on, including for JSON endpoints.',
       'Refuse cross-site state changing requests using Sec-Fetch-Site, falling back to the Origin header.',
       'Ask for the password again, or a second factor, before very sensitive changes such as email or password.',
       'Log refused cross site attempts so you can spot the page sending them.'])}
''', kw=['Fetch Metadata', 'Sec-Fetch-Site', 'Sec-Fetch-Mode', 'Origin header', 'resource isolation policy', 'Express', 're-authentication', 'GET must be safe'])

K.lesson('click', 'Clickjacking and how to stop it', f'''
{talk('Clickjacking is a cousin of CSRF. Another website loads your real page inside an invisible frame and places it under something tempting, so a user who thinks they are clicking a harmless button actually clicks a button on your page. Jeremiah Grossman and Robert Hansen named it in 2008, and in February 2009 a Twitter worm used a hidden frame with a button labelled “Don’t Click” to make users post the same message. The fix is simple and belongs on almost every page: tell browsers that other sites may not put your pages in frames. The modern way is the CSP directive frame-ancestors. The older X-Frame-Options header still helps old browsers, so many sites send both.')}
{run('frame_check')}
{table(['Header', 'Value', 'Meaning'], [
    ['Content-Security-Policy', '<code>frame-ancestors &#39;none&#39;</code>', 'No site may frame this page'],
    ['Content-Security-Policy', '<code>frame-ancestors &#39;self&#39;</code>', 'Only this same origin may frame it'],
    ['Content-Security-Policy', '<code>frame-ancestors https://partner.example</code>', 'Only the named partner may frame it'],
    ['X-Frame-Options', 'DENY', 'Older header: no framing at all'],
    ['X-Frame-Options', 'SAMEORIGIN', 'Older header: same origin only']])}
{note('Old style frame busting scripts are unreliable. Use the headers instead.', 'tip')}
''', kw=['clickjacking', 'UI redressing', 'frame-ancestors', 'X-Frame-Options', 'DENY', 'SAMEORIGIN', 'iframe', 'frame busting', 'Twitter Don’t Click worm', 'Grossman', 'Hansen'])

K.lesson('setup', 'Setting it up on common stacks', f'''
{talk('Here is how teams switch these defences on. Most of it is configuration, not new code.')}
{setup('CSRF and clickjacking settings', [
    ['Django', 'Keep <code>django.middleware.csrf.CsrfViewMiddleware</code> and <code>XFrameOptionsMiddleware</code>. Set <code>SESSION_COOKIE_SAMESITE = "Lax"</code>, <code>SESSION_COOKIE_SECURE = True</code>, <code>CSRF_COOKIE_SECURE = True</code>'],
    ['Express', '<code>npm install helmet</code>, then <code>app.use(helmet())</code>, which sends frame-ancestors and X-Frame-Options. Add the Fetch Metadata check and cookie flags shown above'],
    ['Spring Security', 'Leave CSRF protection on. Use <code>CookieCsrfTokenRepository</code> for single page apps. Headers support adds X-Frame-Options by default'],
    ['Nginx', '<code>add_header Content-Security-Policy "frame-ancestors &#39;self&#39;" always</code> and <code>add_header X-Frame-Options SAMEORIGIN always</code>'],
    ['Check it', 'Browser developer tools, Network tab: look at Set-Cookie for SameSite and at the response headers for frame-ancestors']])}
''', kw=['setup', 'Django settings', 'SESSION_COOKIE_SAMESITE', 'Helmet', 'Spring Security', 'CookieCsrfTokenRepository', 'Nginx add_header'])

K.lesson('detect', 'Detecting CSRF and clickjacking problems', f'''
{talk('Most detection here happens before release. Scanners and code review look for state changes on GET, CSRF protection switched off, cookies missing SameSite and pages missing frame protection. In production, refused cross site requests are worth logging: many refusals for one endpoint from one outside origin usually means a page somewhere is sending them, and that page may be targeting your users. Users reporting settings they did not change is another signal, especially email or password changes followed by a password reset.')}
{run('origin_log')}
{detect('Where CSRF and clickjacking show up', [
    ['State change on a GET endpoint', 'Code review, SAST, API inventory', 'Change to POST and add protection'],
    ['csrf_exempt or csrf disabled', 'Code search in pull requests', 'Remove or justify in writing'],
    ['Cookies without SameSite or Secure', 'Header scanners, browser tools', 'Set the flags explicitly'],
    ['Pages without frame-ancestors or X-Frame-Options', 'Header scanners such as the frame_check program', 'Add the headers site wide'],
    ['Bursts of refused cross site POSTs', 'Application logs, SIEM', 'Find the sending page, warn users if needed'],
    ['Email change followed quickly by a password reset', 'Account audit logs', 'Hold the change, alert the user on the old address']])}
{attck([
    ['Account Manipulation (T1098)', 'Prevent: tokens, SameSite, re-authentication. Detect: audit logs of email and password changes.'],
    ['Email Collection: email forwarding rule (T1114.003)', 'Detect: new forwarding rules, as in the 2007 Gmail case. Respond: remove and notify.']])}
''', kw=['detection', 'SAST', 'header scanner', 'audit log', 'forwarding rule', 'T1098', 'T1114.003', 'account manipulation'])

K.lesson('teams', 'Red, Blue and Purple on CSRF and clickjacking', f'''
{teams('With written permission, lists every state changing endpoint and checks each one for token, SameSite, Origin and frame protection, reporting gaps with the exact endpoint.',
       'Keeps framework protection on, sets cookie flags and frame headers site wide, adds Fetch Metadata checks, and logs refused cross site requests.',
       'Agrees a harmless test on a test account, such as changing a newsletter setting from a test page on another origin, and checks that it is refused and logged.')}
{lab('In PortSwigger Web Security Academy, read the free learning material on CSRF, SameSite restrictions and clickjacking, and for each lab note which of the three layers in this chapter would have stopped it. In your own Juice Shop, use the browser developer tools to look at the Set-Cookie and frame related headers it sends.')}
''', kw=['red team', 'blue team', 'purple team', 'PortSwigger Web Security Academy', 'Juice Shop'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that a cookie alone does not prove the user meant to act. A student sets SameSite and keeps framework tokens on. A professional adds Fetch Metadata checks, frame headers and logging across many services. An expert designs platforms where every service gets these protections by default.')}
{ladder(
    '<p>Never change state with GET. Cookies get SameSite=Lax, Secure, HttpOnly.</p>',
    '<p>Framework CSRF tokens on every form and JSON endpoint. frame-ancestors on every page.</p>',
    '<p>Fetch Metadata resource isolation, Origin checks, re-authentication for sensitive changes, logging of refusals.</p>',
    '<p>Platform level defaults in gateways and frameworks, and measuring coverage across hundreds of services.</p>')}
{grow('Spot GET endpoints that change things.', 'Configure tokens, SameSite and frame headers.', 'Roll out Fetch Metadata and logging across a platform.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>CSRF</b>: another site makes the signed in user’s browser send a request. CWE-352, mapped to A01. Gmail filter case 2007.',
    '<b>SameSite</b>: Lax by default in Chromium since 2020, but set it yourself. Strict, Lax, None plus Secure. __Host- prefix.',
    '<b>Tokens</b>: framework synchroniser tokens on every state changing form and JSON endpoint. Never exempt casually.',
    '<b>Fetch Metadata</b>: refuse unsafe cross-site requests using Sec-Fetch-Site, fall back to Origin.',
    '<b>Clickjacking</b>: frame-ancestors in CSP, plus X-Frame-Options for old browsers.',
    '<b>Detect</b>: scan for GET state changes and disabled protection, log refused cross site requests, watch account changes.'],
    'Web 2.4: safe file uploads.')}
{files('Two tasks: a Fetch Metadata policy and a frame protection checker.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is CSRF?', ['A strong password rule', 'Another site making your browser send a request to a site where you are signed in', 'A database error', 'A slow network'], 1, 'Forged request.', 'The site trusts it because the cookie came along.')
K.quiz('e', 'Which HTTP method should never change anything on the server?', ['POST', 'GET', 'PUT', 'DELETE'], 1, 'Safe method.', 'Links and images use GET, so it must be safe.')
K.quiz('e', 'Which cookie attribute stops it being sent on cross site form posts?', ['HttpOnly', 'SameSite=Lax', 'Path=/', 'Max-Age'], 1, 'Same site only for posts.', 'Lax keeps the cookie home for cross site posts.')
K.quiz('e', 'Which header stops other sites from framing your page?', ['Content-Type', 'CSP frame-ancestors', 'Accept', 'Cache-Control'], 1, 'Frame ancestors.', 'It is the modern clickjacking defence.')
K.quiz('m', 'Why can another website not include a valid CSRF token in its forged request?', ['Tokens are short', 'It cannot read the target site’s pages, so it cannot learn the secret', 'Tokens are public', 'Browsers delete tokens'], 1, 'Reading is blocked.', 'The same origin policy blocks reading other sites.')
K.quiz('m', 'Which Sec-Fetch-Site value should make a server refuse a POST?', ['same-origin', 'none', 'cross-site', 'same-site always'], 2, 'From another site.', 'State changes should come from your own pages.')
K.quiz('m', 'What must a cookie with SameSite=None also have?', ['HttpOnly', 'Secure', 'Domain', 'Expires'], 1, 'HTTPS only.', 'Browsers reject SameSite=None without Secure.')
K.quiz('m', 'A developer adds @csrf_exempt to a Django view to fix a bug. What is the risk?', ['None', 'That endpoint loses CSRF protection', 'The page loads slowly', 'Sessions expire'], 1, 'Exempt means unprotected.', 'Remove it or replace with another strong check.')
K.quiz('m', 'Which 2009 Twitter worm used clickjacking?', ['Samy', '“Don’t Click”', 'Mirai', 'Code Red'], 1, 'A hidden button.', 'A hidden frame made users post a message.')
K.quiz('h', 'Why are SameSite cookies alone not a complete CSRF defence?', ['They are slow', 'Same site subdomains and GET state changes can still get around them', 'They break HTTPS', 'They are not supported anywhere'], 1, 'Site, not origin.', 'Tokens and Origin checks cover the gaps.')
K.quiz('h', 'Why compare CSRF tokens with hmac.compare_digest?', ['It is shorter', 'It takes the same time whatever matches, so timing does not leak the token', 'It encrypts the token', 'It is required by HTTP'], 1, 'Constant time.', 'Ordinary comparison can stop early.')
K.quiz('h', 'Which CWE number is CSRF?', ['CWE-79', 'CWE-89', 'CWE-352', 'CWE-22'], 2, 'Three five two.', 'CWE-79 is XSS, CWE-89 is SQL injection, CWE-22 is path traversal.')
K.quiz('x', 'In the style of a secure design review: what is the strongest extra step before changing an account’s email address?', ['A captcha', 'Ask for the current password or a second factor', 'A longer token', 'A pop up'], 1, 'Re-authenticate.', 'Even a forged request cannot supply the password.')
K.quiz('x', 'In the 2007 Gmail case, what did the CSRF weakness let the attacker add?', ['A new password', 'A mail forwarding filter', 'A new contact', 'A theme'], 1, 'Forwarding.', 'Forwarded mail was then used to take over a domain.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A CSRF token uses 32 random bytes. How many random bits?', '256', '32 &times; 8.', ['One byte is 8 bits.', '32 &times; 8.', eq('256 bits')], check=256)
K.calc('e', 'An app has 50 state changing endpoints. 46 have token protection. How many are missing it?', '4', '50 &minus; 46.', ['Total: 50.', 'Protected: 46.', eq('4')], check=4)
K.calc('e', 'A site has 200 pages, 150 send frame-ancestors. What percent are protected?', '75', '150 / 200.', ['Protected: 150.', '150 / 200 = 0.75.', eq('75%')], check=75)
K.calc('m', 'A guess at a 128 bit token succeeds with chance 1 in 2^128. Roughly how many decimal digits does 2^128 have?', '39', '2^128 is about 3.4 &times; 10^38.', ['log10(2) &asymp; 0.30103.', '128 &times; 0.30103 &asymp; 38.5.', eq('39 digits')], check=39)
K.calc('m', 'Logs show 90 refused cross site POSTs in 3 hours, all to one endpoint. Average per hour?', '30', '90 / 3.', ['Total: 90.', 'Hours: 3.', eq('30 per hour')], check=30)
K.calc('m', 'After setting SameSite=Lax, 18 of 24 CSRF findings in a test are closed. What percent remain?', '25', '6 / 24.', ['Remaining: 6.', '6 / 24 = 0.25.', eq('25%')], check=25)
K.calc('h', 'Three independent layers each miss a forged request with chance 0.05, 0.1 and 0.02. Chance all three miss? Give it as a number like 0.0001.', '0.0001', 'Multiply.', ['0.05 &times; 0.1 = 0.005.', '0.005 &times; 0.02.', eq('0.0001')], check=0.0001)
K.calc('h', 'A token guesser can try 1,000,000,000 guesses per second against a 64 bit token. About how many years to try every value? Round to the nearest whole year (use 365 days).', '585', '2^64 / 10^9 seconds.', ['2^64 &asymp; 1.8447 &times; 10^19.', '/ 10^9 = 1.8447 &times; 10^10 seconds.', '/ 31,536,000 &asymp; 584.9.', eq('&asymp; 585 years')], check=round(2**64 / 1e9 / 31536000))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('fm_policy', 'e', 'A Fetch Metadata policy',
         '<p>Write <code>allow(method, site)</code>. Return True if method is GET, HEAD or OPTIONS. Otherwise return True only if site is None, "same-origin", "same-site" or "none". Return False for anything else.</p>',
         '''
def allow(method, site):
    # your code here
    pass
''', [('allow("POST", "same-origin")', True), ('allow("POST", "cross-site")', False), ('allow("GET", "cross-site")', True), ('allow("DELETE", None)', True)],
         '''
def allow(method, site):
    if method in ("GET", "HEAD", "OPTIONS"):
        return True
    return site in (None, "same-origin", "same-site", "none")
''', 'Safe methods always pass. Unsafe ones pass only from your own site, or from clients that send no header.', '<p>Clients with no header fall back to the token and SameSite layers, which is why layers matter.</p>')
K.assign('frames', 'm', 'Frame protection checker',
         '<p>Write <code>protected(headers)</code>. headers is a dict. Return True if the Content-Security-Policy value contains a part starting with "frame-ancestors", or if X-Frame-Options (any case) is DENY or SAMEORIGIN. Otherwise False.</p>',
         '''
def protected(headers):
    # your code here
    pass
''', [('protected({"X-Frame-Options": "deny"})', True), ('protected({"Content-Security-Policy": "default-src \'self\'; frame-ancestors \'none\'"})', True),
      ('protected({"Content-Type": "text/html"})', False), ('protected({"X-Frame-Options": "ALLOWALL"})', False)],
         '''
def protected(headers):
    csp = headers.get("Content-Security-Policy", "")
    if any(p.strip().startswith("frame-ancestors") for p in csp.split(";")):
        return True
    return headers.get("X-Frame-Options", "").upper() in ("DENY", "SAMEORIGIN")
''', 'Split the CSP on its separators and look for frame-ancestors, then check X-Frame-Options.', '<p>Run a checker like this over every page in a release to find gaps.</p>')

K.must('CSRF', 'Another site makes a signed in user’s browser send a request. CWE-352, mapped to A01. Never change state with GET. Gmail filter case 2007.')
K.must('SameSite', 'Strict, Lax (sensible default, Chromium default since 2020), None needs Secure. Works per site, not origin. Set it explicitly. __Host- prefix.')
K.must('Tokens', 'Framework synchroniser tokens on forms and JSON endpoints. Avoid csrf_exempt and disabling. Constant time comparison.')
K.must('Fetch Metadata', 'Refuse unsafe methods with Sec-Fetch-Site cross-site. Fall back to Origin. Re-authenticate before email or password changes.')
K.must('Clickjacking', 'CSP frame-ancestors none or self, plus X-Frame-Options DENY or SAMEORIGIN. No frame busting scripts. Twitter worm 2009.')

T = K.topic(
    slug='eh-csrf', topic='eh-csrf', step=(2, 'Keeping input as data', 'eh-w2', 'Injection, XSS, CSRF and file uploads: making sure what users send can never act as code.', 'Defending web applications'),
    title='CSRF and clickjacking defence: SameSite cookies, tokens, Fetch Metadata and frame-ancestors', short='CSRF and clickjacking', badge='2.3', minutes=70,
    lead='How defenders make sure a request really came from the user: SameSite cookies, framework CSRF tokens, Fetch Metadata and Origin checks, re-authentication, and stopping clickjacking with frame-ancestors, with setup steps and detection.',
    desc='CSRF, cross site request forgery, CWE-352, SameSite, Lax, Strict, Secure, __Host-, CSRF token, synchroniser token, Django csrf_token, Spring Security, Fetch Metadata, Sec-Fetch-Site, Origin header, clickjacking, frame-ancestors, X-Frame-Options, Helmet, Gmail filter 2007, Twitter Don’t Click',
    summary='What CSRF is, SameSite cookies, framework tokens, Fetch Metadata, clickjacking headers, setup, detection and team roles.',
    keywords=['CSRF', 'SameSite', 'CSRF token', 'Fetch Metadata', 'clickjacking', 'frame-ancestors'],
    recap='<p>Never change state with GET, set SameSite cookies, keep framework tokens on, refuse cross site requests with Fetch Metadata, and stop framing with frame-ancestors.</p>',
    added='2026-12-02')
