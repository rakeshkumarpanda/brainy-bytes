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
<h3>The clerk with your file</h3>
<p>In an old bank branch it worked like this. You go to counter 3, to Mr Lopez. You want to open an account. He asks a hundred questions, and notes everything down on a sheet of paper which he puts next to him. &ldquo;Bring me the proof of address as well.&rdquo; You come back an hour later. Mr Lopez is at lunch. At counter 1 Mrs Silva is free. &ldquo;Can you go on with it?&rdquo; &ldquo;I am sorry, I do not know where he has your papers.&rdquo; You wait. Or you begin again from the beginning.</p>
<p>Today there are branches in which you are given a folder. In it is everything that has been written down so far. You take it with you, and at whichever counter is free, you put it on the table. Mrs Silva opens it, sees what has been done and what is missing, and continues. If Mr Lopez falls ill, nothing is lost. If there are many people, a fourth counter is opened, and it can help straight away.</p>
<p>The clerks did not become better. The memory only moved: from the counter into the folder.</p>
<h3>The same with servers</h3>
<p>A service on the internet that many people use does not run on one computer but on several identical copies. In front of them is a distributor, the load balancer, which sends each request to a free copy.</p>
<p>Until 2025 every MCP connection began with a greeting, the handshake. The server remembered, &ldquo;Session 88: this is Asha&rsquo;s app, it speaks this version.&rdquo; This memory was in one of the copies. So all the further requests from Asha had to go to exactly this copy. If it was restarted, the memory was gone.</p>
<p>On 28 July 2026 a new version of MCP appeared which removes both, the greeting and the session. Each request brings its folder along. This is called stateless, &ldquo;without a state&rdquo;, and means that the server does not have to remember anything between two requests.</p>
{wwh('MCP revision 2026-07-28: each request stands alone, with no handshake and no session.',
     'Sessions pinned users to one server copy and were lost on restarts, which made big deployments hard.',
     'Version and capabilities travel in each request’s _meta, server/discover replaces initialize, and servers ask for input by returning input_required results.')}
{scene('the bank token counter', '<p>At an old bank branch, one clerk would start your work and you had to wait for that same clerk to finish it. If they went on a break, you started again. Modern branches give you a slip with everything written on it, so any free counter can finish your work. Stateless MCP gives every request that slip.</p>')}
{viz('agmcpnew')}
<h3>Pull out the plug</h3>
<p>In the animation you see three copies of a server. First play the new version. Three calls go to three different copies, and each can answer.</p>
<p>Now take the second suggestion: the old version, and after the first call copy 1 is restarted. Watch what happens to the second call. It has to go to copy 1, since the session is there. But copy 1 has just woken up and knows nothing. &ldquo;Session unknown.&rdquo;</p>
<p>Then the third: the new version, the same restart. Nothing. Nobody noticed it. And think about how often copies are restarted in reality. With each new version of the software, with each fault, and in the cloud often simply because at night fewer are needed. It is not the exception. It happens several times a day.</p>
<h3>What a restart costs, in numbers</h3>
<p>Let us work out how much the old way cost. A server runs in three copies, and at the moment 300 people are connected, about 100 at each. In the evening a new version is put online. This is done one copy after another so that there is always something running.</p>
<p>Copy 1 goes off. The 100 people whose session was there get &ldquo;Session unknown&rdquo; and have to begin again. Some of them land at copy 2, others at copy 3. Then copy 2 goes off. Now those who had just fled there are affected again, together with the original ones. Then copy 3.</p>
<p>In the end nobody has got through without an interruption, and some were hit twice. This happened with a planned update, without any fault at all. If a team puts something new online five times a day, it happens five times a day.</p>
<p>In the new way the same evening looks like this. Copy 1 goes off, the distributor sends the requests to 2 and 3. Then 2, then 3. 300 people, no interruption. And if at six in the evening there are twice as many, a fourth copy is started, and it takes on a quarter of the work from the first second on. In the old way it would have stood around idly, since all the sessions were already with the other three.</p>
''', kw=['2026-07-28', 'stateless', 'sessions removed', 'Mcp-Session-Id', 'initialize', 'load balancer', 'replicas'])

K.lesson('meta', 'What each request carries', f'''
<h3>What belongs on the envelope</h3>
<p>If there is no greeting any more, each letter has to say for itself what was said in the greeting. Imagine that you are writing to a large company in which a different person opens your letter each time. You would write at the top each time: who you are, in which language you would like the answer, and whether you can be reached by telephone.</p>
{local('a 2026-07-28 tools/call request', NEW_REQ, {9: 'The protocol version, in every request.', 10: 'What this client can do, such as answer elicitation questions.', 11: 'Who is calling. Useful in server logs.', 12: 'OpenTelemetry trace context, so traces join up across systems.'}, lang='json', how='Real SDKs fill in _meta for you. This shows what travels on the wire.')}
<h3>Four details in _meta</h3>
<p>The place for this is called _meta. The version: &ldquo;I speak the edition of July 2026.&rdquo; The abilities: &ldquo;I can ask my user a question if you need that.&rdquo; The name of the app, useful for the log. And a trace number.</p>
<p>This last one is a small gift for everybody who has to look for faults. When an agent calls a server, and this one calls a database, then there are three logs on three computers. If the same number is written in all three, you can put them together: at 14:03:07 the agent asked, at 14:03:08 the server went to the database, and there it was hanging for six seconds. Without this number you compare times and guess.</p>
<p>You do not have to write any of this yourself. The packages do it. But if you see it in a log, you will know what it is.</p>
{tsrun('per_request_meta', TS_VER, {2: 'Version and capabilities arrive with the request.', 3: 'A JSON-RPC reply holds a result or an error, never both.', 9: 'Unknown version: -32022 UnsupportedProtocolVersion, with the versions this server knows.', 12: 'A tool that needs a missing client capability: -32021.', 14: 'The confirmation itself comes back as input_required.'})}
<h3>What if we do not understand each other</h3>
<p>The small program shows two cases of misunderstanding. The first: the client speaks a version that the server does not know. It does not simply try it and see. It says, &ldquo;I do not know this version. I can do these,&rdquo; with the number -32022. The client can then choose one of them. The second: a tool needs a question to the user, but the client has said that it cannot ask any. Then it is said clearly as well: -32021.</p>
<p>There is an additional call, server/discover, with which a client can ask beforehand, &ldquo;Which versions do you speak, what can you do?&rdquo; It may do so. It does not have to. The difference from the old greeting is that nothing hangs on it. If you leave it out, everything works all the same.</p>
''', kw=['_meta', 'protocolVersion', 'clientCapabilities', 'server/discover', '-32022', '-32021', 'traceparent'])

K.lesson('mrtr', 'Asking the user without a session', f'''
<h3>&ldquo;I need another signature&rdquo;</h3>
<p>You have handed in an application. After an hour a clerk calls: &ldquo;Are you sure that you want to delete all three entries? I need a yes.&rdquo; In the old bank he kept the line open and the file in front of him, and while you were thinking about it he could not do anything else. If you put him on hold for ten minutes and he went home in the meantime, everything was lost.</p>
<p>The new way: he sends you your folder back, with a note on it. &ldquo;For this we need a yes or no. Please hand everything in again.&rdquo; You think about it, for as long as you like. Then you go to any counter with the folder and the answer.</p>
<h3>How this looks in MCP</h3>
<p>The tool is called: &ldquo;Delete these three files.&rdquo; The server does not answer with a result but with input_required, &ldquo;I need something,&rdquo; together with the question. Additionally it gives a small packet, called requestState, in which it says what it had already worked out. With this the first request is finished. Nobody is waiting.</p>
<p>The app asks you. You say yes. The app sends the original request again, this time with the answer and with the packet. Any copy of the server can deal with it.</p>
{run('mrtr')}
<h3>The third line of the output</h3>
<p>&ldquo;input_required -> Delete 3 files?&rdquo; and then &ldquo;3 files deleted for asha&rdquo;. So far it is as expected. Then comes the third line: &ldquo;rejected: requestState was changed&rdquo;.</p>
<p>What happened there? The packet travels through the client. So it is in somebody else&rsquo;s hands for a while. If it says in it, &ldquo;delete 3 files, for asha&rdquo;, a dishonest client could turn it into, &ldquo;delete 300 files, for the boss&rdquo;. This is why the server puts a seal on the packet before it gives it away. This is done with HMAC: from the content and a secret that only the server knows, a kind of fingerprint is calculated. If somebody changes even one letter, the fingerprint no longer fits.</p>
<p>It is like a doctor&rsquo;s note that you carry to the pharmacy yourself. You could change &ldquo;10 tablets&rdquo; to &ldquo;100&rdquo;. So there is a stamp and a signature over it.</p>
{flow([
    ['Client', 'tools/call (id 1)', 'The tool name and arguments'],
    ['Server', 'result, resultType input_required', 'inputRequests (keyed questions such as elicitation/create) and requestState'],
    ['Client', '(asks the user)', 'Nothing on the wire. The first request is finished.'],
    ['Client', 'tools/call (id 2)', 'Same arguments plus inputResponses and the exact requestState'],
    ['Server', 'result, resultType complete', 'The real answer. Any server copy can handle this retry.']])}
<h3>What else belongs in the packet</h3>
<p>The seal proves that the server wrote it. It does not prove that it is still good. So the packet should also contain who it is for, and until when. Otherwise somebody could take a yes from last week and hand it in again today. In the bank it says on such notes, &ldquo;Valid only for this transaction, today.&rdquo; This sentence has a reason.</p>
{note('requestState is attacker controlled input. Sign or encrypt it, include the user and a short expiry inside it, and verify every field on the retry.', 'warn')}
''', kw=['Multi Round-Trip Request', 'MRTR', 'input_required', 'inputRequests', 'inputResponses', 'requestState', 'HMAC', 'elicitation'])

K.lesson('more', 'The other changes', f'''
<h3>The notice with the opening hours</h3>
<p>Before each visit you could call the swimming pool: &ldquo;Are you open today?&rdquo; Or there is a note on the fridge: &ldquo;Open every day from 8 to 20, valid until the end of August.&rdquo; You do not have to call again until September.</p>
<p>In the new version a server may add such a detail to a list: ttlMs. This is the time in milliseconds for which the answer is good. ttl stands for &ldquo;time to live&rdquo;. And with cacheScope it says whether the note may hang in the shared kitchen or only in your own room. A list of tools that is the same for everybody may be shared. A list that depends on what you are allowed to do may not.</p>
{run('cache')}
<h3>Six questions, two journeys</h3>
<p>Six times the list is needed, over 90 seconds. With 0 seconds it is fetched. With 5, 30 and 59 it comes from the store, and it says how long it is still good: 55, 30, 1. With 61 it has expired and is fetched again. &ldquo;server calls: 2 out of 6&rdquo;. Two thirds of the journeys have been saved, and nobody had to accept old information for longer than a minute.</p>
<p>You should also remember the second recommendation: always send the tools in the same order. This sounds like a matter of beauty. But the list of tools is at the very beginning of what is sent to the model, and the provider&rsquo;s cheap store only works if the beginning is the same down to the letter. A server that shuffles its list makes every single round of its users more expensive without knowing it.</p>
{table(['Change', 'What to do'], [
    ['ttlMs and cacheScope on list and read results', 'Cache tools/list until it goes stale'],
    ['Deterministic tools/list order', 'Sort tools so prompt caches keep hitting'],
    ['subscriptions/listen replaces the GET stream and resources/subscribe', 'Opt in to the notifications you need'],
    ['ping and logging/setLevel removed', 'Log level goes in _meta per request, logs to stderr or OpenTelemetry'],
    ['Tasks moved to io.modelcontextprotocol/tasks', 'Poll with tasks/get, send input with tasks/update'],
    ['Resource not found is now -32602', 'Update error handling'],
    ['Roots, Sampling, Logging, HTTP+SSE, DCR deprecated', 'Pass folders as arguments, call model APIs directly, use Streamable HTTP and CIMD']])}
<h3>How to read a table like this</h3>
<p>Nobody learns such a table by heart. Read it like a list of roadworks. You look for the streets that you use. If you build a server that only offers tools and answers quickly, just two rows concern you: the first and the second. If you use Sampling or Roots, then the last one. The packages deal with nearly all the others.</p>
<p>And note how it was done. Nothing was switched off overnight. What is being dropped keeps on working for at least twelve months. This is good manners, and you should do the same with your own server. Other people&rsquo;s agents depend on it, and they cannot ask you.</p>
<h3>Choosing the right time</h3>
<p>How long should such a note be valid? Think of two mistakes, one on each side.</p>
<p>If it is too short, one second for example, then it saves hardly anything. If it is too long, a week for example, then a new tool only appears after a week, and one that has been removed is still being called.</p>
<p>So ask, &ldquo;How long may somebody have old information without any harm?&rdquo; With a list of tools that changes with each new version, an hour is fine. With the number of free seats on a train it is perhaps five seconds. With a bank balance it is nothing at all.</p>
<p>The saving can be worked out. Suppose that a client needs the list 60 times an hour. With a time of 60 seconds it is fetched at most 60 times, so you have gained nothing. With 5 minutes it is 12 times. With an hour, once. From 60 to 12 is a big step. From 12 to 1 is a small one, and for it you accept old information for an hour. Often the value in the middle is the best one.</p>
<p>It is the same with the notice on the swimming pool. A new one every day would be a nuisance. One for the whole year would be wrong on the first public holiday.</p>
''', kw=['ttlMs', 'cacheScope', 'subscriptions/listen', 'tasks extension', 'deprecated', 'twelve months'])

K.lesson('migrate', 'Moving an old server to the new revision', f'''
<h3>Moving house</h3>
<p>When you move, most of it is done by the removal firm. But there are things that only you can do: clearing out the cellar, handing in the keys, and finding the box in which you have been putting everything for years that did not belong anywhere.</p>
<p>If you have an old server, the package does most of it. You install the new version, it speaks both, and old clients go on working. What is left to you is the cellar: all the places at which your server has relied on remembering.</p>
{steps('Migration checklist', [
    'Upgrade to an SDK that serves 2026-07-28 (Python mcp 2.x, TypeScript @modelcontextprotocol/server 2.x).',
    'Find any state kept per session. Move it into explicit handles passed as tool arguments, or into your database.',
    'Replace server initiated elicitation, sampling and roots with input_required results.',
    'Sign requestState and check user, expiry and request on every retry.',
    'Make write tools idempotent, because broken streams are re-sent, not resumed.',
    'Add ttlMs to list results and sort tools/list.',
    'Remove the need for sticky sessions at the load balancer, then test old and new clients.'])}
<h3>The second step with an example</h3>
<p>Suppose that your server has a shopping basket. add_item(&ldquo;bread&rdquo;), add_item(&ldquo;milk&rdquo;), checkout(). In the old version you kept the basket in the session. Nobody had to say which basket was meant.</p>
<p>In the new one you give the basket a number. create_basket() gives back basket 77. Then add_item(77, &ldquo;bread&rdquo;), add_item(77, &ldquo;milk&rdquo;), checkout(77). The contents are in a database that all the copies can reach. The model carries the number along. It is good at that, since the number is in the minutes.</p>
<p>You will notice that this has made something better which was not even the aim. The user can now have two baskets at the same time. They can go on tomorrow. And if you look into the log, you see at every line which basket it was about. Something that was hidden before is now visible.</p>
<p>But be careful with one thing: the number is not a permission. If I say, &ldquo;basket 78&rdquo;, the server has to check whether this basket belongs to me.</p>
<h3>And the order</h3>
<p>Do the last step last. As long as old clients are still about, leave the fixed assignment at the load balancer switched on. Then look at your log to see how many still come with the old greeting. When it is hardly any, you clear up. It is not elegant to have both for half a year. It is considerate.</p>
{see('agents', 'ag-mcpclient', 'Clients and transports', 'Why broken streams are re-sent and tools must be idempotent.')}
''', kw=['migration', 'SDK v2', 'explicit handles', 'sticky sessions', 'backward compatible'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>2026-07-28 removed sessions and the handshake, so any server copy can answer.</p>',
    '<p>_meta in every request, server/discover, input_required, resultType.</p>',
    '<p>Migrates servers, signs requestState, uses ttlMs, idempotent tools.</p>',
    '<p>No hidden state anywhere, plans deprecations, reads and writes spec proposals.</p>')}
{grow('Know what changed.', 'Read the new messages.', 'Migrate a server.')}
<h3>A second example: the emergency department at a change of shift</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a hospital a patient comes in at 6 in the evening with stomach pains. Dr Lindgren examines him. She has a suspicion, orders a blood test, and thinks, &ldquo;If this value is high, then we do an ultrasound.&rdquo; At 8 her shift ends.</p>
<p>In the first version of this hospital she has all this in her head. If she forgets to tell her colleague, he begins again from the beginning at 8. The patient tells his story for the third time. The blood value arrives, and nobody knows why it was ordered. This was not carelessness. The system had simply put its memory in a place that goes home at 8.</p>
<p>In the second version there is a chart at the foot of the bed. In it is everything: what was found, what was ordered, and also why, &ldquo;if above 60, then ultrasound&rdquo;. The colleague comes, reads for one minute, and carries on. At 11 a third takes over since there was an accident and the second is needed. Nobody notices.</p>
<p>Now a question comes up that only the patient can answer: &ldquo;Are you taking any blood thinners?&rdquo; He is asleep. In the old way somebody would have to stand next to the bed until he wakes up. In the new way a note is put on the chart: &ldquo;Ask before the operation: blood thinners?&rdquo; Whoever is there when he wakes up asks, writes it down, and it goes on.</p>
<p>The chart lies openly at the foot of the bed. A visitor could write something on it. So each entry is signed and has a time. An entry without a signature is not valid. An entry of yesterday, &ldquo;may drink&rdquo;, is not valid today without somebody having looked at it again.</p>
<p>On the wall hangs a list with the telephone numbers of all the wards. At the bottom it says, &ldquo;As of 1 December, valid until the 31st.&rdquo; Nobody calls the switchboard for each number.</p>
<p>And if you ask the older nurses, they will tell you that the changeover was no fun. For the first few weeks there was both, the talk at the change of shift and the chart. Some things were written down twice. Some doctors said that it was a waste of time to write down why. Then came the first night on which three people were ill at the same time and complete strangers had to step in. Since then nobody has complained.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Stateless means that the server may not remember anything.&rdquo; It may remember as much as it likes, in a database, under a number that is mentioned openly. What it no longer does is to remember something in secret about the conversation and to rely on being asked again itself. The hospital has not lost its memory. It has only put it in a place where everybody can find it.</p>
{lab('Read the changelog yourself', 'Open the MCP specification site and read the Key Changes page for revision 2026-07-28. For each major change, write one sentence saying which problem it solves. Then open the deprecated features page and note the earliest date each deprecated feature could be removed.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Think of the last time that you had to tell your story to several people one after another: at a hotline, at an authority, at the doctor&rsquo;s. Write down what should have been in the folder so that the second time would have taken ten seconds. Which parts of it would have needed a signature, so that nobody could change them? And which would have needed a date after which they are no longer valid?</p>
<p>Then go to the animation, take the old version, and find out with how many copies the restart is harmless. There is one answer that surprises many people. Try it with 1.</p>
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
