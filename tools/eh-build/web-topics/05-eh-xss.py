# Web 2.2: cross site scripting defence (part of OWASP A05:2025 Injection). Checked against the OWASP Top 10:2025
# list, the OWASP Cross Site Scripting Prevention Cheat Sheet, the OWASP DOM based XSS Prevention Cheat Sheet, the
# OWASP Content Security Policy Cheat Sheet, MDN pages on Content-Security-Policy, strict CSP, the Trusted Types API
# and the HttpOnly cookie attribute, web.dev "Mitigate cross-site scripting with a strict CSP", DOMPurify's README,
# Python's html and html.parser documentation, the Samy worm on MySpace (4 October 2005, over one million profiles in
# about 20 hours), and the TweetDeck XSS worm of June 2014.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-xss')
K = Kit()

K.code('encode_html', r'''
# Output encoding with Python's built in html module
import html

comments = ["Fish <b>and</b> chips", "Tom & Jerry", 'She said "hi"', "It's fine"]
for c in comments:
    safe = html.escape(c, quote=True)          # & < > " and ' become safe codes
    print(f"{c!r:28} -> <p>{safe}</p>")
print("The browser shows every comment exactly as typed, and none of it is read as a tag.")
''')

K.code('contexts', r'''
# Different places in a page need different encoding (made up values)
import html, json
from urllib.parse import quote

city = 'Pune & "Mumbai" <east>'

print("HTML text      :", "<p>" + html.escape(city) + "</p>")
print("HTML attribute :", '<input value="' + html.escape(city, quote=True) + '">')
print("URL parameter  :", "/search?city=" + quote(city, safe=""))
print("JavaScript data:", "const city = " + json.dumps(city) + ";")
print()
print("Rule: encode for the exact place the value lands. HTML text, attribute, URL and script each have their own rules.")
''')

K.code('sanitize', r'''
# A tiny allow list sanitiser for rich text comments, using the built in HTML parser.
# Real apps should use a tested library (DOMPurify in the browser, a maintained sanitiser on the server).
from html.parser import HTMLParser
import html

ALLOWED = {"b", "i", "em", "strong", "p", "br"}       # simple formatting only, no attributes at all

class Clean(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
    def handle_starttag(self, tag, attrs):
        if tag in ALLOWED:
            self.out.append(f"<{tag}>")                # attributes are dropped on purpose
    def handle_endtag(self, tag):
        if tag in ALLOWED and tag != "br":
            self.out.append(f"</{tag}>")
    def handle_data(self, data):
        self.out.append(html.escape(data))             # every piece of text is encoded

def clean(text):
    p = Clean(); p.feed(text); p.close()
    return "".join(p.out)

for t in ["<b>Great</b> post", '<a href="/x">link</a> here', '<p style="color:red">Hi</p>', "1 < 2"]:
    print(f"{t!r:34} -> {clean(t)}")
''')

K.code('csp_nonce', r'''
# Build a strict Content Security Policy with a fresh nonce for every response
import secrets

def strict_csp():
    nonce = secrets.token_urlsafe(16)               # new random value per page load
    policy = "; ".join([
        f"script-src 'nonce-{nonce}' 'strict-dynamic'",
        "object-src 'none'",
        "base-uri 'none'",
        "require-trusted-types-for 'script'",
    ])
    return nonce, policy

for _ in range(2):
    nonce, policy = strict_csp()
    print("Content-Security-Policy:", policy)
    print(f'<script nonce="{nonce}" src="/app.js"></script>')
    print()
print("Only scripts carrying this response's nonce run. A script tag that sneaks into the page without it is blocked.")
''')

K.code('csp_reports', r'''
# Read CSP violation reports and decide what needs attention (made up reports)
from collections import Counter

reports = [  # (page, blocked_source, directive)
    ("/blog/42", "inline", "script-src"), ("/blog/42", "inline", "script-src"),
    ("/shop", "https://cdn.example.net/widget.js", "script-src"),
    ("/blog/42", "inline", "script-src"), ("/home", "chrome-extension", "script-src"),
    ("/blog/77", "inline", "script-src"),
]
noise = {"chrome-extension", "moz-extension"}       # browser add ons cause harmless noise
real = [r for r in reports if r[1] not in noise]
by_page = Counter((page, src) for page, src, _ in real)
for (page, src), n in by_page.most_common():
    hint = "check this page for injected markup" if src == "inline" else "a new third party script: approve or remove"
    print(f"{page:10} {src:36} x{n}  -> {hint}")
''')

DOM_JS = '''// Browser: put text on the page as text
const box = document.querySelector("#comment");

box.textContent = comment;          // safe: always plain text
// box.innerHTML = comment;         // unsafe: reads the comment as HTML

// If you truly need rich text, sanitise it first (DOMPurify library)
box.innerHTML = DOMPurify.sanitize(comment, { ALLOWED_TAGS: ["b", "i", "em", "strong", "p"] });'''

TT_JS = '''// Trusted Types: the browser refuses raw strings in risky places like innerHTML
// Header: Content-Security-Policy: require-trusted-types-for 'script'
const policy = trustedTypes.createPolicy("comments", {
  createHTML: (input) => DOMPurify.sanitize(input)
});

box.innerHTML = policy.createHTML(comment);   // allowed: went through the policy
// box.innerHTML = comment;                   // blocked by the browser, and reported'''

JAVA_ENC = '''// Java with the OWASP Java Encoder library
import org.owasp.encoder.Encode;

out.println("<p>" + Encode.forHtml(comment) + "</p>");
out.println("<input value=\\"" + Encode.forHtmlAttribute(city) + "\\">");
out.println("<a href=\\"/search?q=" + Encode.forUriComponent(term) + "\\">Search</a>");'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'XSS: when a reader’s text becomes page code', f'''
{talk('Cross site scripting, called XSS, is injection aimed at the web browser. A site shows something a user typed, such as a comment, a name or a search word, and if it pastes that text into the page as HTML, the browser may read part of it as code. Code that runs inside a page runs with the full trust of that site. It can read what the page shows, act as the signed in user and change what other visitors see. In the OWASP Top 10 for 2025, XSS is counted inside A05 Injection. The most famous case is the Samy worm. On 4 October 2005 a MySpace user found that his profile could carry script, and the script added him as a friend of every visitor and copied itself to their profiles. More than one million profiles were affected in about 20 hours, and MySpace had to go offline to clean up. In June 2014 a similar worm spread through TweetDeck, a popular Twitter app, by retweeting itself. Both were stopped by the same simple habit this chapter teaches: put text on the page as text.')}
{risk('If a site places user supplied text into a page as HTML or script without encoding it, that text can run as code in other visitors’ browsers with the site’s full trust, acting as them and reading what they see.')}
{wwh('XSS is when user supplied text is placed into a web page in a way that lets the browser run it as code.',
     'Script in a page can act as the signed in user, read private data on the page and spread to others, as the Samy worm showed.',
     'Encode output for where it lands, prefer safe browser APIs, sanitise rich text with a tested library, and add a strict CSP and Trusted Types as safety nets.')}
{table(['Type of XSS', 'Where the text comes from', 'Where it is fixed'], [
    ['Stored', 'Saved data, such as a comment or profile, shown to other people later', 'Encode when showing it, every time'],
    ['Reflected', 'Something in the request, such as a search word, echoed straight back', 'Encode when echoing it'],
    ['DOM based', 'Browser side JavaScript copying text from the URL or storage into the page', 'Use textContent and safe APIs in the JavaScript itself']])}
''', kw=['XSS', 'cross site scripting', 'A05:2025', 'stored XSS', 'reflected XSS', 'DOM based XSS', 'Samy worm', 'MySpace', 'TweetDeck'])

K.lesson('encode', 'The main fix: encode output for where it lands', f'''
{talk('Output encoding means turning special characters into safe codes just before a value is written into a page. In HTML text there are five characters that matter: the ampersand, the two angle brackets and the two kinds of quote. Encoded, they become codes such as <code>&amp;lt;</code> for the less than sign, which the browser shows as the character but never reads as a tag. The animation shows it with a harmless bold tag. Pasted in as markup, the tag is obeyed and the text turns bold, which proves the reader controls the page. Encoded, the reader sees exactly what they typed. Good news: modern template engines, such as Jinja2, Django templates, React, Angular, Vue and Thymeleaf, encode automatically. Most real XSS bugs today come from switching that off, for example with a raw or safe filter, or from browser JavaScript that uses innerHTML.')}
{viz('ehencode')}
{run('encode_html')}
{show('safe and unsafe ways to show text in the browser', DOM_JS, {4: 'textContent always shows plain text.', 5: 'innerHTML reads the value as HTML: avoid it for user text.', 8: 'For rich text, a sanitiser keeps only safe tags.'}, 'javascript')}
{note('Encode on output, not on input. The same name may be shown in HTML, a CSV file and an email, and each needs its own encoding at the moment it is written.', 'warn')}
''', kw=['output encoding', 'HTML encoding', 'html.escape', 'entity', 'textContent', 'innerHTML', 'auto escaping', 'Jinja2', 'React', 'Angular', 'Vue', 'Thymeleaf'])

K.lesson('context', 'Context matters: text, attributes, URLs and script', f'''
{talk('A value can land in different places in a page, and each place has its own rules. Between tags, HTML encoding is enough. Inside an attribute, always put quotes around the value and encode quotes too. Inside a link, encode the value as a URL part, and check that any full link a user supplies starts with https, never with a script scheme. Inside a script block, the safest approach is not to put user values there at all. Instead, put the data in the page as JSON, or in a data attribute, and let your script read it. The OWASP Java Encoder offers one function per place, which makes the right choice easy to see in code review.')}
{run('contexts')}
{show('one encoder per place, in Java', JAVA_ENC, {4: 'Text between tags.', 5: 'Inside a quoted attribute.', 6: 'Part of a URL.'}, 'java')}
{table(['Where the value lands', 'What to do', 'Tool'], [
    ['Between tags', 'HTML encode', 'Template auto escaping, html.escape, Encode.forHtml'],
    ['Inside an attribute', 'Quote it and encode quotes', 'Encode.forHtmlAttribute, html.escape(quote=True)'],
    ['In a link or URL', 'URL encode parts, allow only https and relative links', 'urllib.parse.quote, encodeURIComponent'],
    ['Inside a script block', 'Do not. Pass data as JSON or data attributes', 'json.dumps, JSON.parse, dataset'],
    ['Inside CSS', 'Do not let users write CSS values', 'A fixed list of choices instead']])}
''', kw=['context', 'attribute encoding', 'URL encoding', 'encodeURIComponent', 'JSON', 'data attribute', 'OWASP Java Encoder', 'Encode.forHtml', 'javascript scheme'])

K.lesson('rich', 'Rich text and sanitising with an allow list', f'''
{talk('Some sites must accept a little formatting, such as bold and italics in a comment. Encoding everything would show the tags as text, so these sites sanitise instead. A sanitiser reads the HTML properly and keeps only an allow list of harmless tags, dropping everything else, including every attribute that is not on the list. The program below is a tiny teaching version. In real apps use a tested library such as DOMPurify in the browser, because HTML parsing has many odd corners and attackers study them. Another simple option is Markdown with raw HTML turned off. Never write your own sanitiser with search and replace.')}
{run('sanitize')}
{steps('Safe rich text', ['Decide the smallest set of tags you really need.',
       'Sanitise with a maintained library using that allow list.',
       'Drop all attributes unless one is truly needed, such as href, and then allow only https links.',
       'Sanitise again whenever the library or its rules are updated, and keep the library patched.',
       'Keep a strict CSP as a safety net in case the sanitiser misses something.'])}
''', kw=['sanitise', 'sanitizer', 'allow list', 'DOMPurify', 'rich text', 'Markdown', 'html.parser', 'attributes'])

K.lesson('csp', 'Safety nets: strict CSP, Trusted Types and cookie flags', f'''
{talk('Even careful teams make mistakes, so browsers offer safety nets. A Content Security Policy, CSP, is a response header that tells the browser which scripts may run. The modern advice, from OWASP and Google’s web.dev, is a strict CSP based on a nonce, a random value that changes on every page load. Your own script tags carry the nonce, and any script without it is blocked, so injected script fails even if encoding was missed. Trusted Types goes one step further for browser side code. With it switched on, the browser refuses plain strings in risky places such as innerHTML, and only accepts values that passed through a policy you wrote. Chromium based browsers such as Chrome and Edge support Trusted Types, and other browsers have been adding it, so check current support before relying on it alone. Finally, mark session cookies HttpOnly so page scripts cannot read them, and Secure and SameSite so they travel only where they should.')}
{run('csp_nonce')}
{show('Trusted Types with a sanitising policy', TT_JS, {3: 'A policy is the only door into innerHTML.', 4: 'Everything passing the door is sanitised.', 7: 'Plain strings are refused by the browser.'}, 'javascript')}
{table(['Safety net', 'Header or setting', 'What it stops'], [
    ['Strict CSP', '<code>script-src &#39;nonce-…&#39; &#39;strict-dynamic&#39;; object-src &#39;none&#39;; base-uri &#39;none&#39;</code>', 'Scripts that were not placed by the site'],
    ['Trusted Types', '<code>require-trusted-types-for &#39;script&#39;</code>', 'Plain strings flowing into innerHTML and similar places'],
    ['CSP reporting', '<code>report-to</code> directive with a Reporting-Endpoints header', 'Nothing by itself, but shows you what was blocked'],
    ['HttpOnly cookie', '<code>Set-Cookie: id=…; HttpOnly; Secure; SameSite=Lax</code>', 'Page scripts reading the session cookie']])}
{note('Roll out CSP with the Content-Security-Policy-Report-Only header first. It reports what would be blocked without breaking the site, so you can fix your own inline scripts before enforcing.', 'tip')}
''', kw=['CSP', 'Content Security Policy', 'strict CSP', 'nonce', 'strict-dynamic', 'object-src', 'base-uri', 'Trusted Types', 'require-trusted-types-for', 'Report-Only', 'HttpOnly', 'SameSite', 'Secure cookie'])

K.lesson('setup', 'Setting up CSP on common servers', f'''
{talk('Here is how teams add the header in practice. Start in report only mode, read the reports for a week or two, fix what they show, then switch to enforcing. With a nonce based policy, the nonce must be new for every response, so it is usually added by the application or its framework rather than by a static server setting. Helmet for Express and django-csp for Django both support nonces.')}
{setup('Adding a strict CSP', [
    ['Express (Node.js)', '<code>npm install helmet</code>, then <code>app.use(helmet())</code> and set <code>contentSecurityPolicy.directives.scriptSrc</code> to include a per request nonce function'],
    ['Django', '<code>pip install django-csp</code>, add its middleware, set the script source settings, and use the request’s CSP nonce in templates'],
    ['Nginx in front of an app', 'Let the app set the header. A static <code>add_header Content-Security-Policy-Report-Only "…"</code> line suits sites with no inline scripts'],
    ['Report collection', 'Add a <code>Reporting-Endpoints</code> header and a <code>report-to</code> directive pointing at a small endpoint that stores reports'],
    ['Check the result', 'Open the browser developer tools, Console tab, and look for CSP messages. Also test the policy with Google’s CSP Evaluator']])}
{run('csp_reports')}
''', kw=['setup', 'Helmet', 'Express', 'django-csp', 'Nginx', 'add_header', 'Reporting-Endpoints', 'report-to', 'CSP Evaluator', 'developer tools'])

K.lesson('detect', 'Detecting XSS problems and attempts', f'''
{talk('Defenders watch for XSS in three places. First, in the code: scanning tools and code review flag innerHTML, document.write, eval and template filters that turn auto escaping off. Second, in the browser: CSP violation reports show when a script was blocked, and a sudden cluster on one page usually means injected markup is sitting in some saved data there. Third, in requests: a WAF and the application logs can show inputs full of angle brackets and script words in fields such as names, where they never belong. When a stored XSS is found, fixing the code is only half the job. Clean the saved data too, rotate sessions if cookies could have been read, and check what the injected script could have done.')}
{detect('Where XSS shows up', [
    ['CSP violation reports for inline script on one page', 'Report endpoint, SIEM', 'Search that page’s saved data for markup, fix the output encoding'],
    ['innerHTML, document.write or eval on user data', 'SAST rules, code review, ESLint security plugins', 'Replace with textContent or a sanitiser, block the merge'],
    ['Auto escaping turned off in a template', 'Code search for raw or safe filters, dangerouslySetInnerHTML', 'Justify each one or remove it'],
    ['Markup in fields like name or city', 'WAF and application logs', 'Reject at validation, review the client'],
    ['Many accounts changing profiles in the same way quickly', 'Application audit logs', 'Possible XSS worm: disable the feature, clean data, rotate sessions']])}
{attck([
    ['Initial Access: drive by compromise (T1189)', 'Prevent: encoding and strict CSP. Detect: CSP reports.'],
    ['Credential Access: steal web session cookie (T1539)', 'Prevent: HttpOnly, Secure and SameSite cookies, short sessions.'],
    ['Persistence through stored content', 'Detect: audit logs of profile and comment changes. Respond: clean data and rotate sessions.']])}
''', kw=['detection', 'CSP reports', 'SAST', 'ESLint', 'document.write', 'eval', 'dangerouslySetInnerHTML', 'WAF', 'XSS worm', 'T1189', 'T1539', 'session rotation'])

K.lesson('teams', 'Red, Blue and Purple on XSS', f'''
{teams('With written permission and on a test copy, checks every place user text is shown, including error pages and admin screens, and reports the exact template line or script that writes it unencoded.',
       'Keeps auto escaping on, bans innerHTML for user data through lint rules, sanitises rich text with a library, rolls out strict CSP and Trusted Types, and watches CSP reports.',
       'Agrees a harmless marker, such as a bold tag in a test comment, and checks that it shows as text, that any blocked script produces a CSP report, and that the report reaches the SIEM.')}
{lab('In your own Juice Shop, open the browser developer tools and look at the Content-Security-Policy response header, if any, on the main page. Then in PortSwigger Web Security Academy, read the free XSS learning material and its section on Content Security Policy, and compare each lab’s fix with the table in the context lesson.')}
''', kw=['red team', 'blue team', 'purple team', 'Juice Shop', 'PortSwigger Web Security Academy', 'lint rules'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that text must go on pages as text. A student encodes for each context and sanitises rich text with a library. A professional rolls out strict CSP and Trusted Types across a large site and reads the reports. An expert designs frameworks that make the safe way the only way.')}
{ladder(
    '<p>Text goes on pages as text. Use textContent, keep template auto escaping on.</p>',
    '<p>Encode for HTML text, attributes, URLs and script data. Sanitise rich text with DOMPurify. HttpOnly cookies.</p>',
    '<p>Strict nonce based CSP, Report-Only rollout, Trusted Types, lint and SAST rules, CSP reports in the SIEM.</p>',
    '<p>Design safe by default UI frameworks and template languages, and measure how much of a codebase can still write raw HTML.</p>')}
{grow('Spot innerHTML and turned off escaping.', 'Encode for every context and sanitise rich text.', 'Roll out strict CSP and Trusted Types site wide.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>XSS</b>: user text placed into a page so the browser runs it. Stored, reflected and DOM based. Part of A05:2025. Samy 2005, TweetDeck 2014.',
    '<b>Encode output</b>: for where it lands. Auto escaping templates, html.escape, textContent, OWASP Java Encoder.',
    '<b>Contexts</b>: text, quoted attribute, URL part, script data as JSON. Allow only https links.',
    '<b>Rich text</b>: sanitise with an allow list library such as DOMPurify, never search and replace.',
    '<b>Safety nets</b>: strict nonce CSP, Trusted Types, HttpOnly Secure SameSite cookies, Report-Only rollout.',
    '<b>Detect</b>: CSP reports, SAST and lint for innerHTML and eval, audit logs for worm like changes.'],
    'Web 2.3: CSRF and clickjacking defence.')}
{files('Two tasks: an HTML encoder and a CSP report triage function.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is XSS?', ['A slow database', 'User text placed in a page so the browser runs it as code', 'A strong password', 'A network cable fault'], 1, 'Browser side injection.', 'Text became page code.')
K.quiz('e', 'Which browser property puts user text on the page safely as text?', ['innerHTML', 'textContent', 'outerHTML', 'document.write'], 1, 'Text, not HTML.', 'textContent never reads markup.')
K.quiz('e', 'In HTML encoding, what does the less than sign become?', ['<code>&amp;lt;</code>', '<code>&amp;gt;</code>', '<code>&amp;amp;</code>', '<code>&amp;quot;</code>'], 0, 'lt means less than.', 'The browser shows it but never reads it as a tag.')
K.quiz('e', 'Which famous 2005 worm spread through MySpace profiles?', ['Samy', 'Mirai', 'WannaCry', 'Stuxnet'], 0, 'Over a million in about 20 hours.', 'It used stored XSS.')
K.quiz('m', 'A search word is echoed straight back in the results page. What type of XSS risk is this?', ['Stored', 'Reflected', 'DOM based', 'None'], 1, 'Comes from the request.', 'It is reflected back immediately.')
K.quiz('m', 'When should you encode a value?', ['When it is typed in', 'Just before writing it into the page, for that exact place', 'Never', 'Only once in the database'], 1, 'Encode on output.', 'Each destination needs its own encoding.')
K.quiz('m', 'A site wants users to use bold and italics in comments. Best approach?', ['Allow all HTML', 'Sanitise with an allow list library such as DOMPurify', 'Search and replace script', 'Turn off CSP'], 1, 'Keep only safe tags.', 'A tested library handles odd parsing corners.')
K.quiz('m', 'What does the HttpOnly cookie flag do?', ['Makes cookies faster', 'Stops page scripts from reading the cookie', 'Encrypts the cookie', 'Deletes the cookie'], 1, 'Scripts cannot read it.', 'It limits what injected script could steal.')
K.quiz('m', 'Why roll out CSP in Report-Only mode first?', ['It is faster', 'It shows what would be blocked without breaking the site', 'It blocks more', 'It is required by law'], 1, 'Test before enforcing.', 'Fix your own inline scripts first.')
K.quiz('h', 'How does a nonce based strict CSP stop injected script?', ['It encrypts the page', 'Only script tags carrying the random per response nonce may run', 'It hides cookies', 'It blocks all JavaScript'], 1, 'A fresh random value.', 'Injected script does not know the nonce.')
K.quiz('h', 'What does Trusted Types enforce?', ['Strong passwords', 'Risky sinks like innerHTML accept only values made by a policy, not plain strings', 'HTTPS only', 'Cookie expiry'], 1, 'Policies guard sinks.', 'It targets DOM based XSS.')
K.quiz('h', 'A sudden cluster of CSP reports for inline script on one blog page most likely means what?', ['The CDN is down', 'Injected markup is saved somewhere in that page’s data', 'Users have slow internet', 'Cookies expired'], 1, 'Blocked scripts on one page.', 'Search that page’s saved data and fix the encoding.')
K.quiz('x', 'In the style of a secure coding exam: a value is placed inside an HTML attribute without quotes. Best fix?', ['Encode only angle brackets', 'Quote the attribute and use attribute encoding', 'Use innerHTML', 'Remove the attribute'], 1, 'Unquoted attributes break on spaces.', 'Always quote, then encode for attributes.')
K.quiz('x', 'Where does OWASP Top 10:2025 place XSS?', ['Its own category', 'Inside A05 Injection', 'Inside A01 Broken Access Control', 'It was removed'], 1, 'Merged in 2021.', 'XSS has been part of the Injection category since 2021.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A comment has 3 less than signs and 3 greater than signs. Each becomes a 4 character code. How many characters do those 6 signs become?', '24', '6 &times; 4.', ['Signs: 6.', 'Each becomes 4 characters, like <code>&amp;lt;</code>.', eq('24')], check=24)
K.calc('e', 'The Samy worm reached about 1,000,000 profiles in about 20 hours. Average profiles per hour?', '50000', '1,000,000 / 20.', ['Total: 1,000,000.', 'Hours: 20.', eq('50,000 per hour')], check=50000)
K.calc('e', 'A site has 40 templates, 6 with auto escaping turned off. What percent are risky?', '15', '6 / 40.', ['Risky: 6.', '6 / 40 = 0.15.', eq('15%')], check=15)
K.calc('m', 'A nonce is made from 16 random bytes. How many random bits is that?', '128', '16 &times; 8.', ['One byte = 8 bits.', '16 &times; 8.', eq('128 bits')], check=128)
K.calc('m', 'A CSP Report-Only rollout found 120 reports. 90 came from browser extensions and are noise. What percent are worth a look?', '25', '30 / 120.', ['Real: 120 &minus; 90 = 30.', '30 / 120 = 0.25.', eq('25%')], check=25)
K.calc('m', 'A code scan finds innerHTML in 48 places. The team fixes 12 per week. How many weeks to finish?', '4', '48 / 12.', ['Total: 48.', 'Rate: 12 per week.', eq('4 weeks')], check=4)
K.calc('h', 'An XSS worm doubles infected profiles every hour, starting with 1. After how many whole hours does it first pass 1,000,000?', '20', 'Smallest n with 2^n > 1,000,000.', ['2^19 = 524,288.', '2^20 = 1,048,576.', eq('20 hours')], check=20)
K.calc('h', 'A strict CSP blocks 99% of injected scripts where encoding was missed. Encoding is missed in 2% of 5,000 output points. Expected unblocked points? Give 1 decimal.', '1.0', '5,000 &times; 0.02 &times; 0.01.', ['Missed: 100.', 'Not blocked: 1%.', eq('1.0')], check=1.0)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('encode', 'e', 'Write an HTML encoder',
         '<p>Write <code>encode(text)</code> that replaces <code>&amp;</code> with <code>&amp;amp;</code>, <code>&lt;</code> with <code>&amp;lt;</code>, <code>&gt;</code> with <code>&amp;gt;</code>, the double quote with <code>&amp;quot;</code> and the single quote with <code>&amp;#x27;</code>. Replace the ampersand first.</p>',
         '''
def encode(text):
    # your code here
    pass
''', [('encode("Tom & Jerry")', 'Tom &amp; Jerry'), ('encode("<b>hi</b>")', '&lt;b&gt;hi&lt;/b&gt;'), ('encode("It\'s")', 'It&#x27;s'), ('encode("")', '')],
         '''
def encode(text):
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;").replace(">", "&gt;")
    return text.replace('"', "&quot;").replace("'", "&#x27;")
''', 'Do the ampersand first, otherwise you would encode the ampersands of your own codes again.', '<p>In real code use html.escape or your template engine. Writing it once shows why the order matters.</p>')
K.assign('triage', 'm', 'CSP report triage',
         '<p>Write <code>triage(reports, limit)</code>. reports is a list of <code>(page, source)</code>. Ignore sources starting with "chrome-extension" or "moz-extension". Return the sorted list of pages with at least limit reports whose source is "inline".</p>',
         '''
def triage(reports, limit):
    # your code here
    pass
''', [('triage([("/a", "inline"), ("/a", "inline"), ("/b", "inline")], 2)', ['/a']),
      ('triage([("/a", "chrome-extension://x"), ("/a", "inline")], 2)', []), ('triage([], 1)', [])],
         '''
def triage(reports, limit):
    count = {}
    for page, src in reports:
        if src.startswith(("chrome-extension", "moz-extension")):
            continue
        if src == "inline":
            count[page] = count.get(page, 0) + 1
    return sorted(p for p, n in count.items() if n >= limit)
''', 'Skip extension noise, count inline blocks per page, filter by the limit.', '<p>A page with repeated inline script blocks usually has injected markup saved in its data.</p>')

K.must('XSS', 'User text placed in a page so the browser runs it. Stored, reflected, DOM based. Inside A05:2025 Injection. Samy worm 2005, TweetDeck 2014.')
K.must('Encode output', 'Encode just before writing, for the exact place: HTML text, quoted attribute, URL part, script data as JSON. Keep template auto escaping on. textContent, not innerHTML.')
K.must('Rich text', 'Sanitise with a tested allow list library such as DOMPurify. Drop attributes. Allow only https links. Never search and replace.')
K.must('Safety nets', 'Strict CSP with a per response nonce, strict-dynamic, object-src none, base-uri none. Trusted Types. HttpOnly, Secure, SameSite cookies. Report-Only first.')
K.must('Detect', 'CSP violation reports, SAST and lint for innerHTML, eval and raw filters, WAF logs, audit logs for worm like profile changes.')

T = K.topic(
    slug='eh-xss', topic='eh-xss', step=(2, 'Keeping input as data', 'eh-w2', 'Injection, XSS, CSRF and file uploads: making sure what users send can never act as code.', 'Defending web applications'),
    title='Cross site scripting defence: output encoding, sanitising, CSP and Trusted Types', short='XSS defence', badge='2.2', minutes=75,
    lead='How defenders keep reader text as text in web pages: output encoding for each context, sanitising rich text, strict Content Security Policy with nonces, Trusted Types, cookie flags, setup on common servers and detection with CSP reports.',
    desc='XSS, cross site scripting, stored XSS, reflected XSS, DOM based XSS, output encoding, html.escape, textContent, innerHTML, context encoding, OWASP Java Encoder, sanitise, DOMPurify, CSP, Content Security Policy, nonce, strict-dynamic, Trusted Types, HttpOnly, SameSite, Report-Only, Helmet, django-csp, Samy worm, TweetDeck',
    summary='What XSS is, output encoding, context rules, sanitising rich text, strict CSP and Trusted Types, setup, detection and team roles.',
    keywords=['XSS', 'output encoding', 'CSP', 'Trusted Types', 'DOMPurify', 'textContent'],
    recap='<p>Put text on pages as text, encode for each context, sanitise rich text with a library, and add a strict CSP, Trusted Types and safe cookie flags as safety nets.</p>',
    added='2026-12-02')
