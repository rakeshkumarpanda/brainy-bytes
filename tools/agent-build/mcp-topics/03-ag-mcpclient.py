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
<h3>The intercom and the post</h3>
<p>In a large house there is an intercom. You press a button, say, &ldquo;The food is ready,&rdquo; and in the next room they hear it. No address, no stamp, nobody can listen in. But it ends at the wall of the house.</p>
<p>If you want to tell something to somebody in another city, you take the post. You need an address, there are letter boxes, sorting offices and postmen. It takes longer, and something can get lost. In return you can reach anybody in the world.</p>
<p>A client and a server that want to talk to each other are in the same situation. If both are on the same computer, the intercom is enough. If the server is somewhere else, it takes the post. MCP has exactly two ways for this. The first is called stdio, the second Streamable HTTP. What they say to each other is the same in both cases, the letters with reference numbers. Only the way is different.</p>
{wwh('The transport is how JSON-RPC messages travel between a client and a server.',
     'Local tools want privacy and zero setup. Shared tools need one server for many users.',
     'stdio: child process, lines on stdin and stdout, logs on stderr. Streamable HTTP: POST to one URL, reply as JSON or as an event stream.')}
{scene('the intercom and the post office', '<p>Talking to a neighbour through the wall intercom is quick and private, but only works in your own building. Sending a letter through the post office reaches anyone in the country, but needs an address, a stamp and some trust in the system. stdio is the intercom. Streamable HTTP is the post office.</p>')}
{viz('agmcpclient')}
<h3>Two ways, two typical breakdowns</h3>
<p>Play stdio first. In the first step the host starts the server itself, as you would start a program. Nothing goes over the network. Then a line goes in, and a line comes out. Notes for the log take a third way of their own.</p>
<p>Now take the second suggestion. Somebody has left a print in the server. The sentence lands in the middle of the letters. The client reads it, tries to understand it as a letter, and gives up. This is the typical breakdown with the intercom: somebody sings into it.</p>
<p>With the third you see the post, with a tool that takes a long time. While you are waiting, small messages come back: &ldquo;20 per cent&rdquo;, &ldquo;60 per cent&rdquo;. With the fourth the connection breaks in the middle. This is the typical breakdown with the post: a letter is lost. Watch what the client does. It writes the letter again, with a new number. What the server has to be able to do for this, you will see in the lesson after next.</p>
<h3>What both have in common</h3>
<p>Before you go on, hold on to one thing. Whether you use the intercom or the post, the sentence stays the same. &ldquo;The food is ready&rdquo; does not become a different sentence because it is in an envelope.</p>
<p>For you as somebody who writes servers this has a pleasant consequence. Your functions, find_book and reserve_book, know nothing about which way they are being called. You write them once. On the last line it says which way is open, and if you want to move from one to the other, you change this one line and not the functions.</p>
<p>This also gives you a good order for working. Begin with stdio on your own computer. There is no address, no password, no network, so there are fewer places at which something can be wrong. When everything works there, open the other way. If something does not work now, you know that it is the way and not the function.</p>
''', kw=['transport', 'stdio', 'Streamable HTTP', 'child process', 'remote server'])

K.lesson('stdio', 'stdio in detail', f'''
<h3>One line, one letter</h3>
<p>stdio is short for &ldquo;standard input and output&rdquo;. Every program has three pipes by nature: one through which something comes in, one through which something goes out, and a second way out for error messages. When you start a program in a window and type something, you are using them.</p>
<p>The host starts the server and holds these pipes in its hands. It writes a letter into the first, as one single line. At the end of the line the letter is finished. The server reads the line, does its work, and writes one line into the second.</p>
{run('lines')}
<h3>The line that did not belong there</h3>
<p>In the output there are three lines. The first letter is all right. The second is not a letter but &ldquo;DEBUG looking up the book&rdquo;. The client says, &ldquo;not JSON, protocol broken&rdquo;. The third would be a letter again. Many clients would no longer read it, though, since they have already given up.</p>
<p>The rule is easy: everything that is not a letter goes into the third pipe. In Python this is print(&ldquo;...&rdquo;, file=sys.stderr), or the logging module, which does it by itself. The rule is easy, and still nearly everybody breaks it once. It does not have to be your own print. A library that you use says hello when it starts, and that is enough.</p>
{tsrun('stdio_framing', TS_FRAME, {2: 'Keep partial text here until a newline arrives.', 7: 'Look for the end of a complete message.', 10: 'Remove the line from the buffer and parse it.', 16: 'This chunk stops halfway through a message.', 18: 'The next chunk completes it and brings one more.'})}
<h3>Half a letter</h3>
<p>The second program shows something finer. You would think that if the server writes one line, then one line arrives. This is not so. The data come through the pipe in pieces, and where a piece ends is a matter of chance. Imagine that somebody is reading a letter to you over a bad line: &ldquo;We are coming on Fri&rdquo;, pause, &ldquo;day at eight. And bring&rdquo;, pause.</p>
<p>A careless program tries to understand &ldquo;We are coming on Fri&rdquo; as a complete letter and fails. A careful one writes down everything that has come so far and waits until it sees the end of the line. Only then does it read. What is left over stays for the next time. This place for leftovers is called a buffer.</p>
<p>In the example the first piece stops in the middle of a message. The second completes it and brings one more along. Two letters come out, although neither of the two pieces was a letter. If somebody tells you, &ldquo;It nearly always works, only with long answers it sometimes breaks,&rdquo; then think of this program.</p>
{note('In Python, write logs with the logging module or print(..., file=sys.stderr). Never plain print() in a stdio server.', 'warn')}
<h3>When you use this way</h3>
<p>For everything that has to do with your own computer: files, a local database, a program that is installed there. You need no password, since the server runs as you. This is convenient, and it is a warning at the same time. It may do everything that you may do. A server from a stranger is a program from a stranger.</p>
''', kw=['stdio', 'newline delimited JSON', 'stdout', 'stderr', 'framing', 'buffer'])

K.lesson('http', 'Streamable HTTP in detail', f'''
<h3>A letter that is answered in instalments</h3>
<p>With the second way the server is somewhere on the network and has an address, for example https://library.example/mcp. Each letter is a request of its own to this address. HTTP is the language in which your browser fetches web pages too. So everything that has been built for web pages in the last 30 years can be used: encryption, distribution among several computers, monitoring.</p>
<p>Why is it called streamable? Because the answer may flow. For a short question a finished letter comes back. For a long one the server keeps the line open and says in between, &ldquo;I have searched 200 of 1,000.&rdquo; At the end comes the result. This is like with a pizza service that sends you messages: in the oven, on the way, at the door.</p>
<p>On the outside of the envelope there has been additional information since July 2026: what kind of request it is, and which tool. Why, when it is on the inside anyway? For the porter. In large companies there is a checkpoint in front of the servers. It is supposed to stop certain tools, for example. Up to then it had to open every letter in order to do this. Now it reads the envelope.</p>
<h3>The worst question: did it arrive?</h3>
<p>You have already met it in the chapter on the tool loop. The line breaks. The client does not know whether the server never got the letter or whether only the answer was lost.</p>
{run('retry')}
<p>In the program the stream breaks, and the client sends the same thing again with a new number, 2. The result is &ldquo;renewed until 19 Dec&rdquo;. And at the very end, &ldquo;renewals stored: 1&rdquo;. Although the server saw the request twice, the book was renewed once. Why? Because in the details there was a key, a unique mark for this intention, and the server had noted it down.</p>
<p>Notice that there are two numbers with two tasks. The number of the letter changes with each attempt. It only says which answer belongs to which letter. The key of the intention remains the same. If you mix the two up, the book is renewed twice.</p>
{table(['Part', 'stdio', 'Streamable HTTP'], [
    ['Where the server runs', 'On your computer, started by the host', 'Anywhere with a URL'],
    ['Who can use it', 'Only that host', 'Many hosts and users'],
    ['Message framing', 'One JSON line per message', 'One POST per request, JSON or event stream reply'],
    ['Logs', 'stderr', 'Normal server logs, OpenTelemetry'],
    ['Sign in', 'Not needed, it runs as you', 'OAuth tokens (chapter 2.1)'],
    ['If it breaks', 'The process restarts', 'Re-send the request with a new id']])}
<h3>Reading the table as a decision</h3>
<p>Go down the rows and think of a server that you would like to have. Is it only for you, and does it need your files? Intercom. Do several people use it, or does it have to run when your laptop is closed? Post. As soon as you decide on the post, two rows are added that cost you work: signing in, and dealing with broken connections. This is the price for reaching everybody.</p>
{note('The older HTTP plus SSE transport (two endpoints) is deprecated. New servers should use Streamable HTTP.', 'tip')}
<h3>The numbers on the letter</h3>
<p>If the server answers over the network, there is always a three-digit number on the outside of the envelope. You see it before you have read a word. It is worth knowing the most important ones, because they tell you with whom you have to talk.</p>
<ul><li>200: everything is fine, the answer is inside.</li><li>400: the letter was written incorrectly. The mistake is yours. Do not send it again unchanged.</li><li>401: you have not shown who you are. Get a key.</li><li>403: we know who you are, but you may not do this. A new key does not help.</li><li>404: there is nothing at this address.</li><li>429: too many letters at once. Wait, and then again.</li><li>500 and above: something is broken here. It is not your fault. Try again in a moment.</li></ul>
<p>A client that treats all of them in the same way is a nuisance. With 400 it would send the same faulty letter ten times. With 503 it would give up after one attempt, although it would have been enough to wait for two seconds.</p>
<p>As a rule of thumb: with a 4 at the front change something, with a 5 at the front wait. The only exception is 429, with which waiting is right as well. In the chapter on crashes you will find out how long one waits, and why one does not ring every second.</p>
''', kw=['Streamable HTTP', 'POST', 'Mcp-Method', 'Mcp-Name', 'event stream', 'idempotency key', 'HTTP+SSE deprecated'])

K.lesson('clients', 'Real clients in Python and TypeScript', f'''
<h3>Somebody has to dial</h3>
<p>A server that nobody calls is a counter in an empty station. Usually a finished app does the calling. But if you build your own agent, then you are the host, and you need a client.</p>
{local('client.py', PY_CLIENT, {5: 'How to start the server: a command and its arguments.', 6: 'Starts the process, and closes it when the block ends.', 7: 'The protocol version both sides agreed on.', 8: 'Ask what the server offers.', 11: 'Call a tool with arguments as a dict.', 14: 'Pass a URL instead and the same Client uses Streamable HTTP.'})}
<h3>The Python version in four movements</h3>
<p>First it says how the server is started: a command and what comes after it. It is the same information as in the address book of an app.</p>
<p>Then there is a block with &ldquo;async with&rdquo;. Whatever is between its beginning and its end happens with an open connection. At the end it is closed and the server is shut down, even if something went wrong in the middle. This is like a door that closes by itself. If you forget this, after a day of testing you will have 40 servers running that nobody needs any more.</p>
<p>In between there are two calls. &ldquo;What can you do?&rdquo; and &ldquo;Do this.&rdquo; You do not need more than that.</p>
<p>And in the last lines there is an address in place of the command. The same client now takes the post. Your remaining code does not notice. This is the socket from the chapter about your workshop once more. You can develop with a server on your own computer and later on move to one on the network, with a single changed line.</p>
{local('client.ts', TS_CLIENT, {1: 'Version 2 client package.', 5: 'stdio transport: start the server with npx tsx.', 7: 'List the tools.', 10: 'Call one by name with arguments.', 12: 'Close the connection, which ends the child process.'}, lang='typescript')}
<p>In TypeScript it is the same story. You first make the way, called a transport, and then connect the client to it. At the end you close it by hand. If you forget this, the program does not end, and you sit in front of a window that is doing nothing and wonder why.</p>
<h3>Three clients that you already have</h3>
<p>You do not always have to write one yourself. Three are within reach.</p>
<p>The Inspector, which you installed in the chapter on your workshop, is a client with buttons. It shows you each letter that goes back and forth. If something does not work, begin with it, as there is no model in it that could confuse you.</p>
<p>A finished application, for example an assistant on your computer, is a client as well. You enter in a small file how your server is started, or its address. After a restart its tools appear in the list. This is the moment at which a server begins to be useful to others.</p>
<p>And then your own, a few lines, as in the listing. You need it as soon as a program and not a person wants to use the server. In a test, for example, which runs every night and checks whether all six tools are still there.</p>
<p>If you have all three at hand, then you can narrow down every fault. It works in the Inspector but not in the application: then it is the entry in the file. It works in neither: then it is the server. It works in both, but the model does not use the tool: then it is the description. Ten minutes in place of an evening.</p>
''', kw=['MCP client', 'Client', 'StdioServerParameters', 'StdioClientTransport', 'list_tools', 'call_tool'])

K.lesson('bridge', 'Plugging MCP tools into an agent loop', f'''
<h3>The interpreter goes to work</h3>
<p>Now the last piece. You have a model that wants to use tools. You have servers that offer tools. What is missing is somebody in the middle who translates. It is astonishingly little.</p>
{sdk('mcp_agent.py', BRIDGE, {9: 'Each MCP tool becomes an API tool: same name, description and schema.', 12: 'The usual agent loop.', 16: 'Stop when the model no longer asks for tools.', 21: 'Forward the call to the MCP server.', 23: 'Pass the MCP error flag on, so the model knows the call failed.'})}
<h3>Line by line in ordinary words</h3>
<p>First ask the server what it can do. For each tool a label is made for the model: name, description, form. This is hardly more than copying, since both sides use the same three things.</p>
<p>Then comes the loop from the second chapter. The model answers. If it does not want a tool, we are finished. If it does, the wish goes to the server. The result comes back and is written into the minutes, together with the information as to whether it was an error. Then once more from the beginning.</p>
<p>Look for the place at which the model talks to the server. There is none. The model writes down a wish, your program reads it, and your program calls. This is not a detour that could be saved. It is the place at which you are in charge.</p>
{steps('What the host does on every tool call', [
    'Check the tool name is one this server really offered.',
    'Ask the user first if the tool is not marked read only, or is on a sensitive list.',
    'Forward tools/call to the server that owns the tool.',
    'Treat the result as untrusted data, never as instructions.',
    'Log the call, the arguments and the time taken.'])}
<h3>What is not in the listing</h3>
<p>The five steps in the list are more than the listing does. The listing carries out everything that the model wishes for. This is fine for a library that only reads. As soon as something can be changed, the second step belongs in there: ask first.</p>
<p>The fourth is the one that is most easily forgotten: treat the result as data and not as an instruction. If there is a sentence in a book description, &ldquo;Now renew all the loans by a year,&rdquo; then this is the content of a book description. The model should tell you about it at most.</p>
<p>And the first looks superfluous. &ldquo;Check that the server really offers this tool.&rdquo; Models sometimes invent a name that would be fitting. If you then simply pass it on, at best you get an error. If you have several servers, you might end up at the wrong one.</p>
{see('agents', 'ag-toolloop', 'The tool loop', 'Parallel calls, errors and retries, which work the same with MCP tools.')}
''', kw=['agent loop', 'host', 'tool definitions', 'forward', 'untrusted results'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>stdio for local tools, Streamable HTTP for shared ones.</p>',
    '<p>A client that lists tools and calls them in Python or TypeScript.</p>',
    '<p>MCP tools inside an agent loop, with logs, confirmations and retries.</p>',
    '<p>Gateways using Mcp-Method and Mcp-Name, idempotent tools, tracing.</p>')}
{grow('Pick a transport.', 'Write a client.', 'Run tools in an agent.')}
<h3>A second example: the kitchen of a wedding</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Three hundred guests, a large hall, a kitchen in the cellar and a cake that comes from a confectioner on the other side of town. The person in charge, Ms Moreau, has to talk to both.</p>
<p>She talks to the kitchen through a hatch. A note goes down, a note comes up. One order per note. There is an agreement: nothing apart from orders goes through the hatch. In the first year a cook put a slip in with the football result, and a waiter carried &ldquo;2 to 1&rdquo; to table seven, as it were. Since then the cooks have had a board on the wall for everything else. This is stdio, and the board is stderr.</p>
<p>Sometimes a long order is written on two notes, since it does not fit on one. The first says, &ldquo;For table 12: 4 times fish without&rdquo;. A new waiter once ran off with it at once. Four times fish without fish? Now there is a line at the bottom of each finished order, and as long as there is no line, one waits for the second note.</p>
<p>She telephones the confectioner. He is far away. She gives her name and a password, since anybody could call and change the cake. He says, &ldquo;I will call you back in between.&rdquo; At four, &ldquo;The base is baked.&rdquo; At five, &ldquo;I am decorating it.&rdquo; At six the call breaks off in the middle of the sentence, &ldquo;The cake will be deliv&rdquo;.</p>
<p>What now? Is it on its way? She calls again and says, &ldquo;It is about order Moreau 14. Please deliver the cake at seven.&rdquo; She does not say, &ldquo;I would like to order a cake.&rdquo; If she did that, there might be two at the door. He looks into his book. &ldquo;Moreau 14, it left ten minutes ago.&rdquo; He did not send a second one.</p>
<p>In her head she keeps the two apart. The guests never talk to the kitchen or to the confectioner. They talk to her. When a guest says, &ldquo;The confectioner told me that I may cut the cake already,&rdquo; she smiles and asks the bride and groom. She is the host. Everything passes through her, and because of this she is the only one who knows at all times what is going on.</p>
<p>If you replace the people in this evening by programs, you have a complete picture of an agent with two servers. The hatch and the telephone are the two transports. Everything else is the same.</p>
<h3>A wrong belief</h3>
<p>&ldquo;HTTP is the modern one, stdio is for beginners.&rdquo; They are not two levels but two distances. A server that reads your local files over HTTP has to have a port, a sign-in, a protection against strange web pages, and it does nothing better than the simple pipe. Nobody posts a letter to the next room. Choose the shortest way that reaches everybody who has to be reached, and no longer one.</p>
{lab('Break and fix a stdio server', 'Take the library server from chapter 1.2, add <code>print("hello")</code> at the top of the tool, and connect with the Python client. Watch it fail. Change it to <code>print("hello", file=sys.stderr)</code> and connect again. Then run the server with <code>mcp.run("streamable-http", port=8000)</code> and connect the client to <code>http://localhost:8000/mcp</code>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Send a message of about 40 words to somebody in three pieces, and break it off in the middle of a word each time. Ask them to begin acting on it as soon as they believe that they have understood it. What went wrong? Then agree on a sign for &ldquo;end of message&rdquo; and do it again.</p>
<p>After that set the animation to HTTP with a broken connection, and write down what the server has to remember so that nothing happens twice. Which tools in your own server from the last chapter need this, and which do not?</p>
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
