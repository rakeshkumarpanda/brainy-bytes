# OAuth 1.2: authorization code flow with PKCE. Checked against RFC 6749 sec. 4.1, RFC 7636 (PKCE, Sep 2015, appendix B
# test vector), RFC 9700 (Security BCP, Jan 2025: no implicit grant, no password grant, PKCE for public clients and
# recommended for all, exact redirect URI matching, state or PKCE against CSRF), RFC 8252 (native apps), RFC 9126
# (pushed authorization requests), RFC 10017 (browser-based apps BCP, Aug 2026, backend for frontend pattern) and
# RFC 9207 (iss parameter against mix up). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-authcode')
K = Kit()

K.code('redirect', r'''
# Exact redirect URI matching: the authorization server only sends codes to addresses it already knows
REGISTERED = {"https://print.example/callback"}

def ok_redirect(uri):
    return uri in REGISTERED        # exact string match, no prefixes, no wildcards

tries = [
    "https://print.example/callback",
    "https://print.example/callback/../evil",
    "https://print.example.evil.test/callback",
    "https://print.example/callback?next=https://evil.test",
]
for uri in tries:
    print("accept" if ok_redirect(uri) else "reject", uri)
''')

K.lesson('flow', 'The authorization code flow, step by step', f'''
<h3>The ticket from the cloakroom</h3>
<p>You arrive at the theatre and hand in your coat. You get a small piece of paper with a number. After the performance you put the paper on the counter and get the coat back. The paper itself does not keep anybody warm. It is only good for one thing, and only once.</p>
{scene('the coat check ticket', '<p>At a theatre you hand in your coat and get a numbered ticket. Later you swap the ticket for the coat. The code is that ticket. PKCE adds a secret you whisper to the attendant at the start, so a ticket picked up from the floor is useless to anyone else.</p>')}
<p>In the last chapter we skipped something. You pressed &ldquo;Yes&rdquo; at the album, and then &ldquo;the printing shop received a token&rdquo;. But how does it get there? The album knows only your browser. The printing shop is a completely different server.</p>
<p>The obvious way would be to put the token into the web address with which the browser is sent back to the printing shop. This was really done. But a web address is a very public place. It is in the history of the browser. It is in the log of every server on the way. If the page contains a picture from somewhere else, the address may even be sent there as well. You do not leave cash lying in a shop window.</p>
<p>So one uses the paper from the cloakroom. The browser carries only a code, valid once and for about a minute. The printing shop exchanges it for the token directly at the album, from server to server, past the browser.</p>
<h3>Six steps</h3>
{flow('Authorization code flow with PKCE', [
    ('App', 'App', 'Make a random code_verifier and its SHA-256 code_challenge'),
    ('App', 'Browser', 'Go to /authorize with client_id, redirect_uri, scope, state and code_challenge'),
    ('Person', 'Authorization server', 'Sign in on the real site and approve the scopes'),
    ('Authorization server', 'Browser', 'Redirect to redirect_uri with a one time code and state'),
    ('App', 'Authorization server', 'POST /token with the code and the code_verifier'),
    ('Authorization server', 'App', 'Checks SHA-256(verifier) equals the challenge, then returns tokens')])}
<p>Read the steps slowly, and pay attention to who is speaking to whom.</p>
<p>The app prepares a secret, which we will come to in the next lesson. Then it sends the browser to the album. In the address there is a note: who is asking, what is wanted, where to send the person back to.</p>
<p>Now you are at the album. This is the decisive moment. You type your password or use your passkey on the genuine page of the album. The printing shop is not there and sees nothing. You read what is wanted and press &ldquo;Yes&rdquo;.</p>
<p>The album sends your browser back to the address of the printing shop, with the code. The printing shop takes the code and calls the album itself. &ldquo;Here is a code, and here is the proof that it is mine.&rdquo; The album checks both and answers with the tokens.</p>
<p>There are two channels. The front one goes through your browser, and many eyes can look at it. The back one goes from server to server and is encrypted. Everything valuable takes the back one. Once you have understood this one idea, you have understood the most important thing about OAuth. All other details serve to make sure that nobody can mix up the two channels.</p>
<h3>What you see in the address bar</h3>
<p>If you still have your lab from the first part, look at it once more. In the address of the first redirect there is <code>response_type=code</code>. This is the wish: &ldquo;Please give me a code and not a token.&rdquo; In the second there is <code>code=</code> with a long sequence. Copy it and try to use it a second time. The server refuses. It has been used up.</p>
''', kw=['authorization code flow', 'authorization endpoint', 'token endpoint', 'redirect_uri', 'state', 'front channel', 'back channel'])

K.lesson('pkce', 'PKCE: proof that the code is yours', f'''
<h3>Somebody finds the ticket</h3>
<p>At the theatre you lose your paper with the number. Somebody finds it, goes to the counter and leaves with your coat. The attendant did not do anything wrong. The paper was genuine.</p>
<p>Now imagine that on arrival you whisper a word to the attendant: &ldquo;Papaya.&rdquo; Or better still, you do not even say the word itself. You give them a closed envelope with its fingerprint. When you come back, you put down the paper and say &ldquo;Papaya&rdquo;. The attendant calculates the fingerprint and compares. The finder has the paper but not the word.</p>
<p>This is PKCE, spoken &ldquo;pixie&rdquo;. The abbreviation stands for Proof Key for Code Exchange.</p>
<h3>Who could find the code at all</h3>
<p>On a phone several apps can claim that they are responsible for a certain kind of address. If your printing app uses the address <code>printapp://callback</code>, a malicious app can announce the same. The phone then may give the code to the wrong one. This was the original reason for PKCE in 2015. Later people noticed that codes can also be lost in other places, in logs for example, and that the same trick helps there.</p>
{viz('ztpkce')}
<p>In the animation the malicious app catches the code. It goes to the album and wants to exchange it. The album asks for the secret, and the thief can only guess. The fingerprint does not match, and there are no tokens.</p>
<p>Then switch PKCE off and play it again. Everything is the same, only the question about the secret is missing. The thief gets the tokens. In the third version there is no thief, and you see that for honest people PKCE does not change anything. They do not notice that it exists.</p>
<h3>How the secret is made</h3>
{poly('pkce', 'Make a PKCE code_challenge with S256', py=r"""
import hashlib, base64

def challenge(verifier):
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")

verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"      # test value from RFC 7636 appendix B
c = challenge(verifier)
print("code_challenge:", c)
print("matches RFC 7636:", c == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM")
print("stolen code with a guessed verifier:", challenge("guess") == c)
""", js=r"""
async function challenge(verifier) {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  return btoa(String.fromCharCode(...d)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function main() {
  const verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"; // test value from RFC 7636 appendix B
  const c = await challenge(verifier);
  console.log("code_challenge:", c);
  console.log("matches RFC 7636:", c === "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM" ? "True" : "False");
  console.log("stolen code with a guessed verifier:", (await challenge("guess")) === c ? "True" : "False");
}
main();
""", ts=r"""
async function challenge(verifier: string): Promise<string> {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  return btoa(String.fromCharCode(...d)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function main(): Promise<void> {
  const verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"; // test value from RFC 7636 appendix B
  const c = await challenge(verifier);
  console.log("code_challenge:", c);
  console.log("matches RFC 7636:", c === "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM" ? "True" : "False");
  console.log("stolen code with a guessed verifier:", (await challenge("guess")) === c ? "True" : "False");
}
main();
""")}
<p>The program uses the example from the official document. The <code>code_verifier</code> is the secret word, a random sequence of at least 43 characters. The <code>code_challenge</code> is its SHA-256 fingerprint in base64url. In the first request only the fingerprint is sent. At the exchange the word itself is sent.</p>
<p>The last line shows what a thief can do: they guess, calculate and get something completely different. Going backwards from the fingerprint to the word is not possible, as you know from the chapter on cryptography.</p>
<p>Notice how elegant this is. The printing shop does not need a secret that was agreed with the album beforehand. It thinks up a new one for each login. A mobile app cannot keep a permanent secret at all, because anyone can take the app apart and look inside. But a secret that is made only on this phone and only for this minute cannot be found in the app.</p>
{note('Always use the S256 method. The plain method sends the verifier itself and only exists for very old devices.', 'warn')}
<p>For apps on phones and in the browser PKCE is compulsory. For servers it is recommended, and you should simply always use it. It costs two lines, and nearly every library does it by itself.</p>
''', kw=['PKCE', 'RFC 7636', 'code_verifier', 'code_challenge', 'S256', 'authorization code interception', 'public client'])

K.lesson('rules', 'The rules that keep the flow safe', f'''
<h3>Two shortcuts that were closed</h3>
<p>In the old document from 2012 there were two further ways, and you will still find them in old tutorials and programs. You should recognise them in order to remove them.</p>
<p>The first is called the implicit grant. The token came back directly in the web address, without any code. It was meant for browser apps, which at that time could not speak to other servers directly. That reason disappeared long ago. What remains is the danger from the shop window.</p>
<p>The second is called the password grant. The app shows its own form and asks for the name and password of the user. With this we are back at the printer who wants the key to the house. It was intended as a transition for old programs. Besides the danger there is a practical problem: where in it should the passkey or the second factor go? It simply does not fit in.</p>
<p>RFC 9700 from January 2025 says about both: do not use them any more.</p>
<h3>The address must match exactly</h3>
<p>The album sends the code to an address that is written in the request. What if an attacker writes in their own?</p>
<p>For this reason every app must register its address beforehand. And then the album compares.</p>
{run('redirect')}
<p>There are four attempts in the output, and only the first is accepted. The others show how inventive one can be. In the second there is <code>/../</code> in it, which in many systems means &ldquo;one folder up&rdquo;. In the third the name begins correctly but then continues, so that it is a completely different website. In the fourth there is a parameter attached that leads elsewhere.</p>
<p>A program that only checks whether the address begins with <code>https://print.example</code> would have let all four through, because all four begin like that. A program that compares the complete text character by character is short and has no gaps. This is a lesson that reaches far beyond OAuth: with safety checks the simple comparison is almost always better than the clever one.</p>
<h3>A number against confusion</h3>
<p>There is another trick that goes in the opposite direction. The attacker does not steal your code. They give you theirs. They start a login with their own account, stop it shortly before the end, and send you the link with their code. You click on it. Your browser finishes the login, and now you are logged in with the attacker&rsquo;s account without knowing it. You upload pictures or enter your credit card, and everything lands with them.</p>
<p>The remedy is called <code>state</code>. Before the start the app rolls the dice, gets a number, remembers it in your browser and sends it along. When the browser comes back, the same number must be there. With the link from the attacker there is a number that your browser has never seen. PKCE protects against this as well, because your browser does not know the matching secret.</p>
{table(['Rule', 'Stops'], [
    ['Authorization code with PKCE for every client', 'Stolen codes'],
    ['No implicit grant', 'Tokens leaking from the address bar and history'],
    ['No password grant', 'Apps collecting passwords and skipping MFA'],
    ['Exact redirect URI match', 'Codes sent to an attacker page'],
    ['state value or PKCE', 'Login CSRF on the callback'],
    ['iss in the response (RFC 9207)', 'Mix up between authorization servers'],
    ['Pushed authorization requests (RFC 9126)', 'Tampering with request parameters in the browser']])}
<p>You will need the last two lines only later. <code>iss</code> is important when an app works with several issuers, so that it does not take the code from one to another. And with pushed authorization requests the app hands in its wish directly at the issuer beforehand and gives the browser only a short number, so that nobody can change anything on the way.</p>
''', kw=['RFC 9700', 'implicit grant', 'password grant', 'ROPC', 'exact redirect matching', 'state', 'CSRF', 'mix up attack', 'RFC 9207', 'PAR', 'RFC 9126'])

K.lesson('apps', 'Browser apps, mobile apps and the BFF pattern', f'''
<h3>Where should the tokens live</h3>
<p>We now have tokens. Where do we put them? The answer depends on what kind of app it is.</p>
<p>With an ordinary website that runs on a server it is simple. The tokens stay on the server. The browser gets an ordinary session cookie, as you know it from the previous part.</p>
<p>With an app that runs entirely in the browser it is difficult. Whatever you try, everything that your JavaScript can read can also be read by somebody else&rsquo;s JavaScript that has got into your page. And a modern page often consists of several hundred packages from the internet. If a single one of them is malicious, it runs with the same rights as your own code.</p>
<h3>A small server in between</h3>
{versus('Tokens in the browser', 'Backend for frontend (BFF)', [
    ['Where tokens live', 'JavaScript memory or storage', 'On the BFF server only'],
    ['If XSS happens', 'Script can read or use tokens', 'Script cannot read tokens, session cookie is HttpOnly'],
    ['Client type', 'Public client', 'Confidential client with its own secret or key'],
    ['RFC 10017 view', 'Allowed with care', 'Preferred for high value apps']])}
<p>The current recommendation, RFC 10017 from August 2026, prefers a third way. You put a small server in front of your browser app. It is called backend for frontend, BFF. It does the login, keeps the tokens, and gives the browser only an HttpOnly cookie. If the app wants something from an interface, it asks its small server, which adds the token and passes on the request.</p>
<p>A malicious script in the page can still do harm: it can send requests as long as the page is open. But it cannot carry away the token and use it at home for days. The difference is that between a thief who is in your flat while you are there and one who has a copy of your key.</p>
<p>This costs something. You have to run a server that otherwise you would not need. For a page showing the weather that is too much. For everything with money, health or company data it is worth it.</p>
<h3>On the phone</h3>
<p>For apps on the phone there is one rule that many people break: open the login page in the real browser and not in a window inside your own app.</p>
<p>Why? A window inside the app belongs to the app. It can read every letter that is typed there. The user sees the genuine page of the album and has no way of knowing whether the app is reading along. In addition they are not logged in there, although they have been in the browser for a long time, and their passkey may not work. The systems offer a special browser window for this that belongs to the system and not to the app.</p>
<p>As a user you can recognise it: there is an address line, and you may already be logged in. If an app shows a login page for another service without an address line, be careful.</p>
{ladder(
    '<p>The app gets a one time code, then swaps it for tokens.</p>',
    '<p>PKCE, state, exact redirect URIs.</p>',
    '<p>RFC 9700 rules, BFF for browser apps, system browser for mobile.</p>',
    '<p>PAR, iss checks, mix up defence, sender constrained tokens.</p>')}
<p>A wrong belief: &ldquo;In my browser app I keep the client secret well hidden in the code.&rdquo; Whatever is delivered to a browser can be read by anyone who presses F12. Making it unreadable does not help, it only takes a few minutes longer. A secret that is delivered to a million people is not a secret.</p>
{grow('Explain the coat check ticket.', 'Compute and check a PKCE challenge.', 'Design OAuth for web and mobile.')}
''', kw=['backend for frontend', 'BFF', 'RFC 10017', 'single page app', 'RFC 8252', 'native apps', 'system browser', 'embedded web view'])

K.lesson('recap', 'Chapter summary', f'''
<p>In the authorization code flow the browser carries only a code that is valid once, and the app exchanges it for tokens on a direct line. PKCE ties the code to the app that started the process, because only the app knows the secret whose fingerprint was sent first. The implicit grant and the password grant are no longer used. Redirect addresses are compared character by character, and <code>state</code> protects against foreign codes. For browser apps a small server keeps the tokens, and phone apps open the login page in the real browser.</p>
{recap([
    '<b>Code flow</b>: browser carries a one time code, the app swaps it for tokens on the back channel.',
    '<b>PKCE</b> (RFC 7636): verifier and S256 challenge make a stolen code useless.',
    '<b>RFC 9700</b>: no implicit, no password grant, exact redirect URIs, state or PKCE, iss checks.',
    '<b>Browser apps</b>: BFF keeps tokens off the page (RFC 10017). <b>Mobile</b>: system browser (RFC 8252).'],
    'OAuth 2.1: token types and sender constrained tokens.')}
{files('Two tasks: build a PKCE challenge and check redirect URIs.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In the code flow, what comes back in the browser address?', ['The password', 'A short one time code', 'The refresh token', 'Nothing'], 1, 'Coat ticket.', 'Tokens come on the back channel.')
K.quiz('e', 'PKCE stands for', ['Public Key Crypto Engine', 'Proof Key for Code Exchange', 'Private Key Code Entry', 'Password Key Check'], 1, 'Pixie.', 'RFC 7636.')
K.quiz('e', 'Which grant should a new app use?', ['Implicit', 'Password', 'Authorization code with PKCE', 'None'], 2, 'RFC 9700.', 'The others are not allowed.')
K.quiz('m', 'What does the app send first: the verifier or the challenge?', ['Verifier', 'Challenge (its SHA-256 hash)', 'Both', 'Neither'], 1, 'Hash first.', 'The verifier comes at the token step.')
K.quiz('m', 'Why must redirect URIs match exactly?', ['Speed', 'So codes cannot be sent to an attacker controlled page', 'For SEO', 'Browsers require it'], 1, 'Where codes go.', 'Prefix matching has been abused.')
K.quiz('m', 'The state parameter protects against', ['SQL injection', 'Cross site request forgery on the callback', 'Weak passwords', 'Expiry'], 1, 'CSRF.', 'PKCE also gives this protection.')
K.quiz('m', 'Mobile apps should show sign in in', ['An embedded web view', 'The system browser', 'A text box', 'An email'], 1, 'RFC 8252.', 'The app cannot see the password.')
K.quiz('h', 'Why was the implicit grant dropped?', ['Too slow', 'Tokens in the address bar leak through history, logs and Referer, and cannot be sender constrained', 'It needed PKCE', 'Licensing'], 1, 'Front channel tokens.', 'RFC 9700 says must not use.')
K.quiz('h', 'A BFF keeps tokens', ['In localStorage', 'On its own server, giving the browser only an HttpOnly cookie', 'In the URL', 'In a QR code'], 1, 'Server side.', 'RFC 10017 prefers it.')
K.quiz('h', 'The iss response parameter (RFC 9207) stops', ['Phishing', 'Mix up attacks between authorization servers', 'Expiry', 'XSS'], 1, 'Which server answered.', 'Matters when an app uses several.')
K.quiz('x', 'Interview: a team wants the password grant for their own mobile app. Your answer?', ['Fine', 'No. RFC 9700 says must not use. It teaches users to type passwords into apps and blocks MFA and passkeys. Use the code flow with PKCE in the system browser', 'Use implicit', 'Use API keys'], 1, 'Best practice.', 'First party apps too.')

K.calc('e', 'A code_verifier must be 43 to 128 characters. How many lengths are allowed?', '86', 'Inclusive.', ['128 - 43 = 85.', 'Plus 1 for inclusive.', eq('86')], check=86)
K.calc('e', 'SHA-256 gives 32 bytes. In base64url without padding, how many characters? (30 bytes make 40 characters, 2 bytes make 3.)', '43', 'Add.', ['40 + 3.', 'Characters.', eq('43')], check=43)
K.calc('m', 'A verifier of 32 random bytes gives how many bits of secret?', '256', 'Bytes times 8.', ['32 &times; 8.', 'Bits.', eq('256 bits')], check=256)
K.calc('m', 'Codes live 60 seconds. An attacker needs 75 seconds to use a stolen code. How many seconds too late?', '15', 'Subtract.', ['75 - 60.', 'Seconds.', eq('15')], check=15)
K.calc('h', 'An app registered 3 redirect URIs. An attacker tries 200 variations. With exact match, how many can succeed if none is registered?', '0', 'Exact match.', ['Only registered strings pass.', 'None of the 200 are.', eq('0')], check=0)
K.calc('h', 'A flow has 6 messages. Only 2 go through the browser as redirects. What percent are front channel, rounded?', '33', '2 / 6.', ['2 / 6 = 0.333.', '&times; 100.', eq('33 percent')], check=33)

K.assign('pkce', 'e', 'Make a PKCE challenge',
         '<p>Write <code>challenge(verifier)</code> returning base64url(SHA-256(verifier)) with no = padding.</p>',
         '''
import hashlib, base64

def challenge(verifier):
    # your code here
    pass
''', [('challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")', 'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM'), ('len(challenge("x" * 43))', 43)],
         '''
import hashlib, base64

def challenge(verifier):
    d = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(d).decode().rstrip("=")
''', 'Hash, encode, strip.', '<p>The first test is the RFC 7636 appendix B value.</p>')
K.assign('redir', 'm', 'Check a redirect URI',
         '<p>Write <code>redirect_ok(registered, uri)</code>. registered is a list. Return "ok" only on an exact match. Otherwise return "reject".</p>',
         '''
def redirect_ok(registered, uri):
    # your code here
    pass
''', [('redirect_ok(["https://a.example/cb"], "https://a.example/cb")', 'ok'), ('redirect_ok(["https://a.example/cb"], "https://a.example/cb/x")', 'reject'), ('redirect_ok(["https://a.example/cb"], "https://a.example.evil.test/cb")', 'reject')],
         '''
def redirect_ok(registered, uri):
    return "ok" if uri in registered else "reject"
''', 'Exact match only.', '<p>Exact matching is required by RFC 9700.</p>')

K.must('Code flow', 'Browser carries a one time code. The app swaps it for tokens at the token endpoint on the back channel.')
K.must('PKCE', 'RFC 7636. Random code_verifier, S256 code_challenge = base64url(SHA-256(verifier)). Required for public clients, recommended for all (RFC 9700).')
K.must('RFC 9700 rules', 'No implicit grant, no password grant, exact redirect URI matching, state or PKCE against CSRF, iss (RFC 9207) against mix up, PAR (RFC 9126).')
K.must('Browser apps', 'RFC 10017 (Aug 2026) prefers a backend for frontend that keeps tokens server side and gives the browser an HttpOnly cookie.')
K.must('Mobile apps', 'RFC 8252: system browser, not embedded web views, plus PKCE.')

T = K.topic(
    slug='zt-authcode', topic='zt-authcode', step=(1, 'OAuth basics', 'zt-o1', 'Lending an app a key without your password, and the safe way to get it.', 'OAuth 2.0 and OpenID Connect'),
    title='The authorization code flow and PKCE: the safe way to get tokens', short='Code flow and PKCE', badge='1.2', minutes=50,
    lead='Every step of the authorization code flow, how PKCE makes a stolen code worthless (with the RFC 7636 test value), the RFC 9700 rules, and where tokens should live in browser and mobile apps.',
    desc='authorization code flow, PKCE, RFC 7636, code_verifier, code_challenge, S256, state, redirect URI, RFC 9700, implicit grant, password grant, iss parameter, RFC 9207, PAR, BFF, RFC 10017, RFC 8252',
    summary='Authorization code flow, PKCE, RFC 9700 rules and BFF.',
    keywords=['authorization code', 'PKCE', 'redirect URI', 'RFC 9700', 'BFF'],
    recap='<p>A one time code in the browser, a secret verifier at the token step, and exact redirect addresses.</p>',
    added='2026-12-07')
