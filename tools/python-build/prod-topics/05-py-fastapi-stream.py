# Production web backends 2.1: answers that arrive piece by piece. Checked against the FastAPI 0.168.4 docs (stream
# data, server-sent events since 0.135.0, WebSockets) and source, the uvicorn change log, the WHATWG text about
# server-sent events, RFC 6455, the websockets 17.4 and redis-py docs, and real runs with Redis and PostgreSQL 16.
# All programs run on the build machine, see tools/python-build/PROD.md.
import os

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import versus, recap, src
from pykit import chapter, server, lc, leet, files, leet_items, show, fill, lines, spread

chapter('py-fastapi-stream')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('stream_tokens', 'sse_resume', 'ws_chat', 'ws_slow', 'ws_redis', 'files_stream'):
    K.code(key, SRC(key), long=True)

K.lesson('stream', 'Send the first word before the last one exists', fill('''
[[src]]
<p>Two people tell you the same long story. The first says "wait", goes away for twenty minutes, comes back and reads all of it to you from a sheet. The second begins to speak at once and thinks while he talks. Both need twenty minutes. The first makes you look at your watch, the second makes you listen. After one minute you may even say "thank you, I know enough", and the second one stops.</p>
<p>So far every endpoint in this part was the first person. It worked out the whole answer, then sent it. For a book list that takes five milliseconds nobody can feel the difference. For an answer that needs seconds, everybody can. The best known case today is a language model, a program that writes text word by word. A long export, a progress bar and a live price are of the same kind.</p>
<p>The comparison has one weak point. A speaker sees your face and stops when you leave the room. A server sees nothing unless somebody built that in, and the second half of this lesson is about it.</p>
<h3>How an answer without a known length travels</h3>
<p>A normal HTTP answer begins with headers, and one of them is <code>Content-Length</code>. It says how many bytes follow, so the client knows when the answer is complete. A server that has only the first word cannot know that number. HTTP/1.1 has a way out, called <b>chunked transfer encoding</b>. The server sends the header <code>Transfer-Encoding: chunked</code>, and then pieces, each with its own small length in front. A piece of length zero means the end. The client can work with each piece as soon as it is there.</p>
<p>In Python there is a perfect shape for "one piece, then the next": a generator, a function with <code>yield</code>. FastAPI connects the two. Write an endpoint with <code>yield</code>, say <code>response_class=StreamingResponse</code>, and each piece that you yield is sent at once. An <code>async def</code> endpoint with <code>yield</code> runs on the event loop, and between two words other requests are served. That is why hundreds of slow streams can be open in one process. They are nearly always waiting.</p>
<h3>Four readers, one model</h3>
<p>The next program holds a small stand-in for a language model. It makes twelve words, one every tenth of a second, and it writes into the log how many words it really made. The first reader asks the collecting endpoint, the second the streaming one. The third meets a model that crashes after four words. The fourth leaves after three. Watch the column with the first piece, and then the log.</p>
[[prog]]
[[notes]]
<p>Both good answers were complete after a bit more than a second. The first piece came after 1.2 s from <code>/full</code> and after 0.1 s from <code>/stream</code>. The time to the first piece is the number that people feel, and for language models it has a name of its own, <b>time to first token</b>. Nothing was computed faster. The waiting only moved to a place where there is something to read.</p>
<p>The headers show the difference on the wire. One answer had a content-length of 68 bytes. The other had none and was chunked, in 12 pieces.</p>
<h3>The status was already sent</h3>
<p>Look at the third line. The model crashed after four words, and the status was 200. It could not be anything else. The status stands in the first line of the answer, so it was gone before the crash. All your careful work on error answers from chapter 1.1 is useless from the first <code>yield</code> on. What the client sees is a connection that ends without the piece of length zero, and httpx reports it as a RemoteProtocolError.</p>
<p>Two habits follow. Do everything that can be refused before the first yield. Check the login, the input and the limits, open the connection to the model, and even wait for its first word. Up to that point you can still answer 401, 422 or 503. And for errors that come later, agree with the client on a piece that means "this went wrong", and one that means "this is the end". The next lesson has a format with room for both.</p>
<h3>When the reader leaves</h3>
<p>The fourth reader closed the connection after three words, and the log says that the model made 3 of 12. FastAPI noticed that nobody was there and cancelled the generator. <b>Cancelled</b> means that at the next <code>await</code> an exception called CancelledError is raised inside your code. The <code>finally</code> block ran, which is where a real program would close the connection to the model, so that no more paid words are made.</p>
<p>This only works when nothing stands in the way. If you catch every exception with a bare <code>except:</code> and go on, you swallow the cancellation. If you started the model with <code>asyncio.create_task</code> and only read from it, the reading stops and the task goes on alone. And in a plain <code>def</code> generator there is no <code>await</code> where the exception could come in, so the function finishes its current step first.</p>
[[viz]]
<p>Set the server to collect and the patience to 5 seconds. The reader left, and the model finished its work for nobody. Then try the proxy. Your server sends each word, and a machine in front of it keeps them until it has a bundle. A <b>proxy</b> is a server that stands between the client and yours, and nginx, the most common one, collects answers in a buffer by default. The words arrive in lumps or all at once at the end, although your code is right. If streaming works on your laptop and not in production, look there first. The header <code>X-Accel-Buffering: no</code> switches it off for one answer. Compression in the middle can have the same effect, because a compressor also likes to wait for more.</p>
<h3>A cancellation that showed the wrong data</h3>
<p>Cancelled requests are normal and they are a dangerous corner, since code is left at a point where nobody expected it to stop. On March 20, 2023 some ChatGPT users saw titles from the history of other people. OpenAI explained it in <a href="https://openai.com/index/march-20-chatgpt-outage" target="_blank" rel="noopener">its report</a>. A request was cancelled after its question had been sent to Redis and before the answer was read. The connection went back into the pool with an answer still lying in it, and the next request that used the connection read data that belonged to somebody else. The bug was in the asyncio client of redis-py and was repaired. The lesson for your own code: a connection on which something was interrupted must be closed and never be reused. The pools of SQLAlchemy and asyncpg do this for you, as long as you use them through <code>async with</code>.</p>
<h3>What a stream costs, and when to leave it out</h3>
<p>An open stream holds things for its whole life: a socket, some memory, a place in the limits of every proxy on the way. If the generator holds a database session, it holds one of the few connections from the pool of chapter 1.2 for minutes. Read what you need, give the connection back, then stream.</p>
<p>A stream is also harder to test, cannot be cached, and cannot be repeated from the middle without extra work. If the whole answer takes less than half a second, send it in one piece. If it takes minutes and the user does not watch, make it a job as in chapter 1.4 and answer 202.</p>
<p>A common wrong belief is that streaming makes a slow service fast. It makes the wait bearable. A model that needs 12 seconds still needs 12 seconds, and it still occupies whatever it runs on.</p>
<p>So yield the pieces, decide everything important before the first one, and let the cancellation reach the thing that costs money.</p>
''', src=src('FastAPI 0.168.4 documentation (Stream Data) and real runs with uvicorn 0.58.0. Generators are explained in the chapter about iterators and generators of this subject. The System Design subject has a chapter about the ways to push data to a client. You can read it, but you do not need it here.'),
    prog=server('stream_tokens', 'It starts uvicorn with a stand-in for a language model and reads the answers piece by piece.', needs=('http',)),
    notes=lines(SRC('stream_tokens'), [
        ('await asyncio.sleep(0.1)', 'The model thinks. During this time the event loop serves others, and a cancellation can arrive here.'),
        ('finally:', 'Runs in all cases: at the end, after an error and after a cancellation. Close paid things here.'),
        ('return {"text": "".join(', 'The collecting way. Nothing leaves the server until the last word is there.'),
        ('@app.get("/stream", response_class=StreamingResponse)', 'With this class and a yield in the function, FastAPI sends each piece as it comes.'),
        ('except httpx.RemoteProtocolError:', 'The answer ended without the closing piece, so the client knows that something is missing.'),
        ('if len(pieces) == leave_after:', 'The reader goes away. Leaving the with block closes the connection.')]),
    viz=viz('pystreamtime')),
    kw=['streaming', 'StreamingResponse', 'yield', 'chunked', 'Transfer-Encoding', 'time to first token', 'CancelledError', 'cancellation', 'X-Accel-Buffering', 'nginx', 'async generator'])

K.lesson('sse', 'Server-Sent Events: a stream that survives a tunnel', fill('''
<p>You listen to a football match on the radio in a train. The train goes into a tunnel, there is a minute of silence, and then the reporter is back. If two goals fell in that minute, you will not hear about them, since he goes on with what happens now. A friend who follows the match on a printed ticker has it better. The messages are numbered. He sees that number 14 is followed by 17, and asks for 15 and 16.</p>
<p>The stream of the last lesson is the radio. When the line breaks, the client can only start again. For a chat with a model that is annoying. For the state of an order, or messages from a colleague, it is wrong. We want the ticker: numbered messages, a client that connects again by itself, and a server that knows where to go on. This exists as a web standard since many years. It is called <b>Server-Sent Events</b>, in short SSE.</p>
<p>The picture is honest in one more point. The ticker only works because somebody keeps the old messages. SSE brings the numbers. Keeping the messages is your job.</p>
<h3>The format is plain text</h3>
<p>An SSE answer has the type <code>text/event-stream</code> and never ends by itself. It consists of lines. <code>data:</code> carries the content, <code>event:</code> a name for the kind of message, <code>id:</code> its number, <code>retry:</code> the time in milliseconds before a new attempt. An empty line says that the message is complete. A line that begins with a colon is a comment, and the client ignores it.</p>
<p>In the browser the class <code>EventSource</code> does the whole client side in one line: <code>new EventSource("/orders/7/events")</code>. It reads the lines, calls your function for each message, and remembers the last id. If the connection breaks, it waits a little, connects again, and sends the header <code>Last-Event-ID</code> with that number.</p>
<h3>SSE in FastAPI</h3>
<p>Since version 0.135.0 this is built in. The endpoint yields, and the class is <code>EventSourceResponse</code> from <code>fastapi.sse</code>. A yielded dict or Pydantic model becomes the data as JSON. If you want an id, a name or a comment, yield a <code>ServerSentEvent</code>. Older projects use the package sse-starlette for the same purpose.</p>
<p>The next program follows a parcel through five states. A small client prints every line that it receives, exactly as it came. After the third event we cut the connection. Then the client comes back with the last id in the header. Guess which line will be the first with data in the second connection.</p>
[[prog]]
[[notes]]
<p>First come three headers that FastAPI set by itself. <code>no-cache</code> keeps the stream out of caches, and the last one is the message to nginx from the previous lesson. Then the comment and the time for a retry, and then three messages, each closed by an empty line. The data is in one line of JSON, the id in a line of its own.</p>
<p>The second connection begins with "starting after event 3". The endpoint found the number in the header, since <code>last_event_id</code> with <code>Header()</code> reads the header Last-Event-ID, and it went on with event 4. The client has all five, none missing and none double.</p>
<p>The last message has the name <code>end</code>. It is not part of the standard. It is needed because an EventSource treats every end of the answer as a broken line and connects again, for ever. When the parcel is delivered, the page should call <code>close()</code>. The server can also refuse further attempts with the status 204, and then the browser gives up.</p>
<h3>Cut the line yourself</h3>
<p>In the animation you choose where the line breaks and how much happens during the silence. Compare the three ways in which a server can react to the return of a client.</p>
[[viz]]
<p>With the id there is no gap. A server that ignores the header loses exactly what happened in between, and no error appears anywhere. A server that starts from the beginning sends some messages twice, which is harmless for a progress bar and bad for a chat. All three look the same in a demonstration on a good network.</p>
<h3>Where the old messages live</h3>
<p>In the program the list stands in the code. In a real service it is a table with a growing id: <code>SELECT ... WHERE order_id = 7 AND id > :last ORDER BY id</code>. The endpoint first sends what the table has, then it waits for new rows. You can ask the table once a second, which is simple and enough for many services. Or a message through Redis can say "look again", which is a later lesson of this chapter.</p>
<p>One trap is hidden in growing ids. Two transactions run at the same time, the first gets id 41, the second 42, and the second commits first. A reader who has seen 42 will never ask for 41. If each order writes its own events one after another, this cannot happen. For a list that everybody writes into, read again from a little before the last id and let the client drop what it knows.</p>
<h3>Silence is suspicious</h3>
<p>If nothing happens for a minute, many proxies close the connection because they think that it is dead. FastAPI sends a comment line <code>: ping</code> after 15 seconds without a message, so the line stays warm. The same ping lets the server find out that the client is gone, because writing to a closed connection fails.</p>
<h3>Limits and prices</h3>
<p>SSE goes in one direction, from the server to the browser. To send something the client makes a normal POST, and that is no disadvantage, since your login, your checks and your logs already work for it. An EventSource cannot set own headers, so a bearer token has no place. It does send cookies. Other clients can read the same format with <code>fetch</code> and a POST, and most services with language models do it that way.</p>
<p>With HTTP/1.1 a browser opens at most six connections to one server name, over all tabs together. Six tabs with an open stream, and the seventh page does not load. With HTTP/2, which your proxy can speak to the browser, many streams share one connection and the problem is gone.</p>
<p>Many people reach for WebSockets as soon as they hear "live". Ask first who talks. If the server talks and the client listens, SSE is less code, passes through every proxy, and brings the reconnect with it.</p>
<p>Numbered messages, a header with the last number, and a table that remembers: with these three a cut line costs a second and no data.</p>
''', prog=server('sse_resume', 'It reads the stream line by line, cuts the connection after event 3 and connects again.', needs=('http',)),
    notes=lines(SRC('sse_resume'), [
        ('last_event_id: Annotated[int | None, Header()] = None', 'FastAPI turns the name into Last-Event-ID. On the first visit the header is missing and the value is None.'),
        ('start = last_event_id or 0', 'The only line that is needed to continue instead of starting again.'),
        ('retry=2000', 'Asks the browser to wait two seconds before it connects again.'),
        ('yield ServerSentEvent(id=str(number), event="status"', 'One message with number, name and data. The data is turned into JSON.'),
        ('raw_data="bye"', 'Text that is sent as it is, without quotes around it.'),
        ('if line == "":', 'The empty line ends the message. Only now the id counts as received.')]),
    viz=viz('pyssecut')),
    kw=['Server-Sent Events', 'SSE', 'EventSource', 'EventSourceResponse', 'ServerSentEvent', 'Last-Event-ID', 'retry', 'text/event-stream', 'keep alive', 'ping', 'reconnect'])

K.lesson('ws', 'WebSockets: a line that is open in both directions', fill('''
<p>Letters are a fine way to talk. You ask, the other side answers, and each letter has an address and a stamp. For an argument about where to go for dinner they are useless. You take the phone. It costs a moment to connect, and then both can speak whenever they like, also at the same time, until one hangs up.</p>
<p>HTTP is the letter. The client asks, the server answers. SSE made the answer long, but it stayed an answer. A <b>WebSocket</b> is the phone call. It begins with one HTTP request, the ringing. After that the connection is no longer HTTP. Both sides send messages, in any order. The comparison also explains the price: a phone line is occupied while nobody speaks, and somebody has to notice when the other side has fallen silent for good.</p>
<h3>From a request to a line</h3>
<p>The client sends a GET request with the header <code>Upgrade: websocket</code>. This is the <b>handshake</b>. If the server agrees, it answers with the status 101, Switching Protocols, and from then on the same connection carries small packets called frames. If it does not agree, it answers with a normal error such as 403. So there is exactly one moment at which you can refuse a visitor with an HTTP status, and it is before you accept.</p>
<p>In FastAPI you write <code>@app.websocket("/ws/support")</code> and a function with a <code>WebSocket</code> parameter. Path, query, headers and <code>Depends</code> work as usual. There is no return value. The function is the call: it runs as long as the line is open, typically in a loop around <code>receive_text()</code>.</p>
<h3>Who may come in</h3>
<p>Two checks belong at the door. The first is the login. In a browser the JavaScript class WebSocket cannot set headers, so there is no place for <code>Authorization: Bearer</code>. Cookies are sent. For everything else a <b>ticket</b> is a good way: the page asks a normal, protected endpoint for a random word that is valid once and for some seconds, and puts it into the address. Do not put the real token there, because addresses are written into the logs of every proxy.</p>
<p>The second check is less known. The rule of the browser that stops strange pages from reading your API, CORS, does not apply to WebSockets. Any page on the internet may open a socket to your server from the browser of your customer, and the browser will add the cookie. But it also adds the header <code>Origin</code> with the address of the page, and a page cannot change that. So compare it with your own address and refuse everything else.</p>
<h3>A support chat</h3>
<p>The program below has a room for customers and staff. First two visitors are refused, one with a wrong ticket and one from a page of another site. Then Ann and Bob talk. One message is empty on purpose, to see how a check of the content works in a world without status codes.</p>
[[prog]]
[[notes]]
<p>Both strangers were answered with 403, before the line was open. Then Ann got 101 and Switching Protocols, and from there on nothing in the output looks like HTTP any more. "bob is here" reached Ann although she had asked for nothing. That is the point of the whole thing.</p>
<p>Bob&#39;s empty message was refused by the Pydantic model, as in a normal endpoint. But there is no 422 now. The server sent a message with the key <code>error</code>, and only to Bob. The line stayed open. You need such an agreement for your own messages: a field that says what kind of message it is, and one kind for errors.</p>
<p>At the end both left with the code 1000, a normal goodbye. Each close has a number. 1001 means that somebody goes away, for example the server because of a deploy. 1008 means that a rule was broken. 1011 is an error in the server. 1006 is never sent. Your library reports it when the line was dead without a goodbye, and in production it is the most frequent of all.</p>
<p>Look at the <code>finally</code> in the server. It takes the person out of the room whatever happened. Without it the room would fill with dead sockets, and <code>tell_all</code> would fail at the first of them.</p>
<h3>Dead lines</h3>
<p>If a phone loses its signal in a lift, no goodbye is sent. For the server the connection looks perfectly healthy and quiet. So uvicorn sends a ping frame every 20 seconds, and the client library answers with a pong without asking you. If no answer comes within another 20 seconds, the line is closed and your loop gets a WebSocketDisconnect. Both times can be set with <code>--ws-ping-interval</code> and <code>--ws-ping-timeout</code>.</p>
<p>The browser does not connect again by itself, unlike with SSE. You write that part in JavaScript, with a waiting time that grows and a bit of chance in it. If a server restarts and 5,000 clients come back in the same second, the restart is followed by a second failure.</p>
<h3>What uvicorn and the proxy need</h3>
<p>uvicorn needs a library for WebSockets. It is part of <code>fastapi[standard]</code>. Without it every handshake fails and the log says that no supported library was found. nginx must be told to pass on the upgrade, with two header lines, and its limit for silent connections, 60 seconds by default, has to be longer than the time between two pings.</p>
<h3>When a WebSocket is the wrong tool</h3>
<p>Each open line is <b>state</b>, something that a server has to remember. Normal requests can go to any server, and you can restart one without anybody noticing. With sockets each deploy hangs up on everybody. Caching, tracing and status codes, which you get for free with HTTP, have to be rebuilt.</p>
<p>So take it if both sides speak often and quickly: a chat with typing signs, a shared document, a game, a phone call with a language model. For "tell me when the report is ready", use SSE, or let the page ask every ten seconds. Asking again and again has a bad name that it does not deserve. 300 clients that ask every ten seconds are 30 small requests per second, and one process handles that easily.</p>
[[choose]]
<p>Read the table from the top and stop at the first row that is enough for you. The rows below it can do more, and they cost more to operate.</p>
<p>A WebSocket is a call: check the caller before you pick up, agree on a language, and always notice when the other side has gone.</p>
''', prog=server('ws_chat', 'It starts uvicorn and connects as four different visitors.', needs=('http',)),
    notes=lines(SRC('ws_chat'), [
        ('origin: Annotated[str | None, Header()] = None', 'The browser writes the address of the page here. A page cannot change it.'),
        ('raise WebSocketException(status.WS_1008_POLICY_VIOLATION)', 'Before accept this becomes a 403 answer to the handshake.'),
        ('await ws.accept()', 'Sends the 101. From here on both sides may speak.'),
        ('msg = Message.model_validate_json(await ws.receive_text())', 'Waits for the next message and checks it with a Pydantic model.'),
        ('except WebSocketDisconnect as gone:', 'The other side has hung up, or the ping was not answered.'),
        ('del room[name]', 'Always take the person out of the room, whatever the reason was.')]),
    choose=versus('Four ways to get news to the browser', ['Way', 'Direction', 'Reconnect', 'Good for'], [
        ['Ask every few seconds', 'client asks', 'not needed', 'a report that is ready some time, few changes'],
        ['Stream of one answer', 'server to client', 'none, start again', 'the text of a language model'],
        ['Server-Sent Events', 'server to client', 'built in, with the last id', 'states, notes, progress, live numbers'],
        ['WebSocket', 'both', 'you write it', 'chat, shared editing, games, voice']], 'take the simplest row that does the job')),
    kw=['WebSocket', 'handshake', '101', 'Upgrade', 'WebSocketDisconnect', 'WebSocketException', 'Origin', 'close code', '1008', 'ping', 'ticket', 'polling'])

K.lesson('slow', 'One slow reader must not stop the room', fill('''
<p>A teacher dictates to a class. Twenty nine children write quickly and one slowly. If she waits after each sentence until the last pen is down, the lesson takes three times as long for everybody. If she does not wait, the slow child misses sentences. She could also hand him a written copy at the end. There is no way without a loser. There is only a decision, and a good teacher makes it on purpose.</p>
<p>A server that sends the same messages to many clients is this teacher. Some client will always be slow: a phone at the edge of the network, a laptop that was closed, a browser tab in the background. The question is not whether he exists. It is who pays for him.</p>
<h3>Where unread messages pile up</h3>
<p>When you call <code>await ws.send_text(...)</code>, the message does not go straight into the eyes of the reader. It is copied into a buffer of the operating system on your side, travels, and lands in a buffer on his side. A <b>buffer</b> is a small store for bytes that wait. Only when the client program reads does room become free. If it does not read, first his buffer fills, then yours, and then <code>send_text</code> cannot finish. The <code>await</code> simply waits. This is called <b>backpressure</b>: the pressure of a full reader reaches back to the writer and slows him down.</p>
<p>Backpressure is a good thing. Without it the unread bytes would grow in the memory of your server until it falls over. But look at what it does to the most natural loop in the world:</p>
[[loop]]
<p>With small messages and good clients this works for months, because the buffers take a lot of small messages. Then one laptop is closed at the wrong moment, and nobody in the room gets anything any more.</p>
<h3>The test with a sleeper</h3>
<p>The program connects two clients. The first never reads. The second reads as fast as it can. Then it sends 200 updates of about 100 KB, first with the plain loop, then with a queue of at most five updates for each client and a task of its own that writes. For the client who sleeps the oldest update is thrown away when his queue is full.</p>
[[prog]]
[[notes]]
<p>With the plain loop the broadcast was not finished after three seconds, and it never would have been. The fast reader had received less than half. He was awake and his line was good, and still he got nothing more, because the loop stood at the other one.</p>
<p>With queues the same broadcast finished at once. The fast reader got all 200. For the sleeper more than fifty old updates were thrown away, and at no time more than five waited for him. The memory for each client has an upper limit that you can write down: 5 times 100 KB.</p>
<h3>Choose who loses</h3>
<p>A queue with a limit raises the question what to do when it is full. Try the four answers in the animation, and look each time at Ann, at the queue and at Bob.</p>
[[viz]]
<p>When the sender waited, Ann was late as well. The endless queue was kind to both, until the end of the story, where the memory is gone and with it the process and all its clients. That is why <code>asyncio.Queue()</code> without a <code>maxsize</code> is nearly always a mistake in a server.</p>
<p>The two honest answers are dropping and closing. <b>Drop the oldest</b> if a newer message makes the older one worthless: a price, a position on a map, a percentage. <b>Close the connection</b> if every message counts: a chat, the events of an order. It sounds rude and it is the friendly way, because the client connects again, sends its last id, and gets what it missed from the table, at its own speed. A slow client who keeps his place in the room gets everything late, and one who starts again is up to date after a second.</p>
<h3>The same thing in a single stream</h3>
<p>For a streamed answer to one reader you need none of this. The generator is asked for the next piece only when the last one has been handed on, so a slow reader slows down the generator and nothing piles up. Backpressure works by itself as long as you do not put a queue without a limit in between. It is good to know what it means, however. If the generator holds a database connection, a slow phone in another country now holds it as well.</p>
<h3>How to see it</h3>
<p>Count three things: open connections, dropped messages, and connections that were closed because of a full queue. If drops grow with the number of users, single clients are slow. If all clients drop at the same time, your own process or its network is too slow. A room that falls silent while all connections are open is the plain loop from above.</p>
<p>Also put a time limit around each send. <code>async with asyncio.timeout(10)</code> turns a client who has not taken a byte for ten seconds into an exception that you can handle, namely by saying goodbye.</p>
<h3>Why not simply one task per message</h3>
<p>A frequent repair is to start a task for each send with <code>create_task</code>, so that the loop does not wait. The loop is then fast, and the messages wait inside the tasks instead. It is the endless queue again, only better hidden, and two tasks for the same socket can overtake each other.</p>
<p>Give each reader a small queue and a writer of his own, decide what happens when it is full, and write that decision down where the next colleague will find it.</p>
''', loop=show('the loop that waits for the slowest', '''for ws in connections:
    await ws.send_text(update)''', {2: 'Stops here while this one reader is full. All readers behind him in the list wait too.'}),
    prog=server('ws_slow', 'It connects one client that never reads and one that reads at once.', needs=('http',)),
    notes=lines(SRC('ws_slow'), [
        ('await ws.send_text(PRICE_LIST)', 'The plain way. This line does not come back while the reader is full.'),
        ('asyncio.Queue(maxsize=5)', 'Never without a limit. Five updates of 100 KB are half a megabyte for this reader at most.'),
        ('await ws.send_text(await box.get())', 'Each reader has his own writer. If this one stands still, no other is touched.'),
        ('box.get_nowait()', 'Full, so the oldest goes. For a chat you would close the connection here.'),
        ('await ws.receive_text()', 'Nothing is expected from the client. The call only ends when he leaves.'),
        ('max_queue=1, close_timeout=0.2) as slow', 'The client library also holds messages back for its program, here only one.')]),
    viz=viz('pyslowreader')),
    kw=['backpressure', 'slow consumer', 'asyncio.Queue', 'maxsize', 'broadcast', 'buffer', 'drop oldest', 'fan out', 'timeout'])

K.lesson('many', 'Two processes, one room', fill('''
<p>A hotel has two receptions, one at each entrance. A guest leaves a message at the north desk: "If my brother asks, I am in the garden." The brother asks at the south desk. The clerk there looks through his papers and says truthfully that there is no message. Nobody made a mistake. There are two desks and two piles of paper.</p>
<p>Our chat room is a dictionary in the memory of one process. As long as there is one process, it is the hotel with one desk. In production there are several, because one process uses one processor core and because you want to restart one while the other works. The load balancer sends Ann to A and Bob to B. From this moment on, half of the messages disappear for half of the people. No error is raised. On your laptop, with one process, you cannot see it.</p>
<h3>A line between the desks</h3>
<p>The clerks need a telephone between them. Whoever takes a message calls it out, and both write it down. In our service Redis is a good telephone. It has a feature called <b>publish and subscribe</b>, in short pub/sub. A process subscribes to a channel, which is only a name. Whoever publishes to that name sends a copy to all subscribers. Redis was already there for Celery in chapter 1.4.</p>
<p>So the rule becomes: a process that receives a message from a client does not send it to its sockets. It publishes it. Each process has one listener, and the listener sends what it hears to the sockets of its own process. The speaker&#39;s own process hears the message in the same way, so there is only one path and no special case.</p>
[[viz]]
<p>With two processes and nothing between them, half of the room heard nothing. With Redis it did not matter where somebody was connected. Then put Dan into the tunnel. He never got the message, although Redis was in use. Pub/sub hands a message to those who listen at this moment and keeps nothing. If a process restarts, what was said in those two seconds is gone for its clients.</p>
<h3>Remember as well as call out</h3>
<p>So we use two tools together. The call through pub/sub brings the message quickly to those who are here. A list that is kept serves those who come back. The list may be a table in PostgreSQL, and for a chat it should be, since people want to read it tomorrow. For short histories Redis has the <b>stream</b>, a list in which every entry gets a growing id. <code>XADD</code> puts an entry at the end, <code>XRANGE</code> reads everything after an id. That is the ticker with numbers again.</p>
<p>The program starts two real server processes and lets Ann and Bob connect to different ones. Then Bob is away for two messages.</p>
[[prog]]
[[notes]]
<p>The first line is the bug from the hotel. Ann reads her own message and Bob gets nothing. The second line is the repair. In the third Bob has come back after two messages, and pub/sub has nothing for him. In the last part he tells the server the id of the last message that he has, and the stream gives him both, in order.</p>
<p>A careful look at the endpoint shows a small gap. It reads the past first and then joins the live messages. A message that arrives between these two steps is missed. The safe order is the other way round: join first and hold live messages back, read the past, then send both and leave out ids that were already sent. If each message carries its id, the client can do the last part itself.</p>
<h3>Why one listener per process</h3>
<p>You could subscribe once for each socket. It is easier to write, and with 2,000 clients it means 2,000 connections to Redis and 2,000 copies of every message on the way. One listener for each process means as many copies as processes. The process then does what it is good at, which is handing one text to many sockets.</p>
<p>With many rooms, name the channel after the room and let a process subscribe only to rooms in which it has somebody. Otherwise every process hears everything, and adding servers makes the work bigger instead of smaller.</p>
<h3>Do sticky sessions help</h3>
<p>A load balancer can be told to send the same client always to the same process. This is called a <b>sticky session</b>. It is of use after a reconnect if the process keeps something for the client. It does not solve our problem, because Ann and Bob are two clients and will still sit at different desks. And when a server is removed, the promise is broken for all its clients.</p>
<h3>The price of a message bus</h3>
<p>Redis is now part of the live path. If it is away, nobody hears anybody. The listener has to connect again when the line breaks, and during that time messages are missed, so after each reconnect it should look into the list too. Redis itself does not wait for slow subscribers. When a subscriber lags too far behind, it is cut off, which is the rule "close when full" from the last lesson, applied to you.</p>
<p>PostgreSQL can do the same with <code>LISTEN</code> and <code>NOTIFY</code>, for messages of up to 8,000 bytes. For a small service that is enough and saves a system. For very many messages with a long memory, companies use a log such as Kafka. The System Design subject explains it.</p>
<h3>A deploy hangs up on everybody</h3>
<p>When a process stops, all its sockets end. Tell the clients in time: on the stop signal, close them with the code 1001, a few at a time, and let them connect again after a random wait. With the last id in hand nobody loses anything. If you have built this, then a dropped connection, a tunnel, a restart and a move to another server are all the same event for you, and that is the real aim.</p>
<p>Many believe that WebSockets need one big server so that everybody is in the same memory. The opposite is true. As soon as the memory holds nothing but sockets, and everything worth keeping is outside, you can have as many processes as you like.</p>
<p>Publish what is new, keep what must not be lost, and hold in memory only the open lines.</p>
''', viz=viz('pyfanout'),
    prog=server('ws_redis', 'It starts two uvicorn processes on two ports, which share nothing but Redis.', needs=('redis',)),
    notes=lines(SRC('ws_redis'), [
        ('here: set[WebSocket] = set()', 'Only the sockets of this process. Nothing else is kept in memory.'),
        ('await sub.subscribe("room")', 'From now on this process gets a copy of each message on the channel.'),
        ('task = asyncio.create_task(listener())', 'Started once per process in the lifespan, and cancelled at the end.'),
        ('min="(" + last_id', 'The round bracket means: after this id, not including it.'),
        ('maxlen=1000, approximate=True', 'Keep about the last thousand entries, so that the list cannot grow for ever.'),
        ('await r.publish("room", text)', 'The call to all processes, this one included.')])),
    kw=['Redis', 'pub/sub', 'publish', 'subscribe', 'Redis stream', 'XADD', 'XRANGE', 'sticky session', 'several processes', 'LISTEN NOTIFY', '1001', 'scale out'])

K.lesson('files', 'Large files in small bites', fill('''
<p>A truck with a thousand boxes stands at the door of a warehouse. You can carry all boxes into the hall first and then sort them onto the shelves. For that you need a hall that holds a thousand boxes, and two such halls when a second truck arrives. Or you make a chain of people. Each box goes from hand to hand onto its shelf, and at any moment there are only five boxes between the door and the shelves. The chain does not care whether the truck brings a thousand boxes or a million.</p>
<p>The hall is the memory of your process. A line like <code>data = await file.read()</code> carries everything into it. With a photo of 2 MB that is fine. With a video of 2 GB, or ten people who upload at the same moment, the system ends your process because the memory is used up, and with it every other request in it. The chain is the generator from the first lesson, now also used in the other direction.</p>
<h3>Measure it</h3>
<p>The program makes five tests. For each it starts a new server and reads from Linux how much memory the process has needed at most. It uploads 60 MB in both ways, then 100 MB against a limit of 80. After that it downloads a CSV file with 300,000 rows from PostgreSQL, once as a whole and once in portions of 1,000.</p>
[[prog]]
[[notes]]
<p>The whole upload cost more than 50 MB of memory, about the size of the file. In pieces it was less than 20, and it would be the same for 60 GB. The CSV shows it even more clearly. The finished file has only some megabytes, but 300,000 rows as Python objects plus the complete text cost more than 100 MB. In portions the growth was small. In both pairs the client received the same bytes.</p>
<h3>Uploads: two roads into the server</h3>
<p>A form in the browser sends files as <b>multipart</b>, a format with several parts in one body. In FastAPI the parameter has the type <code>UploadFile</code>. FastAPI reads the parts and keeps small files in memory and larger ones in a temporary file on the disk. So the file is not in the memory until you write <code>await file.read()</code> without a size. Use <code>await file.read(1_000_000)</code> in a loop instead.</p>
<p>The other road is the raw body. The client sends the file with PUT and nothing around it, and you read <code>request.stream()</code>. Each piece arrives as it comes from the network. There is no temporary file, and you can refuse in the middle. In the third test the server answered 413 as soon as it had counted more than 80 MB. It did not wait for the rest.</p>
<p>Never trust the header Content-Length for a limit. It is what the client claims, and with chunked transfer it is missing. Count what really arrives. A limit for the whole app, <code>max_body_size</code>, was shown in chapter 1.1. The proxy in front should have one too, so that a file that is far too large does not reach Python.</p>
<h3>Downloads: read from the database in portions</h3>
<p>For the CSV two things have to be cut into portions, and people often do only the second. The answer is streamed with <code>yield</code>. But if the query is run with <code>execute(...).all()</code>, all rows are in memory before the first yield. The method <code>conn.stream()</code> opens a <b>cursor</b> in PostgreSQL, a bookmark in a result, and fetches the rows as they are needed.</p>
<p>One detail surprised us while writing this chapter. The option <code>yield_per</code> alone gave one single portion with all 300,000 rows. Only when the size was also given to <code>partitions(1000)</code> did the memory stay flat. Do not believe that you stream. Measure it, as here, with a large result.</p>
<p>The generator also holds a database connection and an open transaction for as long as the client needs to download. That is the slow reader again. For large exports it is better to let a job from chapter 1.4 write the file into an object store, and to give the client a link.</p>
<h3>Let others carry the boxes</h3>
<p>The best code for large files is often none. An <b>object store</b> such as S3 keeps files and can hand out <b>presigned addresses</b>. Your server checks the login, then creates an address that is valid for ten minutes and for one file, and the browser sends the file directly to the store. Your process never sees the bytes. For files on your own disk, FastAPI has <code>FileResponse</code>, which streams, sets the length and understands a request for a part of the file, so that a video can jump.</p>
<h3>Do not trust an uploaded file</h3>
<p>Its name comes from outside. A name like <code>../../app/main.py</code> would lead out of your folder. Give each file a name of your own, for example a UUID, and keep the old name only as text in the database. The type in the header is a claim as well, so check the first bytes if it matters. Store uploads where the server never runs them, and send them back with <code>Content-Disposition: attachment</code>, so that a browser saves them and does not open them as a page of your site.</p>
<h3>Small prices</h3>
<p>Pieces cost a little speed. Each one is a step of the event loop, and with pieces of 100 bytes the steps cost more than the data. Between 64 KB and 1 MB is a good size. In the CSV we yield a thousand rows together for the same reason, not one row at a time.</p>
<p>Writing to the disk with plain <code>out.write(piece)</code> blocks the event loop for a short moment. For a fast local disk and a few uploads this is acceptable. If uploads are the main work of the service, hand the writing to a thread with <code>asyncio.to_thread</code>.</p>
<p>Some think that streaming is for video sites. It is for every place where the size is decided by somebody else. A list that has forty rows today and forty thousand in two years belongs to it.</p>
<p>Ask of every endpoint how much memory its largest request needs. If the answer is "it depends on the file", build the chain.</p>
''', prog=server('files_stream', 'Each line of the output comes from a server process of its own. The memory number is read from Linux.', needs=('pg', 'http')),
    notes=lines(SRC('files_stream'), [
        ('data = await file.read()', 'Without a size: the complete file as one object in memory.'),
        ('async for piece in request.stream():', 'The body as it arrives. The parameter is the plain Request.'),
        ('raise HTTPException(413', 'No byte of the answer has been sent yet, so a proper status is still possible.'),
        ('rows = (await conn.execute(QUERY)).all()', 'All rows as Python objects, before the first byte goes out.'),
        ('result = await conn.stream(QUERY', 'A cursor in the database instead of the whole result.'),
        ('async for rows in result.partitions(1000):', 'A list of 1,000 rows per round. Without this number we got one giant portion.'),
        ('yield as_csv(rows)', 'One piece of text for a thousand rows.')])),
    kw=['UploadFile', 'multipart', 'request.stream', '413', 'CSV export', 'cursor', 'yield_per', 'partitions', 'FileResponse', 'presigned URL', 'memory', 'object store'])

lc(649, 'Dota2 Senate', 'dota2-senate', 'm', 'Two queues of positions', 'Two queues, one for each side. The front that comes first in the round survives and goes to the back with a later number, like a client who gets his turn again.', r"""
from collections import deque


def predictPartyVictory(senate):
    n = len(senate)
    r = deque(i for i, c in enumerate(senate) if c == "R")
    d = deque(i for i, c in enumerate(senate) if c == "D")
    while r and d:
        a, b = r.popleft(), d.popleft()
        if a < b:
            r.append(a + n)
        else:
            d.append(b + n)
    return "Radiant" if r else "Dire"
""", [('predictPartyVictory("RD")', 'Radiant'), ('predictPartyVictory("RDD")', 'Dire'), ('predictPartyVictory("DDRRR")', 'Dire')])
lc(1696, 'Jump Game VI', 'jump-game-vi', 'm', 'A queue with a limit that keeps only the best', 'A window of the last k results. Drop what is too old from the front and what is worse than the new one from the back, so the queue never grows beyond k.', r"""
from collections import deque


def maxResult(nums, k):
    best = [nums[0]]
    q = deque([0])
    for i in range(1, len(nums)):
        while q[0] < i - k:
            q.popleft()
        best.append(nums[i] + best[q[0]])
        while q and best[q[-1]] <= best[i]:
            q.pop()
        q.append(i)
    return best[-1]
""", [('maxResult([1, -1, -2, 4, -7, 3], 2)', 7), ('maxResult([10, -5, -2, 4, 0, 3], 3)', 17), ('maxResult([1, -5, -20, 4, -1, 3, -6, -3], 2)', 0)])

K.lesson('practice', 'Lab, project files and LeetCode', fill('''
<p>Everything for this chapter is in <code>fastapi[standard]</code> except the client library for the experiments. Redis has been running since chapter 1.4.</p>
[[setup]]
<p>Your browser is a good client too. Open the developer tools, choose the network tab and click on the open request. For SSE there is a list of events, for a WebSocket a list of messages with their time and size. With curl the switch <code>-N</code> turns off its own buffer, so that you see each piece when it comes.</p>
[[page]]
[[lab]]
[[leet]]
''', setup=setup('Clients for streams and sockets', [
        ('Every system', 'uv add "fastapi[standard]" "redis" and, for the tests, uv add --dev websockets httpx'),
        ('Look at a stream', 'curl -N http://127.0.0.1:8000/orders/7/events'),
        ('Open a socket by hand', 'uv run websockets ws://127.0.0.1:8000/ws/support, then type and press Enter'),
        ('Windows', 'curl.exe is part of Windows 10 and 11. In PowerShell write curl.exe, because curl alone may be another command. For Redis use WSL as in chapter 1.4'),
        ('macOS and Linux', 'curl is already there on macOS. On Linux: sudo apt install curl')]),
    page=show('orders.html, the browser side', '''<ul id="log"></ul>
<script>
  const source = new EventSource("/orders/7/events");
  source.addEventListener("status", e => {
    const item = document.createElement("li");
    item.textContent = `${e.lastEventId}: ${JSON.parse(e.data).status}`;
    document.getElementById("log").append(item);
  });
  source.addEventListener("end", () => source.close());
</script>''', {3: 'Connects, and connects again after each break, with the last id.', 4: 'The name from the line event:.', 6: 'textContent and not innerHTML, so that a message can never become code in the page.', 9: 'Without this the browser would start again after the end.'}, lang='html'),
    lab=lab('live orders for your bookshop', '<p>1. Add an endpoint that streams an answer word by word, and look at it with curl -N. Then stop curl with Ctrl+C and check in the log that the generator was cancelled. 2. Make a table order_event and an SSE endpoint that reads it once a second. Insert rows with psql and watch them appear in the browser. 3. Stop the server, insert two rows, start it again. The page must show both without a reload. 4. Write the support chat with a ticket and the Origin check. Try to connect without a ticket. 5. Start the server with --workers 2 and open the chat in four tabs until two of them do not hear each other. Repair it with Redis. 6. Give each socket a queue of 20 messages and close the connection when it is full. Test it with a client that does not read. 7. Write a CSV export of 200,000 rows and watch the memory of the process while it runs.</p>'),
    leet=leet('<h3>LeetCode practice</h3><p>Two problems with queues: one where the front goes to the back, and one where the queue throws away what is no longer useful.</p>')),
    kw=['setup', 'curl', 'websockets', 'EventSource', 'lab', 'LeetCode', 'deque'])

K.lesson('recap', 'Chapter summary', fill('''
[[recap]]
[[ladder]]
[[files]]
''', recap=recap([
    'An endpoint with yield sends each piece at once. The total time stays the same, the empty screen becomes short.',
    'The status is sent before the first piece. Check everything that can be refused before the first yield, and agree on a piece for errors and one for the end.',
    'When the reader leaves, the generator is cancelled at its next await. Close paid things in finally, and do not swallow the cancellation.',
    'SSE gives each message an id. The browser reconnects with Last-Event-ID, and the server continues from its table.',
    'A WebSocket is open in both directions. Check ticket and Origin before accept, handle the disconnect, and take the client out of the room in finally.',
    'Give each reader a small queue. When it is full, drop the oldest if only the newest counts, otherwise close and let the client reconnect.',
    'With several processes a message must travel through Redis pub/sub, and what must not be lost is kept in a table or a stream.',
    'Read and write large files and results in pieces, and measure the memory to be sure.'],
    'Next: chapter 2.2, how to see what the service is doing while it runs.'),
    ladder=ladder('<p>Write an endpoint that streams text with yield, and read it with curl -N.</p>',
        '<p>Build an SSE endpoint that continues after a cut line, and a chat with a login check and clean disconnects.</p>',
        '<p>Run the chat in several processes with Redis, put a limit on every queue, and export a million rows with flat memory.</p>',
        '<p>Take over a live service with 50,000 open connections that falls over at every deploy. Bring in ids, growing random waits for reconnects, limits per client and a slow goodbye, and show with numbers that no message is lost.</p>', title='What to be able to do at each level'),
    files=files('Three tasks: read an event stream line by line, build a queue with a rule for slow readers, and close the gap between past and live messages.')),
    kw=['summary', 'recap'])

K.quiz('e', 'An answer needs 10 s in both cases. What does streaming change for the reader?', ['The first words appear early, the end comes at the same time', 'The whole answer is ready after 5 s', 'The server needs less computing time', 'The answer becomes shorter'], 0, 'Compare the two tellers of the story.', 'Streaming moves the first piece forward. The work is the same, so the last piece comes at the same time as before.')
K.quiz('e', 'Which header replaces Content-Length when the length is not known yet?', ['Transfer-Encoding: chunked', 'Content-Type: text/plain', 'Connection: close-later', 'X-Accel-Buffering: no'], 0, 'Each piece brings its own length.', 'With chunked transfer every piece says how long it is, and a piece of length zero ends the answer. The last option only speaks to nginx.')
K.quiz('e', 'What ends one message in a Server-Sent Events stream?', ['An empty line', 'A semicolon', 'The line id:', 'The end of the connection'], 0, 'Look at the lines of the program.', 'The fields stand in lines, and the empty line says that the message is complete. The connection stays open.')
K.quiz('m', 'The model crashes after the fourth streamed word. Which status does the client see?', ['200', '500', '502', '206'], 0, 'When was the status sent?', 'The status stands at the very beginning of the answer. After the first piece it cannot be changed, so the client only notices that the closing piece is missing.')
K.quiz('m', 'Streaming works on the laptop, and in production all words arrive at once at the end. What is the most likely reason?', ['A proxy collects the answer in a buffer', 'yield does not work under Linux', 'The model is slower there', 'The client uses HTTP/2'], 0, 'What stands between the client and your server?', 'nginx buffers by default. The header X-Accel-Buffering: no or a setting in nginx turns it off, and FastAPI sends the header for SSE by itself.')
K.quiz('m', 'A browser comes back with Last-Event-ID: 7. What should the server do?', ['Send everything with an id larger than 7, then the live events', 'Send event 7 again', 'Send only events that happen from now on', 'Answer 409'], 0, 'What does the client have already?', 'It has 7 and everything before it. Sending only new events would lose what happened during the break.')
K.quiz('m', 'Where must you check the ticket of a WebSocket client to answer with 403?', ['Before accept()', 'After the first message', 'In the finally block', 'In the CORS middleware'], 0, 'When is it still HTTP?', 'Until accept the connection is a normal request with a status. Afterwards you can only close it with a code. CORS does not cover WebSockets.')
K.quiz('m', 'Why compare the Origin header in a WebSocket endpoint that uses a login cookie?', ['Any page on the internet can open a socket, and the browser adds the cookie', 'Without it the socket is slower', 'It contains the name of the user', 'uvicorn refuses connections without it'], 0, 'CORS does not help here.', 'A strange page can use the browser of your customer. It cannot change the Origin header, so the server recognises it by this.')
K.quiz('h', 'A room of 200 people falls silent, but all connections are open. The code sends in a loop with await. What happened?', ['One client does not read, and the loop waits at him', 'Redis lost its data', 'The event loop has too many sockets', 'All clients were closed with 1006'], 0, 'Where does the loop stand?', 'The buffers of one client are full, so send_text does not return. Everybody behind him in the list waits. A queue for each client solves it.')
K.quiz('h', 'A map shows the position of delivery vans. A phone is slow and its queue is full. What is the best rule?', ['Drop the oldest position', 'Let the queue grow', 'Wait for the phone', 'Close the connection and send all positions again'], 0, 'What is an old position worth?', 'A newer position makes the older one worthless. Growing eats memory, waiting stops the others, and sending all of it again is more work for the slow line.')
K.quiz('h', 'A chat uses Redis pub/sub in all processes. A user was offline for ten seconds. How does he get the messages?', ['From a table or a stream in which they were also stored', 'Redis keeps them in the channel', 'The load balancer repeats them', 'From the memory of the other processes'], 0, 'What does pub/sub remember?', 'Nothing. It hands messages to the subscribers of this moment. Whatever must not be lost has to be written down as well.')
K.quiz('x', 'A CSV endpoint uses yield, and its memory still grows with the number of rows. The query ends with .all(). Why?', ['All rows are loaded as objects before the first yield', 'yield keeps every piece', 'The client reads too fast', 'CSV cannot be streamed'], 0, 'There are two things to cut into portions.', 'Only the text was streamed. The result has to be read in portions as well, with conn.stream() and a cursor in the database.')

K.calc('e', 'A model makes 20 words per second. An answer has 240 words. After how many seconds is a collected answer on the screen?', '12', 'Divide.', ['240 words, 20 per second.', '240 / 20.', eq('12 s')], check=240 / 20)
K.calc('e', 'The same answer is streamed. After how many milliseconds is the first word there, without the network?', '50', 'One word at that speed.', ['20 words in 1 s.', '1,000 ms / 20.', eq('50 ms')], check=1000 / 20)
K.calc('e', '600 pages ask for news every 15 s instead of holding a connection. How many requests per second is that?', '40', 'Divide.', ['Each page asks once in 15 s.', '600 / 15.', eq('40 per second')], check=600 / 15)
K.calc('m', '3,000 clients each have a queue of at most 8 messages of 2 KB. How many MB can the queues need at most? Take 1 MB as 1,000 KB.', '48', 'One client first.', ['8 &times; 2 KB = 16 KB each.', '16 &times; 3,000 = 48,000 KB.', eq('48 MB')], check=3000 * 8 * 2 / 1000)
K.calc('m', 'A room has 500 people. Each writes 2 messages per minute, and each message goes to all 500. How many messages per second does the server send? Round to whole numbers.', '8333', 'First what comes in per second.', ['500 &times; 2 = 1,000 per minute come in.', 'Each goes out 500 times: 500,000 per minute.', '500,000 / 60.', eq('8,333 per second')], check=500 * 2 * 500 / 60, tol=0.5)
K.calc('m', 'The people of a room are spread over 4 processes with one Redis listener each. A message is published. How many copies leave Redis?', '4', 'Who is subscribed?', ['Not the people but the processes are subscribed.', 'One copy for each listener.', eq('4 copies')], check=4)
K.calc('m', 'A reader takes 5 updates per second and 8 per second arrive. His queue holds 30. After how many seconds is it full?', '10', 'How much is left over each second?', ['8 &minus; 5 = 3 more per second.', '30 / 3.', eq('10 s')], check=30 / (8 - 5))
K.calc('h', 'The queue is full and the oldest is dropped. How many of the 8 updates per second does this reader never see?', '3', 'What can he read at most?', ['He reads 5 per second.', '8 come in: 8 &minus; 5.', eq('3 per second')], check=3)
K.calc('h', 'After a restart 6,000 clients reconnect. Each waits a random time between 0 and 30 s. How many handshakes per second arrive on average?', '200', 'Spread them evenly.', ['6,000 clients.', 'Over 30 s: 6,000 / 30.', eq('200 per second')], check=6000 / 30)
K.calc('h', 'An export has 2,000,000 rows. Each row costs 400 bytes as a Python object. How many MB does the portion of 1,000 rows need, if 1 MB is 1,000,000 bytes?', '0.4', 'Only one portion is in memory.', ['1,000 rows &times; 400 bytes = 400,000 bytes.', '400,000 / 1,000,000. All rows together would be 800 MB.', eq('0.4 MB')], check=1000 * 400 / 1e6, tol=0.001)

K.assign('parse_sse', 'e', 'Read an event stream',
         'Write <code>parse_sse(text)</code>. The text is an event stream. Return a list of dicts with the keys <code>id</code>, <code>event</code> and <code>data</code>, one for each message. Lines that start with a colon are ignored. <code>event</code> is <code>"message"</code> if it is not given, and <code>id</code> is the last id seen so far or None. Several data lines are joined with a new line. A message without any data line is not returned, but its id counts.',
         '''def parse_sse(text):
    return []
''',
         [(r'parse_sse("id: 1\ndata: a\n\nid: 2\nevent: end\ndata: b\n\n")', [{'id': '1', 'event': 'message', 'data': 'a'}, {'id': '2', 'event': 'end', 'data': 'b'}]),
          (r'parse_sse(": ping\n\ndata: x\ndata: y\n\n")', [{'id': None, 'event': 'message', 'data': 'x\ny'}]),
          (r'parse_sse("id: 9\n\ndata: z\n\n")', [{'id': '9', 'event': 'message', 'data': 'z'}]),
          (r'parse_sse("data: not complete")', [])],
         '''def parse_sse(text):
    out, last_id, event, data = [], None, "message", []
    for line in text.split("\\n"):
        if line == "":
            if data:
                out.append({"id": last_id, "event": event, "data": "\\n".join(data)})
            event, data = "message", []
        elif not line.startswith(":"):
            name, _, value = line.partition(": ")
            if name == "id":
                last_id = value
            elif name == "event":
                event = value
            elif name == "data":
                data.append(value)
    return out
''',
         'Collect fields until the empty line, then hand the message out and begin a new one.',
         'The last test has no empty line at the end, so the message is not complete and must not be shown. The id lives longer than one message, because it is what the client sends after a break.')
K.assign('reader_queue', 'm', 'A queue with a rule for slow readers',
         'Write the class <code>ReaderQueue(limit, rule)</code>. <code>put(x)</code> adds a message and returns <code>"ok"</code>. If there are already <code>limit</code> messages, the rule decides. With <code>"drop"</code> the oldest is removed, the new one is added and <code>"dropped"</code> is returned. With <code>"close"</code> the queue is emptied and closed and <code>"closed"</code> is returned, and every later <code>put</code> also returns <code>"closed"</code>. <code>take()</code> returns the oldest message, or None if there is none.',
         '''class ReaderQueue:
    def __init__(self, limit, rule):
        self.limit, self.rule = limit, rule

    def put(self, x):
        return "ok"

    def take(self):
        return None


def play(rule):
    q = ReaderQueue(2, rule)
    log = [q.put(1), q.put(2), q.put(3), q.take(), q.put(4)]
    return log + [q.take(), q.take(), q.take()]
''',
         [('play("drop")', ['ok', 'ok', 'dropped', 2, 'ok', 3, 4, None]), ('play("close")', ['ok', 'ok', 'closed', None, 'closed', None, None, None])],
         '''from collections import deque


class ReaderQueue:
    def __init__(self, limit, rule):
        self.limit, self.rule = limit, rule
        self.items = deque()
        self.closed = False

    def put(self, x):
        if self.closed:
            return "closed"
        if len(self.items) < self.limit:
            self.items.append(x)
            return "ok"
        if self.rule == "drop":
            self.items.popleft()
            self.items.append(x)
            return "dropped"
        self.items.clear()
        self.closed = True
        return "closed"

    def take(self):
        return self.items.popleft() if self.items else None


def play(rule):
    q = ReaderQueue(2, rule)
    log = [q.put(1), q.put(2), q.put(3), q.take(), q.put(4)]
    return log + [q.take(), q.take(), q.take()]
''',
         'Check in this order: closed, room left, then the rule.',
         'In both cases the memory has an upper limit. The difference is who notices: with drop the reader misses something and stays, with close he must come back with his last id.')
K.assign('join_past_live', 'h', 'No gap between past and live',
         'A client comes back. It has everything up to <code>last_id</code>. The server first joins the live channel, then reads the history. So the two lists can overlap, and live messages may be older than the end of the history. Write <code>catch_up(last_id, history, live)</code>. Both lists hold pairs <code>(id, text)</code>, <code>history</code> is sorted by id, <code>live</code> is in the order of arrival. Return the texts that must be sent: each id only once, only ids larger than <code>last_id</code>, in growing order of the id.',
         '''def catch_up(last_id, history, live):
    return [text for _, text in history + live]
''',
         [('catch_up(2, [(1, "a"), (2, "b"), (3, "c"), (4, "d")], [(4, "d"), (5, "e")])', ['c', 'd', 'e']),
          ('catch_up(0, [], [(2, "b"), (1, "a")])', ['a', 'b']),
          ('catch_up(5, [(4, "d"), (5, "e")], [(5, "e")])', []),
          ('catch_up(1, [(1, "a"), (3, "c")], [(2, "b"), (3, "c")])', ['b', 'c'])],
         '''def catch_up(last_id, history, live):
    new = {i: text for i, text in history + live if i > last_id}
    return [new[i] for i in sorted(new)]
''',
         'A dict with the id as key removes the doubles.',
         'Joining first and reading second makes overlaps and never gaps. Overlaps can be removed with the id. A gap cannot be repaired, because nobody knows that it is there.')

spread(K, 21)

K.must('Streaming', 'yield plus response_class=StreamingResponse. Total time unchanged, first piece early. The status is gone after the first piece. A leaving reader cancels the generator, and finally cleans up. Proxies may buffer.')
K.must('Server-Sent Events', 'text/event-stream with id, event, data and retry, closed by an empty line. EventSource reconnects with Last-Event-ID. EventSourceResponse and ServerSentEvent from fastapi.sse, ping after 15 s of silence.')
K.must('WebSocket', 'GET with Upgrade, answer 101. Check ticket and Origin before accept. receive in a loop, WebSocketDisconnect at the end, clean up in finally. CORS does not protect it.')
K.must('Backpressure', 'A full reader stops await send. One bounded queue and one writer per client. Full: drop the oldest for prices and positions, close for chats.')
K.must('Several processes', 'Memory holds only the sockets of this process. Redis pub/sub brings messages to all processes and remembers nothing. A table or a Redis stream remembers.')
K.must('Large files', 'request.stream() or UploadFile.read(size) for uploads, count the real bytes, 413 above the limit. conn.stream() with partitions(1000) for exports. Presigned addresses keep the bytes out of your process.')

T = K.topic(
    slug='py-fastapi-stream', topic='py-fastapi-stream',
    step=(2, 'Stream, observe and ship', 'py-p2', 'Send answers piece by piece with streams, Server-Sent Events and WebSockets, see what a running service does with logs, metrics, traces and load tests, then serve it with several workers in a container and replace it without losing a request.', 'Advanced'),
    title='Streaming, Server-Sent Events and WebSockets in FastAPI', short='Streams, SSE and WebSockets', badge='2.1', minutes=130,
    lead='Send an answer word by word, continue a stream after a cut line, and build a chat that works with several server processes. You learn what happens when a reader leaves, when he is too slow, and how to move large files with little memory.',
    desc='Streaming with FastAPI 0.168 and uvicorn: StreamingResponse with yield, time to first token, errors after the status, cancellation when the client leaves, built in Server-Sent Events with Last-Event-ID, WebSockets with ticket and Origin check, close codes and pings, backpressure with bounded queues, a chat over two processes with Redis pub/sub and streams, large uploads and CSV exports from PostgreSQL with flat memory. All programs were really run.',
    summary='Streaming with yield, Server-Sent Events that resume, WebSockets, slow readers and queues, Redis between processes, large files in pieces.',
    keywords=['streaming', 'Server-Sent Events', 'WebSocket', 'StreamingResponse', 'EventSourceResponse', 'backpressure', 'Redis pub/sub', 'UploadFile', 'LLM', 'FastAPI'],
    recap='<p>Send pieces as they come, give messages a number, keep the numbers in a table, limit every queue, and let Redis connect the processes.</p>',
    added='2026-12-26', leet=leet_items())
