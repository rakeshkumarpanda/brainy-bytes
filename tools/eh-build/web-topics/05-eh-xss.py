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
<h3>The noticeboard in the supermarket</h3>
<p>At the entrance of the supermarket there is a noticeboard. &ldquo;Kittens to give away.&rdquo; &ldquo;Looking for a flat, two rooms.&rdquo; Anybody may pin something up. Everybody who reads it knows that these are notes from other customers.</p>
<p>One day a note is hanging there that is printed in precisely the style of the supermarket, with the logo and the same colours. &ldquo;Dear customers, because of building work please leave your trolley and your bag at the entrance.&rdquo; Many people do it. They are not stupid. They trust the supermarket, and the note looks like the supermarket.</p>
<p>A website with comments is such a board. If it shows what people have written as text, then these are notes from other customers. If it pastes it into the page in such a way that the browser reads it as part of the page, then a stranger may speak with the voice of the shop. And a browser believes this voice. It lets it read what is on the page, and act in the name of whoever is sitting in front of it. This is called cross site scripting, XSS for short.</p>
{risk('If a site places user supplied text into a page as HTML or script without encoding it, that text can run as code in other visitors’ browsers with the site’s full trust, acting as them and reading what they see.')}
{wwh('XSS is when user supplied text is placed into a web page in a way that lets the browser run it as code.',
     'Script in a page can act as the signed in user, read private data on the page and spread to others, as the Samy worm showed.',
     'Encode output for where it lands, prefer safe browser APIs, sanitise rich text with a tested library, and add a strict CSP and Trusted Types as safety nets.')}
<h3>The most popular man on MySpace</h3>
<p>In October 2005 a young man called Samy wanted more friends on MySpace, which was then the largest network of this kind. He found out that one could hide a small program in one&rsquo;s own profile. Whoever looked at his profile automatically became his friend, and in addition got the same little program into their own. Whoever then looked at that profile... After about 20 hours it was more than a million people, and MySpace had to be switched off in order to clean up.</p>
<p>He meant no harm by it, and still it was a crime, he was convicted for it. The case shows how quickly this spreads when each visitor becomes a carrier. In 2014 the same thing happened again with TweetDeck, a program for Twitter. One message that forwarded itself.</p>
{table(['Type of XSS', 'Where the text comes from', 'Where it is fixed'], [
    ['Stored', 'Saved data, such as a comment or profile, shown to other people later', 'Encode when showing it, every time'],
    ['Reflected', 'Something in the request, such as a search word, echoed straight back', 'Encode when echoing it'],
    ['DOM based', 'Browser side JavaScript copying text from the URL or storage into the page', 'Use textContent and safe APIs in the JavaScript itself']])}
<h3>Three ways onto the board</h3>
<p>Stored: somebody has pinned a note up, and it hangs there until somebody takes it down. Everybody who comes past reads it. This is the worst kind.</p>
<p>Reflected: the text is in the link itself. You search for &ldquo;blue shoes&rdquo;, and the page says, &ldquo;Results for blue shoes&rdquo;. So whatever is in the link stands on the page for a moment. Somebody has to get you to click on it.</p>
<p>The third kind takes place entirely in the browser. The server never sees anything of it. The page&rsquo;s own little program takes something from the address and puts it onto the page. The remedy belongs in this little program.</p>
''', kw=['XSS', 'cross site scripting', 'A05:2025', 'stored XSS', 'reflected XSS', 'DOM based XSS', 'Samy worm', 'MySpace', 'TweetDeck'])

K.lesson('encode', 'The main fix: encode output for where it lands', f'''
<h3>The interpreter with the quotation marks</h3>
<p>An interpreter at a conference translates a speech in which the speaker is quoting somebody. &ldquo;And then he shouted, everybody out of the hall!&rdquo; A good interpreter says, &ldquo;And then he shouted, quote, everybody out of the hall, unquote.&rdquo; Nobody stands up. The words were passed on completely, nothing was left out, and nevertheless it is clear that this is not an announcement.</p>
<p>Encoding is this &ldquo;quote, unquote&rdquo; for the browser. In the language of pages the sign <code>&lt;</code> means, &ldquo;Attention, here comes an instruction.&rdquo; If a customer types this sign, then one writes <code>&amp;lt;</code> instead. The browser shows a <code>&lt;</code> for it, but it never takes it for an instruction.</p>
{viz('ehencode')}
<h3>Fish and chips in bold</h3>
<p>In the animation somebody writes a comment, <code>Fish &lt;b&gt;and&lt;/b&gt; chips</code>. With the unsafe way the &ldquo;and&rdquo; suddenly appears in bold. This is completely harmless and rather funny. But look at what has happened. The reader wrote something, and the page changed its shape. They were allowed to write a piece of the page. Today it is bold type.</p>
<p>Now choose encoding. The comment appears precisely as it was typed, with the pointed brackets. Perhaps this is not so pretty. But it is what the person wrote. Then try Tom & Jerry. In the source of the page there is <code>&amp;amp;</code>, on the screen there is &. The reader notices nothing of the whole thing.</p>
{run('encode_html')}
<h3>Five characters</h3>
<p>There are only five of them, and in the output you see all of them. The two pointed brackets, the &ldquo;and&rdquo; sign, and the two kinds of quotation marks. Look at the last line, <code>It's fine</code>. Even an apostrophe is written differently, since in some places of a page it can end a text, just as with O&rsquo;Brien in the last chapter.</p>
<p>It is important when one does this. Not when saving but when showing! If you save <code>Tom &amp;amp; Jerry</code> in the database, then tomorrow this will be on an invoice, in an email and in an app, and there it looks wrong. Save what the person wrote. And at the moment in which it goes onto a page, make it safe for precisely this page.</p>
{show('safe and unsafe ways to show text in the browser', DOM_JS, {4: 'textContent always shows plain text.', 5: 'innerHTML reads the value as HTML: avoid it for user text.', 8: 'For rich text, a sanitiser keeps only safe tags.'}, 'javascript')}
<h3>One word in the browser</h3>
<p>Line 4 and line 5 differ in one single word. <code>textContent</code> means, &ldquo;This is text.&rdquo; <code>innerHTML</code> means, &ldquo;This is a piece of the page.&rdquo; If you remember only one thing from this chapter, then this: for everything that comes from people, <code>textContent</code>.</p>
<p>Most frameworks do this for you today. React, Django, Angular and many others encode everything without being asked. Whoever wants to switch it off has to write a word for it that is ugly on purpose, <code>dangerouslySetInnerHTML</code> for example. This is good design. The dangerous path should be uncomfortable to type and easy to find in a search.</p>
{note('Encode on output, not on input. The same name may be shown in HTML, a CSV file and an email, and each needs its own encoding at the moment it is written.', 'warn')}
''', kw=['output encoding', 'HTML encoding', 'html.escape', 'entity', 'textContent', 'innerHTML', 'auto escaping', 'Jinja2', 'React', 'Angular', 'Vue', 'Thymeleaf'])

K.lesson('context', 'Context matters: text, attributes, URLs and script', f'''
<h3>The same word at the airport and in the kitchen</h3>
<p>&ldquo;Fire!&rdquo; At a shooting range this means something different from what it means in a cinema. A word gets its meaning from the place at which it is said.</p>
<p>On a page there are at least four such places. Between two tags. Inside a pair of quotation marks. In a link. In the middle of a little program. In each of them different characters have a special meaning. So there is no encoding that fits everywhere.</p>
{run('contexts')}
<h3>One customer in four coats</h3>
<p>The input is <code>Pune &amp; "Mumbai" &lt;east&gt;</code>, a town, an &ldquo;and&rdquo;, quotation marks and brackets. Look at what becomes of it.</p>
<p>As text and inside an attribute it looks the same here. In a link it becomes <code>Pune%20%26%20%22Mumbai%22</code>, since there the percent sign introduces a special character. And in the script it stays almost as it was, only the quotation marks get a stroke in front of them.</p>
<p>Now imagine that somebody took the first coat and put it on in the wrong place. In the link <code>&amp;quot;</code> would do nothing useful at all, it would even make a mess, because <code>&amp;</code> begins a new parameter there. This is why the tools have a separate function for each place, and the name of the function says which.</p>
{show('one encoder per place, in Java', JAVA_ENC, {4: 'Text between tags.', 5: 'Inside a quoted attribute.', 6: 'Part of a URL.'}, 'java')}
{table(['Where the value lands', 'What to do', 'Tool'], [
    ['Between tags', 'HTML encode', 'Template auto escaping, html.escape, Encode.forHtml'],
    ['Inside an attribute', 'Quote it and encode quotes', 'Encode.forHtmlAttribute, html.escape(quote=True)'],
    ['In a link or URL', 'URL encode parts, allow only https and relative links', 'urllib.parse.quote, encodeURIComponent'],
    ['Inside a script block', 'Do not. Pass data as JSON or data attributes', 'json.dumps, JSON.parse, dataset'],
    ['Inside CSS', 'Do not let users write CSS values', 'A fixed list of choices instead']])}
<h3>The easiest rule for scripts</h3>
<p>The fourth line of the table says simply, &ldquo;Do not.&rdquo; It is so difficult to insert something safely into the middle of a program that one leaves it. There is a neater way. One puts the data down beside it, as in a drawer with a label, and the program opens the drawer and takes it out. Then it is a thing that the program is looking at and no longer a part of the program.</p>
<p>With links there is one more point. If a customer may enter the address of their own homepage, then check that it begins with <code>https</code>. There are other beginnings with which the browser does not open a page at all but does something.</p>
''', kw=['context', 'attribute encoding', 'URL encoding', 'encodeURIComponent', 'JSON', 'data attribute', 'OWASP Java Encoder', 'Encode.forHtml', 'javascript scheme'])

K.lesson('rich', 'Rich text and sanitising with an allow list', f'''
<h3>The parcel through customs</h3>
<p>Sometimes one wants to allow a little. In a forum people should be able to write something in bold. If one encodes everything, then there are only brackets on the screen. If one lets everything through, then one is back at the beginning.</p>
<p>At customs the following applies: books, clothes and sweets may come in. Everything else stays outside. There is no list of everything that is forbidden, since it would never be complete. There is a short list of what is allowed. The official opens the parcel, takes out what is on the list, and packs it anew. The old packaging is thrown away, with everything that may be hidden in it.</p>
{run('sanitize')}
<h3>Four parcels opened</h3>
<p><code>&lt;b&gt;Great&lt;/b&gt;</code> is on the list and goes through. With the link, the sentence is preserved but the link is gone. With the paragraph in red, the paragraph stays and the colour disappears, since details in the tag are not on the list. And <code>1 &lt; 2</code> is not a tag at all but arithmetic. It is encoded and appears correctly.</p>
<p>The last one is a good test for whether somebody has done it properly. Whoever works with search and replace would swallow everything from the bracket onwards. Then in a mathematics forum half of the answers would be missing.</p>
{steps('Safe rich text', ['Decide the smallest set of tags you really need.',
       'Sanitise with a maintained library using that allow list.',
       'Drop all attributes unless one is truly needed, such as href, and then allow only https links.',
       'Sanitise again whenever the library or its rules are updated, and keep the library patched.',
       'Keep a strict CSP as a safety net in case the sanitiser misses something.'])}
<h3>Not your own customs office</h3>
<p>The program here is meant for understanding and not for using. Browsers are very lenient with broken pages. They repair them silently, and each repair is a possibility of slipping something past. The people behind DOMPurify have been dealing with nothing else for years. Take theirs, and keep it up to date.</p>
<p>If you can choose, then consider Markdown. There people write two asterisks for bold type. It covers what 95 percent of people need, and the pointed brackets are not needed for it at all.</p>
''', kw=['sanitise', 'sanitizer', 'allow list', 'DOMPurify', 'rich text', 'Markdown', 'html.parser', 'attributes'])

K.lesson('csp', 'Safety nets: strict CSP, Trusted Types and cookie flags', f'''
<h3>The guest list with a wristband</h3>
<p>At a wedding only those with a wristband may go to the microphone. The band has a different colour at each wedding, and the couple only picks it that same morning. If somebody sneaks in and has brought along a band from last week, it is the wrong colour.</p>
<p>A strict Content Security Policy works like this. With each page the server makes up a random number. Its own programs get this number as a band, and in the header it says, &ldquo;Only whoever is wearing this may run.&rdquo; If in spite of everything somebody has managed to get a little program onto the page, then it stands there without a band. The browser does not let it speak.</p>
{run('csp_nonce')}
<h3>Two pages and two colours</h3>
<p>The first page has <code>CyqHGgUZs...</code>, the second <code>hhKqfuKS...</code>. Both came from the same server, one after the other. If the number were always the same, then somebody could read it once and put it on their own program. So the whole value of this protection lies in the fact that it is new each time and that nobody can guess it.</p>
<p><code>strict-dynamic</code> means that whoever has a band may bring somebody along. A program of your own that loads another one passes on its trust. Without this you would have to put up a long list of addresses, and such lists have always turned out to be full of holes.</p>
{show('Trusted Types with a sanitising policy', TT_JS, {3: 'A policy is the only door into innerHTML.', 4: 'Everything passing the door is sanitised.', 7: 'Plain strings are refused by the browser.'}, 'javascript')}
<h3>The lock on innerHTML</h3>
<p>The second net is called Trusted Types. With it one takes away from <code>innerHTML</code> the right to accept simple text. Only what has come through a checkpoint that you have written yourself is accepted. If a colleague writes the unsafe version by mistake, then the page stops immediately on their own computer, on the first day, and not after an attack in two years.</p>
<p>Not every browser knows this yet, so do not rely on it. But it is already useful if only your developers&rsquo; browser knows it, because the mistake is made there.</p>
{table(['Safety net', 'Header or setting', 'What it stops'], [
    ['Strict CSP', '<code>script-src &#39;nonce-…&#39; &#39;strict-dynamic&#39;; object-src &#39;none&#39;; base-uri &#39;none&#39;</code>', 'Scripts that were not placed by the site'],
    ['Trusted Types', '<code>require-trusted-types-for &#39;script&#39;</code>', 'Plain strings flowing into innerHTML and similar places'],
    ['CSP reporting', '<code>report-to</code> directive with a Reporting-Endpoints header', 'Nothing by itself, but shows you what was blocked'],
    ['HttpOnly cookie', '<code>Set-Cookie: id=…; HttpOnly; Secure; SameSite=Lax</code>', 'Page scripts reading the session cookie']])}
<h3>What the cookie flag saves and what it does not</h3>
<p>HttpOnly means that no program on the page may read the session cookie. So nobody can take it home with them. This is valuable, but do not overestimate it. A foreign program on the page can still act as long as the page is open. It cannot steal the key, but it is standing inside the flat. This is why the nets come after the repair and not in its place.</p>
{note('Roll out CSP with the Content-Security-Policy-Report-Only header first. It reports what would be blocked without breaking the site, so you can fix your own inline scripts before enforcing.', 'tip')}
''', kw=['CSP', 'Content Security Policy', 'strict CSP', 'nonce', 'strict-dynamic', 'object-src', 'base-uri', 'Trusted Types', 'require-trusted-types-for', 'Report-Only', 'HttpOnly', 'SameSite', 'Secure cookie'])

K.lesson('setup', 'Setting up CSP on common servers', f'''
<h3>Two weeks of only listening</h3>
<p>A new rule is introduced in a school: only those with a pass may come in. On the first morning 300 people are standing in front of the door, since the passes for the sixth form were printed with a mistake. Better: for two weeks somebody stands at the door who lets everybody in and only notes down who would not have had one. After that one knows about the sixth form, the caretaker&rsquo;s brother and the woman who delivers the milk.</p>
{setup('Adding a strict CSP', [
    ['Express (Node.js)', '<code>npm install helmet</code>, then <code>app.use(helmet())</code> and set <code>contentSecurityPolicy.directives.scriptSrc</code> to include a per request nonce function'],
    ['Django', '<code>pip install django-csp</code>, add its middleware, set the script source settings, and use the request’s CSP nonce in templates'],
    ['Nginx in front of an app', 'Let the app set the header. A static <code>add_header Content-Security-Policy-Report-Only "…"</code> line suits sites with no inline scripts'],
    ['Report collection', 'Add a <code>Reporting-Endpoints</code> header and a <code>report-to</code> directive pointing at a small endpoint that stores reports'],
    ['Check the result', 'Open the browser developer tools, Console tab, and look for CSP messages. Also test the policy with Google’s CSP Evaluator']])}
<h3>Reading the reports</h3>
<p>The policy has such a mode, called report only. The browser stops nothing but writes a letter to you for everything that it would have stopped.</p>
{run('csp_reports')}
<p>Look at the three lines. <code>/blog/42</code> has three reports about programs written directly on the page. On the page about one single blog post, somebody has probably put something in a comment. <code>/shop</code> is something else. A widget from another server, new. Perhaps marketing has added something. Ask them. And <code>/blog/77</code> has one single report. Look into it, but with less haste.</p>
<p>Not everything in these letters comes from your page. Some people have extensions in their browser which insert something, and this appears here as well. If the same report comes from hundreds of pages but only from three people, then it is that. After a few days one recognises these.</p>
''', kw=['setup', 'Helmet', 'Express', 'django-csp', 'Nginx', 'add_header', 'Reporting-Endpoints', 'report-to', 'CSP Evaluator', 'developer tools'])

K.lesson('detect', 'Detecting XSS problems and attempts', f'''
<h3>Three windows</h3>
<p>One can see XSS in three places, and each shows it at a different time.</p>
{detect('Where XSS shows up', [
    ['CSP violation reports for inline script on one page', 'Report endpoint, SIEM', 'Search that page’s saved data for markup, fix the output encoding'],
    ['innerHTML, document.write or eval on user data', 'SAST rules, code review, ESLint security plugins', 'Replace with textContent or a sanitiser, block the merge'],
    ['Auto escaping turned off in a template', 'Code search for raw or safe filters, dangerouslySetInnerHTML', 'Justify each one or remove it'],
    ['Markup in fields like name or city', 'WAF and application logs', 'Reject at validation, review the client'],
    ['Many accounts changing profiles in the same way quickly', 'Application audit logs', 'Possible XSS worm: disable the feature, clean data, rotate sessions']])}
<p>In the code one sees it before it gets out. A search for <code>innerHTML</code> takes one second. In the browser one sees it at the moment it is about to happen, through the reports. And in the requests one sees somebody trying. In the field &ldquo;town&rdquo; there is something with pointed brackets. No town has a name like that.</p>
<h3>Taking the note down as well</h3>
<p>With the stored kind many people forget half of it. They repair the page, and from now on comments are shown correctly. But if the note is still hanging in the database, then it will do its work again as soon as somebody shows it at another place. In the app for the support staff, for example, which was written by another team.</p>
<p>So there are four steps. Repair the output. Clean up what has been stored. Look at who has seen the page in the meantime, and if the cookie could have been read, then end these sessions. And look at whether something was done in the names of these people which they did not do.</p>
{attck([
    ['Initial Access: drive by compromise (T1189)', 'Prevent: encoding and strict CSP. Detect: CSP reports.'],
    ['Credential Access: steal web session cookie (T1539)', 'Prevent: HttpOnly, Secure and SameSite cookies, short sessions.'],
    ['Persistence through stored content', 'Detect: audit logs of profile and comment changes. Respond: clean data and rotate sessions.']])}
''', kw=['detection', 'CSP reports', 'SAST', 'ESLint', 'document.write', 'eval', 'dangerouslySetInnerHTML', 'WAF', 'XSS worm', 'T1189', 'T1539', 'session rotation'])

K.lesson('teams', 'Red, Blue and Purple on XSS', f'''
<h3>A tag for all fields</h3>
{teams('With written permission and on a test copy, checks every place user text is shown, including error pages and admin screens, and reports the exact template line or script that writes it unencoded.',
       'Keeps auto escaping on, bans innerHTML for user data through lint rules, sanitises rich text with a library, rolls out strict CSP and Trusted Types, and watches CSP reports.',
       'Agrees a harmless marker, such as a bold tag in a test comment, and checks that it shows as text, that any blocked script produces a CSP report, and that the report reaches the SIEM.')}
<p>Purple&rsquo;s test is lovely, since it is so harmless. They write <code>&lt;b&gt;test 1&lt;/b&gt;</code> into every field that they can find. Name, town, company, reason for the return, subject of the support enquiry. Into each a different number. Then they go through the whole building and look at where something appears in bold.</p>
<p>On the customer page everything is fine. In the confirmation email too. And then a colleague from support calls, &ldquo;Why does it say test 14 in bold in my list?&rdquo; Number 14 was the reason for the return. The page for the staff was written six years ago, and nobody had thought of it because &ldquo;only we ourselves see it&rdquo;. But this is precisely where the people with the most rights are sitting.</p>
{lab('In your own Juice Shop, open the browser developer tools and look at the Content-Security-Policy response header, if any, on the main page. Then in PortSwigger Web Security Academy, read the free XSS learning material and its section on Content Security Policy, and compare each lab’s fix with the table in the context lesson.')}
''', kw=['red team', 'blue team', 'purple team', 'Juice Shop', 'PortSwigger Web Security Academy', 'lint rules'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Text goes on pages as text. Use textContent, keep template auto escaping on.</p>',
    '<p>Encode for HTML text, attributes, URLs and script data. Sanitise rich text with DOMPurify. HttpOnly cookies.</p>',
    '<p>Strict nonce based CSP, Report-Only rollout, Trusted Types, lint and SAST rules, CSP reports in the SIEM.</p>',
    '<p>Design safe by default UI frameworks and template languages, and measure how much of a codebase can still write raw HTML.</p>')}
{grow('Spot innerHTML and turned off escaping.', 'Encode for every context and sanitise rich text.', 'Roll out strict CSP and Trusted Types site wide.')}
<h3>Samy in numbers</h3>
<p>One million in 20 hours, how does this come about? Suppose that in each hour each infected profile is looked at by one new person. Then the number doubles every hour. After 10 hours 1,024. After 20 hours 1,048,576. So a completely ordinary number of visitors is enough.</p>
{f"After 20 doublings: {2**20:,}"}
<p>Now the other way round. If the network had noticed it after 10 hours, then it would have been a thousand profiles, an evening&rsquo;s work. Each hour earlier halves the damage. For things which copy themselves, the time until somebody notices is more important than almost everything else. This is why the table under detection contains the line about many accounts that change their profile in the same way.</p>
<h3>A second example: the village radio in Vanuatu</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the island of Tanna there is a small radio station. Each evening at six Leah Nalau reads out messages from people. &ldquo;Greetings to my mother in Lenakel.&rdquo; &ldquo;The boat will leave tomorrow at seven.&rdquo; People slip pieces of paper under the door, and everybody listens, since there are not many telephones up in the hills.</p>
<p>One evening there was a slip of paper on which it said, &ldquo;Attention, attention, this is the disaster office. The water is coming. Everybody to the hills.&rdquo; Leah was tired. She read out what was there, in the same calm voice in which she always read out everything. In the villages by the sea people ran. Two boys had written it for fun. An old man fell and broke his arm.</p>
<p>&ldquo;I only read it out,&rdquo; she said afterwards. &ldquo;But they did not hear the boys. They heard me.&rdquo;</p>
<p>At first she wanted to stop reading out messages. That made everybody sad. Then she wanted to forbid certain words. But fishermen really do write about water, and an aunt was really called Alarm, or almost.</p>
<p>What she does now is simple. Before each message she says, &ldquo;Somebody writes to us.&rdquo; And at the end, &ldquo;So much for the letter.&rdquo; In between she reads out whatever is there. If someone wrote the thing about the water today, then she would read, &ldquo;Somebody writes to us: the water is coming, everybody to the hills. So much for the letter.&rdquo; And everybody would laugh, or shake their heads.</p>
<p>And real warnings begin with a sound, three notes on a shell. The office calls each morning and says which three notes it will be today. They are different every day. Leah writes them on her hand. &ldquo;Whoever wants to pretend that they are the office,&rdquo; she says, &ldquo;would have to know which notes I have on my hand.&rdquo;</p>
<p>Some people want a song with their greeting. This is allowed. There is a list with 40 songs. Once somebody had wished for &ldquo;the national anthem and then five minutes of silence&rdquo;. Leah played the national anthem.</p>
<p>And in the first two weeks with the shell her nephew stood outside with a notebook and asked people what they had understood. Three thought the shell meant that the fish market was opening. So they changed the notes once more.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We remove the word script from everything, so we are safe.&rdquo; There are dozens of ways of getting something to run in a browser, and most of them do not contain this word. Moreover, from a letter to a theatre you would be deleting &ldquo;manuscript&rdquo;. Forbidding words has not worked for anyone in this chapter, not for the harbour, not for the radio and not for a website. What works is to mark clearly what is a quotation.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go to any page with a search field and search for something harmless with a special character, <code>Tom &amp; Jerry</code> for example. Does the page show your words again precisely as you typed them? Then somebody has encoded properly. On many small pages you will see <code>Tom &amp;amp; Jerry</code> instead. There somebody has done it twice. This is not dangerous, only ugly. And it shows you that somebody was thinking about it.</p>
<p>Then look at how newspapers do it when they quote someone. Quotation marks, a different typeface, the name beside it. All of this so that nobody takes the words of a reader for the words of the newspaper.</p>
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
