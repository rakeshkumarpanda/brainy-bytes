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
<h3>The signature on the blank sheet</h3>
<p>A company has a very practical system. Whoever has the blue stamp of the management on a letter gets what is written there. On the desk of the managing director there is the stamp, and he is a busy man. His assistant puts a pile of letters in front of him, he stamps, she puts down the next one.</p>
<p>One day somebody from outside slips a letter into the pile. &ldquo;Please change the delivery address to...&rdquo; The managing director stamps it. He has never read it. In the warehouse it is carried out, for the stamp is genuine! Nobody forged it. The right man pressed it on the right letterhead. He only never wanted it.</p>
<p>Your browser is the managing director. The cookie is the stamp. When you are logged in to a shop, the browser presses it on every request that goes to this shop, without asking you. For a long time it did not even matter which page had caused the request. This is called cross site request forgery, CSRF. The attacker cannot see your stamp and cannot steal it. They only get you to press it on something.</p>
{risk('If a site accepts a state changing request based only on the session cookie, a page on another website can make a signed in user’s browser send that request, and the site will act as if the user asked.')}
{wwh('CSRF is when another website makes your browser send a request to a site where you are signed in, and that site trusts it because your cookie came along.',
     'It can change settings, emails or passwords, or make purchases, without the user meaning to, and the user often never notices.',
     'Use SameSite cookies, check Fetch Metadata or the Origin header, use framework CSRF tokens on every state changing form, and never change state with GET.')}
<h3>The designer and his address</h3>
<p>In December 2007 the web designer David Airey was on holiday. While he was logged in to Gmail, he had at some time visited a page which sent a request in the background. In his mailbox there had been a small new rule since then. Forward certain mail to another address. He noticed nothing of this. With the forwarded mail somebody managed to transfer his internet address to themselves, the one from which he earned his living. He got it back after a lot of trouble.</p>
<p>It was one single click that never happened. This is what is so unpleasant about this kind: there is no strange login, no wrong password. In the logbook it says, &ldquo;David has set up a rule,&rdquo; and this is what it looks like.</p>
{viz('ehcsrf')}
<h3>Asha reads something else</h3>
<p>Play the animation without protection. In a second tab Asha has some page open. It sends a request to the shop. The browser adds the cookie. The shop thinks, &ldquo;Ah, Asha,&rdquo; and changes the setting. At three points it could have been noticed, and at each one nobody was there.</p>
<p>Now switch on the protection one after the other. With <code>SameSite</code> the browser leaves the stamp at home. With the other two the shop itself notices that something is wrong. And at the end the most important test: choose all three and let the request come from the shop&rsquo;s own page, with Asha really clicking. It goes through. A protection that also stops the real Asha is not one.</p>
''', kw=['CSRF', 'cross site request forgery', 'CWE-352', 'A01:2025', 'session cookie', 'state changing request', 'Gmail filter', 'David Airey'])

K.lesson('samesite', 'Layer one: SameSite cookies', f'''
<h3>The house key and the neighbours</h3>
<p>You have a key that opens your front door. It makes no sense for it to jump into the lock by itself whenever somebody out on the street says your address aloud. But this is how cookies worked for 25 years. No matter who said the address, the key came along.</p>
<p><code>SameSite</code> is a small sentence on the key. &ldquo;Only come along if I am setting off from home.&rdquo;</p>
{run('samesite')}
<h3>Five journeys</h3>
<p>First line, <code>None</code>: a foreign page sends a form, and the cookie comes along. This is the old behaviour. Second line, <code>Lax</code>: the same request, and the cookie stays at home. This has solved the problem from the animation.</p>
<p>Third line, <code>Lax</code> again. This time Asha clicks on an ordinary link to the shop in a newspaper article. The cookie comes along, and she is logged in as usual. This is why Lax is so popular. Fourth line, <code>Strict</code>: the same click on the link, and the cookie does not come along. Asha arrives and is not logged in. She wonders. She reloads the page and suddenly is. For a bank this is acceptable, for a shop it is annoying.</p>
<p>And the fifth: Asha is on the shop&rsquo;s own page. With Lax the cookie of course comes along there. Everything as always.</p>
{table(['SameSite value', 'Sent on cross site form post', 'Sent on cross site link click', 'Use it for'], [
    ['Strict', 'No', 'No', 'Banking style apps where users rarely arrive from links'],
    ['Lax', 'No', 'Yes', 'Most session cookies, the sensible default'],
    ['None (with Secure)', 'Yes', 'Yes', 'Only cookies that truly must work inside other sites, such as embedded widgets']])}
<h3>The trap with GET</h3>
<p>Lax has one gap, and it is one that you make yourself. Suppose that in your shop one can delete an account through a simple link, <code>/account/delete</code>. Links are allowed to take the cookie along. So one single link in an email is enough.</p>
<p>The rule is as old as the web and nevertheless it is broken every day. With a link one looks at something. Whoever wants to change something sends a form. If somebody opens all the links on a page in advance, as some browsers and all search engines do, then nothing may happen.</p>
{note('SameSite works per site, not per origin. Two subdomains of the same registered domain count as the same site, so a weak subdomain can still send same site requests. Tokens and Origin checks cover that gap.', 'warn')}
''', kw=['SameSite', 'Lax', 'Strict', 'None', 'Secure', 'Chrome 80', '__Host- prefix', 'cookie attributes', 'same site', 'subdomain'])

K.lesson('token', 'Layer two: CSRF tokens done by the framework', f'''
<h3>The cloakroom ticket</h3>
<p>At the theatre you hand in your coat and get a number. Half of it hangs on the coat, the other half you hold in your hand. When you come back, the two are compared. Somebody who only knows that you have a brown coat here does not get it.</p>
<p>The CSRF token is such a ticket. The shop puts a long random number into every form that it hands out. When the form comes back, it looks whether the number is right. The foreign page can send a request, and it can get the browser to stamp it. But it has never seen the shop&rsquo;s form. So it does not know the number.</p>
{run('csrf_token')}
<h3>Three people at the cloakroom</h3>
<p><code>real form post -&gt; True</code>. The person has the ticket. <code>post with no token -&gt; False</code>. This was our foreign page. <code>post with a guess -&gt; False</code>. Somebody has thought up a number. With a random number of this length they would need longer than the universe has existed.</p>
<p>At one place in the code it does not say <code>==</code> but a special function for comparing. An ordinary comparison stops at the first wrong character. So for a guess whose first three characters are right it takes a tiny bit longer. Whoever can measure this can feel their way forward. The special function always takes the same time.</p>
{show('the framework does the work, in a Django template', DJANGO, {3: 'This tag adds the hidden token field.', 1: 'Django’s CSRF middleware checks every POST automatically.'}, 'html')}
<h3>It is already there</h3>
<p>In Django it is one single line in the form, and in many others not even that. The frameworks have had this built in for many years and it is switched on.</p>
{table(['Framework', 'Built in CSRF protection', 'Common way it gets weakened'], [
    ['Django', 'CsrfViewMiddleware and the csrf_token tag', '@csrf_exempt on a view'],
    ['Ruby on Rails', 'protect_from_forgery, on by default', 'skip_forgery_protection'],
    ['Spring Security', 'CSRF protection on by default', 'http.csrf().disable() for convenience'],
    ['ASP.NET Core', 'Antiforgery tokens with ValidateAntiForgeryToken', 'IgnoreAntiforgeryToken'],
    ['Laravel', 'VerifyCsrfToken middleware and @csrf', 'Adding routes to the except list']])}
<p>Read the right column. This is a collection of the most frequent sentences from a Friday afternoon. &ldquo;The form does not work with the new app. Ah, if I switch this off, it does.&rdquo; Nobody writes down that it is off. If you want to do something useful in ten minutes, then search for these five words in your code. For every hit there should be a reason beside it, and mostly there is none.</p>
''', kw=['CSRF token', 'synchroniser token', 'hidden field', 'double submit cookie', 'Django', 'Rails', 'Spring Security', 'ASP.NET Core', 'Laravel', 'csrf_exempt', 'hmac.compare_digest'])

K.lesson('fetchmeta', 'Layer three: Fetch Metadata and Origin checks', f'''
<h3>The postmark</h3>
<p>On a letter there is a postmark. The sender can write on the envelope what he wants, &ldquo;from the tax office&rdquo; for example. The stamp comes from the post office, and it says where the letter was posted. A letter from the tax office that was posted in a holiday resort is worth a second look.</p>
<p>Modern browsers put such a postmark on every request. <code>Sec-Fetch-Site</code> says where it comes from. From your own page, from a sister page, from a completely foreign one, or the person typed the address themselves. No page can change it. It is the browser that does the stamping.</p>
{run('fetch_meta')}
<h3>Five letters</h3>
<p>The first is from our own page and wants to change something. Allowed. The second is from a foreign page and wants to change something. Refused, that was the attack. The third comes from a foreign page as well, but it is an ordinary click on a link. Of course this is allowed, otherwise nobody could link to us any more.</p>
<p>The fourth is interesting. A foreign page wants to include one of our pictures. Here it is refused. One does not have to do that, but it prevents somebody from finding out through such inclusions whether you are logged in with us.</p>
<p>The fifth has no postmark, <code>None</code>. This is a very old browser or a program without a browser. The rule lets it through. This is a decision. If one refused it, then one would shut out old devices. Since the other two layers still exist, one can afford it here.</p>
{show('a resource isolation check in Express', EXPRESS, {3: 'The browser sets this header. Pages cannot fake it.', 5: 'Refuse unsafe methods that came from other sites.', 10: 'Cookie flags as a second layer.'}, 'javascript')}
{steps('A complete CSRF defence plan', ['Never change anything with GET. Use POST, PUT, PATCH or DELETE.',
       'Session cookies with SameSite=Lax (or Strict), Secure and HttpOnly.',
       'Keep the framework’s CSRF token protection on, including for JSON endpoints.',
       'Refuse cross-site state changing requests using Sec-Fetch-Site, falling back to the Origin header.',
       'Ask for the password again, or a second factor, before very sensitive changes such as email or password.',
       'Log refused cross site attempts so you can spot the page sending them.'])}
<h3>Which of the three</h3>
<p>People like to ask which one is the best. SameSite is a line of settings and catches almost everything. The token is already in your framework. The postmark is ten lines at a central place and then applies to every form, including the one that somebody will write next year. None of them costs anything worth mentioning. So take all three.</p>
<p>The fifth point in the plan is the fourth layer. If somebody wants to change their email address, then ask for the password again. No foreign page can type that in. It is a nuisance, but one that people understand, since it happens rarely and at something important.</p>
''', kw=['Fetch Metadata', 'Sec-Fetch-Site', 'Sec-Fetch-Mode', 'Origin header', 'resource isolation policy', 'Express', 're-authentication', 'GET must be safe'])

K.lesson('click', 'Clickjacking and how to stop it', f'''
<h3>The sheet of glass</h3>
<p>Imagine that somebody lays a sheet of glass on your bank form. On the glass is painted, &ldquo;Click here and win a bicycle.&rdquo; The glass is transparent only for your finger, so to speak. You press on the bicycle, and beneath it is the button &ldquo;Transfer&rdquo;.</p>
<p>On the web this works by loading your page inside another one, in an invisible frame. This is called clickjacking. In 2009 there was a button on Twitter with the label &ldquo;Don&rsquo;t Click&rdquo;. Naturally everybody clicked. Underneath lay the real Twitter button, and so everybody spread the same message.</p>
<p>None of the three layers from before is a certain protection here. The click is real. The person sits on the real page of the shop, only they do not see it.</p>
{run('frame_check')}
<h3>Which page may be put under glass</h3>
<p><code>/login</code> says, &ldquo;Nobody may show me in a frame.&rdquo; <code>/settings</code> says, &ldquo;Only my own house may.&rdquo; And <code>/delete</code> says nothing at all. Of all pages it is the one with the delete button.</p>
<p>That is not a coincidence in this example. It often is like this in real life. Somebody adds the header by hand to the pages that they think of. So set it for all of them at one central place and then allow exceptions, and not the other way round.</p>
{table(['Header', 'Value', 'Meaning'], [
    ['Content-Security-Policy', '<code>frame-ancestors &#39;none&#39;</code>', 'No site may frame this page'],
    ['Content-Security-Policy', '<code>frame-ancestors &#39;self&#39;</code>', 'Only this same origin may frame it'],
    ['Content-Security-Policy', '<code>frame-ancestors https://partner.example</code>', 'Only the named partner may frame it'],
    ['X-Frame-Options', 'DENY', 'Older header: no framing at all'],
    ['X-Frame-Options', 'SAMEORIGIN', 'Older header: same origin only']])}
{note('Old style frame busting scripts are unreliable. Use the headers instead.', 'tip')}
''', kw=['clickjacking', 'UI redressing', 'frame-ancestors', 'X-Frame-Options', 'DENY', 'SAMEORIGIN', 'iframe', 'frame busting', 'Twitter Don’t Click worm', 'Grossman', 'Hansen'])

K.lesson('setup', 'Setting it up on common stacks', f'''
<h3>Ten minutes with a checklist</h3>
{setup('CSRF and clickjacking settings', [
    ['Django', 'Keep <code>django.middleware.csrf.CsrfViewMiddleware</code> and <code>XFrameOptionsMiddleware</code>. Set <code>SESSION_COOKIE_SAMESITE = "Lax"</code>, <code>SESSION_COOKIE_SECURE = True</code>, <code>CSRF_COOKIE_SECURE = True</code>'],
    ['Express', '<code>npm install helmet</code>, then <code>app.use(helmet())</code>, which sends frame-ancestors and X-Frame-Options. Add the Fetch Metadata check and cookie flags shown above'],
    ['Spring Security', 'Leave CSRF protection on. Use <code>CookieCsrfTokenRepository</code> for single page apps. Headers support adds X-Frame-Options by default'],
    ['Nginx', '<code>add_header Content-Security-Policy "frame-ancestors &#39;self&#39;" always</code> and <code>add_header X-Frame-Options SAMEORIGIN always</code>'],
    ['Check it', 'Browser developer tools, Network tab: look at Set-Cookie for SameSite and at the response headers for frame-ancestors']])}
<h3>What you see in the browser</h3>
<p>Open your own app, press F12, and choose the network tab. Log in. Now click on the answer and look for the line <code>Set-Cookie</code>. There should be three words in it, <code>HttpOnly</code>, <code>Secure</code> and <code>SameSite</code>. If one of them is missing, then you know what you are doing this afternoon.</p>
<p>Then look for <code>frame-ancestors</code> in the headers of the page. If it is not there, then make yourself a small test file on your own computer with a single line that loads your page in a frame. If it appears, then anybody can do that. After the repair the frame stays empty, and in the console there is a message about why.</p>
<p>There is one mistake to avoid when copying settings. The cookie flag <code>Secure</code> means that it is only sent over https. On your own computer without https it may be that you can then no longer log in. Browsers make an exception for <code>localhost</code>, but not for an address in the home network. Many people then switch the flag off &ldquo;for a moment&rdquo;. Make it depend on where the program is running, and not on somebody&rsquo;s memory.</p>
''', kw=['setup', 'Django settings', 'SESSION_COOKIE_SAMESITE', 'Helmet', 'Spring Security', 'CookieCsrfTokenRepository', 'Nginx add_header'])

K.lesson('detect', 'Detecting CSRF and clickjacking problems', f'''
<h3>The returned letters</h3>
<p>Most of these mistakes one finds before anything happens, by searching. In operation the refused requests are interesting. If a letter with a strange postmark comes back, then this means two things. The protection is working. And somewhere there is somebody who is posting such letters.</p>
{run('origin_log')}
<p><code>/settings/email from https://other.example x3</code>. Three attempts to change the email address, all from the same foreign page. So this page is running at the moment and is visited by people who are customers of ours. Perhaps it is a partner who has built something in wrongly. Or it is something else. In both cases one opens it, carefully and in a separate environment, and looks.</p>
<p><code>from null x1</code> says less. Some browsers do this for data protection reasons. One single one is nothing.</p>
{detect('Where CSRF and clickjacking show up', [
    ['State change on a GET endpoint', 'Code review, SAST, API inventory', 'Change to POST and add protection'],
    ['csrf_exempt or csrf disabled', 'Code search in pull requests', 'Remove or justify in writing'],
    ['Cookies without SameSite or Secure', 'Header scanners, browser tools', 'Set the flags explicitly'],
    ['Pages without frame-ancestors or X-Frame-Options', 'Header scanners such as the frame_check program', 'Add the headers site wide'],
    ['Bursts of refused cross site POSTs', 'Application logs, SIEM', 'Find the sending page, warn users if needed'],
    ['Email change followed quickly by a password reset', 'Account audit logs', 'Hold the change, alert the user on the old address']])}
<h3>Two things shortly after each other</h3>
<p>The last line in the table is the strongest sign. First the email address is changed. Four minutes later somebody presses &ldquo;Forgot password&rdquo;, and the link goes to the new address. For the real owner this order makes no sense. If they have just changed their address, then they are logged in and know their password.</p>
<p>So one builds in a pause. The new address only becomes valid after a day, and until then a message goes to the old one, &ldquo;Was this you?&rdquo; David Airey would have had one day.</p>
{attck([
    ['Account Manipulation (T1098)', 'Prevent: tokens, SameSite, re-authentication. Detect: audit logs of email and password changes.'],
    ['Email Collection: email forwarding rule (T1114.003)', 'Detect: new forwarding rules, as in the 2007 Gmail case. Respond: remove and notify.']])}
''', kw=['detection', 'SAST', 'header scanner', 'audit log', 'forwarding rule', 'T1098', 'T1114.003', 'account manipulation'])

K.lesson('teams', 'Red, Blue and Purple on CSRF and clickjacking', f'''
<h3>A test page with one form</h3>
{teams('With written permission, lists every state changing endpoint and checks each one for token, SameSite, Origin and frame protection, reporting gaps with the exact endpoint.',
       'Keeps framework protection on, sets cookie flags and frame headers site wide, adds Fetch Metadata checks, and logs refused cross site requests.',
       'Agrees a harmless test on a test account, such as changing a newsletter setting from a test page on another origin, and checks that it is refused and logged.')}
<p>For this test Purple needs one single file on another computer in the laboratory. In it there is a form that wants to switch the newsletter of a test account on or off. Nothing that could hurt anybody. They log in with the test account in one tab and open the file in the other.</p>
<p>Expected: refused, with a line in the logbook and the origin in it. What came out at the first attempt in many teams is, &ldquo;Refused, yes. In the logbook there is nothing.&rdquo; The framework had thrown the request away long before the own code for writing the log was reached. One can live with this until one day one wants to know which page is attacking the customers. So one adds it.</p>
{lab('In PortSwigger Web Security Academy, read the free learning material on CSRF, SameSite restrictions and clickjacking, and for each lab note which of the three layers in this chapter would have stopped it. In your own Juice Shop, use the browser developer tools to look at the Set-Cookie and frame related headers it sends.')}
''', kw=['red team', 'blue team', 'purple team', 'PortSwigger Web Security Academy', 'Juice Shop'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Never change state with GET. Cookies get SameSite=Lax, Secure, HttpOnly.</p>',
    '<p>Framework CSRF tokens on every form and JSON endpoint. frame-ancestors on every page.</p>',
    '<p>Fetch Metadata resource isolation, Origin checks, re-authentication for sensitive changes, logging of refusals.</p>',
    '<p>Platform level defaults in gateways and frameworks, and measuring coverage across hundreds of services.</p>')}
{grow('Spot GET endpoints that change things.', 'Configure tokens, SameSite and frame headers.', 'Roll out Fetch Metadata and logging across a platform.')}
<h3>Three nets with holes</h3>
<p>Suppose each of the three layers has a gap in one request out of a hundred. An old browser, a forgotten form, an exception. If you only have one of them, then one in a hundred attempts gets through. With 10,000 customers who visit a bad page that would be 100.</p>
<p>With two layers that do not depend on each other it is one in ten thousand, that is one customer. With three it is one in a million. So the sum is multiplied and not added, and this is the whole secret behind layers.</p>
<p>But notice the condition, &ldquo;that do not depend on each other&rdquo;. If all three are switched off by the same line, then you have one layer in three coats. With <code>@csrf_exempt</code> and an old address that uses GET, this is quickly the case. So when you count your layers, ask yourself for each pair whether there is a single mistake that switches off both of them.</p>
<h3>A second example: the mill in the Alentejo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a village in the south of Portugal there is an olive mill to which 80 families bring their harvest. In the office sits Dona Conceição. When a family wants to do something, take out oil, sell it, change the account, then she puts a slip of paper in front of them, and they sign it. The signature is what counts.</p>
<p>In the harvest there is a queue out to the road. People sign quickly. One evening Rui, the son of the Matos family, had signed five slips. Four were delivery notes. The fifth said that the proceeds were to go into a different account in future. A man whom nobody knew had put it into the pile that lay on the counter. &ldquo;This is my signature,&rdquo; said Rui, when he saw it. &ldquo;But I have never decided that.&rdquo;</p>
<p>Dona Conceição did not sleep well that night. The next day she changed three things.</p>
<p>First: slips are only signed if she herself has fetched them out of the drawer in this conversation. On each there is a number that she writes in her book beforehand. If somebody comes with a signed slip whose number is not in the book, then it is a piece of paper with a nice signature.</p>
<p>Second: she now asks, &ldquo;Where do you come from with this?&rdquo; If someone says, &ldquo;It was lying outside on the counter,&rdquo; then this is sufficient for a delivery note that somebody wants to read. For the account it is not.</p>
<p>Third: for everything that concerns the account the family has to be there with an identity card. On the same day a message goes to the old telephone number. &ldquo;Somebody wants to change your account from the 15th onwards. If it was not you, call us.&rdquo; In four years it has been necessary once. It was a grandmother who had really wanted it and had not told the others. &ldquo;That was an interesting Sunday for this family,&rdquo; says Dona Conceição.</p>
<p>There was one more thing. On the counter there used to be a sheet of blotting paper with an advertisement printed on it. Somebody pointed out to her that one could lay it over a slip so that only the line for the signature was still showing. Nobody had ever done it. But she threw it away. &ldquo;A slip lies open on the table,&rdquo; she says. &ldquo;Nothing on top of it. Then whoever signs sees what they are signing.&rdquo;</p>
<p>In winter, when there is little going on, she goes through the book and looks for numbers that never came back, and for slips without a number. There are always a few. Mostly it is coffee.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We only use JSON and no forms, so this does not concern us.&rdquo; The browser does not mind what is in the letter. As long as the cookie comes along by itself, the question is always the same: did the person want this? Only if your app does not use cookies at all but adds a key itself to every request does the problem disappear. Then others come in its place, for instance where the key is kept. Whoever has decided against cookies has not finished the subject. They have changed it.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look at what you signed in the last month. A parcel, a school letter, a contract, a tick at the bottom of a form. For which of them could you say today what it said? Your browser is just as absent-minded as you are when it is raining and the courier is in a hurry.</p>
<p>Then watch how the bank does it when you change something important. It asks again. It sends a code, and in the message there is what the code is for, &ldquo;To change your address&rdquo;. This small half-sentence is the best protection against the pile of letters, as it lets you read what you are signing.</p>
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
