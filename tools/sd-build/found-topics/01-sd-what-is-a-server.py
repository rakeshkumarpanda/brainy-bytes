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
{talk('Think of a restaurant. You sit at a table and tell the waiter what you want. The waiter carries your order to the kitchen, the kitchen cooks it, and the waiter brings the plate back. You never walk into the kitchen yourself. On the internet your browser or phone app is the guest, called the client, and the kitchen is the server. A server is not a magic box. It is a normal computer running a program that waits for orders and answers them. The very first web server was a NeXT computer on a desk at CERN, used by Tim Berners-Lee, and on 30 April 1993 CERN gave the web software to everyone for free. Today the same idea runs on millions of machines in data centres.')}
{wwh('A server is a program that waits for requests on a network port and sends back answers. The computer it runs on is also called a server. A client is any program that sends it requests, such as a browser, a phone app or another server.',
     'Everything you do online, from a search to a payment, is clients asking servers. System design is the art of arranging many servers so that millions of these requests are answered fast, correctly and without stopping, even when parts break.',
     'The server program asks the operating system to listen on a port, for example 443 for HTTPS. When a connection arrives, the operating system hands it to that program. The program reads the request, does the work, often by asking other servers such as a database, and writes the response back.')}
{table(['Word', 'Meaning', 'In the restaurant'], [
    ['Client', 'The program that asks: a browser, an app, a script, another service', 'The guest who orders'],
    ['Server', 'The program that answers, and the machine it runs on', 'The kitchen'],
    ['IP address', 'The number that finds one machine on the network, such as 203.0.113.10', 'The street address of the restaurant'],
    ['Port', 'A number from 1 to 65535 that finds one program on that machine', 'Which counter inside: bar, kitchen, desserts'],
    ['Request', 'One message asking for something: show this page, save this order', 'One order on a slip'],
    ['Response', 'The answer: the page, a status code, an error', 'The plate, or sorry, we are out of fish'],
    ['Process and thread', 'A running program, and one line of work inside it', 'The kitchen, and one cook in it']])}
{viz('sdports')}
{note('The same physical computer usually runs many servers at once: a web server on port 443, a database on 5432, Redis on 6379 and SSH on 22. The IP address finds the machine, and the port finds the program. Nothing listening on a port means the operating system answers with connection refused.', 'tip')}
<p>Here is a real server and a real client in one short program. The server listens on a port, the client sends one request and prints the answer, and then the client knocks on a port where nobody listens.</p>
{real('hello_server', HELLO, {7: 'The port comes from the environment, so the page build and your computer can choose a free one.', 10: 'A handler class: one method per HTTP method. do_GET runs for every GET request.', 12: 'The body is just bytes. The server decides what to send back.', 13: 'Status line: 200 means OK.', 19: 'The server logs each request it sees. Here we print it so you can watch the order of events.', 23: 'Listen on 127.0.0.1, your own machine, with a thread per request.', 24: 'serve_forever waits for connections in a background thread, like a kitchen that never closes.', 27: 'The client side: open a TCP connection to the same address and port.', 28: 'Send one request line with a method and a path.', 36: 'A port with no program behind it refuses the connection straight away.'},
       why='It opens real network sockets on your machine.', needs=('http',))}
{see('python', 'py-sockets', 'Sockets in Python', 'The layer under this program: how a socket is opened, bound, listened on and read, byte by byte.')}
''', kw=['server', 'client', 'IP address', 'port', 'request', 'response', 'process', 'listening socket', 'connection refused'])

K.lesson('path', 'The journey of one request', f'''
{talk('When you send a letter, it does not fly straight to your friend. It goes into a post box, then to a sorting office, onto a van, to another sorting office and finally through their door. A web request makes a journey like that, and each stop costs time. First the browser must turn a name like shop.example into an address, which is the DNS lookup. Then it opens a connection, which is the TCP handshake, and makes it private, which is the TLS handshake. Only then does the request leave. It reaches a load balancer at the front door of the data centre, which picks one app server. The app server checks a fast cache, and if the answer is not there it asks the database. The answer then travels all the way back. Each of these stops is a box you will meet again in this course.')}
{steps('The stops of one request', [
    '<b>DNS</b>: the browser asks a resolver for the IP address of the name. The answer is cached for a while, the time to live, so the next visit skips this.',
    '<b>TCP</b>: the client and the server exchange SYN, SYN-ACK and ACK. One round trip before any data can go.',
    '<b>TLS</b>: they agree encryption keys and the server proves who it is with a certificate. TLS 1.3 needs one more round trip for a new connection.',
    '<b>HTTP request</b>: the browser sends GET /menu with headers such as Host and Cookie.',
    '<b>Load balancer</b>: the front door picks a healthy app server and forwards the request inside the data centre.',
    '<b>App server</b>: your code runs. It checks the session, works out what data it needs and builds the answer.',
    '<b>Cache, then database</b>: it looks in an in memory cache first. On a miss it queries the database and saves the result in the cache.',
    '<b>Response</b>: the status, headers and body travel back over the same connection, and the browser draws the page.'])}
{viz('sdreqpath')}
{run('journey')}
{table(['Stop', 'Typical cost', 'What makes it cheaper', 'Chapter'], [
    ['DNS lookup', 'One round trip to a resolver, often under 50 ms, free when cached', 'Long enough TTLs, resolvers close to users', 'Networking that changes designs'],
    ['TCP and TLS', 'One round trip each, so two for HTTPS over TCP with TLS 1.3', 'Reusing connections, HTTP/3 over QUIC, servers closer to users', 'Networking that changes designs'],
    ['Load balancer', 'About a millisecond inside a data centre', 'Health checks and connection reuse to the app servers', 'Load balancers, proxies and gateways'],
    ['App code', 'A few milliseconds when it does little', 'Doing less, doing it in parallel, no slow calls in a loop', 'Anatomy of a production service'],
    ['Cache', 'Under a millisecond', 'A good hit rate and a clear invalidation rule', 'Caching patterns and failures'],
    ['Database', 'A few milliseconds for an indexed read, far more for a scan', 'Indexes, replicas, sharding', 'Data and storage section']])}
{note('Most of the time of a fast page is not your code. It is round trips across the network. That is why the cheapest speed ups in system design are about not travelling: reuse a connection, cache the answer, or put a server closer to the user.', 'tip')}
{see('system-design', 'sd-networking', 'Networking that changes designs', 'Each handshake on this path in detail: TCP, TLS 1.3, HTTP/2, HTTP/3 and QUIC, DNS TTLs, anycast and BGP.')}
''', kw=['request path', 'DNS', 'TCP handshake', 'TLS handshake', 'load balancer', 'app server', 'cache', 'database', 'round trip'])

K.lesson('http', 'Inside an HTTP request and response', f'''
{talk('An order slip in a restaurant has a fixed shape: the table number at the top, the dishes in the middle, any notes such as no onions at the bottom. Everyone in the kitchen can read it because everyone agrees on the shape. HTTP is that agreed shape for the web. A request has a method that says what kind of thing you want, a path that says which thing, headers with extra notes, and sometimes a body. A response has a status code that says how it went, headers, and a body. Because every client and every server agrees on this shape, a browser made by one company can talk to a server written by another.')}
{cfg('One request and its response, as text', HTTP_LISTING, {1: 'The request line: method, target and protocol version.', 2: 'Host says which site on this IP address you want. One machine can serve many sites.', 4: 'Cookies carry the session, so the server knows who you are.', 5: 'An empty line ends the headers. A GET has no body.', 6: 'The status line: 200 OK.', 8: 'Content-Length tells the client how many bytes of body follow.', 9: 'Cache-Control says any cache may keep this answer for 60 seconds.'}, 'http')}
{run('parse')}
{table(['Method', 'Meaning', 'Safe', 'Idempotent'], [
    ['GET', 'Read a resource', 'Yes', 'Yes'],
    ['HEAD', 'Like GET, headers only', 'Yes', 'Yes'],
    ['POST', 'Create something or run an action', 'No', 'No'],
    ['PUT', 'Replace a resource with this one', 'No', 'Yes'],
    ['PATCH', 'Change part of a resource', 'No', 'Not by default'],
    ['DELETE', 'Remove a resource', 'No', 'Yes']])}
{fx('Safe and idempotent', '<p><b>Safe</b>: the request does not change anything on the server. <b>Idempotent</b>: sending it twice has the same effect as sending it once. RFC 9110 defines both. Only idempotent requests may be retried blindly after a timeout.</p>', key=True)}
{table(['Status class', 'Meaning', 'Examples a designer meets'], [
    ['2xx', 'It worked', '200 OK, 201 Created, 204 No Content'],
    ['3xx', 'Look somewhere else', '301 Moved Permanently, 302 Found, 304 Not Modified'],
    ['4xx', 'The client made a mistake', '400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 429 Too Many Requests'],
    ['5xx', 'The server side failed', '500 Internal Server Error, 502 Bad Gateway, 503 Service Unavailable, 504 Gateway Timeout']])}
{note('A 502 or 504 usually comes from a proxy or load balancer, not from your code. 502 means the server behind it gave a broken answer or none, and 504 means it did not answer in time. Reading the status class tells you which box on the path to look at first.', 'warn')}
{deep('Why idempotency matters so much later', '<p>Networks lose replies. When a client times out it cannot tell whether the server did the work or not. If the request was a GET, it can simply ask again. If it was a POST that moved money, asking again may move it twice. Later chapters solve this with idempotency keys, deduplication and the outbox pattern. The habit starts here: for every endpoint, ask what happens if it is called twice.</p>')}
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Idempotency keys, safe retries and the transactional outbox, shown on a real customer integration.')}
''', kw=['HTTP', 'method', 'GET', 'POST', 'status code', 'headers', 'body', 'safe', 'idempotent', '502', '504'])

K.lesson('boxes', 'The boxes of a typical web system', f'''
{talk('A big restaurant chain has more than one kitchen. There is a host at the door who seats guests at free tables, a pantry of ready made sauces so cooks do not start from scratch, a big storeroom for everything else, and a delivery van that takes slow jobs away so the kitchen stays free. A large web system has the same kinds of parts. Once you know the names of the usual boxes and the one job each does, every design in this course is a different arrangement of the same few pieces.')}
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
{versus('Do the work now or later', ['', 'Synchronous', 'Asynchronous with a queue'], [
    ['The user', 'Waits for the answer', 'Gets an accepted reply now and the result later'],
    ['Good for', 'Reads and short writes', 'Emails, video encoding, reports, anything slow'],
    ['When a part is slow', 'The user waits or times out', 'Jobs wait in the queue, the site stays fast'],
    ['Cost', 'Simple', 'A queue, workers, retries and a status to show']],
    'Answer the user from the fast path, and push slow work to a queue.')}
{note('Draw the boxes from left to right in the order a request meets them. Then walk one request through the drawing out loud. If a box has no request passing through it, ask why it is there.', 'tip')}
{see('system-design', 'sd-load-balancing', 'Load balancers, proxies and gateways', 'The front door in depth: layer 4 and layer 7, health checks, draining and global load balancing.')}
{see('system-design', 'sd-caching', 'Caching patterns and failures', 'Cache aside to write behind, stampedes and hot keys, run on a real Redis.')}
''', kw=['architecture', 'CDN', 'load balancer', 'app server', 'cache', 'database', 'queue', 'object storage', 'search index', 'synchronous', 'asynchronous'])

K.lesson('many', 'How one server answers many people at once', f'''
{talk('A kitchen with one cook can make one dish at a time. If a dish needs the oven for ten minutes, a good cook does not stand and stare at the oven. They start the next dish while the first one bakes. Servers face the same choice. Most of the time a request is not using the processor at all. It is waiting for the database or another service to answer. A server that waits doing nothing serves one person at a time. A server with many workers, or one clever cook that switches tasks while things bake, serves many. This is called concurrency, and how a server does it decides how many requests one machine can carry.')}
{viz('sdports', workers=1, hold=2, reqs='443 443 443 443 443 443')}
{run('pool')}
{real('workers', WORKERS, {14: 'Every request sleeps 0.2 s, like a wait for the database. The processor is idle during the sleep.', 33: 'Five clients at the same moment, each in its own thread.', 41: 'HTTPServer handles one request at a time. ThreadingHTTPServer starts a thread for each.', 42: 'The same handler, the same port, only the server style changes.'},
       why='It starts real servers and sends real concurrent requests.', needs=('http',))}
{table(['Model', 'How it serves many', 'Good at', 'Watch out', 'Seen in'], [
    ['A process per request', 'The operating system runs a copy of the program for each', 'Isolation, one crash hurts one request', 'Memory per process, slow to start', 'Classic CGI, PHP-FPM pools'],
    ['A thread pool', 'A fixed number of threads, each serves one request at a time', 'Simple code that waits on I/O', 'Pool size caps concurrency, threads cost memory', 'Tomcat in Spring Boot, gunicorn threads'],
    ['An event loop', 'One thread switches between many requests while each waits on I/O', 'Many slow or idle connections', 'One slow CPU task blocks everyone', 'Node.js, Python asyncio, nginx'],
    ['Virtual threads or goroutines', 'Cheap threads scheduled by the runtime onto a few real ones', 'Simple blocking code at huge concurrency', 'Shared pools and locks still limit you', 'Go, Java 21 virtual threads, Rust Tokio tasks']])}
{fx('Concurrency a server needs', '<p>requests in flight = arrival rate × time each request spends inside. At 200 requests per second and 50 ms each, about 10 are inside at once. This is Little\u2019s law, and it tells you the pool size to start from.</p>', key=True)}
{note('Adding workers helps only while the thing they wait for can keep up. If every worker waits on one database that is already at its limit, more workers just make a longer line at the database.', 'warn')}
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Little\u2019s law worked through with a waiting line simulation, plus 429s and backoff when a dependency says slow down.')}
{see('python', 'py-asyncio', 'asyncio in Python', 'How one event loop thread serves many waiting requests, with real programs.')}
''', kw=['concurrency', 'thread pool', 'event loop', 'worker', 'backlog', 'blocking I/O', 'Little\u2019s law', 'virtual threads'])

K.lesson('tools', 'See it for yourself: curl, the browser and your own server', f'''
{talk('You can watch every stop of a request on your own computer in a few minutes, with tools you probably already have. The curl command can time each phase of a real request: the DNS lookup, the TCP connection, the TLS handshake and the first byte. The browser has a Network tab that draws the same timings as coloured bars. And the small Python server from the first lesson runs on any laptop. Seeing these numbers once makes every later chapter feel concrete.')}
{setup('curl and Python on Windows, macOS and Linux', [
    ('Windows 10 or 11', 'curl is built in. Open PowerShell and type <code>curl.exe --version</code>. Install Python 3.14 from python.org or with <code>winget install Python.Python.3.14</code>, then check <code>py --version</code>.'),
    ('macOS', 'curl is built in. Install Python with the installer from python.org or <code>brew install python@3.14</code>, then check <code>python3 --version</code>.'),
    ('Linux', 'Install with your package manager, for example <code>sudo apt install curl python3</code> on Debian or Ubuntu, or <code>sudo dnf install curl python3</code> on Fedora.'),
    ('Any system', 'Download hello_server.py from the first lesson and run <code>python3 hello_server.py</code>. It picks port 8601 unless you set SD_HTTP_PORT.'),
    ('Browser', 'Open the developer tools (F12 or Cmd Option I), choose the Network tab, reload a page and hover over the timing bar of the first request.')])}
{cfg('Timing a real request with curl', CURL, {3: 'time_namelookup is the DNS lookup, time_connect adds TCP, time_appconnect adds TLS, time_starttransfer is the first byte.', 6: 'Verbose mode prints the address it connected to, the TLS version and the request and response lines.', 9: 'In PowerShell, curl is an alias for another command, so type curl.exe.'}, 'bash')}
{table(['curl timer', 'Ends when', 'Stop on the path'], [
    ['time_namelookup', 'The IP address is known', 'DNS'],
    ['time_connect', 'TCP is connected', 'TCP handshake'],
    ['time_appconnect', 'TLS is set up', 'TLS handshake'],
    ['time_starttransfer', 'The first byte of the answer arrives', 'Server work plus one round trip'],
    ['time_total', 'The last byte arrives', 'Plus the transfer of the body']])}
{note('Every curl timer is counted from the start, not from the end of the stop before it. To get the TLS handshake alone, subtract time_connect from time_appconnect.', 'warn')}
{lab('Trace your own request', 'Run the curl timing command three times against a site near you and a site on another continent. Write down each timer. Work out the round trip time from time_connect minus time_namelookup, then check that the TLS handshake takes about one more round trip. Then run hello_server.py, change the path in the program, and add a second endpoint that returns 404 for unknown paths.')}
{see('linux', 'networking', 'Networking on Linux', 'ip, ss, dig and curl on the command line, for when you need to look under the hood of a server.')}
''', kw=['curl', 'time_namelookup', 'time_connect', 'time_appconnect', 'time to first byte', 'Network tab', 'setup', 'lab'])

K.lesson('fails', 'What can go wrong on the way', f'''
{talk('Back to the letter. It can go wrong at every stop: a wrong address, a closed post office, a van stuck in traffic, a sorting office that loses it. When a web page fails, the first skill is to ask which stop failed, because each stop fails in its own way and gives its own clue. A name that does not resolve points at DNS. Connection refused means the machine is there but nothing listens on the port. A timeout means something on the path is too slow or a firewall drops the packets. A 502 or 504 comes from a proxy in the middle. Reading the clue saves hours.')}
{table(['What the client sees', 'Which stop failed', 'Usual causes', 'First thing to check'], [
    ['Could not resolve host', 'DNS', 'A typo, an expired domain, a broken DNS provider', 'dig or nslookup the name'],
    ['Connection refused', 'TCP, the machine is reachable', 'The process is down or listens on another port', 'ss -ltnp on the server'],
    ['Connection timed out', 'TCP or anything before it', 'A firewall drops packets, the machine is down, a route is broken', 'Can other machines reach it'],
    ['Certificate error', 'TLS', 'An expired certificate, a wrong name, a missing intermediate', 'curl -v and read the TLS lines'],
    ['502 Bad Gateway', 'Between the proxy and the app', 'The app crashed or sent a broken answer', 'App logs and health checks'],
    ['503 Service Unavailable', 'The app or the proxy in front of it', 'Overloaded, draining, or no healthy servers left', 'Load balancer target health'],
    ['504 Gateway Timeout', 'The app is too slow', 'A slow database query, a slow dependency', 'Traces of the slow requests']])}
{field('the path in a real system', [
    ['Users in one country see errors while others are fine', 'Suspect DNS or routing for that region first, then the CDN point of presence that serves it'],
    ['Errors start exactly when a certificate date passes', 'An expired certificate. Automate renewal and alert 30 days before expiry'],
    ['502s appear during every deploy', 'Servers are stopped while still in the load balancer. Drain connections and wait before stopping a process'],
    ['The page is slow only on the first visit', 'DNS, TCP and TLS are paid again. Check keep alive, connection reuse and TLS session resumption']])}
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
    title='What happens when you open a link', short='What is a server', badge='1.1', minutes=55,
    lead='Trace one request from the address bar to the database and back: what a server and a port are, DNS, TCP, TLS, the load balancer, app code, cache and database, the shape of HTTP, how one server serves many people at once, and how each stop fails.',
    desc='what is a server, client, port, request path, DNS, TCP handshake, TLS, load balancer, app server, cache, database, HTTP methods, status codes, idempotent, concurrency, thread pool, event loop, curl timing, 502, 504',
    summary='What a server is and the journey of one request through DNS, TCP, TLS, the load balancer, app, cache and database, with real servers run on the page build.',
    keywords=['what is a server', 'request path', 'DNS', 'HTTP', 'status codes', 'concurrency', 'curl'],
    recap='<p>A server is a program on a port. A request is a journey of round trips. Read the failure clue to find the stop.</p>',
    added='2026-12-25')
