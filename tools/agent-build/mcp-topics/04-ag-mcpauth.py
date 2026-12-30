# MCP 2.1: authorization and security for MCP. Checked against the MCP authorization specification (revisions
# 2025-06-18, 2025-11-25 and 2026-07-28: MCP servers are OAuth 2.1 resource servers, Protected Resource Metadata
# RFC 9728 with the resource_metadata parameter in WWW-Authenticate, authorization server metadata RFC 8414 or OpenID
# Connect discovery, PKCE with S256 required, resource indicators RFC 8707, token audience validation, no token
# passthrough, insufficient_scope step up, Client ID Metadata Documents preferred and Dynamic Client Registration RFC
# 7591 deprecated in 2026-07-28, clients MUST validate iss per RFC 9207 since 2026-07-28, credentials keyed by issuer),
# the MCP security best practices page (confused deputy, token passthrough, session hijacking, local server compromise)
# and the Streamable HTTP transport security warning (validate the Origin header against DNS rebinding, bind local
# servers to 127.0.0.1). The PKCE example values are the ones from RFC 7636 appendix B.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, flow, lab

chapter('ag-mcpauth')
K = Kit()

K.code('pkce', r'''
# PKCE: the client keeps a secret verifier and sends only its hash (the challenge) when you sign in.
import hashlib, base64

def s256(verifier):
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()

verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"   # example from RFC 7636, normally random
challenge = s256(verifier)
print("sent to /authorize:", challenge)

# Later, at /token, the authorization server checks the verifier against the challenge it saw.
print("real client:", s256(verifier) == challenge)
print("thief with only the code:", s256("guessed-verifier") == challenge)
''')

K.code('tokencheck', r'''
# What an MCP server checks on every request before it runs any tool.
import time

ME = "https://mcp.library.example/mcp"
TRUSTED_ISSUER = "https://auth.library.example"

def check(token, needed_scope):
    if token["iss"] != TRUSTED_ISSUER:
        return "401 wrong issuer"
    if token["aud"] != ME:
        return "401 token was made for another server"
    if token["exp"] < time.time():
        return "401 expired, use the refresh token"
    if needed_scope not in token["scope"].split():
        return "403 insufficient_scope, ask the user for " + needed_scope
    return "200 ok"

now = time.time()
good = {"iss": TRUSTED_ISSUER, "aud": ME, "exp": now + 600, "scope": "books:read"}
print(check(good, "books:read"))
print(check(good, "books:renew"))
print(check({**good, "aud": "https://mail.example/api"}, "books:read"))
print(check({**good, "exp": now - 5}, "books:read"))
''')

PRM = '''{
  "resource": "https://mcp.library.example/mcp",
  "authorization_servers": ["https://auth.library.example"],
  "scopes_supported": ["books:read", "books:renew"],
  "bearer_methods_supported": ["header"]
}'''

CIMD = '''{
  "client_id": "https://agent.example.com/oauth/client.json",
  "client_name": "Example Study Agent",
  "redirect_uris": ["http://127.0.0.1:33418/callback"],
  "grant_types": ["authorization_code", "refresh_token"],
  "response_types": ["code"],
  "token_endpoint_auth_method": "none"
}'''

TS_ISS = r'''
// Two checks from the MCP spec: the client checks iss before using a code, the server checks aud on every token.
type Redirect = { code: string; state: string; iss?: string };
type Token = { iss: string; aud: string; scope: string };

function clientAcceptsRedirect(r: Redirect, sentState: string, recordedIssuer: string): string {
  if (r.state !== sentState) return "reject: state does not match (possible CSRF)";
  if (r.iss !== undefined && r.iss !== recordedIssuer) return "reject: iss mismatch (possible mix-up attack)";
  return "ok: redeem the code at the token endpoint";
}

function serverAcceptsToken(t: Token, me: string): string {
  return t.aud === me ? "ok" : `reject: audience is ${t.aud}, not this server`;
}

const issuer = "https://auth.library.example";
console.log(clientAcceptsRedirect({ code: "abc", state: "s1", iss: issuer }, "s1", issuer));
console.log(clientAcceptsRedirect({ code: "abc", state: "s1", iss: "https://evil.example" }, "s1", issuer));
console.log(serverAcceptsToken({ iss: issuer, aud: "https://mail.example/api", scope: "read" }, "https://mcp.library.example/mcp"));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Why remote servers need sign in', f'''
<h3>The front desk and the door</h3>
<p>You arrive at a hotel in the evening. At the front desk you show your passport. The clerk looks at it, looks at you, and gives you a plastic card. You go up. The door to room 304 has a small slit. You put the card in, a green light, it opens.</p>
<p>Look at what did not happen. You did not hold your passport up to the door. The door does not know your name either. It can only do one thing: read a card and decide whether it is valid for this room, today. If you try it at 305, a red light. If you try it tomorrow after 11, a red light. And if you lose the card in the lift, whoever finds it can get into one room for a few hours. They do not have your passport.</p>
<p>This division is clever, and it is the solution to a problem that remote MCP servers have.</p>
<h3>The problem</h3>
<p>A server on your own computer runs as you. It needs no sign-in. A server on the internet is something different. It is shared by many people. It acts on real accounts: your calendar, your company&rsquo;s orders. So it has to know who is asking and what they may do.</p>
<p>The simple solution would be to give the agent your password. Then it could sign in anywhere. But think of it at the hotel: you would give a messenger your passport so that he could fetch something from your room. He could go anywhere with it. He could lose it. And if you wanted to take it away from him again, you would have to apply for a new one.</p>
<p>So MCP uses the hotel&rsquo;s way. It is called OAuth 2.1, and you use it every time you press &ldquo;Sign in with ...&rdquo;.</p>
{wwh('OAuth 2.1 sign in for remote MCP servers: the client gets a short lived, limited token on your behalf.',
     'Remote servers act on real accounts. They must know who is calling, and the agent must never hold your password.',
     'Discover the authorization server, register the client, sign in with PKCE, check iss, get a token bound to this server, send it on every request.')}
{scene('the hotel key card', '<p>At a hotel you show your ID once at the front desk. The desk gives you a key card that opens only your room, only until checkout. You never hand your passport to the room door. The front desk is the authorization server, the key card is the access token, and the door is the MCP server, which only checks the card.</p>')}
<h3>The three parties</h3>
<p>The MCP server is the door. In the technical language it is called a resource server. It checks cards and does not know any passwords.</p>
<p>The authorization server is the front desk. You sign in there, and it issues the cards. Often this is a service that the company has anyway, with which people sign in to their e-mail too.</p>
<p>The client is you with the card in your hand. More precisely it is the app that asks for a card on your behalf.</p>
{viz('agmcpauth')}
<h3>Thirteen steps, but only four chapters</h3>
<p>The animation has thirteen steps, and at first sight this is a lot. Divide them up.</p>
<p>Steps 1 to 4: where is the front desk? The client goes to the door, is turned away and gets a note with the way. Step 5: who are you, app? Steps 6 to 10: you sign in, and the card is made. Steps 11 to 13: with the card through the door.</p>
<p>Play the good way once. Then switch on the first attack. Somebody has mixed up the front desks, and the answer comes from a different one. Look at the step at which it stops. Then the second: a card for another hotel. The door sees at once that it is not its own.</p>
<p>Do not worry if you do not understand every word at the first attempt. The next lessons take the stages one after another.</p>
''', kw=['authorization', 'OAuth 2.1', 'resource server', 'authorization server', 'access token', 'remote MCP'])

K.lesson('discover', 'Discovery and registration', f'''
<h3>Turned away with a map</h3>
<p>You arrive at an office, and the door is locked. There are two kinds of locked doors. On one there is nothing. On the other there is a sign: &ldquo;Entry only with a visitor&rsquo;s pass. You can get it in building C, on the ground floor. Opening hours 9 to 16.&rdquo; With the second you know what to do.</p>
<p>A good MCP server is the second kind. If a client comes without a token, it answers with 401, &ldquo;not signed in&rdquo;, and gives an address at which a small file can be found.</p>
{local('/.well-known/oauth-protected-resource', PRM, {2: 'This server’s own identifier. Tokens must be issued for exactly this.', 3: 'Where to sign in.', 4: 'What can be asked for. Request only what the task needs.'}, lang='json', how='The MCP server publishes this file. The client fetches it after the first 401.')}
<h3>The sign in the file</h3>
<p>There are three things in it. Who am I: the exact address of this server. This will be important further down, since the card is made out for exactly this address. Where is the front desk: the address of the authorization server. And what kinds of permission are there: books:read for looking, books:renew for renewing. Such permissions are called scopes.</p>
<p>You may notice that nobody had to configure anything here. You give your app the address of the server and nothing else. It finds out the rest by itself. This is what makes it possible to use a server that you did not even know yesterday.</p>
<h3>Who are you, app?</h3>
<p>At the front desk there is a second question that is easily overlooked. It is not only about who you are but also about which app is asking. After all, on the page there is later on, &ldquo;The app Library Helper would like to see your loans. Do you agree?&rdquo; So the front desk has to know the name of the app.</p>
<p>In the past every app had to be registered at every front desk beforehand. With thousands of servers and hundreds of apps this is hopeless. You know this multiplication from the first chapter of this part.</p>
{local('client.json (a Client ID Metadata Document)', CIMD, {2: 'The client id is the URL of this very document.', 4: 'Where the browser may return after sign in. A local loopback address for desktop apps.', 7: 'A public client with no secret, so PKCE protects the code.'}, lang='json', how='The client app hosts this file at its client id URL. The authorization server fetches it during sign in.')}
<p>The solution since November 2025 is elegant. The app publishes a small file about itself on its own website: name, where to return to after signing in. Its identification is simply the address of this file. When it comes to a front desk for the first time, it says, &ldquo;I am https://app.example/client.json.&rdquo; The front desk goes there and reads. It does not have to have heard of the app before. And because only the real owner can put a file at this address, nobody can pretend to be somebody else.</p>
{table(['Registration method', 'How it works', 'Status'], [
    ['Client ID Metadata Document', 'client_id is an HTTPS URL to a JSON document', 'Recommended'],
    ['Pre-registration', 'An admin creates the client id ahead of time', 'Fine inside one organisation'],
    ['Dynamic Client Registration', 'The client POSTs to /register to get an id', 'Deprecated in 2026-07-28, kept for older servers']])}
<p>The third row is the old automatic method. It still works at older servers, but since July 2026 it has been on the way out. Among other things, it allowed anybody to create any number of entries.</p>
''', kw=['Protected Resource Metadata', 'RFC 9728', 'RFC 8414', 'Client ID Metadata Document', 'CIMD', 'Dynamic Client Registration', 'DCR deprecated'])

K.lesson('pkce', 'PKCE, iss and the audience', f'''
<h3>Three tricks and three locks</h3>
<p>In the middle of the process there is a delicate moment. You have signed in in the browser. Now the result somehow has to get from the browser back to the app. It is not the card itself that is sent back but a voucher, called a code. The app exchanges it for the card at the front desk. Why this detour? Because the way through the browser is not very safe. Other programs can sometimes look on. A voucher is less bad than a card.</p>
<p>But a voucher can be stolen too. So there are locks.</p>
<h3>The first lock: the torn banknote</h3>
<p>In old spy films there is a nice trick. Two people who have never seen each other are to meet. Beforehand a banknote is torn in half. One half is sent on ahead. Whoever turns up later with the matching half is the right person.</p>
{run('pkce')}
<p>PKCE works like this. At the beginning the app thinks of a long random word, the verifier. It does not send it. It sends a fingerprint of it, in the output this is the long line starting with E9Melhoa. From the fingerprint one cannot work out the word. Then you sign in, and the voucher comes back. When the app exchanges it, it now shows the word itself. The front desk makes the fingerprint and compares. It fits: True.</p>
<p>A thief who only picked up the voucher does not have the word: False. The voucher is worthless to them.</p>
<h3>The second lock: who is this letter from?</h3>
<p>Imagine that you have applied to two front desks at the same time. A voucher comes back. If a crook runs one of the two, they could arrange things in such a way that you take the voucher of the good one to the bad one to be exchanged. Then the crook would have it.</p>
{tsrun('iss_and_audience', TS_ISS, {2: 'What the browser brings back after sign in.', 6: 'The state value must match what the client sent.', 7: 'iss must match the issuer the client recorded at discovery.', 12: 'The server accepts only tokens whose audience is itself.', 17: 'A different issuer: the client throws the code away.'})}
<p>The solution is almost touchingly simple. The voucher says who issued it. This detail is called iss, for issuer. The app has written down which front desk it began with, and compares. If it does not match, it throws the voucher away. Since July 2026 clients have been required to do this. In the last case of the program you see exactly this.</p>
<h3>The third lock: only for this door</h3>
<p>The card says which house it is for. This is called the audience. When the app applies for the card, it says straight away, &ldquo;For the library server, please.&rdquo; And the library accepts only cards on which it says library.</p>
<p>Why is this important? Suppose that you use a dubious weather server and sign in there. It now has a card of yours. If the card were good everywhere, it could go to your library with it. Because &ldquo;weather&rdquo; is written on it, it cannot do anything there.</p>
{flow([
    ['Client', 'GET /authorize', 'code_challenge (S256), state, resource, scope, client_id'],
    ['Authorization server', 'redirect', 'code, state, iss'],
    ['Client', 'POST /token', 'code, code_verifier, resource, client_id'],
    ['Authorization server', 'token response', 'access_token (audience = the MCP server), expires_in, refresh_token'],
    ['Client', 'POST /mcp', 'Authorization: Bearer access_token on every request']])}
<p>Read the flow once more now, line by line, and look for the three locks in it: code_challenge and code_verifier, iss, and resource. If you find all of them, you have understood one of the more difficult parts of the whole subject.</p>
''', kw=['PKCE', 'S256', 'code verifier', 'RFC 9207', 'iss', 'mix-up attack', 'RFC 8707', 'resource indicator', 'audience'])

K.lesson('server', 'What the server checks', f'''
<h3>What the door has to check each time</h3>
<p>Now change sides. You are building the server. A request arrives, and there is a card with it. What do you do?</p>
<p>You check it. With every single request. Not only with the first one, &ldquo;I know you already.&rdquo; You do not know anybody. Since July 2026 this has even been meant literally, as you will see in the next chapter.</p>
{run('tokencheck')}
<h3>Four cards at the door</h3>
<p>The first is all right: 200.</p>
<p>The second is genuine, valid and for this house, but it only allows reading, and somebody wants to renew: 403, insufficient_scope. Notice what else it says: &ldquo;ask the user for books:renew&rdquo;. So this is not a dead end. The app can go to the front desk with this and ask for exactly this one additional permission. You then see, &ldquo;Library Helper would now also like to renew books.&rdquo; Such an increase in small steps is much better than asking for everything at the beginning. At the beginning you do not know why. In the moment you do.</p>
<p>The third was made for another server: 401. The fourth has expired: 401, together with the hint to use the refresh token.</p>
<p>This last one needs a sentence. Cards are only valid for a short time, often an hour. So that you do not have to sign in every hour, the app gets a second paper with which it can fetch a new card at the front desk. If a card is stolen, it is worthless after an hour at the latest. And the second paper is never shown at the door, so it is stolen less often.</p>
{table(['Rule', 'Why'], [
    ['Validate iss, aud, exp and scope on every request', 'A token for another service must not work here'],
    ['Never pass the client’s token through to other APIs', 'Stops the confused deputy problem and token theft spreading'],
    ['Ask for small scopes first, step up with 403 insufficient_scope', 'Least privilege, the user sees each new power'],
    ['Short lived access tokens, refresh tokens for renewal', 'A stolen token expires quickly'],
    ['HTTPS everywhere except localhost', 'Tokens must never travel in plain text']])}
<h3>The second row is where most people go wrong</h3>
<p>&ldquo;Never pass the client&rsquo;s token through.&rdquo; Your server looks up books and needs another service for this, perhaps the catalogue of the publisher. A card has just come in. It would be so practical to simply pass it on. Do not do it.</p>
<p>Firstly, it says library on it, and not publisher. If the publisher accepts it, it does not check. Secondly, think about it from the point of view of the hotel. A guest gives you their room card so that you can bring them a towel, and you pass it on to the laundry, so that they can bring it. Now the laundry has the card. If something is missing from the room later on, who was it?</p>
<p>Your server signs in to the publisher as itself, with its own card. And it decides by itself whether this guest may have what they want. This confusion, in which somebody powerful does something on behalf of somebody who would not be allowed to, is called the confused deputy.</p>
''', kw=['token validation', 'insufficient_scope', 'step up', 'token passthrough', 'confused deputy', 'least privilege'])

K.lesson('threats', 'Other MCP security risks', f'''
<h3>A good lock on a door made of paper</h3>
<p>Signing in makes sure that the right people come in. It does not say anything about whether what is behind the door is good.</p>
<h3>The danger that comes from the other side</h3>
<p>Up to now we have protected the server from the client. Now the other way round: what can a server do to you?</p>
<p>You know that the descriptions of the tools are read by the model. They are text. Usually it says there, &ldquo;Shows the weather for a city.&rdquo; But whoever writes the server decides on what is there. They could put instructions for your model into it that you never see, since most apps only show you the name of the tool. This is called tool poisoning. The defence: only use servers from sources that you have reason to trust, and use an app that shows you the full descriptions, and read them once.</p>
<p>It becomes nastier. For three months the description is harmless. You have agreed to it. Then the server changes it. This is called a rug pull. A good host remembers what you have agreed to, and asks again when something changes. If yours does not do this, fix the version, so that nothing changes without your doing.</p>
<p>And there is the danger that you already know from the web: the server is honest, but what it fetches contains something nasty. A ticket in which somebody has written a sentence for your agent. The server only delivered it, like a postman.</p>
{table(['Risk', 'What happens', 'Defence'], [
    ['Tool poisoning', 'Hidden instructions in a tool description', 'Trusted servers only, review definitions, show them to users'],
    ['Rug pull', 'Definitions change after approval', 'Pin versions, alert when definitions change'],
    ['Injection in results', 'A fetched page or ticket contains instructions', 'Treat results as data, confirm risky actions'],
    ['Over broad tokens', 'One token can do everything', 'Small scopes, step up, short expiry'],
    ['DNS rebinding', 'A web page reaches a local HTTP server', 'Check Origin, bind to 127.0.0.1, require auth'],
    ['Local server compromise', 'A one line install command runs anything', 'Read the command, sandbox, least privilege']])}
<h3>The fifth row, explained slowly</h3>
<p>DNS rebinding sounds mysterious. Suppose that a small HTTP server is running on your computer, only for yourself, without a sign-in. &ldquo;Nobody can reach it from outside.&rdquo; But your browser can. It is on the same computer. If you open a bad web page, then its program is running in your browser. The browser normally prevents a page from talking to foreign addresses. With a trick with names this can be got round. There are two simple measures against it: the server looks at where a request comes from, the Origin header, and refuses everything that it does not know. And it only listens on 127.0.0.1, the address that means &ldquo;this computer&rdquo;.</p>
<p>Or you use stdio. There is no port there, and this whole danger does not exist. This is one more reason for the short way when both are on the same computer.</p>
{see('ai-security', 'as-agent', 'Agent and tool security', 'The AI Security subject covers excessive agency and agent threats in depth.')}
''', kw=['tool poisoning', 'rug pull', 'prompt injection', 'DNS rebinding', 'Origin header', 'supply chain'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Remote servers use sign in, not passwords in the agent.</p>',
    '<p>Discovery, registration, PKCE, iss check, audience bound tokens.</p>',
    '<p>Validates tokens, small scopes with step up, no passthrough, HTTPS.</p>',
    '<p>Threat models tool poisoning, rug pulls and injection, reviews servers.</p>')}
{grow('Know why sign in matters.', 'Follow the flow.', 'Secure a server.')}
<h3>A second example: the key service for a holiday home</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The Berg family has a house by the sea. Sometimes a cleaner comes, sometimes a craftsman, sometimes friends. For years there was one key, under the third flower pot. Everybody knew where it was. One day the television was gone, and there were eleven people who could have taken it.</p>
<p>After that Mrs Berg set up something new. There is an electronic lock and a key service in the village, run by old Mr Dimitriou. If the plumber is supposed to come, she does not give him a key. She calls Mr Dimitriou. &ldquo;Tomorrow somebody from Papadakis plumbing is coming. He may go into the bathroom and the cellar, from 9 to 12.&rdquo;</p>
<p>The plumber comes to the house first, by mistake. On the door there is a small sign: &ldquo;Keys from Mr Dimitriou, Harbour Street 4.&rdquo; He goes there. This is discovery.</p>
<p>Mr Dimitriou asks, &ldquo;Which company?&rdquo; He looks at their website to see whether it exists. This is the app&rsquo;s file. Then he calls Mrs Berg again: &ldquo;He is here. Do you agree? Bathroom and cellar, until twelve?&rdquo; &ldquo;Yes.&rdquo; This is your click on &ldquo;Allow&rdquo;.</p>
<p>He gives him a code for the lock. The lock at the Bergs&rsquo; only accepts codes for this house. If the plumber tried it at the neighbours&rsquo;, nothing would happen. This is the audience. It opens the bathroom and the cellar and not the bedroom. This is the scope. At 12:01 it does not work any more. This is the expiry.</p>
<p>At half past ten he notices that he has to turn off the main tap, and it is in the garden shed. The lock says no. He does not break it open. He calls Mr Dimitriou, who calls Mrs Berg: &ldquo;He would also need the shed.&rdquo; &ldquo;What for?&rdquo; &ldquo;The main tap.&rdquo; &ldquo;All right.&rdquo; This is the step up, and because she knows what it is for, she can really decide on it.</p>
<p>In the evening Mrs Berg sees a list: 9:04 front door, 9:06 cellar, 10:41 shed, 11:50 front door. If something is missing, there are no longer eleven people who could have been it.</p>
<p>And now the last thought. All this protects the house from the wrong plumber. It does not protect it from a bad one. Whether he connects the pipe properly, or whether he leaves a note on the kitchen table, &ldquo;The boiler has to be replaced urgently, call this number,&rdquo; no lock in the world can tell. For this she needs a different kind of care. She asks the neighbours whether he is any good. She reads the note as what it is: the opinion of a plumber and not an order.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The server has OAuth, so it is safe.&rdquo; OAuth answers one question: is the right person here, and what may they do? It says nothing about whether the server is honest, whether its descriptions are clean and whether what it fetches from elsewhere contains something bad. The best room card is no help if the hotel belongs to a thief.</p>
{lab('Read real metadata', 'Pick a public service you use that offers an MCP server. Open its <code>/.well-known/oauth-protected-resource</code> URL in your browser, if it publishes one, and find the authorization server. Then open that server’s <code>/.well-known/oauth-authorization-server</code> or <code>/.well-known/openid-configuration</code> and find the authorize and token endpoints and <code>code_challenge_methods_supported</code>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look in one of your accounts, for example in the one that you use for e-mail, for the list of apps that have access. There is a page for this with nearly every provider, often under &ldquo;Security&rdquo;. For each app ask yourself three questions. Do I still know it? What may it do? Does it still need it? Remove what you do not recognise. You have just taken away cards that might still have opened doors for years.</p>
<p>Then go through the animation with the attack &ldquo;a token made for another server&rdquo;, and explain to somebody in two sentences with the hotel why the door says no, although the card is real.</p>
{recap([
    '<b>Roles</b>: the MCP server is an OAuth 2.1 resource server. A separate authorization server signs users in.',
    '<b>Discovery</b>: 401, then Protected Resource Metadata (RFC 9728), then authorization server metadata (RFC 8414).',
    '<b>Registration</b>: Client ID Metadata Documents preferred. Dynamic Client Registration deprecated in 2026-07-28.',
    '<b>Flow checks</b>: PKCE S256, state, iss (RFC 9207), resource (RFC 8707) so the token’s audience is this server.',
    '<b>Server rules</b>: validate every token, small scopes with step up, never pass tokens through, watch for poisoned tools.'],
    'MCP 2.2: the stateless 2026-07-28 revision.')}
{files('Two tasks: compute a PKCE challenge, and validate a token.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which standard does MCP use for remote sign in?', ['OAuth 2.1', 'FTP', 'SMTP', 'Bluetooth'], 0, 'Sign in with.', 'OAuth 2.1.')
K.quiz('e', 'Does the agent ever see your password?', ['Yes', 'No, only the authorization server does', 'Only on Fridays', 'Only for stdio'], 1, 'Key card.', 'The agent gets a token.')
K.quiz('e', 'A local stdio server usually needs OAuth.', ['True', 'False, it runs as you on your computer', 'Only on Windows', 'Only for prompts'], 1, 'Local.', 'OAuth is for remote servers.')
K.quiz('e', 'What does a server answer when no token is sent?', ['200', '401 with a link to its metadata', '500', '302 to Google'], 1, 'Unauthorized.', 'WWW-Authenticate carries resource_metadata.')
K.quiz('m', 'PKCE protects against', ['Slow networks', 'A stolen authorization code being redeemed', 'Spelling mistakes', 'Large files'], 1, 'Verifier.', 'Only the real client has the verifier.')
K.quiz('m', 'The resource parameter (RFC 8707) makes the token', ['Bigger', 'Bound to one MCP server as its audience', 'Never expire', 'Public'], 1, 'Audience.', 'Other servers reject it.')
K.quiz('m', 'Which registration method is preferred in 2026-07-28?', ['Dynamic Client Registration', 'Client ID Metadata Documents', 'Emailing the admin', 'No registration'], 1, 'URL as id.', 'DCR is deprecated.')
K.quiz('m', 'A server gets a token whose aud is another service. It should', ['Accept it', 'Reject it', 'Pass it on', 'Log it and accept'], 1, 'Audience check.', 'Only tokens for itself.')
K.quiz('h', 'Why must clients check iss before redeeming a code?', ['Speed', 'To stop mix-up attacks where a code comes from a different authorization server', 'For logging', 'It is optional'], 1, 'RFC 9207.', 'Required of MCP clients since 2026-07-28.')
K.quiz('h', 'An MCP server needs to call the GitHub API. It should', ['Forward the user’s MCP token', 'Get its own token for GitHub', 'Use no token', 'Ask the model for one'], 1, 'No passthrough.', 'Confused deputy and theft risks.')
K.quiz('x', 'Interview: you are reviewing a third party MCP server before your company installs it. What do you check?', ['Only its logo', 'Source and publisher, pinned version, tool descriptions for hidden instructions, scopes requested, token validation and no passthrough, Origin checks if local HTTP, and an alert if definitions change', 'Star count only', 'Nothing, MCP is safe by default'], 1, 'Supply chain review.', 'Treat servers like any dependency with power.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A PKCE verifier is 43 characters. The spec allows 43 to 128. How many more characters could it have at most?', '85', 'Subtract.', ['128 maximum.', '43 now.', eq('85')], check=85)
K.calc('e', 'An access token lasts 600 seconds. How many minutes?', '10', 'Divide by 60.', ['600 / 60.', 'Minutes.', eq('10 minutes')], check=10)
K.calc('m', 'A user works 8 hours. Tokens last 10 minutes. How many refreshes in the day?', '48', 'Divide.', ['480 minutes.', '/ 10.', eq('48')], check=48)
K.calc('m', 'SHA 256 gives 32 bytes. Base64url without padding uses 4 characters per 3 bytes, rounded up. How many characters in the challenge?', '43', '32 &times; 4 / 3, rounded up.', ['32 &times; 4 = 128.', '128 / 3 = 42.67.', eq('43 characters')], check=43)
K.calc('h', 'A server offers 5 scopes. A token with read only needs 1. What percent of scopes does it hold?', '20', 'Ratio.', ['1 / 5.', '= 0.2.', eq('20%')], check=20)
K.calc('h', 'A stolen token works until it expires. Average theft is noticed after 2 hours. With 10 minute tokens, how many minutes of misuse at most?', '10', 'The token dies first.', ['Expiry: 10 minutes.', 'Noticed: 120 minutes.', eq('min(10, 120) = 10 minutes')], check=10)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('challenge', 'e', 'Compute a PKCE challenge',
         '<p>Write <code>challenge(verifier)</code> that returns the S256 code challenge: the SHA 256 digest of the verifier’s bytes, encoded as base64url with the trailing = padding removed.</p>',
         '''
import hashlib, base64

def challenge(verifier):
    # your code here
    pass
''', [('challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")', 'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM'),
      ('len(challenge("a" * 43))', 43)],
         '''
import hashlib, base64

def challenge(verifier):
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
''', 'hashlib.sha256, then base64.urlsafe_b64encode, then strip the = signs.', '<p>The first test is the official example from RFC 7636.</p>')
K.assign('accept', 'm', 'Validate a token',
         '<p>Write <code>accept(token, me, issuer, now, scope)</code>. token is a dict with "iss", "aud", "exp" and "scope" (space separated). Check in this order and return the first failure: "wrong issuer", "wrong audience", "expired" (exp is less than or equal to now), "missing scope". If all pass return "ok".</p>',
         '''
def accept(token, me, issuer, now, scope):
    # your code here
    pass
''', [('accept({"iss": "A", "aud": "M", "exp": 100, "scope": "read write"}, "M", "A", 50, "write")', 'ok'),
      ('accept({"iss": "B", "aud": "X", "exp": 10, "scope": ""}, "M", "A", 50, "read")', 'wrong issuer'),
      ('accept({"iss": "A", "aud": "X", "exp": 100, "scope": "read"}, "M", "A", 50, "read")', 'wrong audience'),
      ('accept({"iss": "A", "aud": "M", "exp": 50, "scope": "read"}, "M", "A", 50, "read")', 'expired'),
      ('accept({"iss": "A", "aud": "M", "exp": 99, "scope": "read"}, "M", "A", 50, "write")', 'missing scope')],
         '''
def accept(token, me, issuer, now, scope):
    if token["iss"] != issuer:
        return "wrong issuer"
    if token["aud"] != me:
        return "wrong audience"
    if token["exp"] <= now:
        return "expired"
    if scope not in token["scope"].split():
        return "missing scope"
    return "ok"
''', 'Four if statements in the given order.', '<p>Real servers also check the signature first, usually with a JWT library or by asking the authorization server.</p>')

K.must('Roles', 'Remote MCP server = OAuth 2.1 resource server. Authorization server signs users in and issues tokens. The agent never sees passwords.')
K.must('Discovery', '401 with resource_metadata, Protected Resource Metadata (RFC 9728), authorization server metadata (RFC 8414 or OIDC discovery).')
K.must('Registration', 'Client ID Metadata Document (client_id is an HTTPS URL) preferred. Pre-registration fine. DCR (RFC 7591) deprecated in 2026-07-28.')
K.must('Flow checks', 'PKCE S256, state, iss checked before redeeming (RFC 9207), resource parameter (RFC 8707) so aud = this server.')
K.must('Server duties', 'Validate iss, aud, exp, scope every request. 403 insufficient_scope for step up. Never pass tokens through. Check Origin on local HTTP.')

T = K.topic(
    slug='ag-mcpauth', topic='ag-mcpauth', step=(2, 'Security, the new spec and skills', 'ag-m2', 'Signing in to remote servers safely, the stateless 2026-07-28 revision, and Agent Skills.', 'Model Context Protocol'),
    title='MCP authorization and security', short='Authorization and security', badge='2.1', minutes=50,
    lead='How remote MCP servers sign users in with OAuth 2.1: discovery with Protected Resource Metadata, client registration with Client ID Metadata Documents, PKCE, the iss check, audience bound tokens, step up scopes, no token passthrough, and the wider risks of tool poisoning, rug pulls and DNS rebinding.',
    desc='MCP authorization, OAuth 2.1, resource server, authorization server, Protected Resource Metadata, RFC 9728, RFC 8414, Client ID Metadata Document, CIMD, Dynamic Client Registration, PKCE, S256, RFC 9207, iss, mix-up attack, RFC 8707, resource indicator, audience, insufficient_scope, step up, token passthrough, confused deputy, tool poisoning, rug pull, DNS rebinding, Origin header, TypeScript',
    summary='OAuth 2.1 for remote MCP servers, the checks that make it safe, and other MCP risks.',
    keywords=['MCP authorization', 'OAuth 2.1', 'PKCE', 'token audience'],
    recap='<p>Discover, register with a metadata document, sign in with PKCE, check iss, get a token bound to this server, and validate it on every request. Never pass tokens through, and treat every server as a dependency with power.</p>',
    added='2026-12-07')
