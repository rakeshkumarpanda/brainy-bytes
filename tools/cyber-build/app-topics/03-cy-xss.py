# Application Security 1.3: cross site scripting, CSP, CSRF and clickjacking. Checked against CERT Advisory
# CA-2000-02 (2000), the OWASP XSS Prevention, DOM XSS, CSRF Prevention and Clickjacking Defense cheat sheets,
# W3C Content Security Policy Level 3, Weichselbaum et al., CSP Is Dead, Long Live CSP! (ACM CCS 2016), Zeller and
# Felten, Cross-Site Request Forgeries: Exploitation and Prevention (Princeton, 2008), the Samy worm write ups (2005),
# the UK ICO penalty notice to British Airways (2020), MDN and the Python html and html.parser documentation.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-xss')
K = Kit()

K.code('xss_contexts', r'''
# Output encoding depends on WHERE the data goes. One payload, four places in a page, four different fixes.
import html, json
from urllib.parse import quote, urlsplit

name = '"><script>steal()</script>'
link = "javascript:steal()"

print("1. HTML body")
print("   buggy: <p>Hello " + name + "</p>")
print("   safe:  <p>Hello " + html.escape(name) + "</p>")

print("2. HTML attribute (always quote it, and escape quotes too)")
print('   buggy: <input value="' + name + '">')
print('   safe:  <input value="' + html.escape(name, quote=True) + '">')

print("3. Inside a JavaScript string")
print("   buggy: <script>var user = '" + name + "';</script>")
safe_js = json.dumps(name).replace("<", "\\u003c").replace(">", "\\u003e")   # JSON string, with < > made harmless
print("   safe:  <script>var user = " + safe_js + ";</script>")

print("4. A URL in href: escaping is not enough, check the scheme")
def safe_href(url):
    return url if urlsplit(url).scheme in ("http", "https") else "#"
print('   buggy: <a href="' + html.escape(link) + '">profile</a>   (still runs when clicked)')
print('   safe:  <a href="' + html.escape(safe_href(link)) + '">profile</a>')
print('   query value: /search?q=' + quote(name, safe=""))
''', long=True)

K.code('sanitiser', r'''
# Allowing some HTML (bold, italics) in comments: blocklists fail, an allow list parser works
import html, re
from html.parser import HTMLParser

def blocklist_filter(text):
    return re.sub(r"<script>", "", text, flags=re.I)              # remove the word, once

class AllowList(HTMLParser):
    ALLOWED = {"b", "i", "em", "strong"}                             # tags only, no attributes at all
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
    def handle_starttag(self, tag, attrs):
        if tag in self.ALLOWED:
            self.out.append(f"<{tag}>")
    def handle_endtag(self, tag):
        if tag in self.ALLOWED:
            self.out.append(f"</{tag}>")
    def handle_data(self, data):
        self.out.append(html.escape(data))

def allowlist_filter(text):
    p = AllowList()
    p.feed(text)
    p.close()
    return "".join(p.out)

comments = [
    "Great post, <b>thanks</b>!",
    "<script>steal()</script>",
    "<scr<script>ipt>steal()</script>",
    '<img src=x onerror="steal()">',
    '<a href="javascript:steal()">click</a>',
    "<svg onload=steal()>",
]
for c in comments:
    print(f"input:     {c}")
    print(f"blocklist: {blocklist_filter(c)}")
    print(f"allowlist: {allowlist_filter(c)}")
    print()
print("In real projects use a maintained sanitiser (for example nh3 in Python, DOMPurify in browsers).")
''', long=True)

K.code('csp_check', r'''
# How a browser applies a Content Security Policy to the scripts on a page (a simplified model of CSP Level 3)
import base64, hashlib

def parse(policy):
    out = {}
    for part in policy.split(";"):
        words = part.split()
        if words:
            out[words[0]] = words[1:]
    return out

def allowed(policy, script):
    sources = policy.get("script-src", policy.get("default-src", ["*"]))
    kind, value, nonce = script
    if kind == "inline":
        if nonce and f"'nonce-{nonce}'" in sources:
            return True, "nonce matches"
        digest = base64.b64encode(hashlib.sha256(value.encode()).digest()).decode()
        if f"'sha256-{digest}'" in sources:
            return True, "hash matches"
        if "'unsafe-inline'" in sources:
            return True, "'unsafe-inline' allows every inline script"
        return False, "inline script without a valid nonce or hash"
    host = value.split("/")[2]
    if "'strict-dynamic'" in sources:
        return False, "'strict-dynamic': needs the nonce, or a trusted script must load it"
    if host in sources or "*" in sources:
        return True, "host is listed"
    return False, f"{host} is not in script-src"

page_scripts = [
    ("inline", "initMenu()", "r4nd0mN0nc3"),                       # the site's own script, given the nonce
    ("inline", "steal(document.cookie)", None),                    # injected by an attacker through XSS
    ("external", "https://cdn.example.com/lib.js", None),
    ("external", "https://evil.io/x.js", None),
]
policies = {
    "weak": "default-src 'self'; script-src 'self' 'unsafe-inline' cdn.example.com",
    "allow list": "default-src 'self'; script-src 'self' cdn.example.com",
    "strict (nonce)": "default-src 'self'; script-src 'nonce-r4nd0mN0nc3' 'strict-dynamic'; object-src 'none'; base-uri 'none'",
}
for name, text in policies.items():
    p = parse(text)
    print(f"policy {name}: {text}")
    for s in page_scripts:
        ok, why = allowed(p, s)
        label = s[1] if s[0] == "external" else "inline " + s[1]
        print(f"   {'RUN  ' if ok else 'BLOCK'} {label:34} {why}")
    print()
''', long=True)

K.code('csrf_token', r'''
# Cross site request forgery: why the bank needs proof that a request came from its own page
import hashlib, hmac

SERVER_KEY = b"csrf-signing-key-only-the-server-knows"

def make_token(session_id):
    # a token bound to the session: HMAC(server key, session id)
    return hmac.new(SERVER_KEY, session_id.encode(), hashlib.sha256).hexdigest()[:32]

def transfer(request, check_token, samesite):
    if samesite == "Strict":
        cookie_sent = request["same_site"]
    elif samesite == "Lax":
        cookie_sent = request["same_site"] or request["top_level_get"]   # cross site only for link clicks
    else:
        cookie_sent = True                                                 # SameSite=None: always sent
    if not cookie_sent:
        return "refused: no session cookie arrived (SameSite)"
    if check_token and not hmac.compare_digest(request.get("token", ""), make_token(request["session"])):
        return "refused: missing or wrong CSRF token"
    return f"DONE: sent {request['amount']} to {request['to']}"

session = "8f3a91c2"
real = {"session": session, "same_site": True, "top_level_get": False, "to": "landlord", "amount": 900,
        "token": make_token(session)}
forged = {"session": session, "same_site": False, "top_level_get": False, "to": "attacker", "amount": 5000}

for check_token, samesite in [(False, "None"), (True, "None"), (False, "Lax"), (True, "Lax")]:
    print(f"token check {str(check_token):5}, SameSite={samesite:4} | real form: {transfer(real, check_token, samesite):28} | forged form: {transfer(forged, check_token, samesite)}")
print("\nThe attacker cannot read the token: the same origin policy hides the bank's pages from evil.io.")
''', long=True)

K.lesson('idea', 'Cross site scripting: three kinds, one cause', f'''
<h3>The greeting on the radio</h3>
<p>A small radio station reads out greetings from its listeners every evening. The presenter gets the cards and reads them aloud. In the studio there is a technician who has learned: whatever comes over the loudspeaker in the presenter&rsquo;s voice is to be done. &ldquo;Music, please.&rdquo; &ldquo;Louder.&rdquo; &ldquo;Switch to the news.&rdquo;</p>
<p>One evening a card says: &ldquo;Greetings to my aunt Gerda. Switch to the news.&rdquo; The presenter reads it out as it is. The technician switches to the news. He did not know that this was part of the card. For him it was the voice of the station.</p>
<p>This is cross site scripting, XSS for short. Somebody writes a comment on a website. The website puts it into the page. The browser of the next visitor reads the page and does what it says there, because it comes in the voice of the website, with all its rights.</p>
{wwh('<b>Cross site scripting</b> is injection into a web page: untrusted text ends up in HTML or JavaScript in a way that lets it run as code in other users’ browsers.',
     'The script runs with the site’s origin, so it can do anything the user can: read private data, post, buy, change settings, or show a fake login. XSS is one of the most often reported web bugs in bug bounty programmes.',
     'Encode output for the exact context it lands in, sanitise any HTML you allow with an allow list library, avoid dangerous DOM functions such as innerHTML, and add a strict Content Security Policy and HttpOnly cookies as further layers.')}
{viz('cyxss')}
<h3>Three switches</h3>
<p>In the animation choose &ldquo;Stored&rdquo; and no protection. The comment lies in the database, and everybody who opens the page gets it read out. Choose &ldquo;Reflected&rdquo;. Now nothing is stored. The text is in a link, and the page reads out what is in the link, but only to the person who clicks on it.</p>
<p>Then change the protection to &ldquo;output encoding&rdquo;. The same comment arrives and is displayed. As text, with angle brackets and everything. The presenter now says: &ldquo;The card reads, quote, switch to the news, end of quote.&rdquo; The technician stays in his seat.</p>
{table(['Kind', 'Where the payload lives', 'Who is hit', 'Example'], [
    ['Stored', 'In the server’s database', 'Everyone who views the page', 'Samy worm on MySpace (2005)'],
    ['Reflected', 'In a link or form, echoed once', 'Whoever opens the crafted link', 'Search pages that repeat the query'],
    ['DOM based', 'In the URL or browser state, handled by the page’s own JavaScript', 'Whoever opens the crafted link', 'location.hash written with innerHTML'],
    ['Script supply chain', 'In a third party or altered script file', 'Every visitor', 'British Airways card skimming (2018)']])}
<h3>The last row</h3>
<p>In 2018 it was not a comment. Somebody had changed a script file that an airline used on its payment page. It was 22 lines long, and for two weeks it passed on every card number that was typed in. The page looked just as it always did. That is why this chapter is not only about comments, but about the question of who is allowed to speak in the voice of the page at all.</p>
{safe('The programs build HTML strings and print them. Nothing is served to a browser. Practise XSS only on your own pages or on training labs such as PortSwigger Web Security Academy, Google XSS Game or OWASP Juice Shop.')}
{src('CERT Advisory CA-2000-02, Malicious HTML Tags Embedded in Client Web Requests (2000), OWASP Cross Site Scripting Prevention, DOM based XSS Prevention, Cross-Site Request Forgery Prevention and Clickjacking Defense cheat sheets, W3C Content Security Policy Level 3 and Subresource Integrity, W3C Trusted Types, Weichselbaum, Spagnuolo, Lekies and Janc, CSP Is Dead, Long Live CSP! (ACM CCS 2016), Zeller and Felten, Cross-Site Request Forgeries: Exploitation and Prevention (2008), Samy Kamkar, MySpace worm technical explanation (2005), UK ICO penalty notice to British Airways (2020), Hansen and Grossman on clickjacking (2008), MDN Web Docs.')}
''', kw=['XSS', 'cross site scripting', 'stored XSS', 'reflected XSS', 'DOM XSS', 'Samy worm', 'MySpace', 'British Airways', 'Magecart', 'CERT CA-2000-02', 'JavaScript', 'same origin'])

K.lesson('encoding', 'Output encoding: the right escape for each context', f'''
<h3>The stop sign in the museum</h3>
<p>In a transport museum there is a stop sign in a glass case. Nobody stops in front of it. The same sign at the crossroads, and everybody brakes. The sign is the same. What is different is where it is standing.</p>
<p>In HTML the angle bracket is such a sign. <code>&lt;b&gt;</code> means &ldquo;from here on, bold&rdquo;. If you want to show an angle bracket and not use it, you have to put it in a glass case. You write <code>&amp;lt;</code> for it. The browser sees the glass case, shows an angle bracket and does nothing.</p>
{fxs(fx('Escaping rule for HTML text', '&amp; &rarr; <code>&amp;amp;</code>, &lt; &rarr; <code>&amp;lt;</code>, &gt; &rarr; <code>&amp;gt;</code>, " &rarr; <code>&amp;quot;</code>, \' &rarr; <code>&amp;#x27;</code>', 'Python html.escape does all five with quote=True. Escape &amp; first, or you double escape the others.', key=True))}
<h3>Not every glass case fits everywhere</h3>
<p>This is the point at which most people go wrong. They have learned one glass case and use it everywhere. But a page consists of several rooms with different rules. In the text there is one rule. In a field with quotation marks there is another one. Inside a piece of JavaScript yet another one. And with an address for a link there is no glass case at all.</p>
{table(['Context', 'Example', 'Encode with', 'Watch out for'], [
    ['HTML body', '&lt;p&gt;Hello NAME&lt;/p&gt;', 'html.escape: &amp; &lt; &gt; to entities', 'Template filters that turn escaping off'],
    ['HTML attribute', '&lt;input value="NAME"&gt;', 'html.escape(quote=True), always quote', 'Unquoted attributes, event handler attributes'],
    ['JavaScript string', 'var u = NAME', '<code>json.dumps</code>, plus <code>\\u003c</code> for &lt;', 'Closing script tags, template literals'],
    ['URL in href or src', '&lt;a href="URL"&gt;', 'Scheme allow list, then attribute encoding', 'javascript: and data: URLs'],
    ['URL query value', '/search?q=VALUE', 'urllib.parse.quote', 'Double decoding'],
    ['CSS', 'style="color: VALUE"', 'Avoid user input in CSS', 'expression() in old IE, url()']])}
{run('xss_contexts')}
<h3>Four rooms, one card</h3>
<p>The program takes one single strange name and puts it in four places. Under each number there is first the wrong and then the right version. In room 1 the brackets are put under glass. In room 2 the quotation marks as well, otherwise the name would climb out of the field, just like Mr D&rsquo;Angelo in the last chapter. In room 3 a different kind of glass is needed, because JavaScript does not know the HTML one.</p>
<p>Room 4 is the treacherous one. In a link there is an address, and an address can also be an order. Everything is under glass, and still something happens as soon as somebody clicks on it. Here only a question helps: does it begin with <code>http</code> or <code>https</code>? If not, there will be no link. The safe version only shows a hash sign.</p>
<h3>Why you should not do this by hand</h3>
<p>A normal website has hundreds of such places. If you have to think each time, you will forget it once. Modern tools for building pages put everything under glass automatically. The dangerous places are then those where somebody switched it off on purpose. They often have names that warn you, with &ldquo;dangerously&rdquo; or &ldquo;unsafe&rdquo; in them. Search your code for these words.</p>
''', kw=['output encoding', 'escaping', 'html.escape', 'context', 'HTML attribute', 'JavaScript string', 'javascript: URL', 'autoescape', 'Jinja2', 'React', 'dangerouslySetInnerHTML', 'mark_safe'])

K.lesson('sanitise', 'Allowing some HTML, and DOM based XSS', f'''
<h3>The packed lunch rule</h3>
<p>A kindergarten does not want sweets in the lunch boxes. At first there is a letter: &ldquo;Please no chocolate.&rdquo; The next day there are gummy bears. &ldquo;No chocolate and no gummy bears.&rdquo; Then chocolate cream on bread. Then muesli bars that are chocolate bars in reality. After four weeks the letter has two pages, and there is still something sweet in the boxes.</p>
<p>Then somebody writes a new one: &ldquo;Please give your child: bread, cheese, fruit, vegetables, water.&rdquo; One line. Everything else stays at home, including things nobody has thought of yet.</p>
<p>Some websites want to allow visitors a little formatting, bold and italics. So they cannot simply put everything under glass. They have to decide what may stay. And there are two ways again: a list of what is forbidden, or a list of what is allowed.</p>
{run('sanitiser')}
<h3>Read it line by line</h3>
<p>For each input there are two results. &ldquo;Blocklist&rdquo; is the letter with the two pages. It deletes one word. With the first, harmless comment both do the same. After that the forbidden list fails, again and again. In the third input deleting is even what puts the dangerous word together in the first place. In the fourth to sixth there is no forbidden word at all.</p>
<p>&ldquo;Allowlist&rdquo; knows four things: bold, italics, and two relatives of theirs. Everything else is thrown out. In some lines nothing is left at all. That is all right. It was not lunch.</p>
<h3>Take a finished one</h3>
<p>The last line of the output is the advice of everybody who has ever tried it themselves. Browsers repair broken HTML, and each a little differently. What was harmless before the repair can be dangerous afterwards. There are libraries on which people have been working for more than ten years only for this. Take one of these.</p>
{note('Sanitise once, at output, with a maintained library and its default safe settings. Sanitising on input and then editing the text later is a common way to reintroduce XSS.')}
<h3>If the server never sees it</h3>
<p>There is a third kind of XSS, in which the greeting card is not sent to the station at all. The page itself, in your browser, reads something out of the address line and writes it into the page. The server does not notice anything and therefore cannot check anything.</p>
{table(['Dangerous DOM sink', 'Safer alternative'], [
    ['element.innerHTML = text', 'element.textContent = text'],
    ['document.write(text)', 'createElement and textContent'],
    ['eval(text), new Function(text)', 'JSON.parse for data, real functions for code'],
    ['setTimeout("code", 100)', 'setTimeout(function, 100)'],
    ['a.href = userUrl', 'Check the URL scheme first'],
    ['jQuery $(userText)', 'Build elements explicitly, insert text with .text()']])}
<p>On the left there are the ways in which a page says: &ldquo;Read this out and do what it says.&rdquo; On the right there are those that say: &ldquo;Show this.&rdquo; In most cases it is the change of a single word, <code>textContent</code> instead of <code>innerHTML</code>.</p>
''', kw=['HTML sanitiser', 'allow list', 'blocklist', 'DOMPurify', 'nh3', 'onerror', 'DOM XSS', 'source and sink', 'innerHTML', 'textContent', 'eval', 'Trusted Types'])

K.lesson('csp', 'Content Security Policy and Subresource Integrity', f'''
<h3>The colour of the day</h3>
<p>At a big theatre there is a lot of coming and going behind the stage. Stagehands, musicians, deliveries. Anybody can say &ldquo;I belong here.&rdquo; So each morning the stage manager draws a colour, and all those who belong get a ribbon in this colour. Today it is violet. Whoever has no violet ribbon is not allowed to touch anything, no matter how convincing they are. Tomorrow it is a different one.</p>
<p>This is the idea of the Content Security Policy. The server says to the browser along with each page: "Only those scripts may do anything today that have the ribbon <code>r4nd0mN0nc3</code>." If somebody did get a greeting card into the page after all, it has no ribbon. It stands there and does nothing.</p>
{viz('cycsp')}
<h3>Three rules for the door</h3>
<p>&ldquo;With &rsquo;unsafe-inline&rsquo;&rdquo; says: everybody who is standing backstage may work. This is a rule, it is written on a sign at the door, and it does not stop anybody. In the animation the smuggled in script runs as well.</p>
<p>&ldquo;Host allow list&rdquo; says: only people from these companies. Better. But a big company has thousands of employees, and you do not know them all.</p>
<p>&ldquo;Strict&rdquo; is the ribbon. Two run, two do not, and it is the right two.</p>
{run('csp_check')}
<h3>The sum in the box</h3>
{fxs(fx('Nonce guessing', 'P(guess) = 2<sup>&minus;b</sup> per try, b = nonce bits', 'A 128 bit random nonce: 2<sup>&minus;128</sup>. A fixed nonce reused on every page is worthless once seen.', key=True),
     fx('Hash source', "'sha256-' + base64(SHA-256(exact script text))", 'Any change, even one space, changes the hash and blocks the script.'),
     fx('SRI', 'integrity = "sha384-" + base64(SHA-384(file))', 'A changed library file fails the check and does not run.', key=True))}
<p>If the ribbon has 128 bits, nobody can guess it. But it has to be new for every single page. If somebody gets the idea of always using the same one, because that is easier, then on the second day everyone at the entrance has a violet ribbon.</p>
{table(['Directive', 'What it controls', 'Strict choice'], [
    ['script-src', 'Where scripts may come from', "'nonce-RANDOM' 'strict-dynamic'"],
    ['object-src', 'Plugins such as Flash', "'none'"],
    ['base-uri', 'The base element, which changes relative URLs', "'none'"],
    ['frame-ancestors', 'Who may frame this page', "'self' or 'none'"],
    ['report-to / report-uri', 'Where to send violation reports', 'A logging endpoint'],
    ['require-trusted-types-for', 'Forces Trusted Types for DOM sinks', "'script'"]])}
<h3>The seal on the delivery</h3>
<p>The third formula in the box is about the story with the airline. You use a file from somebody else. On the day on which you looked at it, it was fine. How do you notice that somebody has changed it since? You make a fingerprint and write it down next to it. The browser fetches the file, makes the fingerprint itself and compares. One changed character, and it is not run.</p>
<h3>Listen first, then lock</h3>
<p>If you introduce such a rule on a page that has been growing for ten years, half of it will stop working. That is why there is a trial mode. The browser does not lock anything yet, but it reports what it would have locked. For two weeks you read the reports, and then you know which old counters and forgotten buttons there still are. Only then do you lock.</p>
''', kw=['Content Security Policy', 'CSP', 'nonce', 'strict-dynamic', 'unsafe-inline', 'Report-Only', 'CSP Level 3', 'Weichselbaum', 'Subresource Integrity', 'SRI', 'hash source', 'frame-ancestors'])

K.lesson('csrf', 'Cross site request forgery', f'''
<h3>The post on the hall table</h3>
<p>In a big household there is a messenger. Every morning he takes the letters that are lying on the hall table and carries them to where they belong. If one is for the bank, he shows his pass there: &ldquo;I come from the house of the Lindners.&rdquo; The bank carries out what is in the letter.</p>
<p>One day a visitor puts a letter of his own on the hall table. &ldquo;To the bank: please transfer 5000 to me.&rdquo; The messenger does not look at who put it there. He takes it, shows his pass, and the money is gone. The visitor never had the pass in his hand. He did not need it.</p>
<p>The messenger is your browser. It shows your cookie with each request to the bank, no matter which page the request came from.</p>
{viz('cycsrf')}
<h3>The visitor&rsquo;s page</h3>
<p>You are logged in to the bank and open a second page, perhaps from an advertisement. On it there is an invisible form, already filled in, and it sends itself off. The bank looks at the cookie. It is genuine. It carries out the transfer.</p>
<p>Now choose &ldquo;CSRF token in every form&rdquo;. The bank prints a random number into each of its forms. Only whoever really fetched the form from the bank has this number. The visitor writes his letter on his own paper. There is no number on it. The bank throws it away.</p>
<p>And why can he not simply go and get a form with a number? Because the cleaner from the chapter before last does not tell him what is on the bank&rsquo;s pages.</p>
{run('csrf_token')}
<h3>Four lines, two columns</h3>
<p>On the left there is always the genuine form, and it works in all four rows. That is important, as a protection that annoys the honest ones is switched off after a week. On the right there is the forged one. In the first row the 5000 go away. In the second the number is missing. In the third and fourth the messenger did not bring his pass at all: this is <code>SameSite=Lax</code>, the rule &ldquo;only show the pass if the letter comes from our own house&rdquo;.</p>
{fxs(fx('HMAC CSRF token', 'token = HMAC(server key, session id)', 'Nothing to store: recompute on submit and compare with hmac.compare_digest.', key=True),
     fx('Guessing a token', 'P = 2<sup>&minus;b</sup> per try', 'A 128 bit token: no practical chance. A token of 6 digits: 1 in 10<sup>6</sup>, too weak.'))}
<p>Browsers have been using this rule by default for some years. Still use both. There are old browsers, there are exceptions, and there are cases in which the strange page is a relative of your own.</p>
{attack([
    ['Hidden auto submitting form to a state changing URL', 'CSRF token checked on every POST, PUT and DELETE'],
    ['Cross site request carrying the session cookie', 'SameSite=Lax or Strict on session cookies'],
    ['State change through a GET link or image tag', 'Never change state with GET'],
    ['Request from an unexpected site', 'Check the Origin or Referer header on the server'],
    ['Stealing the token with XSS', 'Fix XSS first: any XSS defeats CSRF defences']])}
<h3>The first row but two</h3>
<p>&ldquo;Never change state with GET.&rdquo; This means: an address that you only look at must not trigger anything. A link &ldquo;Delete everything&rdquo; which deletes when it is called up is also called up by a search engine, by a preview, by a browser that loads pages in advance. This has happened, and nobody was attacking anybody.</p>
''', kw=['CSRF', 'cross site request forgery', 'CSRF token', 'synchroniser token', 'HMAC token', 'SameSite', 'Origin header', 'Zeller and Felten', 'ING Direct', 'GET versus POST'])

K.lesson('clickjacking', 'Clickjacking and framing', f'''
<h3>The carbon paper under the raffle ticket</h3>
<p>At a stall somebody lets you fill in a raffle ticket. Name, signature, thank you. Under the ticket there was a sheet of carbon paper, and under that a contract. You saw the ticket. Your signature is on the contract.</p>
<p>On the web you can put pages on top of each other and make one of them invisible. On top you see &ldquo;Play video&rdquo;. Underneath, exactly at this spot, there is the button &ldquo;Allow camera&rdquo; of a page on which you are logged in. You click on the video. The click goes through.</p>
{table(['Header', 'Value', 'Effect'], [
    ['X-Frame-Options', 'DENY', 'No site may frame the page'],
    ['X-Frame-Options', 'SAMEORIGIN', 'Only the same origin may frame it'],
    ['Content-Security-Policy', "frame-ancestors 'none'", 'Like DENY, the modern way'],
    ['Content-Security-Policy', 'frame-ancestors https://partner.example', 'Only that partner may frame it']])}
<h3>The table underneath</h3>
<p>You cannot stop somebody from using carbon paper. But the contract can say: &ldquo;I do not let myself be placed under anything.&rdquo; This is what these headers do. The browser then simply does not display the page inside another one. One line in the configuration, and the subject is finished.</p>
<p>And for things that really are important a second step helps: &ldquo;Please type in your password once more.&rdquo; You cannot do this by mistake with a click on a video.</p>
{note('Old JavaScript frame busting code, which tried to break out of frames, was bypassed in many ways and should not be relied on. Use the headers.')}
''', kw=['clickjacking', 'UI redressing', 'X-Frame-Options', 'frame-ancestors', 'iframe', 'Hansen', 'Grossman', 'frame busting'])

K.lesson('versus', 'XSS and CSRF compared', f'''
<h3>Whose voice is it</h3>
<p>Three names, all of them have to do with strange pages, and in exams they are mixed up all the time. One question helps: where is the attacker?</p>
<p>With XSS he is inside the house and speaks with its voice. He can see and do everything. With CSRF he is outside and only puts a letter on the hall table. He sees nothing. With clickjacking he is also outside and guides your hand.</p>
{versus('XSS versus CSRF versus clickjacking', ['', 'XSS', 'CSRF', 'Clickjacking'], [
    ['Attacker code runs', 'Inside the victim site', 'On the attacker’s site', 'On the attacker’s site'],
    ['Can read victim data', 'Yes', 'No, blind requests only', 'No'],
    ['Needs', 'An injection bug in the site', 'A state change checked only by cookie', 'A page that can be framed'],
    ['Main defence', 'Output encoding, sanitising, strict CSP', 'CSRF tokens, SameSite, no GET changes', 'frame-ancestors, X-Frame-Options'],
    ['Famous case', 'Samy worm 2005', 'ING Direct 2008', 'Facebook likejacking around 2010']],
    'Fix XSS first, because it breaks the other defences. Then add tokens and SameSite for CSRF, and framing headers for clickjacking.')}
<p>That is why the last sentence is right: first XSS. Whoever is in the house can also read the numbers on the forms. All the other protections assume that nobody is inside.</p>
''', kw=['comparison', 'XSS versus CSRF', 'clickjacking', 'defence in depth'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The prompter</h3>
<p>A young prompter at first only reads along. Then she notices when somebody leaves out a line. Later she hears from the breathing that somebody is about to forget something. And in the end she knows the play better than those who are standing on the stage.</p>
{ladder(
    '<p>Be careful with links and pop ups while logged in, keep the browser updated, and log out of banking sites when done.</p>',
    '<p>Three kinds of XSS, context aware encoding, allow list sanitising, DOM sources and sinks, strict CSP with nonces, SRI, CSRF tokens and SameSite, framing headers.</p>',
    '<p>Review code for innerHTML, eval and template escape hatches, roll out CSP with Report-Only, enforce Trusted Types, and test with Burp Suite and DOM Invader.</p>',
    '<p>Mutation XSS from parser differences, script gadgets in JavaScript frameworks, formal models of browser security, the HTML Sanitizer API, and automatic detection of DOM XSS with taint tracking.</p>')}
{grow('Explain why a site must not show users’ text as code.',
      'Encode, sanitise and set CSP and CSRF defences in lab code.',
      'Audit real apps and keep defences working at scale.')}
<p>Between the second and the third rung lies practice on a page of your own. Switch on the trial mode, look at the reports, and be surprised at who is talking on your page.</p>
''', kw=['beginner', 'expert', 'mutation XSS', 'script gadgets', 'DOM Invader', 'Sanitizer API'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the embroidery group in Funchal</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the island of Madeira a group of women sells embroidered tablecloths. On their website there is a guest book, in which customers from all over the world write. One Monday the page looks strange. The guest book stops in the middle. Under an entry from Canada there is nothing any more, no footer, no prices, no telephone number.</p>
<p>Teresa, who looks after the page, reads the last entry: &ldquo;I <3 your tablecloths!&rdquo; It is meant as a heart, the angle bracket and the three. Her son Nuno, who is studying, grins at first, then he does not any more. The browser took the bracket for the beginning of an order and swallowed everything that came after it.</p>
<p>&ldquo;If a heart can break the page,&rdquo; he says, &ldquo;what else can somebody write in there?&rdquo; On the same page there is the order form with the addresses.</p>
<p>They repair it in three steps. First: everything that comes from the guest book is put under glass. The template system that they use can do that, but somebody had written a small word behind the entry years ago, &ldquo;raw&rdquo;, so that a smiley would be shown. They delete the word. The heart from Canada appears, as an angle bracket and a three, just as it was meant.</p>
<p>Second: they switch on the trial mode. In one week there are reports about five scripts. Three of them they know. One is a visitor counter from a company that no longer exists. Its address belongs to somebody else today. For nine years a stranger could have changed what their page does. They throw it out.</p>
<p>Third: for the script of the map they write down a fingerprint. Two months later the map is suddenly gone, as the provider had changed the file. Teresa is annoyed for a moment. Then she looks at what changed, finds that it is harmless, and enters the new fingerprint. &ldquo;It is like checking the change,&rdquo; she says. &ldquo;It is right almost every time.&rdquo;</p>
<h3>A wrong belief: &ldquo;There is nothing to steal on our page&rdquo;</h3>
<p>A small club, a guest book, no money. But whoever lets their script run on your page does not get your tablecloths. He gets your visitors. He can show them a login window that looks like yours, and many people use the same password everywhere. He can use their browser for something else. And they trust the page because they know you.</p>
<p>The most famous case is a harmless one. In 2005 somebody wrote a few lines into his profile page that made every visitor his friend and copied themselves on to their profile. After about 20 hours he had more than a million friends, and the network had to be switched off. There was nothing to steal there either.</p>
<h3>What you should take with you</h3>
<ul><li>XSS: a stranger&rsquo;s text is read out in the voice of your page.</li><li>Showing instead of doing: a glass case around the sign. And each room needs its own glass case.</li><li>A list of what is allowed, never one of what is forbidden.</li><li>A ribbon in the colour of the day: even what did get in may not do anything.</li><li>A letter on the hall table is not proof that it comes from the house. That is what the number on the form is for.</li><li>Somebody else&rsquo;s file gets a fingerprint.</li></ul>
<p>Something for today: write a comment or a name with a small heart, <code>&lt;3</code>, on a page of your own. If the heart appears as you typed it, the page puts things under glass. If something is missing afterwards, you know where to look. And only on your own page, please.</p>
{recap([
    '<b>XSS</b>: untrusted text read as code in other users’ browsers, with the site’s origin. Stored, reflected, DOM based. Samy worm 2005, British Airways 2018.',
    '<b>Encoding</b>: depends on context. HTML text, attribute (quoted), JavaScript string (json.dumps), URL (scheme allow list). Frameworks escape by default.',
    '<b>Sanitising</b>: allow list parsers such as DOMPurify or nh3, never blocklists. DOM sinks: use textContent, not innerHTML. Trusted Types.',
    '<b>CSP</b>: strict policy with a fresh nonce and strict-dynamic, not unsafe-inline or broad host lists. Report-Only first. SRI hashes for third party files.',
    '<b>CSRF</b>: the browser sends cookies on cross site requests. Defend with tokens (random or HMAC of the session), SameSite=Lax, Origin checks, and no state change on GET.',
    '<b>Clickjacking</b>: hidden frames steal clicks. frame-ancestors or X-Frame-Options.'],
    'Next, Application Security 2.1: memory safety, from buffer overflows to stack canaries, ASLR and Rust.')}
{files('Three tasks: HTML escaping, a URL scheme check, and an HMAC CSRF token.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does an XSS attack let the attacker do?', ['Read the server’s disk', 'Run their own JavaScript inside the victim site in other users’ browsers', 'Crack passwords offline', 'Flood the network'], 1, 'Script in the page.', 'It runs with the site’s origin.')
K.quiz('e', 'Which kind of XSS is saved on the server and hits every visitor?', ['Reflected', 'Stored', 'DOM based', 'Blind'], 1, 'Stored.', 'The Samy worm was stored XSS.')
K.quiz('e', 'The main defence against XSS is', ['A firewall', 'Encoding output for the context it is placed in', 'Longer passwords', 'HTTPS'], 1, 'Encode at output.', 'Frameworks do this by default.')
K.quiz('e', 'CSRF makes the victim’s browser', ['Download malware', 'Send a request to a site where the victim is logged in, with their cookies', 'Show a pop up', 'Delete cookies'], 1, 'Borrowed browser.', 'The attacker never sees the cookie.')
K.quiz('m', 'Why does html.escape not make a javascript: link safe in href?', ['It does', 'The URL contains no special HTML characters, and the browser still runs it when clicked', 'href ignores escaping', 'It only works in Python 2'], 1, 'Scheme.', 'Allow only http and https.')
K.quiz('m', 'Why do blocklist XSS filters fail?', ['They are slow', 'Payloads need no script tag (onerror, onload, javascript: URLs) and nested tricks survive removal', 'They block too much', 'Browsers ignore them'], 1, 'Endless variants.', 'Use allow list sanitisers.')
K.quiz('m', 'Which DOM sink is safe for putting user text on a page?', ['innerHTML', 'textContent', 'document.write', 'eval'], 1, 'Text only.', 'textContent never parses HTML.')
K.quiz('m', "A CSP contains script-src 'self' 'unsafe-inline'. Against injected inline scripts it is", ['Strong', 'Useless, because unsafe-inline allows every inline script', 'Strong only on HTTPS', 'Only for images'], 1, 'unsafe-inline.', 'Use nonces instead.')
K.quiz('m', 'A CSRF token works because', ['It is encrypted', 'The attacker’s page cannot read the bank’s pages to learn it, due to the same origin policy', 'Cookies cannot be sent', 'It changes every second'], 1, 'Unreadable.', 'Any XSS on the site breaks this.')
K.quiz('h', 'What does strict-dynamic add to a nonce based CSP?', ['Allows all hosts', 'Scripts trusted by nonce may load further scripts, so host lists are not needed', 'Turns CSP off', 'Requires HTTPS'], 1, 'Trust propagates.', 'It keeps real sites working with strict CSP.')
K.quiz('h', 'Why is XSS more serious than CSRF?', ['It is not', 'XSS code runs inside the site and can read data and tokens, while CSRF sends blind requests', 'CSRF needs a password', 'XSS only affects admins'], 1, 'Inside versus outside.', 'XSS defeats CSRF tokens.')
K.quiz('h', 'What does Subresource Integrity protect against?', ['SQL injection', 'A third party script file being altered on its server or CDN', 'Weak passwords', 'Clickjacking'], 1, 'Hash check.', 'The browser refuses a file whose hash differs.')
K.quiz('h', 'Which header stops clickjacking?', ['Strict-Transport-Security', "Content-Security-Policy: frame-ancestors 'none'", 'X-Content-Type-Options', 'Set-Cookie'], 1, 'Framing.', 'X-Frame-Options DENY is the older form.')
K.quiz('x', 'In the style of an MIT 6.5660 question: a site sets SameSite=Lax on its session cookie. Which request still carries the cookie from evil.io?', ['A hidden auto submitting POST form', 'A top level GET navigation when the user clicks a link to the site', 'A background fetch()', 'An image load'], 1, 'Lax allows top level GET.', 'So GET requests must never change state.')
K.quiz('x', 'In the style of an IIT Kharagpur web security exam: Google’s 2016 study of real CSP deployments found about what share of policies bypassable?', ['5%', '50%', '95%', '0%'], 2, 'Almost all.', 'About 94.7%, mostly due to unsafe-inline and broad host lists.')

K.calc('e', 'The Samy worm reached 1000000 users in about 20 hours. Assuming steady doubling from 1, what doubling time in hours? Round to 2 decimals.', '1.0', '20 / log<sub>2</sub> 10<sup>6</sup>.', ['log<sub>2</sub> 10<sup>6</sup> = 19.93 doublings.', '20 / 19.93.', eq('about 1.0 hour')], check=round(20 / 19.931568569324174, 2))
K.calc('e', 'How many characters is html.escape("&lt;b&gt;")?', '9', '<code>&amp;lt;</code>b<code>&amp;gt;</code>', ['&lt; becomes <code>&amp;lt;</code> (4 characters).', 'b stays, &gt; becomes <code>&amp;gt;</code> (4 characters).', eq('4 + 1 + 4 = 9')], check=9)
K.calc('e', 'A CSP nonce is 16 random bytes. How many bits?', '128', '8 bits per byte.', ['16 bytes.', '8 bits each.', eq('128 bits')], check=128)
K.calc('m', 'How many base64 characters (with padding) encode a 16 byte nonce?', '24', '4 &times; &lceil;n/3&rceil;.', ['&lceil;16/3&rceil; = 6 groups.', '4 characters per group.', eq('24')], check=24)
K.calc('m', 'Of 26011 policies, 94.72% were bypassable. About how many? Round to a whole number.', '24638', 'Multiply.', ['26011 &times; 0.9472.', '= 24637.6.', eq('24638')], check=round(26011 * 0.9472))
K.calc('m', 'A CSRF token is 6 digits. An attacker gets 1000 tries. Chance of success?', '0.001', 'Tries / possibilities.', ['10<sup>6</sup> possible tokens.', '1000 / 10<sup>6</sup>.', eq('0.001, far too weak')], check=0.001)
K.calc('m', 'A stored XSS sits on a page with 50000 views a day, and 30% of viewers are logged in. Sessions exposed per day?', '15000', 'Multiply.', ['50000 views.', '30% logged in.', eq('15000')], check=15000)
K.calc('m', 'How many base64 characters encode a SHA-384 digest (48 bytes) in an SRI attribute?', '64', '48 / 3 &times; 4.', ['48 bytes = 16 groups of 3.', '4 characters per group.', eq('64')], check=64)
K.calc('h', 'A worm doubles every hour from 1 profile. Whole hours until it reaches at least 1000000?', '20', '&lceil;log<sub>2</sub> 10<sup>6</sup>&rceil;.', ['log<sub>2</sub> 10<sup>6</sup> = 19.93.', 'Round up to whole hours.', eq('20 hours')], check=20)
K.calc('h', 'Entropy of an 8 character token over 62 symbols? Round to 1 decimal.', '47.6', '8 log<sub>2</sub> 62.', ['log<sub>2</sub> 62 = 5.954.', '8 &times; 5.954.', eq('47.6 bits')], check=47.6)
K.calc('h', 'Of 1000 cross site requests, 700 are top level link clicks (GET), 200 are POST forms and 100 are fetch calls. With SameSite=Lax, how many carry the cookie?', '700', 'Only top level GET.', ['POST forms: no cookie.', 'Background fetch: no cookie.', eq('700')], check=700)
K.calc('h', 'How many base64 characters encode a SHA-256 hash in a CSP hash source?', '44', '4 &times; &lceil;32/3&rceil;.', ['32 bytes needs 11 groups of 3.', '11 &times; 4 = 44 (with one = of padding).', eq('44')], check=44)
K.calc('x', 'Each infected profile infects 3 new viewers per hour, so the count multiplies by 4 each hour from 1. Whole hours to reach 1000000?', '10', 'log<sub>4</sub> 10<sup>6</sup>.', ['4<sup>t</sup> &ge; 10<sup>6</sup>.', 't &ge; log<sub>4</sub> 10<sup>6</sup> = 9.97.', eq('10 hours')], check=10)
K.calc('x', 'An attacker can make 10<sup>9</sup> guesses of a 128 bit CSRF token. Probability of any success, to 2 significant figures?', '2.9e-30', '10<sup>9</sup> / 2<sup>128</sup>.', ['2<sup>128</sup> = 3.40 &times; 10<sup>38</sup>.', '10<sup>9</sup> / 3.40 &times; 10<sup>38</sup>.', eq('2.9 &times; 10<sup>&minus;30</sup>')], check=float('%.2g' % (1e9 / 2 ** 128)))

K.assign('escape_html', 'e', 'Escape text for HTML',
         '<p>Write <code>escape_html(text)</code> without using the html module. Replace &amp; with <code>&amp;amp;</code> first, then &lt; with <code>&amp;lt;</code>, &gt; with <code>&amp;gt;</code>, " with <code>&amp;quot;</code> and \' with <code>&amp;#x27;</code>.</p>',
         '''
def escape_html(text):
    # your code here
    pass
''', [('escape_html("<b>")', '&lt;b&gt;'), ('escape_html("a & b")', 'a &amp; b'), ('escape_html(\'"><script>\')', '&quot;&gt;&lt;script&gt;'), ('escape_html("it\'s")', 'it&#x27;s'), ('escape_html("&lt;")', '&amp;lt;')],
         '''
def escape_html(text):
    for ch, ent in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"), (\'"\', "&quot;"), ("\'", "&#x27;")):
        text = text.replace(ch, ent)
    return text
''', 'Do the ampersand first, or the &amp; inside <code>&amp;lt;</code> gets escaped again.', '<p>The last test shows why the order matters: text that already looks like an entity must be shown as typed, so its &amp; must become <code>&amp;amp;</code>.</p>')
K.assign('safe_href', 'm', 'A safe link target',
         '<p>Write <code>safe_href(url)</code> that returns the URL unchanged if its scheme (from <code>urllib.parse.urlsplit</code>, lower cased) is http or https, returns it unchanged if it is a relative link with no scheme that starts with "/", and returns "#" for anything else.</p>',
         '''
from urllib.parse import urlsplit

def safe_href(url):
    # your code here
    pass
''', [('safe_href("https://example.org/a")', 'https://example.org/a'), ('safe_href("javascript:steal()")', '#'), ('safe_href("JaVaScRiPt:steal()")', '#'), ('safe_href("/profile/7")', '/profile/7'), ('safe_href("data:text/html,<script>x</script>")', '#')],
         '''
from urllib.parse import urlsplit

def safe_href(url):
    scheme = urlsplit(url).scheme.lower()
    if scheme in ("http", "https"):
        return url
    if scheme == "" and url.startswith("/"):
        return url
    return "#"
''', 'Lower case the scheme: browsers accept JaVaScRiPt: too.', '<p>Allow lists beat blocklists here as well: data:, vbscript: and future schemes are all refused without being named.</p>')
K.assign('csrf_token', 'h', 'An HMAC CSRF token',
         '<p>Write <code>csrf_token(session_id, key)</code> that returns the first 32 hex characters of HMAC-SHA-256(key, session_id), and <code>csrf_ok(session_id, token, key)</code> that recomputes it and compares with <code>hmac.compare_digest</code>.</p>',
         '''
import hashlib, hmac

def csrf_token(session_id, key):
    # your code here
    pass

def csrf_ok(session_id, token, key):
    # your code here
    pass
''', [('csrf_token("8f3a91c2", b"k")', 'dd0dcb0628bbbe2dbaf20b6f459909de'), ('csrf_token("abc", b"server-key")', '47d19a41e6e236b0198edeec77d8bd90'), ('csrf_ok("abc", "47d19a41e6e236b0198edeec77d8bd90", b"server-key")', True), ('csrf_ok("abc", "00000000000000000000000000000000", b"server-key")', False), ('csrf_ok("other", "47d19a41e6e236b0198edeec77d8bd90", b"server-key")', False)],
         '''
import hashlib, hmac

def csrf_token(session_id, key):
    return hmac.new(key, session_id.encode(), hashlib.sha256).hexdigest()[:32]

def csrf_ok(session_id, token, key):
    return hmac.compare_digest(csrf_token(session_id, key), token)
''', 'hmac.new(key, message, hashlib.sha256).hexdigest() gives 64 hex characters, keep 32.', '<p>The last test shows the binding: a token from one session is useless in another, so a stolen token cannot be replayed by a different user.</p>')

K.must('XSS', 'Untrusted text read as code in the browser, with the site’s origin. Stored, reflected, DOM. CERT CA-2000-02. Samy worm 2005 (1 million in about 20 h). BA 2018.')
K.must('Encoding', 'By context: HTML text (&amp; &lt; &gt;), attribute (quote + encode quotes), JS string (json.dumps), URL (scheme allow list). Frameworks autoescape.')
K.must('Sanitising and DOM', 'Allow list parsers (DOMPurify, nh3), never blocklists. Sinks: innerHTML, document.write, eval. Use textContent. Trusted Types.')
K.must('CSP and SRI', "Strict CSP: fresh nonce + 'strict-dynamic', object-src 'none', base-uri 'none'. No unsafe-inline. Report-Only first. SRI: integrity hash on third party files.")
K.must('CSRF', 'Cookies ride on cross site requests. Tokens (random or HMAC of session), SameSite=Lax default since 2020, Origin check, never change state on GET.')
K.must('Clickjacking', "Invisible frames steal clicks (Hansen and Grossman 2008). frame-ancestors 'none' or X-Frame-Options DENY. Confirm sensitive actions.")

T = K.topic(
    slug='cy-xss', topic='cy-xss', step=(1, 'Attacking and defending the web', 'cy-a1', 'How the web works, the OWASP Top 10, and the injection, cross site and server side request attacks behind most web breaches.', 'Intermediate'),
    title='Cross site attacks: XSS, CSP, CSRF and clickjacking', short='XSS and CSRF', badge='1.3', minutes=80,
    lead='How attackers make websites run their code or act in their users’ names, and how to stop it: stored, reflected and DOM XSS with the Samy worm, output encoding for each context, allow list sanitising, strict Content Security Policy with nonces and Subresource Integrity, CSRF with HMAC tokens and SameSite cookies, and clickjacking with framing headers.',
    desc='XSS, cross site scripting, stored XSS, reflected XSS, DOM XSS, Samy worm, British Airways, Magecart, output encoding, html.escape, context aware escaping, javascript URL, sanitiser, DOMPurify, nh3, innerHTML, textContent, Trusted Types, Content Security Policy, CSP, nonce, strict-dynamic, unsafe-inline, Report-Only, Subresource Integrity, SRI, CSRF, cross site request forgery, CSRF token, SameSite, Origin header, clickjacking, X-Frame-Options, frame-ancestors',
    summary='XSS kinds and output encoding, sanitising and DOM sinks, strict CSP and SRI, CSRF tokens and SameSite, clickjacking.',
    keywords=['XSS', 'output encoding', 'sanitiser', 'DOM XSS', 'CSP', 'nonce', 'SRI', 'CSRF', 'SameSite', 'clickjacking'],
    recap='<p>Encode every output for its context, sanitise with allow lists, add a strict CSP, and protect every state change with tokens and SameSite. Fix XSS first, because it breaks everything else.</p>',
    added='2026-11-15')
