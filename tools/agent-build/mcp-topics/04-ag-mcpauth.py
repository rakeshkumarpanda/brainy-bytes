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
{talk('A local stdio server runs as you, on your computer, so it simply uses your files and keys. A remote server is different. It is shared, it sits on the internet, and it acts on real accounts: your calendar, your company’s tickets, your library loans. It must know who is calling and what they may do. MCP uses OAuth 2.1, the same standard behind every “Sign in with” button. The MCP server is a resource server: it accepts access tokens. A separate authorization server signs you in and issues those tokens. Your password never reaches the agent or the MCP server.')}
{wwh('OAuth 2.1 sign in for remote MCP servers: the client gets a short lived, limited token on your behalf.',
     'Remote servers act on real accounts. They must know who is calling, and the agent must never hold your password.',
     'Discover the authorization server, register the client, sign in with PKCE, check iss, get a token bound to this server, send it on every request.')}
{scene('the hotel key card', '<p>At a hotel you show your ID once at the front desk. The desk gives you a key card that opens only your room, only until checkout. You never hand your passport to the room door. The front desk is the authorization server, the key card is the access token, and the door is the MCP server, which only checks the card.</p>')}
{viz('agmcpauth')}
''', kw=['authorization', 'OAuth 2.1', 'resource server', 'authorization server', 'access token', 'remote MCP'])

K.lesson('discover', 'Discovery and registration', f'''
{talk('The client does not need to be told where to sign in. It finds out. First it calls the server and gets 401 with a link to the server’s Protected Resource Metadata, a small JSON file defined in RFC 9728. That file names the authorization server and the scopes. Then the client reads the authorization server’s own metadata to find its endpoints. Next the client must be known to the authorization server. The preferred way since 2025-11-25 is a Client ID Metadata Document: the client id is simply an HTTPS URL, and the authorization server fetches the client’s details from it. Revision 2026-07-28 deprecates the older Dynamic Client Registration in its favour.')}
{local('/.well-known/oauth-protected-resource', PRM, {2: 'This server’s own identifier. Tokens must be issued for exactly this.', 3: 'Where to sign in.', 4: 'What can be asked for. Request only what the task needs.'}, lang='json', how='The MCP server publishes this file. The client fetches it after the first 401.')}
{local('client.json (a Client ID Metadata Document)', CIMD, {2: 'The client id is the URL of this very document.', 4: 'Where the browser may return after sign in. A local loopback address for desktop apps.', 7: 'A public client with no secret, so PKCE protects the code.'}, lang='json', how='The client app hosts this file at its client id URL. The authorization server fetches it during sign in.')}
{table(['Registration method', 'How it works', 'Status'], [
    ['Client ID Metadata Document', 'client_id is an HTTPS URL to a JSON document', 'Recommended'],
    ['Pre-registration', 'An admin creates the client id ahead of time', 'Fine inside one organisation'],
    ['Dynamic Client Registration', 'The client POSTs to /register to get an id', 'Deprecated in 2026-07-28, kept for older servers']])}
''', kw=['Protected Resource Metadata', 'RFC 9728', 'RFC 8414', 'Client ID Metadata Document', 'CIMD', 'Dynamic Client Registration', 'DCR deprecated'])

K.lesson('pkce', 'PKCE, iss and the audience', f'''
{talk('Three checks make the flow safe. PKCE, short for Proof Key for Code Exchange, stops a stolen code from being useful. The client makes a random secret called the verifier, sends only its SHA 256 hash at sign in, and reveals the verifier only when it swaps the code for a token. The iss check, from RFC 9207 and required of MCP clients since 2026-07-28, stops mix up attacks: the client confirms the code came from the authorization server it started with. Finally the resource parameter, from RFC 8707, binds the token to one MCP server as its audience, and the server rejects any token made for someone else.')}
{run('pkce')}
{tsrun('iss_and_audience', TS_ISS, {2: 'What the browser brings back after sign in.', 6: 'The state value must match what the client sent.', 7: 'iss must match the issuer the client recorded at discovery.', 12: 'The server accepts only tokens whose audience is itself.', 17: 'A different issuer: the client throws the code away.'})}
{flow([
    ['Client', 'GET /authorize', 'code_challenge (S256), state, resource, scope, client_id'],
    ['Authorization server', 'redirect', 'code, state, iss'],
    ['Client', 'POST /token', 'code, code_verifier, resource, client_id'],
    ['Authorization server', 'token response', 'access_token (audience = the MCP server), expires_in, refresh_token'],
    ['Client', 'POST /mcp', 'Authorization: Bearer access_token on every request']])}
''', kw=['PKCE', 'S256', 'code verifier', 'RFC 9207', 'iss', 'mix-up attack', 'RFC 8707', 'resource indicator', 'audience'])

K.lesson('server', 'What the server checks', f'''
{talk('On every request, the MCP server validates the token: the right issuer, the right audience, not expired, and the scope needed for this tool. If the scope is missing, it answers 403 with insufficient scope, and the client can ask the user to approve more. This is called step up: start with read only access and ask for more only when a task needs it. One rule surprises people: an MCP server must never pass the token it received on to another API. If it needs to call another service, it gets its own token for that service. Passing tokens through would let anyone who steals one reach every service behind it.')}
{run('tokencheck')}
{table(['Rule', 'Why'], [
    ['Validate iss, aud, exp and scope on every request', 'A token for another service must not work here'],
    ['Never pass the client’s token through to other APIs', 'Stops the confused deputy problem and token theft spreading'],
    ['Ask for small scopes first, step up with 403 insufficient_scope', 'Least privilege, the user sees each new power'],
    ['Short lived access tokens, refresh tokens for renewal', 'A stolen token expires quickly'],
    ['HTTPS everywhere except localhost', 'Tokens must never travel in plain text']])}
''', kw=['token validation', 'insufficient_scope', 'step up', 'token passthrough', 'confused deputy', 'least privilege'])

K.lesson('threats', 'Other MCP security risks', f'''
{talk('Sign in is only part of the story. A server’s tool descriptions and results go straight into your model’s context, so a malicious or hacked server can hide instructions in them. This is called tool poisoning. A server can also change its tool definitions after you approved them, sometimes called a rug pull. Local HTTP servers have their own risk: a web page in your browser can try to reach a server on your computer through DNS rebinding, so local servers must check the Origin header and listen only on 127.0.0.1. The defences are the same habits as for any software supply chain: install servers only from sources you trust, pin versions, review tool definitions, and keep the host asking you before risky actions.')}
{table(['Risk', 'What happens', 'Defence'], [
    ['Tool poisoning', 'Hidden instructions in a tool description', 'Trusted servers only, review definitions, show them to users'],
    ['Rug pull', 'Definitions change after approval', 'Pin versions, alert when definitions change'],
    ['Injection in results', 'A fetched page or ticket contains instructions', 'Treat results as data, confirm risky actions'],
    ['Over broad tokens', 'One token can do everything', 'Small scopes, step up, short expiry'],
    ['DNS rebinding', 'A web page reaches a local HTTP server', 'Check Origin, bind to 127.0.0.1, require auth'],
    ['Local server compromise', 'A one line install command runs anything', 'Read the command, sandbox, least privilege']])}
{see('ai-security', 'as-agent', 'Agent and tool security', 'The AI Security subject covers excessive agency and agent threats in depth.')}
''', kw=['tool poisoning', 'rug pull', 'prompt injection', 'DNS rebinding', 'Origin header', 'supply chain'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows remote servers use OAuth and that the agent never sees the password. A student can follow each step of the flow. A professional configures scopes, validates tokens and avoids passthrough. An expert reviews third party servers, designs step up permissions and threat models the whole agent, including poisoned tools and injected results.')}
{ladder(
    '<p>Remote servers use sign in, not passwords in the agent.</p>',
    '<p>Discovery, registration, PKCE, iss check, audience bound tokens.</p>',
    '<p>Validates tokens, small scopes with step up, no passthrough, HTTPS.</p>',
    '<p>Threat models tool poisoning, rug pulls and injection, reviews servers.</p>')}
{grow('Know why sign in matters.', 'Follow the flow.', 'Secure a server.')}
{lab('Read real metadata', 'Pick a public service you use that offers an MCP server. Open its <code>/.well-known/oauth-protected-resource</code> URL in your browser, if it publishes one, and find the authorization server. Then open that server’s <code>/.well-known/oauth-authorization-server</code> or <code>/.well-known/openid-configuration</code> and find the authorize and token endpoints and <code>code_challenge_methods_supported</code>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
