# Web and APIs 1.1: HTTP and REST. Checked against RFC 9110 (HTTP semantics: methods, safe and idempotent methods,
# status codes, headers, conditional requests), RFC 9111 (caching), RFC 3986 (URLs), RFC 6265 (cookies) and the
# Python 3.14 documentation of urllib.parse, http, http.server, http.client, http.cookies and urllib.request.
# Programs that open network sockets cannot run in the page's Pyodide, so they use local() and show a real run.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, lc, leet, files, grow, leet_items

chapter('py-http')
K = Kit()

K.code('url_parts', r'''
from urllib.parse import parse_qs, quote, unquote, urlencode, urljoin, urlsplit

url = "https://api.example.com:8443/v1/books/42?fields=title,year&lang=en#reviews"
parts = urlsplit(url)
print("scheme:", parts.scheme)
print("host:", parts.hostname, "port:", parts.port)
print("path:", parts.path)
print("query:", parts.query)
print("query as a dict:", parse_qs(parts.query))
print("fragment:", parts.fragment)          # never sent to the server, the browser keeps it

print(urlencode({"q": "python & web", "page": 2}))   # safe query text from a dict
print(quote("café menu/1"), unquote("caf%C3%A9"))
print(urljoin("https://example.com/docs/intro.html", "api.html"))
print(urljoin("https://example.com/docs/intro.html", "/api.html"))
''')
K.code('status_codes', r'''
from http import HTTPStatus

for code in (200, 201, 204, 301, 304, 400, 401, 403, 404, 409, 422, 429, 500, 503):
    print(code, HTTPStatus(code).phrase)

print(HTTPStatus.NOT_FOUND.value, "-", HTTPStatus.NOT_FOUND.description)


def kind(code):
    if 200 <= code < 300:
        return "success"
    if 300 <= code < 400:
        return "redirect"
    if 400 <= code < 500:
        return "client error: fix the request"
    if 500 <= code < 600:
        return "server error: maybe try again later"
    return "not an HTTP status"


for code in (204, 302, 422, 503, 99):
    print(code, kind(code))
''')
K.code('raw_http', r'''
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


class Hello(BaseHTTPRequestHandler):
    def do_GET(self):
        print("server got:", self.requestline)
        print("server saw the header Accept:", self.headers["Accept"])
        body = b"Hello from the server\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):            # keep the console quiet
        pass


server = HTTPServer(("127.0.0.1", 0), Hello)    # port 0: the system picks a free port
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]

request = (
    "GET /hello?name=ann HTTP/1.1\r\n"
    f"Host: 127.0.0.1:{port}\r\n"
    "Accept: text/plain\r\n"
    "Connection: close\r\n"
    "\r\n"                                      # the blank line ends the headers
)
with socket.create_connection(("127.0.0.1", port)) as sock:
    sock.sendall(request.encode())
    raw = b""
    while True:
        chunk = sock.recv(1024)
        if not chunk:
            break
        raw += chunk

print("--- the raw response ---")
for line in raw.decode().split("\r\n"):
    if not line.startswith(("Date:", "Server:")):   # these two change on every run
        print(repr(line))
server.shutdown()
''', long=True)
K.code('book_api', r'''
import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError

BOOKS = {1: {"id": 1, "title": "Dune"}, 2: {"id": 2, "title": "Emma"}}


class BookAPI(BaseHTTPRequestHandler):
    def send_json(self, status, data, extra_headers=None):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/books":
            return self.send_json(200, list(BOOKS.values()))
        parts = self.path.strip("/").split("/")
        if len(parts) == 2 and parts[0] == "books" and parts[1].isdigit():
            book = BOOKS.get(int(parts[1]))
            if book is None:
                return self.send_json(404, {"error": f"book {parts[1]} not found"})
            return self.send_json(200, book)
        self.send_json(404, {"error": "no such page"})

    def do_POST(self):
        if self.path != "/books":
            return self.send_json(404, {"error": "no such page"})
        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length))
            title = data["title"].strip()
        except (ValueError, KeyError, AttributeError):
            return self.send_json(400, {"error": "send JSON with a title"})
        new_id = max(BOOKS) + 1
        BOOKS[new_id] = {"id": new_id, "title": title}
        self.send_json(201, BOOKS[new_id], {"Location": f"/books/{new_id}"})

    def log_message(self, *args):
        pass


server = HTTPServer(("127.0.0.1", 0), BookAPI)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{server.server_address[1]}"


def call(method, path, data=None):
    body = json.dumps(data).encode() if data is not None else None
    request = urllib.request.Request(BASE + path, data=body, method=method,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, response.headers.get("Location"), json.loads(response.read())
    except HTTPError as err:                     # urllib raises for 4xx and 5xx
        return err.code, None, json.loads(err.read())


print(call("GET", "/books"))
print(call("GET", "/books/2"))
print(call("GET", "/books/99"))
print(call("POST", "/books", {"title": "Ulysses"}))
print(call("POST", "/books", {"name": "no title"}))
print(call("GET", "/books"))
server.shutdown()
''', long=True)
K.code('cookies_cache', r'''
from http.cookies import SimpleCookie

cookie = SimpleCookie()
cookie["session"] = "abc123"
cookie["session"]["httponly"] = True        # JavaScript in the page cannot read it
cookie["session"]["secure"] = True          # only sent over HTTPS
cookie["session"]["samesite"] = "Lax"       # not sent with most requests from other sites
cookie["session"]["max-age"] = 3600         # forget it after one hour
print(cookie.output())

incoming = SimpleCookie("session=abc123; theme=dark")    # the Cookie header a browser sends back
print({name: morsel.value for name, morsel in incoming.items()})


def answer(request_headers, current_etag):
    """What a server answers for a page whose version label (ETag) is current_etag."""
    if request_headers.get("If-None-Match") == current_etag:
        return 304, "Not Modified, no body"
    return 200, f"the full page, ETag {current_etag}"


print(answer({}, '"v7"'))
print(answer({"If-None-Match": '"v7"'}, '"v7"'))
print(answer({"If-None-Match": '"v6"'}, '"v7"'))
''')

WHY_NET = 'It opens a real network socket, and the Python inside this page has no network sockets.'

K.lesson('idea', 'How the web works: one request, one response', f'''
<h3>A letter with a reply card</h3>
<p>In the days of mail order you filled in a card. At the top the address of the company, below it what you wanted: &ldquo;Please send me the catalogue for spring.&rdquo; A few days later there was an envelope in the letterbox. On it was a stamp that said whether it had worked: &ldquo;Delivered&rdquo;. Or &ldquo;Address unknown&rdquo;. Or &ldquo;Out of stock&rdquo;. And inside was the catalogue.</p>
<p>The web is exactly this, only faster. Your browser sends a card, the request. A computer somewhere sends back an envelope, the response. The rules for how the card and the envelope must be filled in are called HTTP. Each time you open a page, this happens dozens of times: once for the text, once for each picture, once for each font.</p>
{src('RFC 9110 (HTTP semantics), RFC 9111 (caching), RFC 3986 (URLs) and the Python 3.14 documentation of urllib, http.server and http.client.')}
{wwh('<b>HTTP</b> (HyperText Transfer Protocol) is the language that browsers, apps and servers use to talk. A client sends a <b>request</b> (a method such as GET, a path and some headers) and the server sends back a <b>response</b> (a status code, headers and usually a body). <b>HTTPS</b> is the same thing inside an encrypted TLS connection.',
     'Programs written in different languages on different computers need one shared, simple set of rules to ask for data and send it. Without a standard every website and app would need its own protocol.',
     'HTTP messages are plain text lines sent over a TCP connection: a first line, headers, a blank line, then the body. Because the format is so simple, any language can read and write it, and Python has it in the standard library.')}
{viz('pyhttp')}
<p>Start with the GET of a book. Each step adds one line, and you see the real text that travels through the cable. Then take the POST and compare. There something comes along inside the card, and the answer has a different number.</p>
{versus('Ways for programs to talk over the network', ['', 'REST over HTTP', 'GraphQL', 'gRPC', 'WebSocket'], [
    ['Idea', 'URLs name resources, methods say what to do', 'One URL, the client writes a query for exactly the fields it wants', 'Call functions on a server, messages in Protocol Buffers', 'One connection that stays open, both sides send at any time'],
    ['Data', 'Usually JSON', 'JSON', 'Binary, typed', 'Text or binary frames'],
    ['Good for', 'Public APIs, most web apps', 'Apps that need flexible queries', 'Fast calls between internal services', 'Chat, live prices, games'],
    ['Caching', 'Built into HTTP', 'Harder', 'Do it yourself', 'Not for messages'],
    ['In Python', 'requests, Flask, Django, FastAPI', 'graphene, strawberry', 'grpcio', 'websockets']],
    'Learn REST over HTTP first: almost every API you will call uses it, and the others build on the same ideas.')}
<h3>One question, one answer, and then forgotten</h3>
<p>There is something about this that surprises many people. When the answer has been sent, the server forgets you. The next request from you is, for the server, one from a complete stranger. HTTP has no memory. This sounds like a disadvantage and is the reason why the web works for billions of people: any server can answer any card, nobody has to keep anything in mind. How one can stay logged in nevertheless, we shall see with the cookies.</p>
''', kw=['HTTP', 'HTTPS', 'request', 'response', 'client', 'server', 'TCP', 'TLS', 'DNS', 'REST', 'GraphQL', 'gRPC', 'WebSocket'])

K.lesson('urls', 'URLs: the address of a resource', f'''
<h3>An address, read from the front</h3>
<p>A postal address goes from the small to the large: name, street, town, country. A web address has its own order, and each piece has a job.</p>
{run('url_parts')}
<p>Take <code>https://api.example.com:8443/v1/books/42?fields=title,year&amp;lang=en#reviews</code> apart.</p>
<ul><li><code>https</code> says how one talks. The s stands for encrypted.</li><li><code>api.example.com</code> is the house. A telephone directory of the internet, DNS, turns it into a number.</li><li><code>8443</code> is the door in the house, the port. Usually it is left out, because everybody knows that 443 is the one for https.</li><li><code>/v1/books/42</code> is the thing in the house you want: book 42.</li><li><code>?fields=title,year&amp;lang=en</code> are wishes about it, in pairs.</li><li><code>#reviews</code> is a bookmark for yourself. The browser keeps it and does not send it along.</li></ul>
{table(['Part', 'Example', 'Meaning'], [
    ['scheme', 'https', 'How to talk: http, https, ftp, mailto ...'],
    ['host', 'api.example.com', 'Which computer. DNS turns it into an IP address'],
    ['port', '8443', 'Which program on that computer. Default 80 for http, 443 for https'],
    ['path', '/v1/books/42', 'Which resource on the server'],
    ['query', 'fields=title,year&amp;lang=en', 'Extra options as name=value pairs joined with &amp;'],
    ['fragment', 'reviews', 'A place inside the page. The browser keeps it and never sends it']])}
<h3>Signs that need packing</h3>
<p>What do you do if somebody searches for &ldquo;python & web&rdquo;? The <code>&amp;</code> already has a job in the address, it separates the wishes. So it has to be packed: <code>%26</code>. A blank becomes a plus or <code>%20</code>, and é becomes two pieces, because it consists of two bytes. <code>urlencode</code> does this for you. If you stick addresses together with f-strings, it goes well until the first person searches for &ldquo;Marks & Spencer&rdquo;.</p>
{note('URLs may only contain a small set of characters. Others, like spaces, é or &amp; inside a value, must be <b>percent encoded</b>: each byte becomes % and two hex digits, so a space is %20 and é (2 bytes in UTF-8) is %C3%A9. Use urlencode or let requests do it with params=, never glue query text together by hand.', 'exam')}
<p>The last two lines show how relative links work. From the page <code>/docs/intro.html</code> the link <code>api.html</code> leads to a neighbour in the same folder. <code>/api.html</code> with a stroke at the front begins again at the front door. This is the same as with files on your computer.</p>
<h3>The way of a click</h3>
<p>Let us put it together. You type in an address and press Enter. What happens in the next half second?</p>
<ul><li>The browser takes the name of the house and asks DNS for the number. &ldquo;Where does example.com live?&rdquo; It remembers the answer for a while.</li><li>It goes to this number, to door 443, and says hello.</li><li>Both agree on a secret code, so that nobody on the way can read along. In doing so the house shows its identity card, the certificate.</li><li>Only now does the card go out: GET, address, headers.</li><li>The answer comes, a page. In it there are references to forty further things, pictures, fonts, programs. For each of them a new card goes out, several at the same time over the same line.</li></ul>
<p>If a page is slow, the problem lies in one of these five steps. In the browser you can see with F12 how long each one took. This is far better than guessing.</p>
<h3>The first slash and everything you must not take for granted</h3>
<p>An address may contain letters from all over the world, or so it seems. In truth only a small set of signs can travel along the line. A name with an umlaut is quietly rewritten beforehand, and a blank becomes <code>%20</code>. In the browser you see the pretty version, in the log of the server the other. It is like a sign language interpreter on television. The content is the same, but whoever only knows one of the two languages does not recognise it.</p>
<p>Therefore never compare two addresses as plain texts. <code>/caf%C3%A9</code> and <code>/café</code> are the same page. Capital letters in the host do not matter, in the path they usually do. And whether there is a slash at the end is for many servers a real difference. If something works in the browser and not in your program, put both addresses next to each other and compare sign by sign. Very often it is exactly one.</p>
''', kw=['URL', 'scheme', 'host', 'port', 'path', 'query string', 'fragment', 'urlsplit', 'parse_qs', 'urlencode', 'percent encoding', 'urljoin'])

K.lesson('message', 'Inside an HTTP message', f'''
<h3>Looking through the envelope</h3>
<p>HTTP is astonishingly readable. It is ordinary text, line by line. The next program builds a card by hand, without any help, and sends it to a small server of its own.</p>
{local('raw_http', WHY_NET)}
<p>Look at the card. In the first line stand what you want, where and which version of the rules. Then come lines with a name and a value, the headers: which house, which format do I want, close the line afterwards. Then an empty line. It says: that was it. If you forget it, the server waits for more, and you wait for the server, and nothing happens any more.</p>
<p>The answer is built in the same way. The first line contains the stamp, 200 OK. Then headers, among them how long the contents are. An empty line. And then the contents.</p>
{note('BaseHTTPRequestHandler answers with HTTP/1.0 unless you set protocol_version = "HTTP/1.1" in the class. Every line ends with &#92;r&#92;n (carriage return and new line), and an empty line separates the headers from the body.', 'tip')}
<h3>What you can ask for: the verbs</h3>
<p>At the beginning of the card there is a verb. <code>GET</code> means: show me. <code>POST</code> means: here is something new. <code>PUT</code>: replace it with this. <code>PATCH</code>: change this one thing about it. <code>DELETE</code>: away with it.</p>
{table(['Method', 'Means', 'Safe (changes nothing)', 'Idempotent (same result if repeated)', 'Has a body'], [
    ['GET', 'Read a resource', 'Yes', 'Yes', 'No'],
    ['HEAD', 'Like GET, but only the headers', 'Yes', 'Yes', 'No'],
    ['POST', 'Create something, or run an action', 'No', 'No', 'Yes'],
    ['PUT', 'Replace the whole resource', 'No', 'Yes', 'Yes'],
    ['PATCH', 'Change part of a resource', 'No', 'Not always', 'Yes'],
    ['DELETE', 'Remove a resource', 'No', 'Yes', 'Usually no'],
    ['OPTIONS', 'Ask what is allowed (used by CORS)', 'Yes', 'Yes', 'No']])}
<p>There are two words in this table that sound difficult and mean something very practical.</p>
<p>Safe means that nothing changes when one looks. You can look into a shop window as often as you like. That is why nothing may ever be deleted with a GET. A search engine follows all the links it can find, and if one of them is called &ldquo;delete&rdquo;, it is deleted.</p>
<p>Idempotent means that twice has the same effect as once. If you press the button in the lift three times, it still comes once. If you put three coins into the machine, you get three drinks. DELETE is the lift. POST is the machine. This becomes important when the connection breaks off and you do not know whether the card has arrived. Pressing the lift button again does no harm. With POST you might order twice.</p>
<h3>The stamp on the envelope</h3>
{run('status_codes')}
<p>You do not have to learn sixty numbers. The first digit says almost everything.</p>
<ul><li>2 means: all right.</li><li>3 means: look over there.</li><li>4 means: you have done something wrong.</li><li>5 means: I have done something wrong.</li></ul>
<p>This difference decides what you do next. With a 404 there is no point in asking again, the book will not be there in ten seconds either. With a 503 it is worthwhile, the server is only overloaded at the moment.</p>
{table(['Range', 'Meaning', 'Common codes'], [
    ['1xx', 'Wait, more is coming', '101 Switching Protocols (WebSocket)'],
    ['2xx', 'Success', '200 OK, 201 Created, 204 No Content'],
    ['3xx', 'Look somewhere else', '301 Moved Permanently, 302 Found, 304 Not Modified'],
    ['4xx', 'The client made a mistake', '400 Bad Request, 401 Unauthorized (not logged in), 403 Forbidden (not allowed), 404 Not Found, 409 Conflict, 422 invalid data, 429 Too Many Requests'],
    ['5xx', 'The server failed', '500 Internal Server Error, 502 Bad Gateway, 503 Service Unavailable, 504 Gateway Timeout']])}
<p>401 and 403 are often confused. 401 is the doorman who asks: &ldquo;Who are you?&rdquo; 403 is the doorman who says: &ldquo;I know who you are, and you are not coming in here.&rdquo;</p>
''', kw=['request line', 'status line', 'headers', 'body', 'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'safe', 'idempotent', 'status codes', 'HTTPStatus'])

K.lesson('rest', 'REST: designing an API with resources', f'''
<h3>A counter where everything has its place</h3>
<p>There are many ways of building a service on the web. One of them has established itself because it is so predictable. It is called REST, and the idea fits into one sentence: addresses name things, verbs say what is to happen.</p>
{local('book_api', WHY_NET)}
<p>Follow the six calls at the end of the output.</p>
<ul><li>GET on <code>/books</code> gives all of them.</li><li>GET on <code>/books/2</code> gives one.</li><li>GET on <code>/books/99</code> gives 404, and in the body there is a sentence explaining why.</li><li>POST on <code>/books</code> with a title creates a new one. The answer is 201, &ldquo;created&rdquo;, and in the header <code>Location</code> stands where one can find it.</li><li>POST without a title gives 400, and it says what was expected.</li><li>At the end once again all of them, and now there are three.</li></ul>
{table(['Action', 'Method and path', 'Success', 'Typical errors'], [
    ['List books', 'GET /books', '200 with a JSON list', ''],
    ['Read one book', 'GET /books/2', '200 with the book', '404 if it does not exist'],
    ['Create a book', 'POST /books with JSON', '201 Created and a Location header', '400 or 422 for bad data'],
    ['Replace a book', 'PUT /books/2 with JSON', '200 or 204', '404, 400'],
    ['Change a book', 'PATCH /books/2 with some fields', '200', '404, 400'],
    ['Delete a book', 'DELETE /books/2', '204 No Content', '404']])}
{steps('Rules of a good REST API', [
    'Paths name <b>things</b> (nouns): /books, /books/2/reviews. The method says the <b>action</b>, so there is no /getBook or /deleteBook.',
    'Use the status code that fits: 201 after creating, 404 for missing, 400 or 422 for bad input, never 200 with an error inside.',
    'Send and accept JSON with Content-Type: application/json, and give errors a JSON body such as {"error": "..."}.',
    'Keep every request <b>stateless</b>: it carries everything the server needs, such as an auth token, so any server in a group can answer it.',
    'Add a version (/v1/books) and paging (?page=2&amp;size=50) before many clients depend on the API.'])}
<p>The nice thing about it is that you can guess. If you know that there is <code>/books</code>, then you can imagine how to delete book 2, without looking into any manual. That is the entire purpose. A supermarket in a foreign town works for you because the fruit is at the front there too.</p>
{note('urllib.request.urlopen raises HTTPError for 4xx and 5xx answers. The requests library in the next chapters does not: it returns the response, and you call raise_for_status() when you want an exception.', 'exam')}
<h3>Good error messages are part of the service</h3>
<p>An answer of 400 without anything else is a slammed door. Somebody on the other side sits there and tries things out for an hour. <code>{{"error": "send JSON with a title"}}</code> is one line more work for you and saves that hour. But do not say too much either. The full error message from inside your program, with file names and lines, belongs in your log and not in the answer.</p>
<h3>Versions, because people depend on you</h3>
<p>In the address stood <code>/v1/</code>. What is that for? As soon as other people use your service, you can no longer change it as you like. If you rename <code>title</code> to <code>name</code>, ten programs that you do not know break tonight.</p>
<p>Adding something is harmless. A new field hurts nobody who does not look at it. Renaming or removing is a break. For this you open a new counter, <code>/v2/</code>, and leave the old one open for a while, with a sign saying until when. Imagine that you are moving a bus stop. You do not just take the old sign away. You hang up a notice, and for some weeks the bus stops at both.</p>
<h3>Safe to repeat or not</h3>
<p>Among the verbs there is a difference that decides about real money. Some requests may be repeated as often as one likes. If I ask twice for the timetable, nothing has happened. If I say twice &ldquo;set my address to Mill Lane 4&rdquo;, then my address is Mill Lane 4, once. But if I say twice &ldquo;book a ticket&rdquo;, I have two tickets.</p>
<p>Networks sometimes lose the answer and not the question. Your program sees only silence. Was the ticket booked or not? With GET, PUT and DELETE it may simply try again. With POST it may not, unless both sides have agreed on something: the program sends a number of its own along with each booking, and the server remembers which numbers it has already dealt with. If the same number comes again, it returns the old answer. Payment services all work like this. The number is called an idempotency key.</p>
''', kw=['REST', 'resource', 'endpoint', 'JSON API', 'Location header', 'stateless', 'versioning', 'pagination', 'urllib.request', 'HTTPError', 'http.server'])

K.lesson('headers', 'Headers, cookies and caching', f'''
<h3>The wristband at the festival</h3>
<p>At a festival you show your ticket once at the entrance and get a wristband. After that you show only the wristband at every stage. The people at the stages do not know you. They know the wristband.</p>
<p>A cookie is this wristband. When you have logged in, the server sends a header <code>Set-Cookie</code> with a long random value. Your browser keeps it and sends it along with every further card by itself. In this way something without a memory gets one.</p>
{run('cookies_cache')}
<p>The additions in the first line are the instructions for the wristband. <code>HttpOnly</code>: no program in the page may read it. <code>Secure</code>: only show it over an encrypted line. <code>SameSite</code>: do not hand it over when somebody else&rsquo;s page is asking. <code>Max-Age</code>: after an hour it falls off. A wristband that somebody copies opens all the doors for them. That is why these four words matter.</p>
{table(['Header', 'Sent by', 'Does'], [
    ['Host', 'Client', 'Which site on a server with many sites'],
    ['Accept, Content-Type', 'Both', 'Which format is wanted, which format is sent'],
    ['Authorization', 'Client', 'Proves who you are, for example Bearer and a token'],
    ['User-Agent', 'Client', 'Names the program that sends the request'],
    ['Set-Cookie, Cookie', 'Server, then client', 'The server stores a small value in the browser, which sends it back on every request'],
    ['Cache-Control, ETag, If-None-Match', 'Both', 'How long a copy may be kept, its version, and "is my version still right?"'],
    ['Location', 'Server', 'Where a new resource is, or where to go for a redirect'],
    ['Access-Control-Allow-Origin', 'Server', 'Which other websites may call this API from a browser (CORS)']])}
<h3>Has anything changed since the last time</h3>
<p>You ring up the library: &ldquo;I have edition 7 of the catalogue. Is there a newer one?&rdquo; &ldquo;No.&rdquo; You put down the receiver, and nobody had to send a parcel.</p>
<p>This is what the lower part of the program shows. Each page has a label for its edition, an ETag. The browser sends along the one that it has. If it is still the same, the answer is 304, &ldquo;not changed&rdquo;, without contents. With a page that has large pictures that saves nearly everything.</p>
{note('HTTP itself has no memory between requests. Logins work because the server gives the browser a session cookie or a token, and the client sends it back every time. Mark session cookies HttpOnly, Secure and SameSite, as in the example.', 'warn')}
<h3>Logging in without cookies</h3>
<p>For programs that talk to each other a wristband from the browser is not suitable. They use a token that is sent along in a header: <code>Authorization: Bearer ...</code>. It works like a hotel key card. Whoever holds it gets in, and nobody asks for a name. That is why it must only travel over an encrypted line, and why it should run out after a while.</p>
<p>Both ways solve the same problem: a server without a memory has to recognise somebody. The browser does it with a cookie, because it sends that along by itself. A program does it with a header, because there it can decide for itself.</p>
<h3>Why one address can give two different things</h3>
<p>You ask for <code>/report/7</code>. A browser gets a pretty page, your program gets JSON, and both asked for the same address. How does the server know? Through the heading <code>Accept</code>. The browser says &ldquo;I would like HTML best&rdquo;, the program says &ldquo;I would like JSON&rdquo;. This is called content negotiation, and you know it from a bakery where the assistant asks &ldquo;sliced or whole?&rdquo; It is the same bread.</p>
<p><code>Accept-Language</code> works in the same way for the language, and <code>Accept-Encoding</code> for packing. If you get a page in the wrong language in your program, then your program has not said which one it would like. And if you build a service yourself, always say in the answer with <code>Content-Type</code> what is really in it. A JSON that calls itself <code>text/html</code> is like a tin without a label.</p>
''', kw=['headers', 'Content-Type', 'Accept', 'Authorization', 'User-Agent', 'cookies', 'Set-Cookie', 'session', 'Cache-Control', 'ETag', 'If-None-Match', '304', 'CORS'])

K.lesson('maths', 'The maths: latency, bandwidth and caching', f'''
<h3>Why far away is slow</h3>
<p>The light needs time, even in a glass fibre. To a server on another continent and back it takes perhaps 150 milliseconds. That is called a round trip, and before the first letter of the answer arrives, about three of them are necessary: say hello, agree on the encryption, ask.</p>
{fxs(fx('Time to first byte', 'about (TCP 1 + TLS 1 + request 1) round trips &times; RTT', 'RTT 50 ms: 3 &times; 50 = 150 ms before the first byte of the answer, however small it is.', key=True),
     fx('Transfer time', 'time = size &times; 8 / bandwidth', '2 MB at 40 Mbit/s: 16 Mbit / 40 = 0.4 s.'),
     fx('Average time with a cache', 'average = hit rate &times; hit time + (1 &minus; hit rate) &times; miss time', '80 % hits at 5 ms, misses at 200 ms: 0.8 &times; 5 + 0.2 &times; 200 = 44 ms.', key=True),
     fx('Little\'s law', 'requests in progress = arrival rate &times; time per request', '200 requests a second, 50 ms each: 10 requests at the same moment.'),
     fx('Bandwidth delay product', 'bits in flight = bandwidth &times; RTT', '100 Mbit/s and 80 ms: 8 Mbit (1 MB) on the wire at once.'),
     fx('Percent encoding size', 'a byte outside the allowed set becomes 3 characters', '"é" is 2 bytes in UTF-8, so it becomes 6 characters: %C3%A9.'))}
{steps('Worked example: why do small requests feel slow far away?', [
    'A server in another continent has an RTT of 150 ms. A new HTTPS connection needs about 3 round trips: 450 ms.',
    'The answer is only 5 KB. At 50 Mbit/s that takes 40,000 / 50,000,000 s, less than 1 ms.',
    'So almost all the time is waiting for round trips, not sending data.',
    'Keeping the connection open (requests.Session, HTTP keep alive) saves the 2 handshake round trips on later requests: 150 ms instead of 450 ms.',
    eq('Latency, not bandwidth, decides the speed of small requests')])}
<p>The result surprises people. With small answers the speed of your line is almost of no importance. 5 kilobytes are through in less than a thousandth of a second, but the greeting takes 450. A line that is ten times as fast changes nothing about this. Two things help: moving the server closer, and not hanging up after each question but asking the next one over the same connection.</p>
''', kw=['latency', 'RTT', 'round trip', 'bandwidth', 'transfer time', 'cache hit rate', 'Little law', 'keep alive'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the card to the architecture</h3>
{ladder(
    '<p>Read a URL, know GET and POST, the main status codes and what JSON in a body looks like.</p>',
    '<p>Design REST paths and status codes, use headers for content type, auth and caching, and run a small server with http.server.</p>',
    '<p>Understand safe and idempotent methods, conditional requests, cookies and CORS, and measure latency in round trips.</p>',
    '<p>Know HTTP/2 multiplexing and HTTP/3 over QUIC, TLS 1.3, CDNs, caching rules from RFC 9111, and how to design APIs that evolve for years.</p>')}
{grow('Read and send simple requests.', 'Design REST endpoints and use headers well.', 'Tune latency, caching and protocol versions.')}
<h3>A second example: the canal boats of Friesland</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Friesland in the north of the Netherlands Jelle looks after a small service. Skippers can look up which bridges are open. Under <code>/bridges</code> there is a list, and under <code>/bridges/17/open</code> the bridge keeper can open number 17 by clicking on a link.</p>
<p>One Sunday morning at four o&rsquo;clock all 31 bridges go up. Nobody is on the water. The police ring up. It turns out that a search engine had found the page and dutifully followed every link. Opening had been a GET, and GET means looking. Jelle rebuilds it on the same day. Opening is now a <code>POST</code> to <code>/bridges/17/openings</code>, and only for people who are logged in.</p>
<p>In summer the skippers complain about the display. It says &ldquo;open&rdquo; when the bridge has long been closed. He had told the browser it could keep the list for an hour. An hour is an eternity for a bridge. He reduces it to ten seconds and gives the list an ETag. Most of the answers are now a 304 with a few bytes, and that pleases above all those who have bad reception on the lake.</p>
<p>Then an app is added by a different author. It reports &ldquo;All bridges are fine&rdquo; even when the server is down. Jelle looks at his answers. In the case of an error he had sent a page with the text &ldquo;Error!&rdquo;, with the stamp 200. The app only looked at the stamp. Since then a problem on his side has been a 503.</p>
<p>&ldquo;What was the most difficult thing?&rdquo; his neighbour wants to know. &ldquo;Telling the truth in the first line,&rdquo; says Jelle.</p>
<h3>A wrong belief: the padlock means that the page is honest</h3>
<p>The s in https says two things. Nobody on the way can read along, and you are really talking to the house whose name stands in the address. It says nothing about whether good people live in this house. A fraudulent page can have a padlock too, that takes five minutes. So look at the name in the address, letter by letter, and not only at the lock.</p>
<h3>What you should take with you</h3>
<ul><li>One request, one response, and then the server forgets you.</li><li>An address has a house, a door, a thing and wishes.</li><li>Verbs: GET looks, POST creates, PUT replaces, PATCH changes, DELETE removes.</li><li>Nothing may change with a GET.</li><li>2 all right, 3 somewhere else, 4 your mistake, 5 my mistake.</li><li>The empty line separates the headers from the contents.</li><li>Cookies are the wristband. Protect them.</li><li>With small answers distance counts, not the thickness of the line.</li></ul>
<p>Something for today: press F12 in your browser, open &ldquo;Network&rdquo;, and load a page you use every day. Count the requests, look for one that is not 200, and find out why.</p>
''', kw=['beginner', 'expert', 'HTTP/2', 'HTTP/3', 'QUIC', 'CDN', 'API design'])

lc(1961, 'Check If String Is a Prefix of Array', 'check-if-string-is-a-prefix-of-array', 'e', 'Join pieces until the text is long enough', 'Like building a URL path from its parts. Add the words one by one and stop as soon as the joined text is as long as s.', r'''
def is_prefix_string(s, words):
    joined = ""
    for word in words:
        joined += word
        if len(joined) >= len(s):
            return joined == s
    return False
''', [('is_prefix_string("iloveleetcode", ["i", "love", "leetcode", "apples"])', True), ('is_prefix_string("iloveleetcode", ["apples", "i", "love", "leetcode"])', False), ('is_prefix_string("/api/books", ["/api", "/books", "/1"])', True)])
lc(1309, 'Decrypt String from Alphabet to Integer Mapping', 'decrypt-string-from-alphabet-to-integer-mapping', 'e', 'Look two places ahead for #', 'This is decoding, like reading %20 in a URL. If the character two places ahead is #, read two digits, otherwise one.', r'''
def freq_alphabets(s):
    result = []
    i = 0
    while i < len(s):
        if i + 2 < len(s) and s[i + 2] == "#":
            number = int(s[i:i + 2])
            i += 3
        else:
            number = int(s[i])
            i += 1
        result.append(chr(ord("a") + number - 1))
    return "".join(result)
''', [('freq_alphabets("10#11#12")', 'jkab'), ('freq_alphabets("1326#")', 'acz')])
lc(1773, 'Count Items Matching a Rule', 'count-items-matching-a-rule', 'e', 'Pick the column by its name', 'Like a query string such as ?color=silver filtering records. Map the rule key to a column index with a dict.', r'''
def count_matches(items, rule_key, rule_value):
    column = {"type": 0, "color": 1, "name": 2}[rule_key]
    return sum(1 for item in items if item[column] == rule_value)
''', [('count_matches([["phone", "blue", "pixel"], ["computer", "silver", "lenovo"], ["phone", "gold", "iphone"]], "color", "silver")', 1), ('count_matches([["phone", "blue", "pixel"], ["computer", "silver", "phone"], ["phone", "gold", "iphone"]], "type", "phone")', 2)])
lc(2185, 'Counting Words With a Given Prefix', 'counting-words-with-a-given-prefix', 'e', 'str.startswith', 'Routers match URL paths by prefix in the same way. Count the words that start with the prefix.', r'''
def prefix_count(words, pref):
    return sum(1 for word in words if word.startswith(pref))
''', [('prefix_count(["pay", "attention", "practice", "attend"], "at")', 2), ('prefix_count(["leetcode", "win", "loops", "success"], "code")', 0)])
lc(811, 'Subdomain Visit Count', 'subdomain-visit-count', 'm', 'Every suffix of a host name', 'A visit to discuss.leetcode.com also counts for leetcode.com and com. Split on dots and add the count to every ending with a Counter.', r'''
from collections import Counter


def subdomain_visits(cpdomains):
    counts = Counter()
    for entry in cpdomains:
        number, domain = entry.split()
        parts = domain.split(".")
        for i in range(len(parts)):
            counts[".".join(parts[i:])] += int(number)
    return sorted(f"{count} {name}" for name, count in counts.items())
''', [('subdomain_visits(["9001 discuss.leetcode.com"])', ['9001 com', '9001 discuss.leetcode.com', '9001 leetcode.com']), ('subdomain_visits(["900 google.mail.com", "50 yahoo.com", "1 intel.mail.com", "5 wiki.org"])', ['1 intel.mail.com', '5 org', '5 wiki.org', '50 yahoo.com', '900 google.mail.com', '901 mail.com', '951 com'])])
lc(93, 'Restore IP Addresses', 'restore-ip-addresses', 'm', 'Try every split into four parts', 'Each part is 0 to 255 with no leading zero, like a real IPv4 address. Try lengths 1, 2 and 3 for each of the four parts.', r'''
def restore_ip_addresses(s):
    found = []

    def valid(part):
        return part == "0" or (part[0] != "0" and int(part) <= 255)

    def build(start, parts):
        if len(parts) == 4:
            if start == len(s):
                found.append(".".join(parts))
            return
        for length in (1, 2, 3):
            part = s[start:start + length]
            if len(part) == length and valid(part):
                build(start + length, parts + [part])

    build(0, [])
    return found
''', [('restore_ip_addresses("25525511135")', ['255.255.11.135', '255.255.111.35']), ('restore_ip_addresses("0000")', ['0.0.0.0']), ('restore_ip_addresses("101023")', ['1.0.10.23', '1.0.102.3', '10.1.0.23', '10.10.2.3', '101.0.2.3'])])
lc(1268, 'Search Suggestions System', 'search-suggestions-system', 'm', 'Sort once, then filter by the growing prefix', 'This is what a search box API returns while you type. Sort the products, and for each typed prefix keep the first three that start with it.', r'''
def suggested_products(products, search_word):
    products = sorted(products)
    result = []
    prefix = ""
    for ch in search_word:
        prefix += ch
        matches = [p for p in products if p.startswith(prefix)]
        result.append(matches[:3])
    return result
''', [('suggested_products(["mobile", "mouse", "moneypot", "monitor", "mousepad"], "mouse")', [['mobile', 'moneypot', 'monitor'], ['mobile', 'moneypot', 'monitor'], ['mouse', 'mousepad'], ['mouse', 'mousepad'], ['mouse', 'mousepad']])])
lc(2284, 'Sender With Largest Word Count', 'sender-with-largest-word-count', 'm', 'A Counter, then max with a tuple key', 'Count the words each sender wrote. Pick the largest count, and on a tie the name that is largest in alphabetical order: max by (count, name).', r'''
from collections import Counter


def largest_word_count(messages, senders):
    words = Counter()
    for message, sender in zip(messages, senders):
        words[sender] += len(message.split())
    return max(words, key=lambda name: (words[name], name))
''', [('largest_word_count(["Hello userTwooo", "Hi userThree", "Wonderful day Alice", "Nice day userThree"], ["Alice", "userTwo", "userThree", "Alice"])', 'Alice'), ('largest_word_count(["How is leetcode for everyone", "Leetcode is useful for practice"], ["Bob", "Charlie"])', 'Charlie')])
lc(140, 'Word Break II', 'word-break-ii', 'h', 'Recursion with a cache of endings', 'All the ways to cut a string into dictionary words. sentences(start) returns every sentence for s[start:], and functools.cache remembers each answer.', r'''
from functools import cache


def word_break(s, word_dict):
    words = set(word_dict)

    @cache
    def sentences(start):
        if start == len(s):
            return [""]
        found = []
        for end in range(start + 1, len(s) + 1):
            word = s[start:end]
            if word in words:
                for rest in sentences(end):
                    found.append(word + (" " + rest if rest else ""))
        return found

    return sorted(sentences(0))
''', [('word_break("catsanddog", ["cat", "cats", "and", "sand", "dog"])', ['cat sand dog', 'cats and dog']), ('word_break("pineapplepenapple", ["apple", "pen", "applepen", "pine", "pineapple"])', ['pine apple pen apple', 'pine applepen apple', 'pineapple pen apple']), ('word_break("catsandog", ["cats", "dog", "sand", "and", "cat"])', [])])
lc(301, 'Remove Invalid Parentheses', 'remove-invalid-parentheses', 'h', 'Breadth first search by number of removals', 'Check all strings with one character removed, then two, and so on. The first level that has valid strings gives the answer with the fewest removals.', r'''
def remove_invalid_parentheses(s):
    def valid(text):
        depth = 0
        for ch in text:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return False
        return depth == 0

    level = {s}
    while True:
        good = [text for text in level if valid(text)]
        if good:
            return sorted(good)
        next_level = set()
        for text in level:
            for i in range(len(text)):
                if text[i] in "()":
                    next_level.add(text[:i] + text[i + 1:])
        level = next_level
''', [('remove_invalid_parentheses("()())()")', ['(())()', '()()()']), ('remove_invalid_parentheses("(a)())()")', ['(a())()', '(a)()()']), ('remove_invalid_parentheses(")(")', [''])])

K.lesson('leetcode', 'LeetCode practice', leet('<p>Web code reads and checks a lot of text: URL paths, host names, IP addresses, query filters, search box suggestions and messages. These problems practise exactly that kind of parsing.</p>'), kw=['LeetCode', 'parsing', 'prefix', 'IP address', 'domain', 'autocomplete', 'Counter', 'backtracking', 'BFS'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'HTTP is a request (method, path, headers, optional body) and a response (status, headers, body) as text lines over TCP. HTTPS adds TLS encryption.',
    'A URL has a scheme, host, port, path, query and fragment. Build query strings with urlencode, never by hand.',
    'GET reads, POST creates, PUT replaces, PATCH changes, DELETE removes. GET, PUT and DELETE are idempotent, POST is not.',
    'Status codes: 2xx success, 3xx redirect, 4xx client mistake, 5xx server failure. REST paths are nouns, methods are verbs.',
    'Headers carry the content type, auth tokens, cookies and caching rules. ETag with If-None-Match gives a cheap 304.'],
    'Next: what is under HTTP, with sockets, TCP and UDP.')}
{files('Three tasks: read a query string correctly, describe status codes and decide when to retry, and parse a raw HTTP request into its parts.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which HTTP method is used to read a resource without changing it?', ['POST', 'GET', 'DELETE', 'PATCH'], 1, 'Read.', 'GET is safe: it should never change data on the server.')
K.quiz('e', 'What does status code 404 mean?', ['Server error', 'Not Found', 'Created', 'Redirect'], 1, '4xx is the client side.', 'The URL points to nothing on that server.')
K.quiz('e', 'Which part of https://shop.com/cart?id=5#top is never sent to the server?', ['/cart', 'id=5', '#top', 'shop.com'], 2, 'The browser keeps it.', 'The fragment only moves the view inside the page.')
K.quiz('m', 'Which status code fits best after a POST created a new order?', ['200 OK', '201 Created', '204 No Content', '302 Found'], 1, 'Something new exists.', 'Also send a Location header with the address of the new order.')
K.quiz('m', 'Which of these methods is NOT idempotent?', ['GET', 'PUT', 'DELETE', 'POST'], 3, 'Repeat it twice.', 'Two identical POSTs usually create two resources.')
K.quiz('m', 'What separates the headers from the body in an HTTP message?', ['A comma', 'An empty line', 'The word BODY', 'A semicolon'], 1, '&#92;r&#92;n twice in a row.', 'That is why HTTP needs Content-Length (or chunked encoding) to know where the body ends.')
K.quiz('m', 'urllib.request.urlopen gets a 404 answer. What happens?', ['It returns the response', 'It raises urllib.error.HTTPError', 'It returns None', 'It retries'], 1, 'urllib raises for 4xx and 5xx.', 'The requests library returns the response instead, and you call raise_for_status().')
K.quiz('m', 'What does a 304 Not Modified answer contain?', ['The full page', 'No body: the client uses its cached copy', 'An error message', 'A redirect URL'], 1, 'Conditional request.', 'It answers a request with If-None-Match or If-Modified-Since.')
K.quiz('m', 'Which header says the format of the body you send?', ['Accept', 'Content-Type', 'Host', 'Location'], 1, 'Type of the content.', 'Accept says which format you want back.')
K.quiz('h', 'What is the difference between 401 and 403?', ['None', '401: not logged in or the credentials are wrong, 403: logged in but not allowed', '401 is for servers, 403 for clients', '403 means the page moved'], 1, 'Who are you, and may you.', '401 is about authentication, 403 about authorisation.')
K.quiz('h', 'Why should a REST API be stateless?', ['To use less memory', 'Each request carries all it needs, so any server can answer it and servers can be added freely', 'Because HTTP forbids sessions', 'To avoid JSON'], 1, 'Scaling.', 'State such as the user goes in a token or in the database, not in the memory of one server.')
K.quiz('x', 'In the style of a Stanford CS 144 exam: with HTTP/1.1 a browser opens 6 connections, each fetching one file per round trip. How long do 30 small files take at RTT 100 ms, compared with one HTTP/2 connection that sends all requests at once?', ['Both 100 ms', 'About 500 ms with HTTP/1.1, about 100 ms with HTTP/2', '3 s and 100 ms', 'HTTP/2 is slower'], 1, '30 / 6 = 5 rounds.', 'HTTP/2 multiplexes many requests on one connection, so the files share the same round trip.')
K.quiz('x', 'In the style of an MIT 6.033 exam: a client retries a POST /payments after a timeout, but the first request did reach the server. How do good APIs stop a double payment?', ['They cannot', 'The client sends an idempotency key, and the server ignores a second request with the same key', 'Use GET instead', 'Use a shorter timeout'], 1, 'Make POST safe to retry.', 'Payment APIs keep each key and its first result for some time.')

K.calc('e', 'How many characters is the body {"id": 1} as written by json.dumps?', '9', 'Count every character.', ['{"id": 1}', 'Braces, quotes, colon, space, digit.', eq('9')], check=len('{"id": 1}'))
K.calc('e', 'A new HTTPS connection needs 3 round trips before the first byte. The RTT is 50 ms. How many ms is that?', '150', '3 &times; 50.', ['TCP, TLS, request.', '3 &times; 50.', eq('150 ms')], check=3 * 50)
K.calc('e', 'How many characters does percent encoding make of the 2 byte letter é?', '6', 'Each byte becomes 3 characters.', ['%C3 and %A9.', '2 &times; 3.', eq('6')], check=len('%C3%A9'))
K.calc('m', 'How many seconds does a 2 MB file take at 40 Mbit/s (1 MB = 8 Mbit)?', '0.4', 'size &times; 8 / bandwidth.', ['2 MB = 16 Mbit.', '16 / 40.', eq('0.4 s')], check=16 / 40)
K.calc('m', 'A cache answers 80 % of requests in 5 ms, the rest take 200 ms. What is the average in ms?', '44', 'Weighted average.', ['0.8 &times; 5 = 4.', '0.2 &times; 200 = 40.', eq('44 ms')], check=0.8 * 5 + 0.2 * 200)
K.calc('m', '200 requests arrive each second and each takes 0.05 s. How many are in progress on average?', '10', 'Little\'s law.', ['L = &lambda; &times; W.', '200 &times; 0.05.', eq('10')], check=200 * 0.05)
K.calc('m', 'A request fails with probability 0.1 and is tried at most 3 times. What is the expected number of tries?', '1.11', '1 + p + p².', ['Always 1 try.', 'A 2nd with 0.1, a 3rd with 0.01.', eq('1.11')], check=round(1 + 0.1 + 0.01, 2))
K.calc('h', 'How many megabytes are in flight at 100 Mbit/s with an RTT of 80 ms?', '1', 'bandwidth &times; RTT.', ['100 Mbit/s &times; 0.08 s = 8 Mbit.', '8 Mbit / 8.', eq('1 MB')], check=100 * 0.08 / 8)
K.calc('h', 'Base64 for HTTP Basic auth: how many characters is the encoding of the 6 bytes "ann:pw"?', '8', '4 &times; &lceil;n / 3&rceil;.', ['6 / 3 = 2 groups.', '4 characters each.', eq('8')], check=len(__import__('base64').b64encode(b'ann:pw')))
K.calc('x', 'In the style of a Stanford CS 144 exam: 30 small files, 6 HTTP/1.1 connections, one file per connection per round trip, RTT 100 ms. How many ms are saved by one HTTP/2 connection that needs a single round trip?', '400', '5 rounds against 1.', ['30 / 6 = 5 rounds = 500 ms.', 'HTTP/2: 100 ms.', eq('400 ms saved')], check=(30 // 6) * 100 - 100)

K.assign('querystring', 'e', 'Read a query string correctly',
         '<p>Write <code>parse_query(query)</code> that turns a query string such as "q=hello%20world&amp;page=2" into a dict of names and values. Decode percent encoding and + as a space, keep names without a value as "" and, when a name appears twice, keep the last value. Use urllib.parse.parse_qsl with keep_blank_values=True.</p>',
         '''
def parse_query(query):
    result = {}
    for pair in query.split("&"):
        name, value = pair.split("=")
        result[name] = value
    return result
''', [('parse_query("page=2&size=10")', {'page': '2', 'size': '10'}), ('parse_query("q=hello%20world")', {'q': 'hello world'}), ('parse_query("q=fish+%26+chips")', {'q': 'fish & chips'}), ('parse_query("debug&page=3")', {'debug': '', 'page': '3'}), ('parse_query("")', {})],
         '''
from urllib.parse import parse_qsl


def parse_query(query):
    result = {}
    for name, value in parse_qsl(query, keep_blank_values=True):
        result[name] = value
    return result
''', 'Splitting by hand misses %20, + and names without "=". parse_qsl does all of that, and keep_blank_values=True keeps "debug".', '<p>Frameworks such as Flask (request.args) and Django (request.GET) do this parsing for you, with the same rules.</p>')
K.assign('statuses', 'm', 'Describe status codes and decide when to retry',
         '<p>Write <code>describe(code)</code> that returns text like "404 Not Found (client error)" with the kinds success, redirect, client error and server error, and raises ValueError for a number that is not a known HTTP status. Also write <code>should_retry(code)</code>: True only for 408, 429, 500, 502, 503 and 504, because other errors will fail again in the same way. Use http.HTTPStatus.</p>',
         '''
from http import HTTPStatus


def describe(code):
    return f"{code} {HTTPStatus(code).phrase}"


def should_retry(code):
    return code >= 400


def unknown_code(code):
    try:
        describe(code)
    except ValueError:
        return "ValueError"
    return "no error"
''', [('describe(404)', '404 Not Found (client error)'), ('describe(201)', '201 Created (success)'), ('describe(503)', '503 Service Unavailable (server error)'), ('describe(301)', '301 Moved Permanently (redirect)'), ("unknown_code(299)", 'ValueError'), ('[c for c in (400, 404, 408, 429, 500, 501, 503) if should_retry(c)]', [408, 429, 500, 503])],
         '''
from http import HTTPStatus

RETRY = {408, 429, 500, 502, 503, 504}


def describe(code):
    status = HTTPStatus(code)            # raises ValueError for unknown codes
    if 200 <= code < 300:
        kind = "success"
    elif 300 <= code < 400:
        kind = "redirect"
    elif 400 <= code < 500:
        kind = "client error"
    else:
        kind = "server error"
    return f"{code} {status.phrase} ({kind})"


def should_retry(code):
    return code in RETRY


def unknown_code(code):
    try:
        describe(code)
    except ValueError:
        return "ValueError"
    return "no error"
''', 'HTTPStatus(code) already raises ValueError for unknown numbers. Add the kind from the first digit. Retry only temporary problems: timeouts (408), rate limits (429) and some server errors.', '<p>Retrying a 400 or 404 only repeats the same mistake, and retrying 501 Not Implemented never helps. Real clients also wait longer between each retry.</p>')
K.assign('rawrequest', 'h', 'Parse a raw HTTP request',
         '<p>Write <code>parse_request(raw)</code> for the text of a request. Lines end with &#92;r&#92;n and a blank line separates the headers from the body. Return a dict with method, path (without the query), query (a dict, like in the first task), version, headers (a dict with lower case names) and body (the first Content-Length characters after the blank line, or "" when there is no Content-Length). Raise ValueError when the request line does not have exactly three parts or the version does not start with "HTTP/".</p>',
         '''
def parse_request(raw):
    lines = raw.split("\\n")
    method, path, version = lines[0].split()
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            name, value = line.split(":", 1)
            headers[name] = value.strip()
    return {"method": method, "path": path, "query": {}, "version": version, "headers": headers, "body": ""}


def error_of(raw):
    try:
        parse_request(raw)
    except ValueError:
        return "ValueError"
    return "no error"


GET = "GET /books?page=2&q=sci%20fi HTTP/1.1\\r\\nHost: shop.com\\r\\nAccept: application/json\\r\\n\\r\\n"
POST = "POST /books HTTP/1.1\\r\\nHost: shop.com\\r\\nContent-Type: application/json\\r\\nContent-Length: 17\\r\\n\\r\\n{\\"title\\": \\"Emma\\"}"
''', [('parse_request(GET)', {'method': 'GET', 'path': '/books', 'query': {'page': '2', 'q': 'sci fi'}, 'version': 'HTTP/1.1', 'headers': {'host': 'shop.com', 'accept': 'application/json'}, 'body': ''}), ('parse_request(POST)["body"]', '{"title": "Emma"}'), ('parse_request(POST)["headers"]["content-length"]', '17'), ('error_of("GET /books\\r\\n\\r\\n")', 'ValueError'), ('error_of("GET /books FTP/1.0\\r\\n\\r\\n")', 'ValueError')],
         '''
from urllib.parse import parse_qsl


def parse_request(raw):
    head, _, rest = raw.partition("\\r\\n\\r\\n")
    lines = head.split("\\r\\n")
    parts = lines[0].split()
    if len(parts) != 3 or not parts[2].startswith("HTTP/"):
        raise ValueError(f"bad request line: {lines[0]!r}")
    method, target, version = parts
    path, _, query_text = target.partition("?")
    query = {}
    for name, value in parse_qsl(query_text, keep_blank_values=True):
        query[name] = value
    headers = {}
    for line in lines[1:]:
        name, _, value = line.partition(":")
        headers[name.strip().lower()] = value.strip()
    length = int(headers.get("content-length", 0))
    return {"method": method, "path": path, "query": query, "version": version, "headers": headers, "body": rest[:length]}


def error_of(raw):
    try:
        parse_request(raw)
    except ValueError:
        return "ValueError"
    return "no error"


GET = "GET /books?page=2&q=sci%20fi HTTP/1.1\\r\\nHost: shop.com\\r\\nAccept: application/json\\r\\n\\r\\n"
POST = "POST /books HTTP/1.1\\r\\nHost: shop.com\\r\\nContent-Type: application/json\\r\\nContent-Length: 17\\r\\n\\r\\n{\\"title\\": \\"Emma\\"}"
''', 'partition("&#92;r&#92;n&#92;r&#92;n") splits the head from the body. Check the request line before unpacking it, lower case the header names (HTTP header names ignore case), and use Content-Length to cut the body.', '<p>This is roughly what http.server, Flask and Django do with every request before your code sees it. Real servers also limit sizes, so that a huge Content-Length cannot fill the memory.</p>')

K.must('Messages', 'Request line (method, path, version), headers, blank line, body. Status line, headers, blank line, body. &#92;r&#92;n line ends.')
K.must('Methods and codes', 'GET read, POST create (201 + Location), PUT replace, PATCH change, DELETE (204). 2xx ok, 3xx redirect, 4xx client, 5xx server.')
K.must('URLs', 'urlsplit, parse_qs, parse_qsl, urlencode, quote, urljoin. Percent encoding: one byte becomes %XX.')
K.must('Headers', 'Content-Type, Accept, Authorization, Set-Cookie (HttpOnly, Secure, SameSite), Cache-Control, ETag and If-None-Match for 304.')
K.must('Python', 'http.server.BaseHTTPRequestHandler (do_GET, send_response, send_header, end_headers, wfile), urllib.request, HTTPError for 4xx and 5xx.')

T = K.topic(
    slug='py-http', topic='py-http', step=(1, 'How the web works: HTTP, REST and sockets', 'py-w1', 'See what really travels between a program and a server: HTTP requests and responses, REST design, and the sockets underneath.', 'Intermediate'),
    title='HTTP and REST: how the web talks', short='HTTP and REST', badge='1.1', minutes=90,
    lead='See exactly what a program and a server send each other. Learn URLs, methods, status codes and headers, build a small JSON API with http.server, and learn the rules of REST design and caching.',
    desc='URLs and urllib.parse, percent encoding, the HTTP request and response format, methods, safe and idempotent methods, status codes and HTTPStatus, headers, cookies, caching with ETag and 304, REST resources and status codes, a JSON API with http.server and urllib.request, latency, bandwidth and cache maths.',
    summary='HTTP messages, URLs, methods, status codes, headers, cookies, caching and REST design.',
    keywords=['HTTP', 'REST', 'URL', 'status codes', 'headers', 'cookies', 'caching', 'http.server', 'urllib', 'JSON API'],
    recap='<p>A request names a resource and an action, a response gives a status and the data. Everything else, cookies, caching and auth, travels in headers.</p>',
    added='2026-11-07', leet=leet_items())
