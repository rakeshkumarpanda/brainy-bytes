# Foundations 1.1: what happens when you open a link. One request traced from the address bar through DNS, TCP,
# TLS, the load balancer, the app server, the cache and the database, and back. Checked against RFC 9110 (HTTP
# semantics: methods, safe and idempotent methods, status code classes), RFC 9293 (TCP), RFC 8446 (TLS 1.3, one
# round trip full handshake), the Python 3.14 http.server and http.client docs (ThreadingHTTPServer), and CERN's page
# on the birth of the web (the first server ran on Tim Berners-Lee's NeXT computer, CERN put the web software in the
# public domain on 30 April 1993). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from sdkit import see, real, story, field, cfg, setup, lab

chapter('sd-what-is-a-server')
K = Kit()

K.code('journey', r'''
# One request, hop by hop. Change the numbers and see where the time goes.
rtt = 40                 # ms for one round trip between you and the server
dns_cached = False       # does the browser already know the address
reuse = False            # is a connection to the server already open
cache_hit = False        # is the answer already in the cache

hops = []
if not dns_cached:
    hops.append(("DNS lookup", rtt + 20))
if not reuse:
    hops.append(("TCP connect", rtt))
    hops.append(("TLS 1.3 handshake", rtt))
hops.append(("request travels out", rtt / 2))
hops.append(("load balancer and app code", 6))
hops.append(("cache lookup", 1))
if not cache_hit:
    hops.append(("database query", 10))
hops.append(("response travels back", rtt / 2))

total = 0
for name, ms in hops:
    total += ms
    print(f"{name:28s} {ms:5.0f} ms   running total {total:5.0f} ms")
network = sum(ms for name, ms in hops if name in ("DNS lookup", "TCP connect", "TLS 1.3 handshake",
                                                  "request travels out", "response travels back"))
print(f"network share {network / total:.0%} of {total:.0f} ms")
''')

K.code('parse', r'''
# What a server receives: plain text lines. This parser reads an HTTP/1.1 request the way a server does.
raw = (
    "GET /menu?table=7 HTTP/1.1\r\n"
    "Host: shop.example\r\n"
    "Accept: text/html\r\n"
    "Cookie: session=ab12\r\n"
    "\r\n"
)

head, _, body = raw.partition("\r\n\r\n")
lines = head.split("\r\n")
method, target, version = lines[0].split(" ")
path, _, query = target.partition("?")
headers = {}
for line in lines[1:]:
    name, _, value = line.partition(":")
    headers[name.strip().lower()] = value.strip()

print("method :", method)
print("path   :", path)
print("query  :", query)
print("version:", version)
print("host   :", headers["host"])
print("cookie :", headers.get("cookie"))
print("body   :", repr(body))
''')

K.code('pool', r'''
# A web server with a fixed pool of workers. Each request needs one worker for some milliseconds.
# Requests that find every worker busy wait in the backlog.
workers = 2
arrivals = [0, 0, 10, 20, 20, 30]        # ms when each request arrives
service = 50                             # ms each request holds a worker

free_at = [0] * workers                  # when each worker is next free
for i, t in enumerate(arrivals):
    w = min(range(workers), key=lambda k: free_at[k])
    start = max(t, free_at[w])
    free_at[w] = start + service
    wait = start - t
    print(f"request {i + 1}: arrives {t:3d} ms, worker {w + 1}, waits {wait:3d} ms, done at {start + service:3d} ms")
print("last answer at", max(free_at), "ms")
''')

HELLO = r'''
# A real web server in about 40 lines: it listens on a port, reads requests and answers them.
import http.client
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))


class Kitchen(BaseHTTPRequestHandler):
    def do_GET(self):
        body = f"Hello from the server. You asked for {self.path}\n".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("server saw:", self.command, self.path, "from", self.client_address[0])


server = ThreadingHTTPServer(("127.0.0.1", PORT), Kitchen)
threading.Thread(target=server.serve_forever, daemon=True).start()
print("server is listening on 127.0.0.1 port", PORT)

conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
conn.request("GET", "/menu?table=7")
resp = conn.getresponse()
print("client got:", resp.status, resp.reason)
print("content type:", resp.getheader("Content-Type"))
print("body:", resp.read().decode().strip())
conn.close()

try:
    other = http.client.HTTPConnection("127.0.0.1", PORT + 1, timeout=2)
    other.request("GET", "/")
except ConnectionRefusedError:
    print("port", PORT + 1, "answered: connection refused, no program listens there")
server.shutdown()
server.server_close()
'''

WORKERS = r'''
# Five requests at once against a server that handles one at a time, then against one that
# starts a thread per request. Each request waits 0.2 s, as if it were waiting for a database.
import http.client
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))


class Slow(BaseHTTPRequestHandler):
    def do_GET(self):
        time.sleep(0.2)                      # the database is thinking
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def one_request():
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10)
    c.request("GET", "/")
    c.getresponse().read()
    c.close()


def five_at_once():
    start = time.perf_counter()
    threads = [threading.Thread(target=one_request) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return time.perf_counter() - start


for name, kind in (("one request at a time", HTTPServer), ("a thread per request", ThreadingHTTPServer)):
    server = kind(("127.0.0.1", PORT), Slow)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    took = five_at_once()
    server.shutdown()
    server.server_close()
    print(f"{name:24s} 5 requests took {took:.1f} s")
'''

HTTP_LISTING = '''GET /menu?table=7 HTTP/1.1
Host: shop.example
Accept: text/html
Cookie: session=ab12

HTTP/1.1 200 OK
Content-Type: text/html; charset=utf-8
Content-Length: 1532
Cache-Control: max-age=60

<!doctype html><html>... the page ...</html>'''

CURL = '''# Ask curl to time each phase of one real request (Linux, macOS, and Windows 10 or later all ship curl)
curl -s -o /dev/null https://example.com \\
  -w "dns %{time_namelookup}s  tcp %{time_connect}s  tls %{time_appconnect}s  first byte %{time_starttransfer}s  total %{time_total}s\\n"

# The same with every header and the TLS version shown
curl -sv -o /dev/null https://example.com 2>&1 | grep -E "Connected|SSL connection|^> |^< HTTP"

# On Windows PowerShell, call curl.exe so you get the real curl and not the Invoke-WebRequest alias
curl.exe -s -o NUL https://example.com -w "first byte %{time_starttransfer}s\\n"'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('server', 'What a server is', f'''
<h3>Start with a restaurant</h3>
<p>You sit down in a restaurant and you are hungry. You do not walk into the kitchen, open the fridge and start cooking. You tell a waiter what you want. The waiter carries a slip of paper to the kitchen, the cooks prepare the dish, and the waiter brings back a plate. You never see how the dish was made, and you do not need to. You only need to know how to ask.</p>
<p>The internet works in the same way. When you open a link, your browser is the guest. It does not have the page. It has to ask for it. Somewhere, perhaps in another country, a computer is switched on and running a program whose whole job is to wait for such questions and answer them. That program is a server. The program that asks is called the client. The question is called a request, and the answer is called a response.</p>
<p>The comparison helps in one more way. A kitchen does not start cooking until an order arrives, and a server is the same. It sits idle and waits. It never decides on its own to send you a page. The client always speaks first. This small rule explains a lot of later chapters, because sometimes we do want the server to speak first, for example to deliver a chat message, and special tricks are needed for that.</p>
<p>The comparison also has a limit. A kitchen can cook perhaps fifty dishes in an hour. One ordinary server can answer thousands of requests every second, because most answers are small and are only copied from memory or looked up. So do not carry the restaurant speed in your head. Carry the roles: one side asks, the other side waits and answers.</p>
<h3>Why the work is split between two computers</h3>
<p>You may think your own phone could simply keep everything itself. It could not, and an example shows why.</p>
<p>Take a shop with 50,000 products and one million customers. If every phone held its own copy of the product list, then changing one price would mean changing one million copies. Some phones are switched off, so they would keep showing the old price for days. Two customers could also both buy the last pair of shoes, because neither phone knows what the other one did.</p>
<p>With a server there is one trusted copy, in one place, and everybody asks it. A price is changed once and the next request sees it. The last pair of shoes can be sold once, because every buyer passes through the same place. That is the deep reason servers exist. They give many people one shared version of the truth. The rest of this course is about the trouble that follows from this good idea. If everybody depends on one place, that place can become too slow, too far away or broken, and we need ways to deal with each of those.</p>
{wwh('A server is a program that waits for requests on a network port and sends back answers. The computer it runs on is also called a server. A client is any program that sends it requests, such as a browser, a phone app or another server.',
     'Everything you do online, from a search to a payment, is clients asking servers. System design is the art of arranging many servers so that millions of these requests are answered fast, correctly and without stopping, even when parts break.',
     'The server program asks the operating system to listen on a port, for example 443 for HTTPS. When a connection arrives, the operating system hands it to that program. The program reads the request, does the work, often by asking other servers such as a database, and writes the response back.')}
<h3>How a request finds the right program</h3>
<p>Suppose your browser wants to talk to a server. It must answer two questions, in this order. The first is which computer, out of the billions connected to the internet. The second is which program on that computer, because one computer runs many programs at the same time.</p>
<p>The first question is answered by an IP address. It is a number given to a machine on a network, usually written as four small numbers with dots, such as 203.0.113.10. It works like the street address of a building. Networks around the world know how to pass a message along until it reaches the building with that address.</p>
<p>The second question is answered by a port. A port is a number between 1 and 65535 that a program reserves for itself. Think of one building with many counters inside, where counter 443 serves web pages and counter 5432 serves the database. A port is not a physical socket on the back of the computer. It is only a number that the operating system writes in a list, next to the name of the program that asked for it. The operating system is the main software of the machine, such as Linux or Windows, and it manages all the other programs.</p>
<p>When a program starts and says to the operating system that it wants every connection for port 443, we say the program is listening on port 443. From then on, each connection that arrives with the number 443 on it is handed to that program. If a connection arrives for a port that nobody has reserved, the operating system does not know whom to give it to. It sends back a short refusal at once. Your browser shows this as connection refused. It is a useful message, because it proves that the machine is alive and reachable. Only the program is missing.</p>
<p>Some port numbers have a common meaning that everyone agreed on. Secure web pages use 443 and plain web pages use 80. That is why you never type a port in the address bar. The browser sees https at the start of the address and quietly adds 443 for you.</p>
<p>The table below collects these words in one place, so you can return to it later.</p>
{table(['Word', 'Meaning', 'In the restaurant'], [
    ['Client', 'The program that asks: a browser, an app, a script, another service', 'The guest who orders'],
    ['Server', 'The program that answers, and the machine it runs on', 'The kitchen'],
    ['IP address', 'The number that finds one machine on the network, such as 203.0.113.10', 'The street address of the restaurant'],
    ['Port', 'A number from 1 to 65535 that finds one program on that machine', 'Which counter inside: bar, kitchen, desserts'],
    ['Request', 'One message asking for something: show this page, save this order', 'One order on a slip'],
    ['Response', 'The answer: the page, a status code, an error', 'The plate, or sorry, we are out of fish'],
    ['Process and thread', 'A running program, and one line of work inside it', 'The kitchen, and one cook in it']])}
<h3>Watch the operating system sort the requests</h3>
<p>In the next animation one machine has four programs listening. Requests arrive one after another, each with a port number on it. Before you press Step, look at the next port in the list and decide for yourself which program should receive it. Pay special attention to port 8080, and to what happens when several web requests arrive close together.</p>
{viz('sdports')}
<p>Two different things happened there, and they are easy to mix up. The request for port 8080 was refused, because no program had reserved that number. Waiting longer would not have helped. The extra web requests were not refused. The web server exists, but both of its workers were busy, so the requests stood in a line called the backlog until a worker became free. A refusal means nobody is there. A wait means somebody is there but busy. When you look at a broken system, telling these two apart is often the first step.</p>
{note('The same physical computer usually runs many servers at once: a web server on port 443, a database on 5432, Redis on 6379 and SSH on 22. The IP address finds the machine, and the port finds the program. Nothing listening on a port means the operating system answers with connection refused.', 'tip')}
<h3>Build a real server and talk to it</h3>
<p>A server can sound like something only large companies own. The program below is a complete one, and it runs on any laptop. It plays both roles so that you can see the whole conversation in one place. It is going to prove three things: that a server is only a program waiting on a port, that the client must speak first, and that a port with nobody behind it refuses.</p>
<p>Here is a real server and a real client in one short program. The server listens on a port, the client sends one request and prints the answer, and then the client knocks on a port where nobody listens.</p>
{real('hello_server', HELLO, {7: 'The port comes from the environment, so the page build and your computer can choose a free one.', 10: 'A handler class: one method per HTTP method. do_GET runs for every GET request.', 12: 'The body is just bytes. The server decides what to send back.', 13: 'Status line: 200 means OK.', 19: 'The server logs each request it sees. Here we print it so you can watch the order of events.', 23: 'Listen on 127.0.0.1, your own machine, with a thread per request.', 24: 'serve_forever waits for connections in a background thread, like a kitchen that never closes.', 27: 'The client side: open a TCP connection to the same address and port.', 28: 'Send one request line with a method and a path.', 36: 'A port with no program behind it refuses the connection straight away.'},
       why='It opens real network sockets on your machine.', needs=('http',))}
<p>Read the recorded output from the top. The first line appears when the server has reserved its port and started to wait. Nothing else happens until the client sends its request. The second line is printed by the server. It saw a GET request for the path /menu?table=7, and it came from 127.0.0.1. That address is special. It always means this same machine, so the client and the server here are two parts of one computer talking to each other. The next three lines are printed by the client after the answer came back: status 200, which means all is well, then the type of the content, then the text itself.</p>
<p>The last line is the test of the empty counter. The client tried the next port number, where nothing was listening, and the refusal came back at once. If you change the path in the client from /menu to /drinks and run it again, only the lines that mention the path will change. The server does not check whether such a page exists. It answers whatever it was programmed to answer, and this one repeats the path back to you.</p>
<h3>What the operating system does behind the scenes</h3>
<p>When the program asks to listen, the operating system creates a listening socket. A socket is one end of a network conversation, and a program reads from it and writes to it almost like a file. The listening socket itself never carries any pages. Its only job is to accept visitors. For every client that connects, the operating system creates a new, separate socket for that one conversation. This is how ten thousand browsers can all talk to port 443 on the same machine without their answers getting mixed up. Each conversation is identified by four values together: the address and port of the client, and the address and port of the server. The server side is the same for everyone, but the client side always differs.</p>
<p>Connections that have arrived but have not yet been picked up by the program wait in a line of limited length, which is the backlog you saw in the animation. If the program is too slow for too long, that line fills up and new clients cannot get in. They usually see a timeout rather than a refusal.</p>
<h3>A server is a role, not a kind of machine</h3>
<p>Many people picture a server as a special, powerful kind of computer. Data centres do use strong machines, but strength is not what makes something a server. The role does. Your laptop became a server the moment the program above started to listen. The same machine is even a client and a server at the same time. The shop web server answers your browser, and a moment later it becomes a client itself when it asks the database for the prices.</p>
<p>Keep this sentence from the lesson. A server is a program that waits on a port and answers, the IP address finds the machine, and the port finds the program.</p>
{see('python', 'py-sockets', 'Sockets in Python', 'The layer under this program: how a socket is opened, bound, listened on and read, byte by byte.')}
''', kw=['server', 'client', 'IP address', 'port', 'request', 'response', 'process', 'listening socket', 'connection refused'])

K.lesson('path', 'The journey of one request', f'''
<h3>From your finger to the page</h3>
<p>You type shop.example/menu and press Enter. About a fifth of a second later the page appears. It feels like one event, but it is a chain of small journeys, and each one must finish before the next can begin. Once you can name every link of this chain, a slow or broken website stops being a mystery. You can point at the link that is to blame.</p>
<p>Think of phoning a shop you have never called before. First you must find the number, so you look it up. Then you dial and wait until somebody picks up and says hello. If you want to talk about something private, you first make sure that you really reached the shop and that nobody else is listening. Only after all of that do you ask your real question. Then somebody in the shop walks to the shelf, checks, returns and tells you the answer. A web request has the same parts in the same order.</p>
<h3>Before the question can be asked</h3>
<p>The first link is the name. People remember shop.example, but networks only understand IP addresses. DNS, the Domain Name System, is the phone book that turns one into the other. Your computer asks a helper called a resolver, which is often run by your internet provider. The resolver finds the answer and hands it back, together with a time in seconds that says how long the answer may be remembered. During that time your computer does not need to ask again.</p>
<p>The second link is the connection. The internet itself only throws small packets from machine to machine, and it promises nothing. Packets can get lost or arrive in the wrong order. TCP, the Transmission Control Protocol, adds the promises. It numbers the data, asks again for lost pieces and puts everything back in order. Before it can do that, both sides must agree to start. Your computer sends a packet that says it would like to talk, the server replies that it agrees, and your computer confirms. This is called the three way handshake. Your computer can send data together with the confirmation, so the delay you feel is one trip to the server and one trip back.</p>
<p>That trip there and back has a name you will meet in every chapter. It is the round trip time, written RTT. If the server is 40 ms away in this sense, then every time your computer has to ask something and wait for the reply, 40 ms pass, no matter how fast both computers are.</p>
<p>The third link is privacy. TLS, Transport Layer Security, is what puts the s in https. The server shows a certificate, which is a kind of passport proving that it really is shop.example, and both sides agree on a secret key. After this, anyone who watches the network sees only scrambled bytes. With the current version, TLS 1.3, this costs one more round trip on a new connection.</p>
<p>Notice what has happened so far. Several round trips have passed, and your browser has not yet asked for the menu.</p>
<h3>Inside the data centre</h3>
<p>Now the request leaves. It takes half a round trip to arrive, because it only travels one way. The first machine that receives it is usually not the one that will answer it. It is a load balancer, which stands at the door and passes each request to one of several identical app servers. A busy site needs many app servers, both to share the work and to keep going when one of them breaks.</p>
<p>The app server runs the code that the company wrote. It reads who you are and what you asked for, and it works out which data it needs. The data lives in a database, which stores everything safely on disk. Asking the database takes several milliseconds and the database is shared by everybody, so most systems first look in a cache. A cache is a small, very fast store in memory that remembers recent answers. If the menu is there, that is a cache hit, and the database is not disturbed at all. If it is not there, that is a cache miss. The app asks the database and then leaves a copy in the cache for the next person.</p>
<p>Then the answer travels back, which is the other half of the round trip, and your browser draws the page. Here is the whole chain in order.</p>
{steps('The stops of one request', [
    '<b>DNS</b>: the browser asks a resolver for the IP address of the name. The answer is cached for a while, the time to live, so the next visit skips this.',
    '<b>TCP</b>: the client and the server exchange SYN, SYN-ACK and ACK. One round trip before any data can go.',
    '<b>TLS</b>: they agree encryption keys and the server proves who it is with a certificate. TLS 1.3 needs one more round trip for a new connection.',
    '<b>HTTP request</b>: the browser sends GET /menu with headers such as Host and Cookie.',
    '<b>Load balancer</b>: the front door picks a healthy app server and forwards the request inside the data centre.',
    '<b>App server</b>: your code runs. It checks the session, works out what data it needs and builds the answer.',
    '<b>Cache, then database</b>: it looks in an in memory cache first. On a miss it queries the database and saves the result in the cache.',
    '<b>Response</b>: the status, headers and body travel back over the same connection, and the browser draws the page.'])}
<h3>Follow the clock</h3>
<p>The animation below adds one link of the chain on each Step and keeps a running total of the time. Run the first visit from beginning to end. Watch how much time has passed at the moment the request finally leaves your browser. Then choose the return visit and compare.</p>
{viz('sdreqpath')}
<p>On the first visit most of the clock was used up before any server did useful work. On the return visit the address was remembered, the connection was still open and the answer was in the cache, so whole links of the chain disappeared. Nobody made a computer faster. The gain came from steps that did not have to happen.</p>
<h3>The same sum by hand</h3>
<p>Take a round trip of 40 ms and a first visit. Let the DNS answer take 60 ms, which is one round trip plus 20 ms for the resolver to do its own search. TCP costs one round trip, 40 ms, which brings us to 100 ms. TLS 1.3 costs one more, and now we are at 140 ms. The request travels one way, 20 ms, making 160 ms. The load balancer and the app code use 6 ms, the look in the cache 1 ms, and the database 10 ms, making 177 ms. The answer travels back in 20 ms. The total is 197 ms.</p>
<p>Now separate the two kinds of time. The machines that did the work used 6 + 1 + 10 = 17 ms. The network used the other 180 ms. That is 91 percent of the total. If a team worked for a month and made the database twice as fast, the visitor would save 5 ms out of 197 and notice nothing. If the same team made sure the connection could be reused, the visitor would save 80 ms.</p>
<p>The next program does this sum for you, so you can try your own numbers.</p>
{run('journey')}
<p>The program prints the same 197 ms, link by link, and the last line shows the network share of 91 percent. Now change rtt from 40 to 200, which is roughly what a user on the far side of the world may have. The 17 ms of server work does not move, but every line that involves a trip grows five times. This is why a site can feel quick in the office of the team that built it and slow for customers in another country, while the servers report that all is fine.</p>
<p>Put rtt back to 40, then change reuse and cache_hit to True, one at a time. Reusing the connection saves two round trips, which is 80 ms. The cache hit saves the database query, which is 10 ms. With a far server at 200 ms, reuse saves 400 ms and the cache hit still saves only 10. The cache is worth having for another reason. It protects the database from doing the same work thousands of times, as a later lesson shows.</p>
<p>The table sums up each stop, what it usually costs and which chapter teaches how to make it cheaper. The numbers are typical sizes to build a feeling, not promises. In the lesson on tools you will measure your own.</p>
{table(['Stop', 'Typical cost', 'What makes it cheaper', 'Chapter'], [
    ['DNS lookup', 'One round trip to a resolver, often under 50 ms, free when cached', 'Long enough TTLs, resolvers close to users', 'Networking that changes designs'],
    ['TCP and TLS', 'One round trip each, so two for HTTPS over TCP with TLS 1.3', 'Reusing connections, HTTP/3 over QUIC, servers closer to users', 'Networking that changes designs'],
    ['Load balancer', 'About a millisecond inside a data centre', 'Health checks and connection reuse to the app servers', 'Load balancers, proxies and gateways'],
    ['App code', 'A few milliseconds when it does little', 'Doing less, doing it in parallel, no slow calls in a loop', 'Anatomy of a production service'],
    ['Cache', 'Under a millisecond', 'A good hit rate and a clear invalidation rule', 'Caching patterns and failures'],
    ['Database', 'A few milliseconds for an indexed read, far more for a scan', 'Indexes, replicas, sharding', 'Data and storage section']])}
{note('Most of the time of a fast page is not your code. It is round trips across the network. That is why the cheapest speed ups in system design are about not travelling: reuse a connection, cache the answer, or put a server closer to the user.', 'tip')}
{see('system-design', 'sd-networking', 'Networking that changes designs', 'Each handshake on this path in detail: TCP, TLS 1.3, HTTP/2, HTTP/3 and QUIC, DNS TTLs, anycast and BGP.')}
<h3>What this chain does not show</h3>
<p>Real pages repeat this story many times. The first answer is usually only the skeleton of the page. It mentions pictures, styles and scripts, and the browser must ask for each of those too. Browsers soften the cost by reusing the open connection and by asking for several files at the same time, which the next chapter explains.</p>
<p>The savings also have a price. An open connection that waits to be reused takes up memory on the server. A remembered DNS answer can become wrong when the site moves to a new address, and visitors then knock on the old door until the answer expires. A cached menu can show yesterday's price. Every shortcut in this course has this shape. We remember something to save a trip, and in return we risk that what we remember is out of date.</p>
<h3>Why a stronger server often changes nothing</h3>
<p>When a page is slow, the first idea of most beginners is to buy a stronger server. The sum above shows why that often changes nothing. A stronger server only shrinks the 17 ms. Always find out where the time goes before choosing the cure.</p>
<p>Keep this from the lesson. One click is a chain of trips, each must finish before the next, and the fastest trip is the one that never has to be made.</p>
''', kw=['request path', 'DNS', 'TCP handshake', 'TLS handshake', 'load balancer', 'app server', 'cache', 'database', 'round trip'])

K.lesson('http', 'Inside an HTTP request and response', f'''
<h3>Why both sides need an agreed shape</h3>
<p>By now we have a private, reliable connection. It can carry any bytes from one side to the other. That is not enough. Picture two people on a clear phone line who speak different languages. Every sound arrives perfectly and nothing is understood. The two programs need an agreement about what the bytes mean, such as where a message starts, where it ends and what is being asked.</p>
<p>A kitchen solves this with a printed order slip. The table number is always at the top, the dish in the middle, and special wishes at the bottom. A new cook can read the slips on the first day, because every slip has the same shape. HTTP, the Hypertext Transfer Protocol, is that printed slip for the web. A protocol is simply a set of rules that both sides follow. Because the rules are public, a browser made by one company can talk to a server written by a stranger thirty years later.</p>
<h3>The four parts of a request</h3>
<p>The first part is the method, a single word in capital letters that says what kind of action you want. GET means please show me something. POST means please take this and do something with it, such as creating an order. The second part is the target, which says what the action is about, for example /menu. It may carry extra details after a question mark, such as ?table=7.</p>
<p>The third part is a list of headers. Each header is one line with a name, a colon and a value. Headers are notes about the message, in the way an envelope carries notes about the letter. One header says which site you want, because a single server may host hundreds of sites on the same address. Another carries a cookie. HTTP itself forgets you after every answer. A server that wants to remember that you are logged in gives your browser a small token, and the browser sends the token back with each request. The fourth part is the body, the actual content you are sending. A GET usually has none. A POST that places an order carries the order in its body.</p>
<p>An empty line separates the headers from the body. It looks like nothing, but it is how the reader knows that the notes are over and the content begins.</p>
<h3>The parts of a response</h3>
<p>The answer has almost the same shape. In place of a method and a target, its first line holds a status code, a three digit number that says how things went. After that come headers, an empty line and the body, which is the page itself. Here is one full exchange, written out as it would appear in version 1.1 of the protocol.</p>
{cfg('One request and its response, as text', HTTP_LISTING, {1: 'The request line: method, target and protocol version.', 2: 'Host says which site on this IP address you want. One machine can serve many sites.', 4: 'Cookies carry the session, so the server knows who you are.', 5: 'An empty line ends the headers. A GET has no body.', 6: 'The status line: 200 OK.', 8: 'Content-Length tells the client how many bytes of body follow.', 9: 'Cache-Control says any cache may keep this answer for 60 seconds.'}, 'http')}
<p>Look at the header named Content-Length. The connection stays open after the answer so that it can be reused, so the client cannot simply wait for the line to go quiet. It needs to know how many bytes belong to this answer. The server says 1532, the client reads exactly that many, and it knows that anything after them belongs to the next answer.</p>
<p>Next, a program takes the raw text of a request apart in the way a server does. There is no magic library in it. It cuts at the empty line, then cuts the top into lines, then cuts the first line at its spaces.</p>
{run('parse')}
<p>The output shows the pieces that were hidden in one block of text. The method is GET. The path is /menu, and the part after the question mark has been split away as the query. The header names were turned into small letters, because the rules say that Host and host mean the same thing. The body is empty, printed as two quote marks, which is normal for a GET. Every web framework you will ever use does this work before your own code runs. When you later write a function that receives a request object with a path and headers, you will know where they came from.</p>
<h3>Two promises hidden in the method</h3>
<p>The method is more than a label. It makes a promise to everyone on the way, including browsers, caches and load balancers. To see why that matters, imagine you press Pay and the screen freezes. No answer arrives. Two very different things may have happened. Perhaps your request got lost on the way and no money moved. Perhaps the server took the money and only its reply got lost. From where you sit, both look exactly the same.</p>
<p>If you only wanted to read the menu, this would not matter. You would ask again. Reading twice harms nobody. A request that changes nothing on the server is called safe, and GET is safe.</p>
<p>Some requests do change something, yet can still be repeated without harm. Suppose you send a request that says set my address to 12 Lake Road. If it arrives twice, your address is still 12 Lake Road. Such a request is called idempotent, which means that doing it twice leaves things as if it had been done once. PUT, which replaces a thing with the version you send, and DELETE are idempotent. A light switch that has separate On and Off buttons behaves like this. Pressing On five times gives the same light as pressing it once.</p>
<p>Now compare a request that says charge 500 rupees. If that arrives twice, 1,000 rupees are gone. POST makes no promise, so nobody on the way may repeat it blindly. The table shows which promise belongs to which method.</p>
{table(['Method', 'Meaning', 'Safe', 'Idempotent'], [
    ['GET', 'Read a resource', 'Yes', 'Yes'],
    ['HEAD', 'Like GET, headers only', 'Yes', 'Yes'],
    ['POST', 'Create something or run an action', 'No', 'No'],
    ['PUT', 'Replace a resource with this one', 'No', 'Yes'],
    ['PATCH', 'Change part of a resource', 'No', 'Not by default'],
    ['DELETE', 'Remove a resource', 'No', 'Yes']])}
{fx('Safe and idempotent', '<p><b>Safe</b>: the request does not change anything on the server. <b>Idempotent</b>: sending it twice has the same effect as sending it once. RFC 9110 defines both. Only idempotent requests may be retried blindly after a timeout.</p>', key=True)}
<p>These promises only hold if the programmer keeps them. Nothing stops a careless developer from writing a GET that deletes a record. It works in testing. Then a search engine visits every link on the site, as search engines do, and the records vanish. The crawler did nothing wrong. It trusted the promise that a GET is safe.</p>
<h3>Reading the answer number</h3>
<p>The status code tells you how it went, and the first digit already tells most of the story. A code that starts with 2 means success. A 3 means the thing you want is somewhere else, or that the copy you already have is still good. A 4 means the request itself was at fault, so sending the same thing again will fail again. A 5 means the request may have been fine but the server side failed, so trying later could work. This difference between 4 and 5 decides who has to act. For a 404, someone must fix the address. For a 500, someone must look at the server.</p>
{table(['Status class', 'Meaning', 'Examples a designer meets'], [
    ['2xx', 'It worked', '200 OK, 201 Created, 204 No Content'],
    ['3xx', 'Look somewhere else', '301 Moved Permanently, 302 Found, 304 Not Modified'],
    ['4xx', 'The client made a mistake', '400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 429 Too Many Requests'],
    ['5xx', 'The server side failed', '500 Internal Server Error, 502 Bad Gateway, 503 Service Unavailable, 504 Gateway Timeout']])}
{note('A 502 or 504 usually comes from a proxy or load balancer, not from your code. 502 means the server behind it gave a broken answer or none, and 504 means it did not answer in time. Reading the status class tells you which box on the path to look at first.', 'warn')}
{deep('Why idempotency matters so much later', '<p>Networks lose replies. When a client times out it cannot tell whether the server did the work or not. If the request was a GET, it can simply ask again. If it was a POST that moved money, asking again may move it twice. Later chapters solve this with idempotency keys, deduplication and the outbox pattern. The habit starts here: for every endpoint, ask what happens if it is called twice.</p>')}
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Idempotency keys, safe retries and the transactional outbox, shown on a real customer integration.')}
<h3>POST does not mean private</h3>
<p>It is common to hear that POST is secure and GET is not, because the details of a GET are visible in the address bar. Neither method hides anything on the network. Privacy comes from TLS, which scrambles the whole message, including the path. There is still a good reason not to put a password in a GET. Addresses are saved in browser history and in server logs, so the secret would be written down in places you do not control.</p>
<p>Keep this from the lesson. HTTP is an agreed shape for questions and answers, the method makes a promise about what repeating it will do, and the first digit of the status says who has to act.</p>
''', kw=['HTTP', 'method', 'GET', 'POST', 'status code', 'headers', 'body', 'safe', 'idempotent', '502', '504'])

K.lesson('boxes', 'The boxes of a typical web system', f'''
<h3>Let a small shop grow</h3>
<p>Drawings of large systems can be frightening. They show ten or more boxes with arrows in every direction. The best way to understand such a drawing is to never see it all at once. We will start with one box and add another only when something hurts. Each box will then have a reason, and you will remember the reason more easily than the picture.</p>
<p>Imagine a small online bakery. On the first day there is one computer. It runs the app code and it also keeps the database. Ten people visit. Everything works, and this is a perfectly good design. Adding anything more would be wasted effort.</p>
<h3>The first pain: two hungry programs on one machine</h3>
<p>The bakery becomes known and a few hundred people visit at the same time. The app code wants the processor and the database wants the memory. They take from each other and both become slow. So we move the database to its own machine. Now each can have the kind of machine that suits it. The price is that every question to the database now crosses the network, which costs a fraction of a millisecond each time.</p>
<h3>The second pain: one app server is not enough</h3>
<p>Before a festival thousands of visitors arrive, and the single app server cannot keep up. We could buy a bigger machine. That works for a while, but there is always a biggest machine, and if it stops, the shop is closed. So we run several copies of the app instead, and we put a load balancer in front to hand out the requests. This only works if any copy can serve any visitor. If the shopping basket were kept in the memory of copy number one, then a visitor who is sent to copy number two would find an empty basket. So the copies must not keep anything about a visitor for themselves. They put it in a shared place. We call such servers stateless, and this one habit is what makes it possible to add or remove copies at any time.</p>
<h3>The third pain: the same question again and again</h3>
<p>Now there are ten app servers, and all of them ask one database. Look at what they ask. Nine out of ten requests want today's menu, which changes once a day. The database works out the same answer thousands of times. So we add a cache, a fast store in memory. The app looks there first, and only the rare miss reaches the database. The price is that when the baker changes the menu, the cache still holds the old one until it is cleared or expires.</p>
<h3>The fourth pain: slow jobs that make people wait</h3>
<p>When an order is placed, the app also sends an email and prepares an invoice. The email service sometimes needs three seconds, and the customer stares at a spinning wheel for a job they do not care about at that moment. So the app writes a short note that says send the email for order 88, puts it in a queue, and answers the customer at once. A queue is a waiting line for jobs. Separate programs called workers take notes from the line and do them. If the email service is down for ten minutes, the notes wait safely and no order is lost.</p>
<h3>The last pains: big files, far visitors and search</h3>
<p>Photos of cakes are large, and a database is an expensive place to keep them. They go to object storage, which is made to hold huge numbers of files cheaply. Visitors far away wait long for these photos because of the distance, so a content delivery network, or CDN, keeps copies in many cities and serves each visitor from a near one. Finally, customers want to type choc cake and find Chocolate Cake. An ordinary database is poor at such loose matching, so a search index is added, which works like the index at the back of a book.</p>
<p>That is the whole drawing. The table lists the same boxes with their one job, so you can use it as a map for the rest of the course.</p>
{table(['Box', 'Its one job', 'Restaurant picture', 'Where it is taught'], [
    ['Client', 'Shows the user interface and sends requests', 'The guest', 'This chapter'],
    ['DNS', 'Turns names into addresses', 'The phone book', 'Networking that changes designs'],
    ['CDN', 'Keeps copies of files and pages close to users', 'A kiosk on every corner with the popular snacks', 'CDNs and the edge'],
    ['Load balancer', 'Spreads requests over healthy servers', 'The host who seats guests', 'Load balancers, proxies and gateways'],
    ['App servers', 'Run the business logic, keep no user state of their own', 'The cooks', 'Anatomy of a production service'],
    ['Cache', 'Answers repeated questions from memory', 'Ready made sauces', 'Caching patterns and failures'],
    ['Database', 'Keeps the true data safely on disk', 'The storeroom with the stock book', 'Data and storage section'],
    ['Queue and workers', 'Holds slow jobs and does them in the background', 'The order rail and the delivery van', 'Queues and async work'],
    ['Object storage', 'Keeps big files such as photos and videos', 'The cold store', 'Object and blob storage'],
    ['Search index', 'Finds things by words, fast', 'The menu index', 'Search and typeahead']])}
<h3>Which work may wait</h3>
<p>The queue deserves a closer look, because deciding what may wait is one of the most useful choices a designer makes. Work that is done while the customer waits is called synchronous. Work that is written down now and done later is called asynchronous. A good test is to think about what the customer needs to know before leaving the page. They need to know that the order was accepted, so saving the order must be synchronous. They do not need to know that the invoice file exists, so making it can wait.</p>
<p>Here is the effect in numbers. Saving the order takes 20 ms, the email 3,000 ms and the invoice 480 ms. Done one after another, the customer waits 3,500 ms. With a queue, the customer waits for the save and for the writing of two short notes, about 1 ms each, so roughly 22 ms. The total work did not shrink. It only moved to a place where nobody is watching it.</p>
<p>The cost is that the system must now be honest about work that is not finished. The screen should say that the invoice is being prepared, a job that fails must be tried again, and somebody must notice when the waiting line keeps growing.</p>
{versus('Do the work now or later', ['', 'Synchronous', 'Asynchronous with a queue'], [
    ['The user', 'Waits for the answer', 'Gets an accepted reply now and the result later'],
    ['Good for', 'Reads and short writes', 'Emails, video encoding, reports, anything slow'],
    ['When a part is slow', 'The user waits or times out', 'Jobs wait in the queue, the site stays fast'],
    ['Cost', 'Simple', 'A queue, workers, retries and a status to show']],
    'Answer the user from the fast path, and push slow work to a queue.')}
{note('Draw the boxes from left to right in the order a request meets them. Then walk one request through the drawing out loud. If a box has no request passing through it, ask why it is there.', 'tip')}
{see('system-design', 'sd-load-balancing', 'Load balancers, proxies and gateways', 'The front door in depth: layer 4 and layer 7, health checks, draining and global load balancing.')}
{see('system-design', 'sd-caching', 'Caching patterns and failures', 'Cache aside to write behind, stampedes and hot keys, run on a real Redis.')}
<h3>The fewest boxes that work</h3>
<p>Beginners often draw every box in the first minute of a design, because large companies have them all. Each box is one more thing that can break, one more thing to pay for and one more thing to understand at three in the morning. A senior designer starts with the fewest boxes that work and can name the pain that each extra box removes. If you cannot name the pain, leave the box out.</p>
<p>Keep this from the lesson. Every box in a large system was added to remove one particular pain, and it brought one new problem along with it.</p>
''', kw=['architecture', 'CDN', 'load balancer', 'app server', 'cache', 'database', 'queue', 'object storage', 'search index', 'synchronous', 'asynchronous'])

K.lesson('many', 'How one server answers many people at once', f'''
<h3>The cook and the oven</h3>
<p>Picture a cook who prepares a pizza in one minute and then puts it in the oven for nine. If the cook stands in front of the oven and watches, one pizza takes ten minutes and six pizzas take an hour. Nobody in a real kitchen works like that. While the first pizza bakes, the cook prepares the second, and then the third. The oven time still passes for each pizza, but the times overlap.</p>
<p>A server is in the same position. Suppose a request takes 50 ms. If you look inside, the processor is often busy for only 2 or 3 ms of that. The rest is waiting for the database, or for another service, to reply. Programmers call this waiting on I/O, short for input and output. A server that waits in front of the oven wastes almost all of its strength.</p>
<p>Handling many requests in overlapping time is called concurrency. It is not the same as doing things at the very same instant. One cook with an oven is concurrent, because several pizzas are in progress although there is only one pair of hands. Two cooks who knead dough at the same moment are parallel. A server with one processor core can be concurrent. It needs several cores to be parallel.</p>
<h3>One worker and a growing line</h3>
<p>First, look at the bad case. The animation has a single worker and six web requests in a row. A worker is one line of work inside the server, and it deals with one request at a time. Watch the length of the backlog.</p>
{viz('sdports', workers=1, hold=2, reqs='443 443 443 443 443 443')}
<p>Each request on its own was quick, but the later ones spent most of their life standing in line. A visitor cannot tell the difference between a slow server and a long line. Both feel slow. That is why measuring only how long the work takes hides the real problem. You must also measure the wait before the work.</p>
<h3>Two workers, worked out by hand</h3>
<p>Now take two workers. Each request keeps a worker for 50 ms, and requests arrive at 0, 0, 10, 20, 20 and 30 ms. The first two find free workers and finish at 50. The third arrives at 10, finds both busy and must wait until 50. Its wait is 40 ms, and it finishes at 100. The fourth arrives at 20, takes the other worker at 50, waits 30 ms and also finishes at 100. The fifth arrives at 20, and the next free moment is 100, so it waits 80 ms and finishes at 150. The sixth arrives at 30, waits 70 ms and finishes at 150 as well.</p>
<p>The work was 50 ms for everyone, but the fifth visitor experienced 130 ms, because 80 ms of waiting came first. The program below prints the same schedule. Change workers to 3 or 6 and see the waits shrink.</p>
{run('pool')}
<p>With six workers nobody waits, because there are only six requests. This suggests a simple question that every team must answer: how many workers are enough. There is a small and beautiful rule for it. Count how many requests arrive in one second and multiply by how many seconds each stays inside. If 200 arrive per second and each stays 0.05 seconds, then 200 × 0.05 = 10 requests are inside at any moment on average. You need at least 10 workers, and some extra, because arrivals come in bursts and not evenly. The rule is called Little's law.</p>
<h3>The same thing with a real server</h3>
<p>Numbers on paper are easy to believe and easy to forget. So here is a real experiment. The same request handler pauses for 0.2 seconds, as if a database were thinking. Five clients call at the same moment. The first server handles one request at a time. The second starts a new thread for each request. A thread is a separate line of work inside one program, and the operating system switches between threads very quickly.</p>
{real('workers', WORKERS, {14: 'Every request sleeps 0.2 s, like a wait for the database. The processor is idle during the sleep.', 33: 'Five clients at the same moment, each in its own thread.', 41: 'HTTPServer handles one request at a time. ThreadingHTTPServer starts a thread for each.', 42: 'The same handler, the same port, only the server style changes.'},
       why='It starts real servers and sends real concurrent requests.', needs=('http',))}
<p>The first server needed 1.0 second, which is 5 × 0.2, because each client had to wait for all the ones before it. The second needed 0.2 seconds for all five together, because all five pauses overlapped. Nothing about the machine changed, and no request became faster. The only change was that nobody stood in front of the oven.</p>
<p>Be careful with the lesson you draw from this. The handler was only sleeping. If each request had spent those 0.2 seconds calculating, then five threads on one processor core would have fought over the same pair of hands, and the total would have stayed close to 1 second. Overlap helps with waiting. It does not create more computing power.</p>
<h3>Four ways to avoid standing at the oven</h3>
<p>The oldest way is to start a whole copy of the program for each request. It is like opening a separate small kitchen for each guest. An accident in one kitchen cannot hurt the others, but kitchens are large and slow to build.</p>
<p>The second way is a pool of threads. A fixed team of cooks shares one kitchen, and each cook looks after one order from start to finish. The code is easy to write and to read. The limit is the size of the team. When all the cooks are waiting for ovens, the next guest waits too, even though nobody is truly working.</p>
<p>The third way is an event loop. There is one very quick cook who never waits. The cook puts a pizza in the oven, sets a timer and turns to the next order. When a timer rings, the cook finishes that pizza. One thread can look after thousands of slow connections like this. The danger is a task that needs the hands for a long time, such as resizing a large photo. While the cook does that, every timer rings and nobody answers.</p>
<p>The fourth and newest way gives you the simple style of the second with most of the reach of the third. The language itself provides very light threads, so light that you can have a hundred thousand of them, and it moves them on and off a few real threads whenever they wait. Go calls them goroutines, and Java has had virtual threads as a finished feature since version 21.</p>
<p>The table puts the four next to each other. To choose, think about what your requests do. If they mostly wait on other services and there are many of them, choose an event loop or light threads. If they mostly calculate, no model will save you, and you need more processor cores or a queue with workers.</p>
{table(['Model', 'How it serves many', 'Good at', 'Watch out', 'Seen in'], [
    ['A process per request', 'The operating system runs a copy of the program for each', 'Isolation, one crash hurts one request', 'Memory per process, slow to start', 'Classic CGI, PHP-FPM pools'],
    ['A thread pool', 'A fixed number of threads, each serves one request at a time', 'Simple code that waits on I/O', 'Pool size caps concurrency, threads cost memory', 'Tomcat in Spring Boot, gunicorn threads'],
    ['An event loop', 'One thread switches between many requests while each waits on I/O', 'Many slow or idle connections', 'One slow CPU task blocks everyone', 'Node.js, Python asyncio, nginx'],
    ['Virtual threads or goroutines', 'Cheap threads scheduled by the runtime onto a few real ones', 'Simple blocking code at huge concurrency', 'Shared pools and locks still limit you', 'Go, Java 21 virtual threads, Rust Tokio tasks']])}
{fx('Concurrency a server needs', '<p>requests in flight = arrival rate × time each request spends inside. At 200 requests per second and 50 ms each, about 10 are inside at once. This is Little\u2019s law, and it tells you the pool size to start from.</p>', key=True)}
{note('Adding workers helps only while the thing they wait for can keep up. If every worker waits on one database that is already at its limit, more workers just make a longer line at the database.', 'warn')}
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Little\u2019s law worked through with a waiting line simulation, plus 429s and backoff when a dependency says slow down.')}
{see('python', 'py-asyncio', 'asyncio in Python', 'How one event loop thread serves many waiting requests, with real programs.')}
<h3>When more workers make things worse</h3>
<p>It is tempting to answer every slowdown by adding workers. Suppose the database can handle 20 questions at once. With 20 workers it is busy but fine. With 200 workers, 200 questions reach it together. They fight for the same disk and the same memory, each one takes longer, and soon all of them are slow. The line did not disappear. It moved from the door of the server, where it was harmless, to the inside of the database, where it hurts everyone. A limit on the number of workers is not a weakness. It protects the thing behind them.</p>
<p>In a running system you notice this by watching two numbers together: how many requests are inside, and how long the database takes to answer. If both rise at the same time, more workers will not help.</p>
<p>Keep this from the lesson. Requests mostly wait, a good server uses that waiting time for other requests, and Little's law tells you how many are inside at once.</p>
''', kw=['concurrency', 'thread pool', 'event loop', 'worker', 'backlog', 'blocking I/O', 'Little\u2019s law', 'virtual threads'])

K.lesson('tools', 'See it for yourself: curl, the browser and your own server', f'''
<h3>From believing to seeing</h3>
<p>So far you have trusted the numbers in this chapter. Now you will measure the same chain on your own computer, against a real website. It takes ten minutes, and it changes how the rest of the course feels, because a round trip stops being a word and becomes something you have timed.</p>
<p>The tool is called curl. It is a small program that makes a web request from the command line, without drawing any page. Think of it as a browser with the picture switched off, so that only the conversation is left. It has a stopwatch for each link of the chain. If you have never used a command line, it is the window called Terminal on macOS and Linux and PowerShell on Windows. You type one line, press Enter and read the reply.</p>
{setup('curl and Python on Windows, macOS and Linux', [
    ('Windows 10 or 11', 'curl is built in. Open PowerShell and type <code>curl.exe --version</code>. Install Python 3.14 from python.org or with <code>winget install Python.Python.3.14</code>, then check <code>py --version</code>.'),
    ('macOS', 'curl is built in. Install Python with the installer from python.org or <code>brew install python@3.14</code>, then check <code>python3 --version</code>.'),
    ('Linux', 'Install with your package manager, for example <code>sudo apt install curl python3</code> on Debian or Ubuntu, or <code>sudo dnf install curl python3</code> on Fedora.'),
    ('Any system', 'Download hello_server.py from the first lesson and run <code>python3 hello_server.py</code>. It picks port 8601 unless you set SD_HTTP_PORT.'),
    ('Browser', 'Open the developer tools (F12 or Cmd Option I), choose the Network tab, reload a page and hover over the timing bar of the first request.')])}
<h3>Ask curl to hold the stopwatch</h3>
<p>The first command below makes one request and throws away the page itself, because we only want the times. The part after -w is a sentence with blanks in it, and curl fills in each blank with a measured value. The second command shows the conversation itself, including the certificate step and the headers you met in the HTTP lesson.</p>
{cfg('Timing a real request with curl', CURL, {3: 'time_namelookup is the DNS lookup, time_connect adds TCP, time_appconnect adds TLS, time_starttransfer is the first byte.', 6: 'Verbose mode prints the address it connected to, the TLS version and the request and response lines.', 9: 'In PowerShell, curl is an alias for another command, so type curl.exe.'}, 'bash')}
<h3>How to read the numbers</h3>
<p>There is one trap here, and almost everyone falls into it once. The timers do not show how long each step took. Each one shows how much time had passed since the very start when that step was finished. It is like the times called out to a runner at each corner of the track. To know how long one section took, you subtract the time at its start from the time at its end.</p>
<p>Say curl prints dns 0.012, tcp 0.052, tls 0.094 and first byte 0.141. The address was known after 12 ms. The TCP handshake took 52 − 12 = 40 ms, and since that handshake is one round trip, you have just measured the RTT to that server. The TLS handshake took 94 − 52 = 42 ms, almost the same, which fits what you learned about TLS 1.3 needing one round trip. From there to the first byte took 141 − 94 = 47 ms. One round trip of about 40 ms is hidden in that number, because the request had to travel there and the answer back. So the server itself needed only about 7 ms.</p>
<p>That last step is worth practising. The time to first byte is often blamed on the server, when most of it is distance. Taking away one round trip gives you a fair idea of what the server really did.</p>
{table(['curl timer', 'Ends when', 'Stop on the path'], [
    ['time_namelookup', 'The IP address is known', 'DNS'],
    ['time_connect', 'TCP is connected', 'TCP handshake'],
    ['time_appconnect', 'TLS is set up', 'TLS handshake'],
    ['time_starttransfer', 'The first byte of the answer arrives', 'Server work plus one round trip'],
    ['time_total', 'The last byte arrives', 'Plus the transfer of the body']])}
{note('Every curl timer is counted from the start, not from the end of the stop before it. To get the TLS handshake alone, subtract time_connect from time_appconnect.', 'warn')}
{lab('Trace your own request', 'Run the curl timing command three times against a site near you and a site on another continent. Write down each timer. Work out the round trip time from time_connect minus time_namelookup, then check that the TLS handshake takes about one more round trip. Then run hello_server.py, change the path in the program, and add a second endpoint that returns 404 for unknown paths.')}
{see('linux', 'networking', 'Networking on Linux', 'ip, ss, dig and curl on the command line, for when you need to look under the hood of a server.')}
<p>The browser can show the same thing as a picture. In the Network tab each file has a coloured bar, and the colours stand for the same links: name lookup, connection, TLS, waiting and download. Load a page twice and compare the bars of the first file. On the second load the first three colours are usually missing. That is connection reuse and caching, visible on your own screen.</p>
<p>Your numbers will change each time you measure, because the network is shared with other people. Never trust a single measurement. Repeat it several times and look at the usual value and at the worst value. A later chapter explains why the worst values deserve so much attention.</p>
<p>Keep this from the lesson. The timers count from the start, so subtract to get each step, and take one round trip away from the first byte before you judge the server.</p>
''', kw=['curl', 'time_namelookup', 'time_connect', 'time_appconnect', 'time to first byte', 'Network tab', 'setup', 'lab'])

K.lesson('fails', 'What can go wrong on the way', f'''
<h3>An error message is a clue</h3>
<p>Imagine a letter that never got an answer. You could shout that the post does not work, or you could ask how far it got. If it came back stamped address unknown, the address is wrong. If it came back stamped moved away, the house exists but the person does not live there. If nothing ever came back, it may be lost anywhere on the way. Each outcome points at a different place.</p>
<p>A failed web request is the same. The chain has a fixed order, and each link can only be reached if all the links before it worked. So an error from one link proves that everything before it is healthy. This is a powerful idea. If you see a certificate error, you already know that DNS gave an address and that the TCP connection opened, because TLS comes after both. In one glance you have ruled out half of the system.</p>
<h3>Walk down the chain</h3>
<p>If the message says that the host could not be resolved, the chain broke at the very first link. The name was mistyped, or the domain was not renewed, or the DNS service has trouble. The server itself may be in perfect health, and looking at its logs would waste time, since no request ever reached it.</p>
<p>If the connection was refused, the address was right and the machine answered, but no program was waiting on that port. Usually the program has crashed, was never started or listens on another number.</p>
<p>If the connection timed out, there was only silence. This is a harder case, because silence has many causes. A firewall, which is a guard that drops unwanted packets, often drops them without saying so. The machine may be switched off, or a road on the way may be broken. Refused is an answer. A timeout is the lack of one.</p>
<p>If you do receive a status code, then DNS, TCP and TLS all worked, and the trouble is inside the data centre. Three codes are easy to confuse. A 502 means that the load balancer asked an app server and got a broken reply or none at all, which often means the app crashed. A 503 means that there is nobody able to take the request right now, for example because all copies are overloaded or restarting. A 504 means that the load balancer asked, waited patiently and gave up, so the app is alive but too slow.</p>
<h3>A case worked through</h3>
<p>Customers report that the bakery shop shows an error. You try it and see 504. You know at once that the name, the connection and the certificate are fine, and that the load balancer is alive, because it wrote the message. The app did not answer in time. You look at the slow requests and find that all of them wait for one database question, which usually takes 10 ms and now takes 40 seconds. Someone had removed an index that morning. The index is put back and the 504s stop. Without reading the clue, the team might have restarted the load balancer, then the app and then the network, and still been searching in the evening.</p>
<p>The table lists the clues together with the first thing to check for each.</p>
{table(['What the client sees', 'Which stop failed', 'Usual causes', 'First thing to check'], [
    ['Could not resolve host', 'DNS', 'A typo, an expired domain, a broken DNS provider', 'dig or nslookup the name'],
    ['Connection refused', 'TCP, the machine is reachable', 'The process is down or listens on another port', 'ss -ltnp on the server'],
    ['Connection timed out', 'TCP or anything before it', 'A firewall drops packets, the machine is down, a route is broken', 'Can other machines reach it'],
    ['Certificate error', 'TLS', 'An expired certificate, a wrong name, a missing intermediate', 'curl -v and read the TLS lines'],
    ['502 Bad Gateway', 'Between the proxy and the app', 'The app crashed or sent a broken answer', 'App logs and health checks'],
    ['503 Service Unavailable', 'The app or the proxy in front of it', 'Overloaded, draining, or no healthy servers left', 'Load balancer target health'],
    ['504 Gateway Timeout', 'The app is too slow', 'A slow database query, a slow dependency', 'Traces of the slow requests']])}
<h3>Patterns in time and place</h3>
<p>The message is one clue. When and where the errors appear is another. If only visitors in one country are affected, the app code is an unlikely suspect, because it is the same code for everyone. Something regional is, such as DNS or a network route. If the errors began at an exact moment, find out what changed at that moment. If they return with every new release, the release process itself is at fault. The next table shows four such patterns from daily work.</p>
{field('the path in a real system', [
    ['Users in one country see errors while others are fine', 'Suspect DNS or routing for that region first, then the CDN point of presence that serves it'],
    ['Errors start exactly when a certificate date passes', 'An expired certificate. Automate renewal and alert 30 days before expiry'],
    ['502s appear during every deploy', 'Servers are stopped while still in the load balancer. Drain connections and wait before stopping a process'],
    ['The page is slow only on the first visit', 'DNS, TCP and TLS are paid again. Check keep alive, connection reuse and TLS session resumption']])}
<h3>The danger of trying again too fast</h3>
<p>When something fails, many people press reload again and again, and many programs do the same automatically. One retry is reasonable. Thousands of clients that all retry at the same time can keep a struggling server on its knees, because each failed request turns into several new ones. A later chapter on resilience shows how to retry politely, by waiting a little longer each time and by giving up at some point.</p>
<p>Keep this from the lesson. The chain has an order, so every error proves that the links before it are healthy, and that tells you where to look first.</p>
{ladder(
    '<p>A server is a computer program that waits for questions and sends answers. Your browser asks, the server answers.</p>',
    '<p>A request passes DNS, TCP, TLS, a load balancer, app code, a cache and a database, and every stop adds time. HTTP methods, status codes and headers are the shared language.</p>',
    '<p>Most latency is round trips, so designs win by reusing connections, caching and moving servers closer. Concurrency models (threads, event loops, virtual threads) decide how many requests one machine carries, and Little\u2019s law sizes the pool.</p>',
    '<p>Each stop has its own failure signature, and production systems are designed around them: health checked load balancers, connection draining, certificate automation, caches with invalidation rules and dependency timeouts, all measured with traces across every hop.</p>')}
{grow('Run the hello server and read its log.', 'Time each phase of a real request with curl and explain every number.', 'Explain to a teammate which stop failed from one error message and one trace.')}
''', kw=['failure', 'DNS failure', 'connection refused', 'timeout', 'certificate', '502', '503', '504', 'debugging'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>A server is a program</b> listening on a port. The IP address finds the machine, the port finds the program, and nothing listening means connection refused.',
    '<b>One request</b> passes DNS, TCP, TLS, the load balancer, app code, the cache and the database, and back. Every stop adds time, and round trips are most of it.',
    '<b>HTTP</b> is the shared shape: a method, a path, headers and a body, answered by a status code. Safe and idempotent methods may be retried.',
    '<b>Concurrency</b>: threads, event loops and virtual threads let one server serve many people while each waits on I/O. Little\u2019s law sizes the pool.',
    '<b>Failures have signatures</b>: each stop fails in its own way, so read the clue first and look at the right box.'],
    'Next: Networking that changes designs, each handshake and protocol on this path in detail.')}
{files('Two tasks: add up the time of a request from its hops, and read an HTTP request the way a server does.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What finds one program on a machine that runs many servers?', ['The IP address', 'The port number', 'The domain name', 'The MAC address'], 1, 'Counters inside one restaurant.', 'The IP address finds the machine and the port finds the program on it.')
K.quiz('e', 'Which box turns a name such as shop.example into an IP address?', ['The load balancer', 'DNS', 'The cache', 'The database'], 1, 'The phone book.', 'DNS resolves names to addresses, and the answer is cached for its TTL.')
K.quiz('e', 'What does a 404 status code mean?', ['The server crashed', 'The resource was not found', 'The request worked', 'Too many requests'], 1, '4xx is a client side problem.', '404 Not Found. The server is fine, the thing asked for does not exist.')
K.quiz('e', 'A client gets connection refused. What is most likely?', ['The DNS name is wrong', 'The machine is reachable but no program listens on that port', 'The certificate expired', 'The database is slow'], 1, 'The building is there, the counter is closed.', 'The operating system answers at once with a reset when nothing listens.')
K.quiz('m', 'Which HTTP method is idempotent but not safe?', ['GET', 'PUT', 'POST', 'HEAD'], 1, 'Same effect when sent twice, but it changes things.', 'PUT replaces a resource. Doing it twice leaves the same state, but it is a change, so it is not safe.')
K.quiz('m', 'On a first visit with a 40 ms round trip, roughly how much time do the TCP and TLS 1.3 handshakes add before the request can leave?', ['0 ms', '40 ms', '80 ms', '160 ms'], 2, 'One round trip each.', 'TCP is one round trip and a new TLS 1.3 handshake is one more: 2 × 40 = 80 ms.')
K.quiz('m', 'Where does a 504 Gateway Timeout usually come from?', ['The browser', 'A proxy or load balancer whose upstream did not answer in time', 'DNS', 'The user\u2019s Wi-Fi'], 1, 'Gateway means something in the middle.', 'The proxy waited for the app server and gave up. Look for slow requests behind it.')
K.quiz('m', 'Why does a return visit to a page often feel much faster?', ['The server is less busy', 'DNS is cached, the connection is reused and the answer may be in a cache', 'The page is smaller', 'The browser skips HTTP'], 1, 'Count the stops that disappear.', 'Skipping DNS, TCP and TLS removes several round trips, and a cache hit skips the database.')
K.quiz('h', 'A server has 8 threads. Each request spends 40 ms waiting for the database. Ignoring CPU time, about how many requests per second can it finish?', ['8', '40', '200', '320'], 2, 'Each thread finishes 1 / 0.04 per second.', 'One thread does 25 per second, so 8 threads do 8 × 25 = 200 per second.')
K.quiz('h', 'An event loop server becomes slow for every user when one request resizes a large image. Why?', ['The image is too big for the network', 'The CPU heavy task blocks the single loop thread, so nobody else is served', 'The cache was cleared', 'DNS slowed down'], 1, 'One cook who never puts the knife down.', 'An event loop only helps while tasks wait on I/O. Move CPU heavy work to a worker pool or a queue.')
K.quiz('h', 'Users see 502 errors only during deploys. What is the most likely fix?', ['Bigger servers', 'Drain connections and remove a server from the load balancer before stopping it', 'A longer DNS TTL', 'More database replicas'], 1, 'The host still seats guests at a closed table.', 'The load balancer keeps sending traffic to a process that is shutting down. Drain first, then stop.')
K.quiz('x', 'A page takes 900 ms for users on another continent and 120 ms nearby, with the same server time. Which change helps the far users most?', ['A faster database', 'Serving from a location near them and cutting round trips with connection reuse or HTTP/3', 'More app servers', 'A bigger cache in the data centre'], 1, 'The difference is distance, not work.', 'The extra 780 ms is round trips. Fewer handshakes and a closer edge fix distance, faster code does not.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A request makes these hops: DNS 60 ms, TCP 40 ms, TLS 40 ms, request 20 ms, app 6 ms, cache 1 ms, database 10 ms, response 20 ms. What is the total in ms?', '197', 'Add every hop.', ['Network: 60 + 40 + 40 + 20 + 20 = 180 ms.', 'Servers: 6 + 1 + 10 = 17 ms.', eq('180 + 17 = 197 ms')], check=197)
K.calc('e', 'The round trip is 40 ms. A request needs a TCP handshake, a TLS 1.3 handshake and then the request and its reply. How many ms of network time is that?', '120', 'Three round trips.', ['TCP: 1 round trip.', 'TLS 1.3: 1 round trip. Request and reply: 1 round trip.', eq('3 × 40 = 120 ms')], check=120)
K.calc('m', 'In the 197 ms request above, the next visit has DNS cached, the connection reused and a cache hit. What is the new total in ms?', '47', 'Remove DNS, TCP, TLS and the database.', ['Left: request 20, app 6, cache 1, response 20.', 'Sum the four.', eq('20 + 6 + 1 + 20 = 47 ms')], check=47)
K.calc('m', 'A thread pool has 16 threads and each request holds a thread for 80 ms. How many requests per second can it finish at most?', '200', 'One thread first.', ['One thread finishes 1 / 0.08 = 12.5 requests per second.', '16 threads in parallel.', eq('16 × 12.5 = 200 per second')], check=200)
K.calc('m', 'A site gets 300 requests per second and each spends 50 ms inside the server. On average how many are in flight at once?', '15', 'Little\u2019s law.', ['L = arrival rate × time inside.', '50 ms = 0.05 s.', eq('300 × 0.05 = 15 in flight')], check=15)
K.calc('h', 'Two workers each take 50 ms per request. Requests arrive at 0, 0, 10, 20, 20 and 30 ms. When does the last one finish, in ms?', '150', 'Give each request the worker that is free first.', ['Requests 1 and 2 finish at 50. Request 3 starts at 50, done at 100. Request 4 starts at 50, done at 100.', 'Request 5 starts at 100, done at 150. Request 6 starts at 100, done at 150.', eq('last answer at 150 ms')], check=150)
K.calc('h', 'curl shows time_namelookup 0.012 s, time_connect 0.052 s and time_appconnect 0.094 s. How many ms did the TLS handshake take?', '42', 'Every timer counts from the start.', ['TLS ends at time_appconnect and starts at time_connect.', '0.094 − 0.052 = 0.042 s.', eq('42 ms')], check=42)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('reqtime', 'e', 'Add up the time of one request',
         '<p>Write <code>request_time(rtt, dns_cached, reuse, cache_hit)</code>. Use these rules: a DNS lookup costs rtt + 20 ms unless dns_cached is True. Without reuse, the TCP and the TLS handshakes cost rtt each. The request out and the response back cost rtt / 2 each. Load balancer and app code cost 6 ms, the cache lookup 1 ms, and a database query 10 ms unless cache_hit is True. Return the total in ms as a number.</p>',
         '''
def request_time(rtt, dns_cached, reuse, cache_hit):
    # your code here
    return 0
''', [('request_time(40, False, False, False)', 197.0), ('request_time(40, True, True, True)', 47.0), ('request_time(100, True, False, True)', 307.0), ('request_time(10, False, True, False)', 57.0)],
         '''
def request_time(rtt, dns_cached, reuse, cache_hit):
    total = 0.0
    if not dns_cached:
        total += rtt + 20
    if not reuse:
        total += 2 * rtt
    total += rtt / 2 + 6 + 1
    if not cache_hit:
        total += 10
    total += rtt / 2
    return total
''', 'Start at 0 and add one stop at a time.', '<p>Writing the path as a sum is how you find which stop to make cheaper first.</p>')
K.assign('parsereq', 'm', 'Read an HTTP request',
         '<p>Write <code>parse_request(raw)</code>. raw is the text of an HTTP/1.1 request: a request line, header lines, an empty line and a body, with lines ending in <code>\\r\\n</code>. Return a dict with <code>method</code>, <code>path</code> (without the query), <code>query</code> (the part after ? or an empty string), <code>headers</code> (a dict with lower case names and stripped values) and <code>body</code>.</p>',
         '''
def parse_request(raw):
    # your code here
    return {}
''', [('parse_request("GET /a?x=1 HTTP/1.1\\r\\nHost: s.example\\r\\n\\r\\n")', {'method': 'GET', 'path': '/a', 'query': 'x=1', 'headers': {'host': 's.example'}, 'body': ''}),
      ('parse_request("POST /orders HTTP/1.1\\r\\nHost: s\\r\\nContent-Type: text/plain\\r\\n\\r\\ntwo pizzas")', {'method': 'POST', 'path': '/orders', 'query': '', 'headers': {'host': 's', 'content-type': 'text/plain'}, 'body': 'two pizzas'}),
      ('parse_request("DELETE /x HTTP/1.1\\r\\nX-Id:   7  \\r\\n\\r\\n")["headers"]', {'x-id': '7'})],
         '''
def parse_request(raw):
    head, _, body = raw.partition("\\r\\n\\r\\n")
    lines = head.split("\\r\\n")
    method, target, _ = lines[0].split(" ")
    path, _, query = target.partition("?")
    headers = {}
    for line in lines[1:]:
        name, _, value = line.partition(":")
        headers[name.strip().lower()] = value.strip()
    return {"method": method, "path": path, "query": query, "headers": headers, "body": body}
''', 'partition splits at the first match and always returns three parts.', '<p>Every web framework does exactly this before your handler runs.</p>')

K.must('Server', 'A program listening on a port. IP finds the machine, port finds the program, nothing listening means connection refused.')
K.must('The path', 'DNS, TCP, TLS, load balancer, app, cache, database and back. Round trips are most of the time.')
K.must('HTTP', 'Method, path, headers, body and a status code. Safe means no change, idempotent means twice equals once.')
K.must('Concurrency', 'Threads, event loops and virtual threads serve many while each waits. In flight = arrival rate × time inside.')
K.must('Failure signatures', 'Could not resolve is DNS, refused is the port, timeout is the path, 502 and 504 are the proxy and what is behind it.')

T = K.topic(
    slug='sd-what-is-a-server', topic='sd-what-is-a-server', step=(1, 'How the web works', 'sd-f1', 'Servers, the path of a request, the networking under it and the numbers every design starts from.', 'Beginner'),
    title='What happens when you open a link', short='What is a server', badge='1.1', minutes=90,
    lead='Trace one request from the address bar to the database and back: what a server and a port are, DNS, TCP, TLS, the load balancer, app code, cache and database, the shape of HTTP, how one server serves many people at once, and how each stop fails.',
    desc='what is a server, client, port, request path, DNS, TCP handshake, TLS, load balancer, app server, cache, database, HTTP methods, status codes, idempotent, concurrency, thread pool, event loop, curl timing, 502, 504',
    summary='What a server is and the journey of one request through DNS, TCP, TLS, the load balancer, app, cache and database, with real servers run on the page build.',
    keywords=['what is a server', 'request path', 'DNS', 'HTTP', 'status codes', 'concurrency', 'curl'],
    recap='<p>A server is a program on a port. A request is a journey of round trips. Read the failure clue to find the stop.</p>',
    added='2026-12-25')
