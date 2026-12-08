# MCP 1.3: clients and transports. Checked against the MCP specification revision 2026-07-28 (transports: stdio with
# newline delimited JSON-RPC on stdin and stdout and logs on stderr, Streamable HTTP with one POST per request, JSON or
# text/event-stream responses, the Mcp-Method and Mcp-Name headers, no SSE resumability so a broken stream means the
# client re-issues the request with a new id, HTTP+SSE deprecated). The Python client (mcp 2.3.0, from mcp import
# Client, StdioServerParameters, client.list_tools, client.call_tool) and the TypeScript client
# (@modelcontextprotocol/client 2.4.0, Client, StdioClientTransport) were run against a real server while writing.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, sdk, setup, lab

chapter('ag-mcpclient')
K = Kit()

K.code('lines', r'''
# stdio framing: one JSON-RPC message per line. A stray print on stdout breaks the reader.
import json

server_stdout = [
    '{"jsonrpc": "2.0", "id": 1, "result": {"tools": [{"name": "book_status"}]}}',
    'DEBUG looking up the book',
    '{"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": "on shelf"}]}}',
]

for line in server_stdout:
    try:
        msg = json.loads(line)
        print("message id", msg["id"], "ok")
    except json.JSONDecodeError:
        print("not JSON, protocol broken by:", repr(line))
''')

K.code('retry', r'''
# Streamable HTTP: a broken stream loses the request. Re-send it with a new id, but the same idempotency key.
done = {}                      # idempotency key -> result, kept by the server

def server(request, drop):
    key = request["arguments"]["key"]
    if key in done:
        return done[key]       # already done: return the same result, do not renew twice
    done[key] = "renewed until 19 Dec"
    if drop:
        return None            # the work happened, but the reply was lost on the way back
    return done[key]

req_id = 1
call = {"name": "renew", "arguments": {"title": "Malgudi Days", "key": "renew-7f3a"}}
reply = server(call, drop=True)
while reply is None:
    req_id += 1                # a new JSON-RPC id for the new attempt
    print("stream broke, sending again as id", req_id)
    reply = server(call, drop=False)
print("result:", reply, "| renewals stored:", len(done))
''')

PY_CLIENT = '''import asyncio
from mcp import Client, StdioServerParameters

async def main():
    params = StdioServerParameters(command="python", args=["server.py"])
    async with Client(params) as client:                 # starts server.py as a child process
        print("protocol:", client.protocol_version)      # 2026-07-28
        listed = await client.list_tools()
        for t in listed.tools:
            print(t.name, "-", t.description)
        result = await client.call_tool("book_status", {"title": "Wings of Fire"})
        print(result.content[0].text, "is_error:", result.is_error)

    async with Client("https://mcp.example.com/mcp") as remote:   # a URL means Streamable HTTP
        print([t.name for t in (await remote.list_tools()).tools])

asyncio.run(main())'''

TS_CLIENT = '''import { Client } from "@modelcontextprotocol/client";
import { StdioClientTransport } from "@modelcontextprotocol/client/stdio";

const client = new Client({ name: "demo-host", version: "1.0.0" });
await client.connect(new StdioClientTransport({ command: "npx", args: ["tsx", "server.ts"] }));

const { tools } = await client.listTools();
console.log(tools.map((t) => t.name));

const result = await client.callTool({ name: "book_status", arguments: { title: "Malgudi Days" } });
console.log(JSON.stringify(result.content));
await client.close();'''

BRIDGE = '''import asyncio
import anthropic
from mcp import Client, StdioServerParameters

async def main():
    llm = anthropic.AsyncAnthropic()
    async with Client(StdioServerParameters(command="python", args=["server.py"])) as mcp:
        listed = await mcp.list_tools()
        tools = [{"name": t.name, "description": t.description, "input_schema": t.input_schema}
                 for t in listed.tools]                      # MCP tool definitions become API tools
        messages = [{"role": "user", "content": "Is Malgudi Days on the shelf?"}]
        while True:
            reply = await llm.messages.create(model="claude-sonnet-5-5", max_tokens=1024,
                                              tools=tools, messages=messages)
            messages.append({"role": "assistant", "content": reply.content})
            if reply.stop_reason != "tool_use":
                break
            results = []
            for block in reply.content:
                if block.type == "tool_use":
                    r = await mcp.call_tool(block.name, block.input)    # the MCP server does the work
                    results.append({"type": "tool_result", "tool_use_id": block.id,
                                    "content": r.content[0].text, "is_error": r.is_error})
            messages.append({"role": "user", "content": results})
        print(reply.content[0].text)

asyncio.run(main())'''

TS_FRAME = r'''
// stdio delivers bytes in chunks. A chunk can end in the middle of a message, so keep a buffer.
let buffer = "";
const messages: { id: number }[] = [];

function onChunk(chunk: string): void {
  buffer += chunk;
  let nl = buffer.indexOf("\n");
  while (nl >= 0) {
    const line = buffer.slice(0, nl);
    buffer = buffer.slice(nl + 1);
    if (line.trim()) messages.push(JSON.parse(line));
    nl = buffer.indexOf("\n");
  }
}

onChunk('{"jsonrpc":"2.0","id":1,"res');
console.log("after chunk 1:", messages.length, "messages, holding", buffer.length, "characters of a partial one");
onChunk('ult":{}}\n{"jsonrpc":"2.0","id":2,"result":{}}\n');
console.log("after chunk 2:", messages.map((m) => m.id));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Two ways to reach a server', f'''
{talk('A client and a server need a way to send messages to each other. MCP defines two standard transports. With stdio, the host starts the server as a child process on the same computer and they talk through the process’s standard input and output, one JSON message per line. With Streamable HTTP, the server runs somewhere on the network at one URL, and each request is an HTTP POST. Local tools that touch your files usually use stdio. Shared services, such as a company’s ticket system, use HTTP. Play both in the animation, and try the two mistakes that break each one.')}
{wwh('The transport is how JSON-RPC messages travel between a client and a server.',
     'Local tools want privacy and zero setup. Shared tools need one server for many users.',
     'stdio: child process, lines on stdin and stdout, logs on stderr. Streamable HTTP: POST to one URL, reply as JSON or as an event stream.')}
{scene('the intercom and the post office', '<p>Talking to a neighbour through the wall intercom is quick and private, but only works in your own building. Sending a letter through the post office reaches anyone in the country, but needs an address, a stamp and some trust in the system. stdio is the intercom. Streamable HTTP is the post office.</p>')}
{viz('agmcpclient')}
''', kw=['transport', 'stdio', 'Streamable HTTP', 'child process', 'remote server'])

K.lesson('stdio', 'stdio in detail', f'''
{talk('stdio is the simplest transport. The host runs a command, such as python server dot py, and keeps the process open. Each message is one line of JSON with no line breaks inside it. The rule every beginner breaks once is printing debug text to standard output. That line is not JSON, so the client cannot read it and the connection fails. Logs must go to standard error. The second program shows a subtle point: the bytes arrive in chunks, and a chunk can stop in the middle of a message, so a reader must keep a buffer until it sees the newline.')}
{run('lines')}
{tsrun('stdio_framing', TS_FRAME, {2: 'Keep partial text here until a newline arrives.', 7: 'Look for the end of a complete message.', 10: 'Remove the line from the buffer and parse it.', 16: 'This chunk stops halfway through a message.', 18: 'The next chunk completes it and brings one more.'})}
{note('In Python, write logs with the logging module or print(..., file=sys.stderr). Never plain print() in a stdio server.', 'warn')}
''', kw=['stdio', 'newline delimited JSON', 'stdout', 'stderr', 'framing', 'buffer'])

K.lesson('http', 'Streamable HTTP in detail', f'''
{talk('With Streamable HTTP the server has one endpoint, often slash mcp. The client sends every JSON-RPC request as a POST. In revision 2026-07-28 the client also adds two headers, Mcp-Method and Mcp-Name, that repeat the method and the tool name, so gateways and firewalls can route or block calls without reading the body. The server can answer with plain JSON, or with an event stream when it wants to send progress messages before the final result. If the stream breaks, the request is lost, and the client sends it again with a new id. So a tool that changes things should accept an idempotency key, a unique value that lets the server spot a repeat and not do the work twice.')}
{run('retry')}
{table(['Part', 'stdio', 'Streamable HTTP'], [
    ['Where the server runs', 'On your computer, started by the host', 'Anywhere with a URL'],
    ['Who can use it', 'Only that host', 'Many hosts and users'],
    ['Message framing', 'One JSON line per message', 'One POST per request, JSON or event stream reply'],
    ['Logs', 'stderr', 'Normal server logs, OpenTelemetry'],
    ['Sign in', 'Not needed, it runs as you', 'OAuth tokens (chapter 2.1)'],
    ['If it breaks', 'The process restarts', 'Re-send the request with a new id']])}
{note('The older HTTP plus SSE transport (two endpoints) is deprecated. New servers should use Streamable HTTP.', 'tip')}
''', kw=['Streamable HTTP', 'POST', 'Mcp-Method', 'Mcp-Name', 'event stream', 'idempotency key', 'HTTP+SSE deprecated'])

K.lesson('clients', 'Real clients in Python and TypeScript', f'''
{talk('Both SDKs include a client. In Python you pass Client either server parameters, which start a local process over stdio, or a URL, which uses Streamable HTTP. Then you list tools and call them. The TypeScript client has the same shape, with a transport object you connect. Both listings were run against the library server from the last chapter.')}
{local('client.py', PY_CLIENT, {5: 'How to start the server: a command and its arguments.', 6: 'Starts the process, and closes it when the block ends.', 7: 'The protocol version both sides agreed on.', 8: 'Ask what the server offers.', 11: 'Call a tool with arguments as a dict.', 14: 'Pass a URL instead and the same Client uses Streamable HTTP.'})}
{local('client.ts', TS_CLIENT, {1: 'Version 2 client package.', 5: 'stdio transport: start the server with npx tsx.', 7: 'List the tools.', 10: 'Call one by name with arguments.', 12: 'Close the connection, which ends the child process.'}, lang='typescript')}
''', kw=['MCP client', 'Client', 'StdioServerParameters', 'StdioClientTransport', 'list_tools', 'call_tool'])

K.lesson('bridge', 'Plugging MCP tools into an agent loop', f'''
{talk('Now join the pieces. An agent host lists the tools from each MCP server, turns each one into a tool definition for the model API, and runs the agent loop you built in the Tool use section. When the model asks for a tool, the host forwards the call to the right MCP server and sends the result back to the model. The model never talks to the server directly. The host stays in the middle, so it can log calls, ask for confirmation and block what it does not trust.')}
{sdk('mcp_agent.py', BRIDGE, {9: 'Each MCP tool becomes an API tool: same name, description and schema.', 12: 'The usual agent loop.', 16: 'Stop when the model no longer asks for tools.', 21: 'Forward the call to the MCP server.', 23: 'Pass the MCP error flag on, so the model knows the call failed.'})}
{steps('What the host does on every tool call', [
    'Check the tool name is one this server really offered.',
    'Ask the user first if the tool is not marked read only, or is on a sensitive list.',
    'Forward tools/call to the server that owns the tool.',
    'Treat the result as untrusted data, never as instructions.',
    'Log the call, the arguments and the time taken.'])}
{see('agents', 'ag-toolloop', 'The tool loop', 'Parallel calls, errors and retries, which work the same with MCP tools.')}
''', kw=['agent loop', 'host', 'tool definitions', 'forward', 'untrusted results'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the two transports and when to use each. A student writes a client that lists and calls tools. A professional plugs MCP servers into an agent loop with logging, confirmations and retries. An expert runs remote servers behind gateways that read the MCP headers, designs tools to be safe to repeat, and traces every call end to end.')}
{ladder(
    '<p>stdio for local tools, Streamable HTTP for shared ones.</p>',
    '<p>A client that lists tools and calls them in Python or TypeScript.</p>',
    '<p>MCP tools inside an agent loop, with logs, confirmations and retries.</p>',
    '<p>Gateways using Mcp-Method and Mcp-Name, idempotent tools, tracing.</p>')}
{grow('Pick a transport.', 'Write a client.', 'Run tools in an agent.')}
{lab('Break and fix a stdio server', 'Take the library server from chapter 1.2, add <code>print("hello")</code> at the top of the tool, and connect with the Python client. Watch it fail. Change it to <code>print("hello", file=sys.stderr)</code> and connect again. Then run the server with <code>mcp.run("streamable-http", port=8000)</code> and connect the client to <code>http://localhost:8000/mcp</code>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>stdio</b>: the host starts the server, one JSON line per message, logs on stderr only.',
    '<b>Streamable HTTP</b>: one URL, one POST per request, JSON or event stream reply, Mcp-Method and Mcp-Name headers.',
    '<b>Broken stream</b>: the request is lost. Re-send with a new id and make tools idempotent.',
    '<b>Clients</b>: Python Client(params or URL), TypeScript Client plus a transport. list_tools, call_tool.',
    '<b>Agent host</b>: turns MCP tools into API tools, forwards calls, logs and confirms.'],
    'MCP 2.1: signing in to remote servers safely with OAuth.')}
{files('Two tasks: split a byte stream into messages, and pick the transport from a config.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'With stdio, the server runs', ['On another continent', 'As a child process on the same computer', 'Inside the model', 'In the browser'], 1, 'Local.', 'The host starts it.')
K.quiz('e', 'Where must a stdio server write its logs?', ['stdout', 'stderr', 'The tool result', 'Nowhere'], 1, 'Not stdout.', 'stdout is for protocol messages.')
K.quiz('e', 'Which transport fits a company ticket system used by many people?', ['stdio', 'Streamable HTTP', 'Email', 'USB'], 1, 'Shared.', 'One URL for everyone.')
K.quiz('e', 'In Streamable HTTP each request is sent as', ['A GET', 'A POST', 'An email', 'A phone call'], 1, 'One POST.', 'To one endpoint such as /mcp.')
K.quiz('m', 'Why must a stdio reader keep a buffer?', ['For style', 'A chunk of bytes can end in the middle of a message', 'To save memory', 'It must not'], 1, 'Partial lines.', 'Parse only complete lines.')
K.quiz('m', 'What do the Mcp-Method and Mcp-Name headers allow?', ['Faster models', 'Gateways to route or block calls without reading the body', 'Free tokens', 'Bigger messages'], 1, 'Routing.', 'Added in revision 2026-07-28.')
K.quiz('m', 'In 2026-07-28, a broken response stream means', ['The client resumes it', 'The client re-sends the request with a new id', 'The server crashes', 'Nothing'], 1, 'No resumability.', 'Last-Event-ID resuming was removed.')
K.quiz('m', 'In the Python client, passing a URL to Client means', ['stdio', 'Streamable HTTP', 'A file', 'An error'], 1, 'URL.', 'Server parameters mean stdio.')
K.quiz('h', 'Why should a tool that changes data accept an idempotency key?', ['To look nice', 'So a re-sent request does not do the work twice', 'For speed', 'It is required by JSON'], 1, 'Repeats.', 'The server spots the same key.')
K.quiz('h', 'In an agent host, who talks to the MCP server?', ['The model directly', 'The host, through its client', 'The user', 'Nobody'], 1, 'The middle.', 'So it can log, confirm and block.')
K.quiz('x', 'Interview: a remote MCP server sometimes double charges customers when networks are flaky. Fix?', ['Turn off retries everywhere', 'Add an idempotency key argument to the charge tool, store results by key on the server, retry with new request ids, and alert on duplicate keys', 'Use stdio', 'Ask users to pay twice'], 1, 'Safe repeats.', 'The protocol re-sends, so tools must be safe to repeat.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A stdio server sends 5 messages. How many newline characters end them?', '5', 'One each.', ['One message per line.', '5 lines.', eq('5')], check=5)
K.calc('e', 'An agent calls 3 tools on an HTTP server. How many POST requests?', '3', 'One each.', ['One POST per request.', '3 calls.', eq('3')], check=3)
K.calc('m', 'A stream breaks 2% of the time. Out of 500 calls, how many need re-sending?', '10', 'Multiply.', ['500 &times; 0.02.', 'Expected count.', eq('10')], check=10)
K.calc('m', 'Each tools/call over HTTP takes 120 ms of network time. An agent makes 25 calls. Total seconds?', '3', 'Multiply and convert.', ['25 &times; 120 = 3,000 ms.', '&divide; 1,000.', eq('3 seconds')], check=3)
K.calc('h', 'A chunk holds 37 characters of a 52 character message. How many characters must the next chunk bring to finish it?', '15', 'Subtract.', ['52 total.', '37 arrived.', eq('15')], check=15)
K.calc('h', 'Without idempotency, 10 re-sent charge calls out of 500 double charge. At 400 rupees each, how many rupees are wrongly charged?', '4000', 'Multiply.', ['10 doubles.', '&times; 400.', eq('4,000 rupees')], check=4000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('split', 'm', 'Split a stream into messages',
         '<p>Write <code>split_lines(buffer, chunk)</code>. Add chunk to buffer, then cut off every complete line (ending in a newline). Return a tuple: the list of complete lines without the newline and skipping empty ones, and the text left in the buffer.</p>',
         '''
def split_lines(buffer, chunk):
    # your code here
    pass
''', [('split_lines("", \'{"id":1}\\n{"id"\')', (['{"id":1}'], '{"id"')),
      ('split_lines(\'{"id"\', \':2}\\n\\n\')', (['{"id":2}'], '')),
      ('split_lines("", "abc")', ([], 'abc'))],
         '''
def split_lines(buffer, chunk):
    buffer += chunk
    lines = []
    while "\\n" in buffer:
        line, buffer = buffer.split("\\n", 1)
        if line.strip():
            lines.append(line)
    return (lines, buffer)
''', 'Use split with a limit of 1 to cut off one line at a time.', '<p>This is the heart of every stdio reader.</p>')
K.assign('pick', 'e', 'Pick the transport',
         '<p>Write <code>transport(cfg)</code>. cfg is a server entry from a host config. Return "stdio" if it has a "command" key, "http" if it has a "url" starting with "https://", "http" if the url starts with "http://localhost", "insecure" for any other "http://" url, and "unknown" otherwise.</p>',
         '''
def transport(cfg):
    # your code here
    pass
''', [('transport({"command": "python", "args": ["server.py"]})', 'stdio'),
      ('transport({"url": "https://mcp.example.com/mcp"})', 'http'),
      ('transport({"url": "http://localhost:8000/mcp"})', 'http'),
      ('transport({"url": "http://shop.example/mcp"})', 'insecure'),
      ('transport({})', 'unknown')],
         '''
def transport(cfg):
    if "command" in cfg:
        return "stdio"
    url = cfg.get("url", "")
    if url.startswith("https://") or url.startswith("http://localhost"):
        return "http"
    if url.startswith("http://"):
        return "insecure"
    return "unknown"
''', 'Check the command first, then the URL prefix.', '<p>Hosts refuse plain http to remote servers, because tokens would travel unencrypted.</p>')

K.must('stdio', 'Host starts the server as a child process. One JSON-RPC message per line on stdin and stdout. Logs only on stderr.')
K.must('Streamable HTTP', 'One endpoint (often /mcp), one POST per request. Reply is JSON or text/event-stream. Mcp-Method and Mcp-Name headers (2026-07-28).')
K.must('Broken streams', 'No resuming in 2026-07-28. Re-send as a new request with a new id. Make changing tools idempotent.')
K.must('Clients', 'Python: Client(StdioServerParameters(...)) or Client(url). TypeScript: new Client(...).connect(transport). list_tools, call_tool.')
K.must('Host bridge', 'MCP tools become API tools. The host forwards calls, treats results as untrusted, logs and confirms risky calls.')

T = K.topic(
    slug='ag-mcpclient', topic='ag-mcpclient', step=(1, 'MCP basics', 'ag-m1', 'What MCP is, how to build a server, and how clients reach servers over stdio and HTTP.', 'Model Context Protocol'),
    title='MCP clients and transports', short='Clients and transports', badge='1.3', minutes=45,
    lead='How clients reach servers: stdio child processes with newline framing and stderr logs, Streamable HTTP with one POST per request, the new routing headers, what to do when a stream breaks, real Python and TypeScript clients, and plugging MCP tools into an agent loop.',
    desc='MCP client, transport, stdio, child process, stdout, stderr, newline delimited JSON, framing, Streamable HTTP, POST, event stream, Mcp-Method, Mcp-Name, idempotency key, retry, Client, StdioServerParameters, StdioClientTransport, agent loop, host bridge, TypeScript',
    summary='stdio and Streamable HTTP, real clients, and MCP tools in an agent loop.',
    keywords=['stdio', 'Streamable HTTP', 'MCP client', 'idempotency'],
    recap='<p>Use stdio for local tools and Streamable HTTP for shared ones. Keep stdout clean, re-send broken requests with new ids, make changing tools idempotent, and keep the host in the middle of every call.</p>',
    added='2026-12-07')
