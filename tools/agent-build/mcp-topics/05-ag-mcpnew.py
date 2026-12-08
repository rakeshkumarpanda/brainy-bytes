# MCP 2.2: the 2026-07-28 revision. Checked against the official changelog for 2026-07-28 (no protocol sessions and no
# Mcp-Session-Id, no initialize handshake, _meta keys io.modelcontextprotocol/protocolVersion, clientCapabilities,
# clientInfo and serverInfo, server/discover, subscriptions/listen, ping and logging/setLevel removed, tasks moved to the
# io.modelcontextprotocol/tasks extension, Multi Round-Trip Requests with InputRequiredResult, resultType on every
# result, no SSE resumability, Mcp-Method and Mcp-Name headers, ttlMs and cacheScope on list and read results,
# deterministic tools/list order, error codes -32020 to -32022, OpenTelemetry trace context in _meta, Roots, Sampling,
# Logging, HTTP+SSE and Dynamic Client Registration deprecated, a twelve month deprecation window), the Multi Round-Trip
# Requests page (inputRequests map, inputResponses, requestState is attacker controlled and must be integrity protected,
# a new JSON-RPC id on retry), and the MCP blog post on the SDK betas (Python and TypeScript v2 serve both revisions).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, flow, lab

chapter('ag-mcpnew')
K = Kit()

K.code('mrtr', r'''
# Multi Round-Trip Request: the server asks for input by returning a result, then the client retries.
import hmac, hashlib, json

SECRET = b"server-only-key"      # demo only: real servers load this from a secret store

def sign(state):
    body = json.dumps(state, sort_keys=True)
    return body + "." + hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()[:16]

def unsign(token):
    body, tag = token.rsplit(".", 1)
    if hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()[:16] != tag:
        raise ValueError("requestState was changed")
    return json.loads(body)

def delete_files(params):
    answers = params.get("inputResponses", {})
    if "confirm" not in answers:
        return {"resultType": "input_required",
                "inputRequests": {"confirm": {"method": "elicitation/create", "params": {"message": "Delete 3 files?"}}},
                "requestState": sign({"files": 3, "user": "asha"})}
    state = unsign(params["requestState"])
    if answers["confirm"]["action"] != "accept":
        return {"resultType": "complete", "content": "nothing deleted"}
    return {"resultType": "complete", "content": str(state["files"]) + " files deleted for " + state["user"]}

first = delete_files({"id": 1})
print(first["resultType"], "->", first["inputRequests"]["confirm"]["params"]["message"])
retry = {"id": 2, "inputResponses": {"confirm": {"action": "accept"}}, "requestState": first["requestState"]}
print(delete_files(retry))
tampered = first["requestState"].replace('"files": 3', '"files": 300')
try:
    delete_files({"id": 3, "inputResponses": {"confirm": {"action": "accept"}}, "requestState": tampered})
except ValueError as e:
    print("rejected:", e)
''')

K.code('cache', r'''
# ttlMs: a client may reuse a tools/list result until it goes stale, instead of asking again and again.
TTL_MS = 60_000                 # the server said: fresh for 60 seconds
fetched_at = None
fetches = 0

def tools_list(now_ms):
    global fetched_at, fetches
    if fetched_at is None or now_ms - fetched_at >= TTL_MS:
        fetches += 1
        fetched_at = now_ms
        return "fetched from server"
    return "from cache, " + str((TTL_MS - (now_ms - fetched_at)) // 1000) + " s left"

for t in [0, 5_000, 30_000, 59_000, 61_000, 90_000]:
    print(str(t // 1000).rjust(3), "s:", tools_list(t))
print("server calls:", fetches, "out of 6")
''')

NEW_REQ = '''{
  "jsonrpc": "2.0",
  "id": 7,
  "method": "tools/call",
  "params": {
    "name": "book_status",
    "arguments": { "title": "Malgudi Days" },
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientCapabilities": { "elicitation": {} },
      "io.modelcontextprotocol/clientInfo": { "name": "study-agent", "version": "1.4.0" },
      "traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    }
  }
}'''

TS_VER = r'''
// Every 2026-07-28 request carries its own version and capabilities, so any server copy can answer it alone.
type Meta = { protocolVersion: string; clientCapabilities: { elicitation?: object } };
type Reply = { result?: { resultType: "complete" | "input_required"; text?: string }; error?: { code: number; message: string } };

const SUPPORTED = ["2025-11-25", "2026-07-28"];

function handle(tool: string, meta: Meta): Reply {
  if (!SUPPORTED.includes(meta.protocolVersion)) {
    return { error: { code: -32022, message: `unsupported version, try one of ${SUPPORTED.join(", ")}` } };
  }
  if (tool === "delete_files" && !meta.clientCapabilities.elicitation) {
    return { error: { code: -32021, message: "this tool needs the elicitation capability" } };
  }
  return { result: tool === "delete_files" ? { resultType: "input_required" } : { resultType: "complete", text: "on shelf" } };
}

console.log(JSON.stringify(handle("book_status", { protocolVersion: "2026-07-28", clientCapabilities: {} })));
console.log(JSON.stringify(handle("book_status", { protocolVersion: "2024-11-05", clientCapabilities: {} })));
console.log(JSON.stringify(handle("delete_files", { protocolVersion: "2026-07-28", clientCapabilities: {} })));
console.log(JSON.stringify(handle("delete_files", { protocolVersion: "2026-07-28", clientCapabilities: { elicitation: {} } })));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Why MCP went stateless', f'''
{talk('Until 2025, every MCP connection began with a handshake called initialize, and remote servers handed out a session id. That session lived in the memory of one server copy. Big services run many copies behind a load balancer, so every request from a user had to reach the same copy, and a restart lost every session on it. Revision 2026-07-28, published on 28 July 2026, removed sessions and the handshake. Each request now carries everything the server needs to answer it alone. Any copy can answer any request, restarts are harmless, and MCP servers scale like ordinary web APIs. Play the animation with both revisions and restart a copy in the middle.')}
{wwh('MCP revision 2026-07-28: each request stands alone, with no handshake and no session.',
     'Sessions pinned users to one server copy and were lost on restarts, which made big deployments hard.',
     'Version and capabilities travel in each request’s _meta, server/discover replaces initialize, and servers ask for input by returning input_required results.')}
{scene('the bank token counter', '<p>At an old bank branch, one clerk would start your work and you had to wait for that same clerk to finish it. If they went on a break, you started again. Modern branches give you a slip with everything written on it, so any free counter can finish your work. Stateless MCP gives every request that slip.</p>')}
{viz('agmcpnew')}
''', kw=['2026-07-28', 'stateless', 'sessions removed', 'Mcp-Session-Id', 'initialize', 'load balancer', 'replicas'])

K.lesson('meta', 'What each request carries', f'''
{talk('Without a handshake, the client puts its protocol version, its capabilities and its name into a field called underscore meta in every request. Servers name themselves in each result the same way. A client may first call server discover to learn which versions and features the server supports, but it does not have to. If the server does not support the version, it returns the error UnsupportedProtocolVersion, now code minus 32022. Underscore meta can also carry OpenTelemetry trace context, so one trace can follow a request from the agent through the MCP server.')}
{local('a 2026-07-28 tools/call request', NEW_REQ, {9: 'The protocol version, in every request.', 10: 'What this client can do, such as answer elicitation questions.', 11: 'Who is calling. Useful in server logs.', 12: 'OpenTelemetry trace context, so traces join up across systems.'}, lang='json', how='Real SDKs fill in _meta for you. This shows what travels on the wire.')}
{tsrun('per_request_meta', TS_VER, {2: 'Version and capabilities arrive with the request.', 3: 'A JSON-RPC reply holds a result or an error, never both.', 9: 'Unknown version: -32022 UnsupportedProtocolVersion, with the versions this server knows.', 12: 'A tool that needs a missing client capability: -32021.', 14: 'The confirmation itself comes back as input_required.'})}
''', kw=['_meta', 'protocolVersion', 'clientCapabilities', 'server/discover', '-32022', '-32021', 'traceparent'])

K.lesson('mrtr', 'Asking the user without a session', f'''
{talk('Sometimes a tool needs something from the user in the middle of a call, such as a yes before deleting files. Older revisions let the server send its own request back to the client while the call was open, which needed a live connection to that one server copy. The new Multi Round-Trip Request pattern turns this around. The server returns a result with resultType input required, a map of questions, and an opaque requestState. The client asks the user, then retries the original call with a new id, the answers and the same requestState. Because requestState passes through the client, the server must protect it with a signature, as this program does with HMAC, and reject it if it was changed.')}
{run('mrtr')}
{flow([
    ['Client', 'tools/call (id 1)', 'The tool name and arguments'],
    ['Server', 'result, resultType input_required', 'inputRequests (keyed questions such as elicitation/create) and requestState'],
    ['Client', '(asks the user)', 'Nothing on the wire. The first request is finished.'],
    ['Client', 'tools/call (id 2)', 'Same arguments plus inputResponses and the exact requestState'],
    ['Server', 'result, resultType complete', 'The real answer. Any server copy can handle this retry.']])}
{note('requestState is attacker controlled input. Sign or encrypt it, include the user and a short expiry inside it, and verify every field on the retry.', 'warn')}
''', kw=['Multi Round-Trip Request', 'MRTR', 'input_required', 'inputRequests', 'inputResponses', 'requestState', 'HMAC', 'elicitation'])

K.lesson('more', 'The other changes', f'''
{talk('A few more changes complete the picture. List and read results now include ttlMs, a freshness hint in milliseconds, and cacheScope, which says whether shared caches may keep the result. Clients reuse a fresh tools list instead of asking again, and servers should list tools in a fixed order so model prompt caches stay warm. Change notifications move to one long lived stream called subscriptions listen. Ping and the logging level method are gone. Long running work moves to an official tasks extension. And several older features are deprecated: Roots, Sampling, Logging, the old HTTP with SSE transport and Dynamic Client Registration. Deprecated features keep working for at least twelve months, so there is time to move.')}
{run('cache')}
{table(['Change', 'What to do'], [
    ['ttlMs and cacheScope on list and read results', 'Cache tools/list until it goes stale'],
    ['Deterministic tools/list order', 'Sort tools so prompt caches keep hitting'],
    ['subscriptions/listen replaces the GET stream and resources/subscribe', 'Opt in to the notifications you need'],
    ['ping and logging/setLevel removed', 'Log level goes in _meta per request, logs to stderr or OpenTelemetry'],
    ['Tasks moved to io.modelcontextprotocol/tasks', 'Poll with tasks/get, send input with tasks/update'],
    ['Resource not found is now -32602', 'Update error handling'],
    ['Roots, Sampling, Logging, HTTP+SSE, DCR deprecated', 'Pass folders as arguments, call model APIs directly, use Streamable HTTP and CIMD']])}
''', kw=['ttlMs', 'cacheScope', 'subscriptions/listen', 'tasks extension', 'deprecated', 'twelve months'])

K.lesson('migrate', 'Moving an old server to the new revision', f'''
{talk('You rarely change the protocol code yourself. The Python and TypeScript SDK version 2 releases speak the new revision and still accept older clients that send initialize. Your work is in the parts that relied on sessions. If a tool kept per session state, such as a shopping cart, return an explicit handle, like a cart id, and pass it back as an ordinary tool argument. Replace server initiated questions with input required results. Make every tool safe to retry. Then test with clients on both revisions before you remove old code.')}
{steps('Migration checklist', [
    'Upgrade to an SDK that serves 2026-07-28 (Python mcp 2.x, TypeScript @modelcontextprotocol/server 2.x).',
    'Find any state kept per session. Move it into explicit handles passed as tool arguments, or into your database.',
    'Replace server initiated elicitation, sampling and roots with input_required results.',
    'Sign requestState and check user, expiry and request on every retry.',
    'Make write tools idempotent, because broken streams are re-sent, not resumed.',
    'Add ttlMs to list results and sort tools/list.',
    'Remove the need for sticky sessions at the load balancer, then test old and new clients.'])}
{see('agents', 'ag-mcpclient', 'Clients and transports', 'Why broken streams are re-sent and tools must be idempotent.')}
''', kw=['migration', 'SDK v2', 'explicit handles', 'sticky sessions', 'backward compatible'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the new revision removed sessions so servers scale. A student can read a request’s underscore meta and the input required flow. A professional migrates servers, signs requestState and uses caching hints. An expert designs servers with no hidden state at all, plans deprecations, and follows the spec process through new proposals.')}
{ladder(
    '<p>2026-07-28 removed sessions and the handshake, so any server copy can answer.</p>',
    '<p>_meta in every request, server/discover, input_required, resultType.</p>',
    '<p>Migrates servers, signs requestState, uses ttlMs, idempotent tools.</p>',
    '<p>No hidden state anywhere, plans deprecations, reads and writes spec proposals.</p>')}
{grow('Know what changed.', 'Read the new messages.', 'Migrate a server.')}
{lab('Read the changelog yourself', 'Open the MCP specification site and read the Key Changes page for revision 2026-07-28. For each major change, write one sentence saying which problem it solves. Then open the deprecated features page and note the earliest date each deprecated feature could be removed.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Stateless</b>: no initialize, no Mcp-Session-Id. Version, capabilities and client info travel in each request’s _meta.',
    '<b>Discovery</b>: server/discover is optional up front. Unsupported versions get -32022.',
    '<b>MRTR</b>: servers return input_required with inputRequests and requestState. Clients retry with a new id and inputResponses.',
    '<b>Other</b>: resultType everywhere, ttlMs and cacheScope, subscriptions/listen, tasks extension, Mcp-Method and Mcp-Name headers.',
    '<b>Deprecated</b>: Roots, Sampling, Logging, HTTP+SSE, Dynamic Client Registration. At least twelve months notice.'],
    'MCP 2.3: Agent Skills, packaged know how that agents load on demand.')}
{files('Two tasks: check a signed requestState, and decide when a cached list is stale.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What did revision 2026-07-28 remove?', ['Tools', 'Sessions and the initialize handshake', 'JSON', 'Servers'], 1, 'Stateless.', 'No Mcp-Session-Id.')
K.quiz('e', 'Why was that helpful?', ['Prettier logs', 'Any server copy can answer any request, so scaling and restarts are easy', 'Smaller models', 'Fewer tools'], 1, 'No sticky sessions.', 'Like ordinary web APIs.')
K.quiz('e', 'Where does the protocol version travel now?', ['In the URL', 'In each request’s _meta', 'In a cookie', 'Nowhere'], 1, 'Per request.', 'io.modelcontextprotocol/protocolVersion.')
K.quiz('e', 'Which method can a client call first to learn what a server supports?', ['server/discover', 'ping', 'initialize', 'hello'], 0, 'Discover.', 'Optional, replaces the handshake.')
K.quiz('m', 'A tool needs the user’s yes. In 2026-07-28 the server', ['Sends its own request on an open connection', 'Returns resultType input_required with inputRequests', 'Guesses yes', 'Crashes'], 1, 'MRTR.', 'The client retries with inputResponses.')
K.quiz('m', 'On the retry, the JSON-RPC id must be', ['The same', 'Different', 'Zero', 'Missing'], 1, 'New request.', 'They are independent requests.')
K.quiz('m', 'Why must requestState be signed?', ['For speed', 'It passes through the client, which could change it', 'It is required by HTTP', 'To make it shorter'], 1, 'Attacker controlled.', 'HMAC or AEAD, plus user and expiry.')
K.quiz('m', 'What does ttlMs on a tools/list result tell the client?', ['The tool’s speed', 'How long the list can be cached', 'The token expiry', 'The price'], 1, 'Freshness.', 'Fewer repeated calls.')
K.quiz('h', 'A server kept a cart per session. How should it work in 2026-07-28?', ['Keep sessions secretly', 'Return a cart id handle and accept it as a tool argument', 'Drop carts', 'Use cookies'], 1, 'Explicit handles.', 'State becomes visible and portable.')
K.quiz('h', 'How long do deprecated features keep working at least?', ['One week', 'Twelve months', 'Forever', 'They stop at once'], 1, 'Lifecycle policy.', 'Time to migrate.')
K.quiz('x', 'Interview: your MCP server runs 6 copies with sticky sessions and loses users on every deploy. Plan?', ['Add more memory', 'Upgrade the SDK to serve 2026-07-28, move session state into explicit handles or the database, switch questions to input_required with signed requestState, make tools idempotent, then drop sticky routing', 'Deploy less often', 'Use one big server'], 1, 'Stateless design.', 'Then deploys and autoscaling stop hurting users.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'With 3 replicas and round robin routing, which replica gets request number 7? (Replicas 1 to 3, request 1 goes to replica 1.)', '1', 'Remainder.', ['(7 &minus; 1) mod 3 = 0.', 'Add 1.', eq('Replica 1')], check=1)
K.calc('e', 'A user confirms once. How many tools/call requests does an MRTR flow send in total?', '2', 'First call and retry.', ['Call 1: input_required.', 'Call 2: complete.', eq('2')], check=2)
K.calc('m', 'ttlMs is 60,000. A client needs the tool list every 5 seconds for 10 minutes. How many server fetches?', '10', 'One per minute.', ['10 minutes.', 'Fresh for 1 minute.', eq('10 fetches')], check=10)
K.calc('m', 'Without caching, how many fetches would that be?', '120', 'Divide.', ['600 s / 5 s.', 'Every time.', eq('120')], check=120)
K.calc('h', 'With sticky sessions, one of 4 replicas restarts. If users are spread evenly over 2,000 users, how many lose their session?', '500', 'One quarter.', ['2,000 / 4.', 'Their sessions lived there.', eq('500 users')], check=500)
K.calc('h', 'A deprecated feature was deprecated on 28 July 2026. With a twelve month minimum window, in what year is the earliest removal?', '2027', 'Add one year.', ['28 July 2026.', '+ 12 months.', eq('28 July 2027')], check=2027)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('verify', 'm', 'Check a signed requestState',
         '<p>Write <code>verify(state, secret, user, now)</code>. state is a string "BODY.TAG" where BODY is JSON with "user" and "exp" and TAG is the first 16 hex characters of HMAC SHA 256 of BODY with secret (bytes). Return the dict if the tag matches, the user matches and exp is greater than now. Otherwise return one of "bad tag", "wrong user" or "expired", checked in that order.</p>',
         '''
import hmac, hashlib, json

def verify(state, secret, user, now):
    # your code here
    pass
''', [('verify(\'{"exp": 100, "user": "asha"}.\' + hmac.new(b"k", b\'{"exp": 100, "user": "asha"}\', hashlib.sha256).hexdigest()[:16], b"k", "asha", 50)', {'exp': 100, 'user': 'asha'}),
      ('verify(\'{"exp": 100, "user": "asha"}.0000000000000000\', b"k", "asha", 50)', 'bad tag'),
      ('verify(\'{"exp": 100, "user": "asha"}.\' + hmac.new(b"k", b\'{"exp": 100, "user": "asha"}\', hashlib.sha256).hexdigest()[:16], b"k", "ravi", 50)', 'wrong user'),
      ('verify(\'{"exp": 100, "user": "asha"}.\' + hmac.new(b"k", b\'{"exp": 100, "user": "asha"}\', hashlib.sha256).hexdigest()[:16], b"k", "asha", 100)', 'expired')],
         '''
import hmac, hashlib, json

def verify(state, secret, user, now):
    body, tag = state.rsplit(".", 1)
    good = hmac.new(secret, body.encode(), hashlib.sha256).hexdigest()[:16]
    if not hmac.compare_digest(good, tag):
        return "bad tag"
    data = json.loads(body)
    if data["user"] != user:
        return "wrong user"
    if data["exp"] <= now:
        return "expired"
    return data
''', 'Split on the last dot, recompute the tag, compare with hmac.compare_digest.', '<p>These are the checks the MCP spec asks servers to make on every retry.</p>')
K.assign('stale', 'e', 'Is the cached list stale?',
         '<p>Write <code>fetches(times, ttl)</code>. times is a sorted list of moments (in ms) when the client needs the tool list. The first need always fetches. Later needs fetch again only if at least ttl ms have passed since the last fetch. Return how many fetches happen.</p>',
         '''
def fetches(times, ttl):
    # your code here
    pass
''', [('fetches([0, 5000, 30000, 59000, 61000, 90000], 60000)', 2), ('fetches([], 1000)', 0), ('fetches([0, 10, 20], 10)', 3)],
         '''
def fetches(times, ttl):
    count, last = 0, None
    for t in times:
        if last is None or t - last >= ttl:
            count += 1
            last = t
    return count
''', 'Remember when you last fetched.', '<p>Caching lists with ttlMs saves calls and keeps prompts stable.</p>')

K.must('Stateless', '2026-07-28 (28 Jul 2026): no initialize handshake, no Mcp-Session-Id. Any server copy can answer any request.')
K.must('_meta', 'Each request carries io.modelcontextprotocol/protocolVersion, clientCapabilities, clientInfo. server/discover is optional. Bad version: -32022.')
K.must('MRTR', 'Server returns resultType input_required with inputRequests and requestState. Client retries with a new id, inputResponses and the same requestState. Sign requestState.')
K.must('Other changes', 'resultType on all results, ttlMs and cacheScope, subscriptions/listen, tasks extension, Mcp-Method and Mcp-Name headers, no stream resuming.')
K.must('Deprecated', 'Roots, Sampling, Logging, HTTP+SSE, Dynamic Client Registration. At least twelve months before removal.')

T = K.topic(
    slug='ag-mcpnew', topic='ag-mcpnew', step=(2, 'Security, the new spec and skills', 'ag-m2', 'Signing in to remote servers safely, the stateless 2026-07-28 revision, and Agent Skills.', 'Model Context Protocol'),
    title='Stateless MCP: the 2026-07-28 revision', short='The stateless revision', badge='2.2', minutes=45,
    lead='What changed in MCP revision 2026-07-28 and why: no sessions or handshake, per request _meta, server/discover, Multi Round-Trip Requests with signed requestState, caching hints, subscriptions, the tasks extension, deprecations, and how to migrate a server.',
    desc='MCP 2026-07-28, stateless, sessions removed, Mcp-Session-Id, initialize, _meta, protocolVersion, clientCapabilities, server/discover, Multi Round-Trip Requests, MRTR, input_required, inputRequests, inputResponses, requestState, HMAC, resultType, ttlMs, cacheScope, subscriptions/listen, tasks extension, deprecated, migration, TypeScript',
    summary='The stateless MCP revision, its new request flow, and how to migrate.',
    keywords=['2026-07-28', 'stateless MCP', 'input_required', 'migration'],
    recap='<p>Every request now stands alone. Servers ask for input by returning input_required, protect requestState with a signature, publish caching hints, and keep no hidden session state.</p>',
    added='2026-12-07')
