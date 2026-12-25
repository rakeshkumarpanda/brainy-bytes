# Building blocks 2.1: load balancers, proxies and gateways. Checked against the NGINX upstream module docs (weighted
# round robin by default, least_conn, random two, hash consistent, max_fails=1, fail_timeout=10s, slow_start, drain), the
# AWS Application Load Balancer docs (round robin by default, least outstanding requests, deregistration delay 300 s, fail
# open, slow start, stickiness), the Google SRE book chapters 19 and 20 (DNS limits, virtual IPs, direct server response,
# lame duck state, up to 2x CPU spread with round robin, errors attracting traffic), the Maglev paper (NSDI 2016: in use
# since 2008, 65537 table slots, offset and skip, the example of table 1), Mitzenmacher, Richa and Sitaraman, "The Power
# of Two Random Choices: A Survey" and Mitzenmacher's 2001 paper, "Implementing health checks" from the Amazon Builders'
# Library, the AWS summary of the event of 19 and 20 October 2025 (aws.amazon.com/message/101925), RFC 7239 (Forwarded)
# and the Kubernetes page on pod termination. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-load-balancing')
K = Kit()

K.code('pick', r'''
# The same nine requests, spread over three servers in two ways. Two of the requests are slow.
work = [900, 50, 50, 900, 50, 50, 50, 50, 50]      # ms each request needs
gap = 60                                           # a new request arrives every 60 ms

def spread(rule):
    busy = [[], [], []]                            # finish times of the open requests of each server
    turn = 0
    row = []
    for i, ms in enumerate(work):
        now = i * gap
        busy = [[t for t in b if t > now] for b in busy]      # finished requests leave
        if rule == "round robin":
            s = turn % 3
            turn += 1
        else:                                      # least connections, the first server wins a tie
            s = min(range(3), key=lambda k: len(busy[k]))
        start = max([now] + busy[s])               # each server works on one request at a time
        busy[s].append(start + ms)
        row.append((s + 1, start - now))
    return row

for rule in ("round robin", "least connections"):
    row = spread(rule)
    print(rule)
    print("  server :", " ".join(f"{s:4d}" for s, wait in row))
    print("  wait ms:", " ".join(f"{wait:4d}" for s, wait in row))
    print("  total waiting:", sum(wait for s, wait in row), "ms")
''')

CHOICES = r'''
# 1,000 requests are placed on 1,000 servers. How full is the fullest server?
import random

random.seed(7)
N = 1000

def fullest(choices):
    load = [0] * N
    for _ in range(N):
        looked_at = [random.randrange(N) for _ in range(choices)]
        best = min(looked_at, key=lambda s: load[s])      # the emptier one of those we looked at
        load[best] += 1
    return max(load), load.count(0)

print("look at   fullest server (20 runs)   idle servers")
for choices in (1, 2, 3):
    runs = [fullest(choices) for _ in range(20)]
    worst = [m for m, idle in runs]
    idle = sum(i for m, i in runs) / len(runs)
    print(f"{choices}         {min(worst)} to {max(worst)}                     {idle / N:.0%}")

# Now the balancer sees only an old picture of the load. It is renewed after every 100 requests.
def biggest_burst(rule):
    open_now = [0] * 20
    burst = 0
    for _ in range(50):
        seen, got = open_now[:], [0] * 20                 # the picture for the next 100 requests
        for _ in range(100):
            if rule == "least busy":
                s = min(range(20), key=lambda k: seen[k])
            else:
                a, b = random.sample(range(20), 2)
                s = a if seen[a] <= seen[b] else b
            got[s] += 1
        burst = max(burst, max(got))
        open_now = [n + g for n, g in zip(open_now, got)]
    return burst

print("20 servers, a fair burst would be 5 requests per server")
for rule in ("least busy", "two choices"):
    print(f"  {rule:12s} biggest burst on one server: {biggest_burst(rule)}")
'''

MODRING = r'''
# 1,000 users are pinned to servers by a hash. Then a fifth server is added. How many users move?
import hashlib
from bisect import bisect

def h(text):
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)

users = [h("user-%d" % i) for i in range(1000)]

def by_modulo(n):
    return [u % n for u in users]

def by_ring(n, points):
    ring = sorted((h("server-%d-%d" % (s, p)), s) for s in range(n) for p in range(points))
    keys = [k for k, s in ring]
    return [ring[bisect(keys, u) % len(ring)][1] for u in users]

def report(name, before, after):
    moved = sum(a != b for a, b in zip(before, after))
    sizes = [after.count(s) for s in range(5)]
    print(f"{name:22s} moved {moved / len(users):4.0%}   users per server {sizes}")

report("hash modulo N", by_modulo(4), by_modulo(5))
report("ring, 1 point each", by_ring(4, 1), by_ring(5, 1))
report("ring, 100 points each", by_ring(4, 100), by_ring(5, 100))
'''

K.code('maglev', r'''
# The Maglev lookup table, with the small example of the paper: 3 backends, 7 slots.
M = 7
prefs = {"B0": (3, 4), "B1": (0, 2), "B2": (3, 1)}      # (offset, skip) of each backend

def build(backends):
    table = [None] * M
    nxt = {b: 0 for b in backends}                       # how far each backend is in its wish list
    filled = 0
    while True:
        for b in backends:                               # they take turns
            offset, skip = prefs[b]
            slot = (offset + nxt[b] * skip) % M
            while table[slot] is not None:               # already taken, go to the next wish
                nxt[b] += 1
                slot = (offset + nxt[b] * skip) % M
            table[slot] = b
            nxt[b] += 1
            filled += 1
            if filled == M:
                return table

for b, (offset, skip) in prefs.items():
    print(b, "wants the slots", [(offset + j * skip) % M for j in range(M)])
full = build(["B0", "B1", "B2"])
less = build(["B0", "B2"])
print("slot        ", *[f"{i:3d}" for i in range(M)])
print("all three   ", *[f"{b:>3s}" for b in full])
print("without B1  ", *[f"{b:>3s}" for b in less])
print("changed although B1 was not there:", sum(a != b and a != "B1" for a, b in zip(full, less)))
''')

L4L7 = r'''
# The same client behind two kinds of load balancer. It opens two connections and sends three requests on each.
import http.client
import os
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
FRONT, APPS = BASE, [BASE + 100, BASE + 200]


class App(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"                      # keep the connection open between requests
    wbufsize = -1

    def do_GET(self):
        name = "A" if self.server.server_port == APPS[0] else "B"
        body = f"{name} sees client {self.headers.get('X-Forwarded-For', 'unknown, only the balancer')}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def pump(src, dst):                                    # copy bytes one way until the sender stops
    while data := src.recv(65536):
        dst.sendall(data)
    dst.close()


def layer4(listener):                                  # decides once per connection, never reads the content
    for i in range(2):
        client, _ = listener.accept()
        app = socket.create_connection(("127.0.0.1", APPS[i % 2]))
        threading.Thread(target=pump, args=(client, app), daemon=True).start()
        threading.Thread(target=pump, args=(app, client), daemon=True).start()


class Layer7(BaseHTTPRequestHandler):                  # reads each request and decides again
    protocol_version = "HTTP/1.1"
    wbufsize = -1
    turn = 0

    def do_GET(self):
        port = APPS[Layer7.turn % 2]
        Layer7.turn += 1
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        c.request("GET", self.path, headers={"X-Forwarded-For": self.client_address[0]})
        r = c.getresponse()
        body = r.read()
        c.close()
        self.send_response(r.status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def client(title):
    print(title)
    for n in (1, 2):
        c = http.client.HTTPConnection("127.0.0.1", FRONT, timeout=5)
        for r in range(3):
            c.request("GET", "/menu")
            print(f"  connection {n}, request {r + 1}: {c.getresponse().read().decode()}")
        c.close()


for port in APPS:
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), App).serve_forever, daemon=True).start()

listener = socket.create_server(("127.0.0.1", FRONT))
threading.Thread(target=layer4, args=(listener,), daemon=True).start()
client("layer 4 balancer")
listener.close()

front = ThreadingHTTPServer(("127.0.0.1", FRONT), Layer7)
threading.Thread(target=front.serve_forever, daemon=True).start()
client("layer 7 balancer")
'''

SINK = r'''
# Four servers, one of them broken. It answers every request with an error, and it does so very quickly.
def simulate(rule, eject=False):
    busy = [[], [], [], []]                  # finish times of the open requests on each server
    strikes, errors, turn = 0, 0, 0
    out = False                              # has the broken server been taken out
    for i in range(2000):
        now = i * 5                          # a request arrives every 5 ms
        busy = [[t for t in b if t > now] for b in busy]
        pool = [0, 1, 2] if out else [0, 1, 2, 3]
        if rule == "round robin":
            s = pool[turn % len(pool)]
            turn += 1
        else:
            s = min(pool, key=lambda k: len(busy[k]))
        if s == 3:                           # the broken one: an error after 2 ms
            busy[s].append(now + 2)
            errors += 1
            strikes += 1
            if eject and strikes == 5:       # five errors in a row
                out = True
        else:                                # a healthy one: a good answer after 100 ms
            busy[s].append(now + 100)
    return errors

for rule in ("round robin", "least connections"):
    print(f"{rule:18s} {simulate(rule) / 2000:4.0%} of the users get an error")
print("least connections, server removed after 5 errors:", simulate("least connections", True), "errors in total")
'''

DRAIN = r'''
# A release: server B is replaced while eight users keep sending requests that take 50 ms each.
# First B is simply switched off. Then it is drained: no new requests, finish the old ones, stop.
import http.client
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))
A, B = BASE + 100, BASE + 200


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        time.sleep(0.05)
        if self.server.dead:                           # the process is gone, nobody answers
            self.close_connection = True
            return
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def start(port):
    s = ThreadingHTTPServer(("127.0.0.1", port), App)
    s.dead = False
    threading.Thread(target=s.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    return s


def release(polite):
    servers = {A: start(A), B: start(B)}
    pool = [A, B]                                      # where the balancer sends new requests
    open_on = {A: 0, B: 0}
    result = {"ok": 0, "failed": 0}
    lock = threading.Lock()
    stop = time.time() + 1.5

    def user(n):
        i = n
        while time.time() < stop:
            with lock:
                port = pool[i % len(pool)]
                open_on[port] += 1
            i += 1
            try:
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                c.request("GET", "/")
                good = c.getresponse().status == 200
                c.close()
            except (OSError, http.client.HTTPException):
                good = False
                time.sleep(0.05)
            with lock:
                open_on[port] -= 1
                result["ok" if good else "failed"] += 1

    users = [threading.Thread(target=user, args=(n,)) for n in range(8)]
    for u in users:
        u.start()
    time.sleep(0.4)
    if polite:
        pool.remove(B)                                 # 1. no new requests for B
        while open_on[B]:                              # 2. wait for the open ones
            time.sleep(0.005)
    servers[B].dead = True                             # 3. now B may stop
    servers[B].shutdown()
    servers[B].server_close()
    if not polite:
        time.sleep(0.3)                                # the health check needs a moment to notice
        pool.remove(B)
    for u in users:
        u.join()
    servers[A].shutdown()
    servers[A].server_close()
    return result


for polite in (False, True):
    r = release(polite)
    print("drained first" if polite else "switched off ", "->", "failed requests:", "none" if not r["failed"] else r["failed"],
          "of about", round(r["ok"] + r["failed"], -1))
'''

NGINX = '''# /etc/nginx/conf.d/shop.conf   a small layer 7 load balancer
upstream shop_app {
    least_conn;                                             # fewest open requests wins
    server 10.0.1.11:8000 max_fails=3 fail_timeout=10s;
    server 10.0.1.12:8000 max_fails=3 fail_timeout=10s;
    server 10.0.1.13:8000 max_fails=3 fail_timeout=10s;
}

upstream shop_images {
    server 10.0.2.21:8000;
    server 10.0.2.22:8000;
}

server {
    listen 443 ssl;
    server_name shop.example;
    ssl_certificate     /etc/ssl/shop.example.pem;
    ssl_certificate_key /etc/ssl/shop.example.key;

    location /images/ { proxy_pass http://shop_images; }

    location / {
        proxy_pass http://shop_app;
        proxy_set_header Host            $host;
        proxy_set_header X-Forwarded-For $remote_addr;      # overwrite, do not trust what the client sent
        proxy_connect_timeout 1s;
        proxy_read_timeout 5s;
    }
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('door', 'One door in front of many servers', f'''
<h3>The host at the door</h3>
<p>On a Saturday evening a restaurant has six waiters and a long line outside. At the door stands a host. Guests speak only to her. She looks into the room, sees which waiter has time, and leads the next group to one of his tables. The guests do not know how many waiters there are. If one of them goes home with a fever, the host stops sending people to him, and nobody outside notices anything.</p>
<p>In a web system the guests are browsers and apps, the waiters are app servers, and the host is a load balancer. A load balancer is a program or a device that receives every request at one address and passes each one to one of several servers behind it. The servers are called its backends, and all of them together are called the pool.</p>
<p>The picture stops being true in one place. After the host has seated you, you talk to the waiter directly. A load balancer usually stays in the middle. Your request goes through it, and the answer comes back through it. So it must be fast, and it must never be the only one of its kind. The last lesson of this chapter comes back to that.</p>
<h3>What people did before</h3>
<p>Go back to a shop with one app server that can answer 500 requests per second. The evening brings 900. You buy a second server, and now you have a new problem. The second server has its own IP address, and your customers know only the first one.</p>
<p>The oldest answer is to write both addresses into DNS, the phone book that turns shop.example into an address. Some visitors then get the first address and some the second. This looks free, and it fails on the day you need it. When the first server dies, half of your visitors still have its address in the memory of their computer or of their provider. DNS answers may be remembered for the time written in the record, the TTL, and you cannot take them back. With a TTL of 300 seconds, a crash at 20:00 still hurts people at 20:05. DNS also has no idea how busy a server is. It hands out addresses like leaflets.</p>
<p>So we want something that stands closer to the servers, that sees each request, and that can change its mind within a second. That is the reason for the box at the door.</p>
<h3>The four jobs at the door</h3>
<p>The first job is to spread the work. With two servers of 500 requests per second, the 900 become 450 for each, and both have some air. The second job is to notice when a server is ill and to leave it out. The third job is to let you change the servers without closing. You take one out, install the new version, put it back and go on with the next. The fourth job is to give the outside world one stable address, while the machines behind it come and go.</p>
<p>People often buy a load balancer for the first job and are most grateful for the other three. Even a site that one server could carry should have two of them with a balancer in front, simply because machines fail and versions change.</p>
<h3>Proxies, forward and reverse</h3>
<p>You will hear the word proxy all the time, so let us place it. A proxy is somebody who acts for somebody else. A forward proxy acts for the client. A company may send all web traffic of its staff through one machine that filters it. The websites see only that machine and not the person behind it. A reverse proxy acts for the server. The browser believes that it talks to the shop, and in truth it talks to a machine in front of the shop, which asks the real servers.</p>
<p>A load balancer that understands HTTP is a reverse proxy with several backends. The same program can also hold the certificate for https, compress answers, keep copies of pictures and refuse people who ask too often. Well known programs of this kind are NGINX, HAProxy and Envoy. Cloud providers rent the same thing as a service.</p>
{wwh('A load balancer is the single address of a service. It receives each request or connection and passes it to one healthy server out of a pool.',
     'One server is too weak for a busy hour, and even a strong one fails or needs an update. A pool behind one door can grow, shrink and be repaired while the service stays open.',
     'It keeps a list of servers, checks their health all the time, and applies a rule for each request, such as the server with the fewest open requests. Then it passes the bytes in both directions.')}
<h3>How much spare room the pool needs</h3>
<p>Here is a calculation that many teams forget. Four servers can handle 500 requests per second each, and the busy hour brings 1,700. The capacity is 4 × 500 = 2,000, so the pool runs at 1,700 ÷ 2,000 = 85 percent. That looks healthy.</p>
<p>Now one server fails. Three remain, with 1,500 together. The balancer does its work perfectly and sends 1,700 ÷ 3 = 567 requests per second to each. That is more than any of them can do. They become slow, then they fail their health checks too, and the balancer removes the next one, and the two that are left get 850 each. The whole pool falls like dominoes, and it began with one broken machine. This chain is called a cascading failure.</p>
<p>So plan for the pool that is left after a loss. With 1,700 requests and 500 per server you need 3.4 servers, so four at least, and one more in reserve makes five. Engineers call this N + 1. For five servers the normal load is 1,700 ÷ 2,500 = 68 percent, and after one failure 85 percent.</p>
{fx('Room for one failure', '<p>servers = round up(peak ÷ capacity of one) + 1. With 1,700 and 500: round up(3.4) + 1 = 5.</p>', key=True)}
<h3>What the door costs</h3>
<p>Every request makes one more stop. Inside a data centre this usually adds less than a millisecond, or a few when the balancer has to open encrypted connections. You also have one more thing that can be configured wrongly, and a wrong rule at the door touches everybody at the same time. And you lose some information. The app server sees a connection from the balancer and no longer from the user. The next lesson shows how to get the address of the user back.</p>
<p>A tiny internal tool with one server does not need any of this. But if an hour of outage would hurt, put two servers behind a balancer before you do anything clever.</p>
<h3>A balancer does not make anything faster</h3>
<p>It is a common belief that a load balancer speeds up a slow site. It does not. If one page needs 800 ms because of a bad database query, it needs 800 ms on every server in the pool. The balancer removes waiting that comes from a line in front of a busy server. If there was no line, nothing changes. If all servers wait for the same slow database, more servers will even make the line at the database longer.</p>
<p>Take this from the lesson: the balancer turns many replaceable machines into one stable address, and the pool must be large enough to lose one of them.</p>
{see('system-design', 'sd-requirements#scale', 'Scaling up, scaling out and stateless servers', 'Why any server can take any request only when sessions live outside the app servers.')}
''', kw=['load balancer', 'reverse proxy', 'forward proxy', 'backend', 'pool', 'N + 1', 'cascading failure', 'DNS round robin'])

K.lesson('layers', 'Layer 4, layer 7 and the API gateway', f'''
<h3>The postman and the secretary</h3>
<p>Two people sort the letters of a large company. The postman in the cellar looks only at the envelope. This one goes to building B, so it lands in the box of building B. He never opens a letter, and he sorts thousands in an hour. The secretary on the third floor opens each letter and reads it. A complaint goes to the service team, an invoice to accounting, and an advertisement goes into the bin. She does much more for you, and she needs much more time per letter. She also gets to read everything.</p>
<p>Load balancers come in the same two kinds. The envelope is the outside of a network packet: the IP address and port of the sender, the IP address and port of the receiver, and the protocol. The letter inside is the HTTP request with its path, its headers and its cookies. The numbers 4 and 7 come from an old model that sorts network functions into seven layers. Layer 4 is transport, such as TCP. Layer 7 is the application, such as HTTP.</p>
<p>The comparison bends at one point. A postman sorts every letter anew. A layer 4 balancer may decide only once for each connection, because TCP is a conversation, and a conversation cannot continue with another partner in the middle of a sentence.</p>
<h3>Layer 4: fast and blind</h3>
<p>When a client opens a TCP connection, the layer 4 balancer picks a server and from then on sends every packet of this connection to it. It does not know whether a photo or a password travels inside. If the traffic is encrypted, it cannot know, and it does not need to. This has real advantages. It works for any protocol, for a database, for email, for a game. It needs little computing for each packet. The certificate and its secret key stay on your servers.</p>
<p>The blindness has a price. It cannot send /images to one group of servers and /checkout to another, since the path is inside the letter. It cannot repeat a failed request on another server, since it does not know what a request is. And it balances connections and not requests, which becomes a trap in a moment.</p>
<h3>Layer 7: slower and wise</h3>
<p>A layer 7 balancer ends the connection of the client at its own door. It decrypts the traffic, reads a complete HTTP request, decides, and sends it to a server over a second connection that it opened itself. Ending the encryption here is called TLS termination. The certificate lives in one place, and that makes it easy to renew.</p>
<p>Because it reads the request, it can choose by path, by host name or by header. It can send 5 percent of the users to a new version. It can answer some requests itself. It can repeat a read on another server when the first one does not answer. It keeps a set of open connections to the backends and reuses them, so your servers do not have to shake hands with every visitor.</p>
<p>It costs more computing power, since it decrypts and reads. It must understand the protocol. And it sees everything in clear text, so it belongs to the parts of your system that you protect most.</p>
<h3>The trap of the long connection</h3>
<p>Modern clients keep a connection open and send many requests over it. HTTP/2 even sends many at the same time. Imagine that ten internal services each open one long connection to a pool of three servers, through a layer 4 balancer. It spreads ten connections, perhaps 4, 3 and 3. If one of these services sends a hundred times more requests than the others, all of them go to one server. The balancer reports a perfect balance of connections, and one server burns.</p>
<p>It becomes worse when you add a fourth server to help. All connections already exist, so the new server gets nothing until somebody reconnects. The cure is a layer 7 balancer that spreads the requests, or a client that knows all servers and balances by itself, or servers that close connections after some minutes so that they are spread again.</p>
<h3>Both kinds, with real connections</h3>
<p>The next program builds the smallest balancer of each kind that really works. Behind them are two servers, A and B. A client opens two connections and sends three requests on each. Each server answers with its own name and with the client address it believes in. If the text above is right, the layer 4 balancer will choose once per connection and the layer 7 balancer once per request.</p>
{real('l4l7', L4L7, {12: 'Two app servers with the same code. The name comes from the port.', 17: 'The app reads the client address from a header, because the connection itself comes from the balancer.', 28: 'The heart of layer 4: copy bytes, look at nothing.', 37: 'One decision for each connection: the first goes to A, the second to B.', 42: 'The layer 7 balancer is itself a web server for the client.', 48: 'The balancer changes server on every request.', 51: 'It is also a client, and it tells the app who the real client was.', 64: 'The same client code talks to both balancers.'},
       why='It opens real sockets for two balancers and two servers.', needs=('http',))}
<p>Look at the first block. The three requests of connection 1 all went to A, and those of connection 2 all went to B. The balancer has never seen a request. It has seen two connections. The servers also do not know the client. They see only the balancer, because the connection to them was opened by the balancer.</p>
<p>In the second block the answers alternate between A and B inside each connection. The client did nothing different. And now the servers know the address of the client, 127.0.0.1, because the balancer wrote it into a header. If the client opened only one connection, layer 4 would use only server A, and layer 7 would still use both.</p>
<h3>Who is calling, when everybody looks like the balancer</h3>
<p>Your app wants the address of the user for logs, for limits and against abuse. Two ways are common. A layer 7 balancer adds a header. For years this was the unofficial X-Forwarded-For, and there is also a standard one called Forwarded, RFC 7239. A layer 4 balancer cannot write into the letter, so it may send one short line before the first byte. This is the PROXY protocol, and its first version looks like <code>PROXY TCP4 192.168.0.1 192.168.0.11 56324 443</code>.</p>
<p>Be careful with the header. Anybody can send a request that already contains X-Forwarded-For with a false address. The standard says it plainly: the header cannot be relied upon to be correct. So your outermost balancer must overwrite whatever the client sent, and your app may believe the header only when the connection comes from your own balancer. Many limits on password guessing have been useless because this one line was missing.</p>
<h3>The API gateway</h3>
<p>Once a box at the door reads every request, people give it more work. It checks the login token, counts requests for each customer, translates between protocols, writes logs, and sends /orders to the order service and /users to the user service. A layer 7 balancer with these duties is called an API gateway. The borders between the words are soft. A reverse proxy passes requests on, a load balancer passes them on to one of many equal servers, and a gateway passes them on to one of many different services and applies common rules on the way.</p>
<p>Keep business rules out of the gateway. The question whether a person has a valid token belongs there. The question whether this person may cancel this order belongs to the order service, because only it knows the order. A gateway that knows too much becomes a program that every team has to change for every feature.</p>
{versus('Two kinds of balancer', ['', 'Layer 4', 'Layer 7'], [
    ['It looks at', 'Addresses and ports', 'The whole request'],
    ['It decides', 'Once per connection', 'Once per request'],
    ['Encryption', 'Passes through', 'Usually ends here'],
    ['Can choose by path, repeat a request', 'No', 'Yes'],
    ['Cost per byte', 'Very low', 'Higher'],
    ['Good for', 'Databases, games, very large traffic, the outer layer', 'Web pages, APIs, gRPC']],
    'Take layer 7 for HTTP unless you have a reason not to. Take layer 4 when the protocol is not HTTP, when the traffic must stay encrypted up to your server, or as a thin layer in front of many layer 7 balancers.')}
<p>In words: a web shop starts with one layer 7 balancer and nothing else. A very large site uses both, one behind the other. Layer 4 stands outside because it can carry enormous traffic with few machines, and layer 7 stands behind it because it is clever. You will see in the last lesson how they are stacked.</p>
<h3>Layer 7 is not simply the better one</h3>
<p>It is easy to conclude that the wise box always wins. But each clever function is one more thing that can break for everybody at once. A new rule that reads every request can stop the whole door, as you will see in the chapter on the edge. For a database connection a layer 7 web balancer is useless, because it does not speak that language.</p>
<p>The sentence to remember: layer 4 chooses a server for a connection, layer 7 chooses a server for a request.</p>
''', kw=['layer 4', 'layer 7', 'TLS termination', 'X-Forwarded-For', 'Forwarded', 'PROXY protocol', 'API gateway', 'long lived connections', 'HTTP/2'])

K.lesson('pick', 'Choosing a server: turns, counts and two dice', f'''
<h3>Which line at the supermarket</h3>
<p>Three tills are open. A strict manager tells each customer in turn: you to till one, you to till two, you to till three. Every till gets the same number of customers, and he is proud of his fairness. Then a woman with two full carts lands at till one. The manager goes on counting, and sends the fourth and the seventh customer to stand behind her, while till two is empty.</p>
<p>The tills are your servers and the customers are requests. The full carts are slow requests, such as a report or a search with many filters. The manager is the rule called round robin. In one thing servers differ from tills. A server works on many requests at the same time. But it has a limit, and beyond it new requests wait just like people do.</p>
<h3>Taking turns</h3>
<p>Round robin sends request 1 to server 1, request 2 to server 2, and so on, and then begins again. It is simple, it needs no information about the servers, and it is the standard choice of NGINX and of the application load balancer of AWS. If all requests cost about the same and all servers are equally strong, it is hard to beat.</p>
<p>If one machine is twice as strong, you give it a weight of 2, and it gets two turns in each round. That is weighted round robin.</p>
<p>The weakness is that it counts requests and not work. Google describes in its book on reliability that round robin in its data centres led to a difference of up to two times in processor use between the least and the most loaded copy of a service. The reasons were requests of different cost, machines of different strength, and other programs on the same machine.</p>
<h3>Looking at what is still open</h3>
<p>So we need a number that shows how busy a server is right now. The simplest one is already in the hand of the balancer. It knows how many requests it has sent to each server and how many answers have come back. The difference is the number of open requests. The rule of least connections sends the next request to the server with the fewest open ones.</p>
<p>The beauty of it is that it needs no report from the server. A slow server collects open requests, so it gets fewer new ones. A server that is weaker, or that shares its machine with a noisy neighbour, is treated gently without anybody typing in a weight.</p>
<h3>Watch a line grow</h3>
<p>In the animation three servers get twelve requests. Every third one is slow. First let the rule be round robin, and look at server 1. Then take least connections with the same list.</p>
{viz('sdlbpick')}
<p>With round robin the three slow requests all landed on server 1, since they came at places 1, 4 and 7. Its line reached three, while servers 2 and 3 had nearly nothing to do. The list was made to hurt, but such patterns do exist, for example when a page always sends the same three calls in the same order. With least connections the slow requests found a different server each time, and no line was longer than two.</p>
<h3>The same thing in milliseconds</h3>
<p>Now a case with times. Nine requests arrive, one every 60 ms. Requests 1 and 4 need 900 ms and the others 50 ms. To make the effect clear, each server works on one request at a time. Do it by hand for round robin. Request 1 starts on server 1 at 0 and ends at 900. Request 4 arrives at 180 and it is again the turn of server 1. It waits 900 − 180 = 720 ms and ends at 1,800. Request 7 arrives at 360, also for server 1. It waits 1,800 − 360 = 1,440 ms, although it needs only 50 ms of work. The program checks this and then tries the other rule.</p>
{run('pick')}
<p>The first block shows exactly our numbers, 720 and 1,440, and a sum of 2,160 ms of waiting. In the second block the line of zeros says that nobody waited. The servers did not become faster, and the work is the same. Request 4 went to server 2, because server 1 still had an open request. If you change the second 900 in the list to 50, round robin improves a lot and still loses, since requests 4 and 7 wait behind the first one.</p>
<h3>Two dice instead of a perfect overview</h3>
<p>Least connections has a problem of its own at large size. A big site has many balancers, and each one sees only the requests it sent itself. One could let them share their numbers, but then the numbers are always a little old. Imagine that twenty balancers all read that server 9 is nearly empty. All of them send their next requests there, and a moment later server 9 is the fullest of all. Everybody ran to the empty till at the same time. This is called the herd effect.</p>
<p>There is a surprisingly good way out. Pick two servers at random and send the request to the one that has fewer open requests. You throw two dice and make one comparison. The two dice spread the balancers over all servers, and the comparison avoids the full ones.</p>
<p>Researchers have measured how strong this is. Throw n balls into n boxes at random, and the fullest box gets about ln n ÷ ln ln n balls. If each ball looks at two boxes and takes the emptier one, the fullest box gets only about ln ln n ÷ ln 2 plus a small constant. The second number hardly grows at all. A third box to look at brings only a little more. The next program tries it with 1,000 servers and 1,000 requests, and then it plays the herd.</p>
{real('choices', CHOICES, {7: 'One experiment: place N requests, each time looking at some random servers.', 11: 'Of the servers we looked at, take the one with the fewest requests.', 27: 'All 100 requests of a round use the same old picture.', 29: 'Least busy: the lowest number in the old picture wins, for all 100 of them.', 32: 'Two choices: two random servers, then one comparison in the same old picture.'},
       why='It repeats the experiment many times, which would take long in the browser.', needs=())}
<p>In the first table, pure chance put between 5 and 7 requests on the fullest server, and 37 percent of the servers got nothing. With a second look the fullest one never had more than 3, and with a third look it was 2 or 3. The big step is from one to two. In the second part 100 requests at a time used an old picture. The rule that always takes the least busy server sent all 100 to one machine. Two choices never sent more than 18 to one. Fair would be 5. So with old information a careful guess is worth more than false precision. NGINX offers this rule as <code>random two least_conn</code>.</p>
{fx('Balls into boxes', '<p>One random choice: fullest box ≈ ln n ÷ ln ln n. Best of d choices: fullest box ≈ ln ln n ÷ ln d + a constant.</p>', 'Two choices change the kind of growth. More than two change only the divisor.')}
<h3>Slow start, and the empty server</h3>
<p>Counting open requests has a dangerous moment. A new server joins with zero open requests, so it looks like the best one, and the balancer pours everything onto it. But a fresh server is slow. Its caches are empty, and its connections to the database are not open yet. Good balancers have a slow start: they raise the share of a new server step by step over some seconds. If yours has none, let a server warm itself up before it says that it is healthy.</p>
{versus('Four rules', ['Rule', 'Knows', 'Weak point', 'Take it when'], [
    ['Round robin', 'Nothing', 'Slow requests pile up', 'Requests are alike and servers are alike'],
    ['Weighted round robin', 'Strength of each server', 'Weights are typed by hand and get old', 'Machines differ in size'],
    ['Least connections', 'Open requests now', 'Herds when many balancers share old numbers, rushes to new or broken servers', 'One or a few balancers, requests of different cost'],
    ['Two random choices', 'Open requests of two servers', 'Not better than taking turns with very few servers', 'Many servers and many balancers']],
    'Begin with least connections for requests of different cost. Move to two random choices when you have many balancers.')}
<p>Said in words: for a small shop with one balancer and four servers, least connections is the best simple answer. With hundreds of servers and dozens of balancers, two choices gives almost the same quality and cannot stampede.</p>
<h3>Equal numbers are not the goal</h3>
<p>Dashboards often show the number of requests per server, and people are happy when all bars have the same height. The last example shows why that means little. Equal bars with one drowning server is a bad result, and unequal bars with equal processor use is a good one. Compare the time that requests take on each server, and let the counts be what they are.</p>
<p>In short: count what is still open and not what was sent, and when your information is old, throw two dice.</p>
''', kw=['round robin', 'weighted round robin', 'least connections', 'power of two choices', 'herd effect', 'slow start', 'balls into bins'])

K.lesson('pin', 'Sending the same user to the same server', f'''
<h3>The cloakroom</h3>
<p>A theatre has four cloakrooms. You could hand your coat in anywhere, but you must return to the same one to get it back. The theatre needs no list for this. It says: look at the last digit of your ticket, and the digit tells you the room. Everybody can work it out alone, at any time, and always gets the same answer.</p>
<p>Then a fifth cloakroom opens in the middle of the evening, and the rule is changed. Now most people calculate a room where their coat is not. The coats are what a server remembers about you, the ticket is your user name or the address of your computer, and the rule is a hash. A hash is a function that turns any text into a number that looks random, and the same text always gives the same number. The comparison is milder than reality in one way. A theatre can carry the coats over. A server that lost its memory cannot.</p>
<h3>When any server is not good enough</h3>
<p>In the chapter on requirements you learned to keep app servers stateless, so that any server can take any request. That remains the best design. But some things live well in one place. A cache is worth more if the same product is always looked up on the same cache server, because then it is stored once and found again. A chat room is simpler if all its members are connected to one machine. And a layer 4 balancer must send every packet of a connection to the same server, or the connection breaks.</p>
<p>One could write down each decision in a big table. With millions of users the table is large, every balancer needs the same copy, and when a balancer crashes its table is gone. So we want a rule that can be calculated, like the ticket.</p>
<h3>The simple rule and its flaw</h3>
<p>The first idea is to divide the hash by the number of servers and take the remainder, hash modulo N. With 4 servers, a user with hash 91 goes to server 91 mod 4 = 3. It spreads people evenly and costs nothing.</p>
<p>Now add a server. 91 mod 5 = 1. The user moves. Take another one with hash 60: 60 mod 4 = 0 and 60 mod 5 = 0, and this one stays. Let us count how often somebody stays. The two remainders are the same only for 4 out of every 20 numbers: 0, 1, 2 and 3. For all others they differ. So 16 of 20, or 80 percent, move when you go from 4 to 5 servers. If these servers are caches, 80 percent of all lookups suddenly miss, and the full load falls on the database at the very moment when you added a server because there was too much load.</p>
<h3>A ring instead of a remainder</h3>
<p>The flaw is that N sits inside the formula. Consistent hashing removes it. Imagine a clock face with positions from 0 to 359. Each server gets a position by hashing its name. Each user also gets a position. The rule: start at your own position and walk clockwise until you meet a server. That one is yours.</p>
<p>Now add a server at position 200, and suppose that its neighbour before it stands at 150. Only the users between 150 and 200 are affected. They used to walk past 200 to the next server, and now they stop at the new one. All others walk exactly as before. When a server disappears, only its own users walk on to the next. With five equal servers this is about a fifth of the users, and it could not be less, because the new server must get a fair share from somewhere.</p>
<p>One thing is still ugly. With one position per server the pieces of the ring are very unequal, and one server may get four times as much as another. So each server gets many positions, for example 100, under names such as server-3-1 and server-3-2. Many small pieces add up to nearly equal shares. These are called virtual nodes.</p>
<h3>Count the users who move</h3>
<p>In the animation sixteen users are placed on four servers, and then a fifth server joins. Run it first with modulo and count the red frames. Then choose the ring. Notice where the moved users go.</p>
{viz('sdlbring')}
<p>With modulo 13 of the 16 users had to move, and they moved between old servers that had nothing to do with the change. With the ring only 4 moved, and each of them went to the new server. Nobody was pushed from one old server to another. The next program repeats it with 1,000 users.</p>
{real('modring', MODRING, {5: 'A hash: the same text always gives the same number, and it looks random.', 11: 'The simple rule: the remainder after dividing by the number of servers.', 14: 'Each server gets several points on the ring under different names.', 16: 'bisect finds the next point clockwise. The remainder jumps over the top of the ring.', 19: 'Compare the server of each user before and after the change.'}, why='It places 1,000 users three times.', needs=())}
<p>Modulo moved 79 percent, close to the 80 we worked out. The ring with one point per server moved only 13 percent, which looks wonderful until you read the last column. One server has 416 users and another has 42. With 100 points for each server the sizes lie between 166 and 225, and 18 percent moved, near the ideal fifth. If you change 100 to 500 points, the sizes become more equal still, and the list that must be searched becomes five times longer.</p>
<h3>Maglev, a ring turned into a table</h3>
<p>Google needed this for a layer 4 balancer that decides for every single packet. Its Maglev system has served the traffic of Google since 2008, and one machine can fill a network link of 10 Gbps with small packets. At that speed even searching a ring is slow. So Maglev computes the answer in advance. It builds a table with a fixed number of slots, a prime number, 65,537 by default. For a packet it hashes the five values of the envelope, takes the slot, and reads the server from it. One look and nothing to search.</p>
<p>The trick is how the table is filled. Each server has its own wish list, an order in which it would like to have the slots. The servers take turns. Each one takes the first slot on its list that is still free, until all slots are gone. Because they take turns, everybody gets almost the same number of slots. And because the wish lists do not change when another server disappears, most slots end up with the same owner as before. The program runs the small example from the Maglev paper, with 3 servers and 7 slots.</p>
{run('maglev')}
<p>Follow the first round. B0 wants slot 3 most and gets it. B1 gets slot 0. B2 also wants 3, which is taken, so it takes its second wish, 4. In the second round B0 would like 0, which is gone, and 4, which is gone, and takes 1. The line named all three is the finished table. Then B1 is removed and the table is built again. The slots 0 and 2 belonged to B1 and must change. Among all others only one slot, number 6, changed its owner. That one is an unlucky connection that breaks for nothing. With 65,537 slots in place of 7 such cases are rare, and Maglev also remembers the connections it already knows, so that most of these are saved too.</p>
{ladder(
    '<p>Turn the name into a number, and let the number choose the server. Then the same person always reaches the same server, and nobody has to write a list.</p>',
    '<p>hash mod N moves almost everybody when N changes. A ring moves about 1 in N. Give each server many points on the ring so that the shares are equal.</p>',
    '<p>With v points per server, shares spread by roughly 1 ÷ √v around the mean. A ring lookup is a binary search over N × v points. Maglev trades a little extra movement for a constant time lookup and almost perfect balance.</p>',
    '<p>Consistent hashing alone cannot bound the load of a hot key. Variants with bounded loads refuse a server that is above a limit and walk on. In a packet balancer, connection tables cover the few entries that a rebuild changes.</p>')}
<h3>Sticky cookies and what they cost</h3>
<p>For web pages there is a simpler way to pin somebody. The balancer puts a cookie into the first answer with the name of the server and reads it on each request. This is a sticky session. It works also when people change their network address. But all pinning has the same three costs. The load becomes less even, since a heavy user stays where he is. A new server gets only new users. And when a server dies, everything that lived only on it is lost.</p>
<p>So pin to make things faster, and never to make things correct. A lost cache entry costs a few milliseconds. A lost shopping basket costs a customer.</p>
<h3>Consistent does not mean nobody moves</h3>
<p>The name leads people to think that with consistent hashing nothing happens when a server is added. About one key in N does move, and those must be loaded again. If you double the number of servers in one step, half of the keys move. So grow in small steps and give the caches time to fill.</p>
<p>What to keep: put N into the formula and nearly everyone moves, put servers on a ring and only the neighbours do. The chapter on partitioning uses the same ring to spread a database.</p>
''', kw=['hash', 'modulo', 'consistent hashing', 'virtual nodes', 'Maglev', 'sticky session', 'session affinity', 'lookup table'])

K.lesson('health', 'Health checks, and what a server should say about itself', f'''
<h3>The morning call</h3>
<p>A small taxi company has ten drivers. Every hour the woman in the office calls each car. If the driver answers, he stays on the list. If he does not answer, she waits, because he may be in a tunnel, and calls again a little later. After the second silence she sends him no more customers. When he answers again, he is back on the list.</p>
<p>This is exactly what a load balancer does. The call is a health check: a small request, often to a path such as /healthz, sent to every server every few seconds. The list is the pool. The tunnel is a short hiccup of the network, and the second call is the threshold, the number of failed checks in a row that are needed before a server is removed. The office could make a mistake that a machine also makes. It could believe that a driver who picks up the phone can also drive. A server may answer the check and fail every real request.</p>
<h3>Two ways of noticing</h3>
<p>An active check asks. The balancer sends its own small request at a fixed interval. A passive check watches. The balancer looks at the real requests of users and counts those that fail. NGINX does the second by default: with one failed attempt within 10 seconds, a server is left out for the next 10 seconds.</p>
<p>The passive way reacts at once when there is much traffic, and it costs nothing. But a user has to pay for every discovery. The active way finds a dead server at night when nobody calls, and it can tell when the server is well again. Good setups use both.</p>
<h3>From the crash to the removal</h3>
<p>Let us see how long a crash hurts. The check runs every 3 seconds, and 2 failures in a row are needed. If a server dies just after a check, almost 3 seconds pass until the next one, which fails. After 3 more seconds the second one fails too, and the server is removed. So the worst case is about 2 × 3 = 6 seconds, plus the time the check itself waits for an answer. A server in a pool of four gets a quarter of all requests. At 1,000 requests per second, 6 seconds mean 6 × 250 = 1,500 failed requests.</p>
{fx('Time until a dead server is out', '<p>about interval × threshold + the timeout of one check</p>')}
<p>In the animation server 3 crashes at second 4. Watch the row of user requests. Every red square is a person who saw an error.</p>
{viz('sdlbhealth')}
<p>The checks at seconds 6 and 9 failed, and six users were hurt before the server left the pool. After that the server was still dead, but nobody noticed any more. Also look at the end. The server was repaired at second 16, and it came back only at 18, when a check found it. Then try one check per second with a threshold of 1. Only one user is hurt. It is tempting to use this everywhere, and it would be a mistake. A server that is busy for a moment, or one lost packet, would then throw out a healthy machine, and its load would fall on the others.</p>
<h3>What the check should look at</h3>
<p>There are three depths. The shallow check only proves that the program runs and answers. A local check also tests what belongs to this one machine: is the disk writable, are the helper programs alive. A deep check asks the things that all servers share, such as the database.</p>
<p>The deep one sounds best, and it is the dangerous one. Suppose that every server reports itself as ill when the database does not answer within a second. Now the database has a slow minute. All ten servers fail the check in the same moment, and the balancer removes all ten. A slow site has become a dead site, although many pages could have been served from the cache. So let the check that removes a server look only at problems that this server has alone. Problems of shared parts belong on a dashboard and into an alarm.</p>
<h3>When everybody seems to be ill</h3>
<p>Good balancers have a last protection. If all servers fail their checks at the same time, it is more likely that the check is wrong, or that something shared is broken, than that all machines died together. Then the balancer ignores the checks and sends requests to all servers again. This is called failing open. The balancers of AWS do it when there are not enough healthy servers. It is a safety net and not a plan. The team at Amazon that wrote about it says that they are careful about relying on it.</p>
{story('Health checks that removed healthy servers', '19 and 20 October 2025, AWS region us-east-1', '<p>The event began with an empty DNS record for the database service DynamoDB. Many hours were needed until everything was well again, and one part of the story is about load balancers. New machines were added to the Network Load Balancer before their network settings had fully arrived. Health checks to them failed, then succeeded, then failed. Machines were taken out of DNS and put back again and again. This extra work slowed the health check system itself, so checks came late, and whole zones were taken out automatically although their machines were fine. At 9:36 in the morning engineers switched the automatic removal off, and all healthy machines served again. AWS wrote that it will add a limit on how much capacity one balancer may remove when health checks fail.</p>', 'https://aws.amazon.com/message/101925/')}
<p>Keep the last sentence in mind. A machine that removes sick servers is a machine that can remove all servers. It needs a limit. A simple one says that never more than a third of the pool may be out because of health checks. When more than that look ill, stop and call a human.</p>
<h3>The server that fails too fast</h3>
<p>Now a surprise. Think of a server that is broken in such a way that it answers every request with an error, and does it at once. Its open requests are always near zero, because nothing takes any time. The rule of least connections sees the best server of all and sends it nearly everything. The broken machine pulls in the traffic like a drain in a bath.</p>
<p>The next program has four servers. Three are healthy and need 100 ms for a good answer. One needs 2 ms for an error.</p>
{real('sink', SINK, {8: 'Finished requests leave, so the list holds only the open ones.', 14: 'Least connections: the server with the fewest open requests.', 16: 'The broken server is free again after 2 ms.', 19: 'The balancer counts the errors and takes the server out after five.', 22: 'A good answer keeps the server busy for 100 ms.'}, why='It sends 2,000 requests three times.', needs=())}
<p>With round robin the broken server gets its fair quarter, and 25 percent of the users see an error. With the clever rule it is 85 percent. In the last line the balancer also counts the results and removes a server after five errors in a row. Then five errors is all that happens. If you change <code>now + 2</code> to <code>now + 100</code>, so that the broken server is as slow as the others, least connections comes back to about a quarter. The speed of the failure was the magnet. Amazon tells the same story from its own shop, where one web server returned empty error pages very quickly and drew more and more visitors.</p>
<p>So a balancer that looks at open requests must also look at errors. Google counts a recent error as if it were an open request, which makes a failing server look busy.</p>
{field('health checks', [
    ['All servers leave the pool at the same moment', 'The check asks a shared part such as the database. Make it shallow, and alarm on the shared part'],
    ['A server flaps in and out every few seconds', 'It is at its limit. Raise the threshold, require several good checks before it returns, and add capacity'],
    ['The check is green and users see errors', 'The check does not touch the real path. Count the errors of real requests as well'],
    ['A new server gets traffic before it is ready', 'Let the check fail until caches are warm and connections are open']])}
<h3>A green check is not a promise</h3>
<p>A health check says that the server answered one small question some seconds ago. It does not say that it can do the work now. People see ten green lights and look for the fault elsewhere for an hour. Always compare the green lights with the error rate that the users have.</p>
<p>The lesson in brief: check often enough to be quick, demand more than one failure to be calm, ask only about the server itself, and never let the checks empty the pool.</p>
''', kw=['health check', 'active check', 'passive check', 'threshold', 'interval', 'fail open', 'deep health check', 'flapping', 'AWS October 2025'])

K.lesson('drain', 'Taking a server out without hurting anyone', f'''
<h3>Closing a till</h3>
<p>At nine in the evening the supermarket closes one of its tills. There are two ways. The cashier can stand up in the middle of a customer, with the milk already on the belt, and go home. Or she puts a small sign behind the last person in her line. Nobody new joins, she serves those who are there, and then she goes. The second way takes four minutes longer, and nobody writes an angry letter.</p>
<p>The sign is called draining. A server that drains gets no new requests and finishes the ones it has. The customers with milk on the belt are the requests in flight, those that were sent and not yet answered. The limit of the picture is patience. A cashier can see how long her line is. A server may have a connection that stays open for hours, such as a chat, and nobody can wait for that.</p>
<h3>Why this matters more than crashes</h3>
<p>Count how often a server stops. A crash happens perhaps twice in a year. But every release of new code restarts every server. A team that releases five times a week with ten servers stops a server 2,600 times in a year. If every stop breaks 25 requests, that is 65,000 broken requests, and the users who had them were just paying or saving something. Most of the errors of many young companies are made by their own releases.</p>
<h3>Three steps in the right order</h3>
<p>First the balancer must stop sending new requests. Then the server finishes what it has. Only then may the program end. It sounds obvious, and yet the order is often wrong, because the server and the balancer are two different programs, and nobody told one about the other.</p>
<p>Here is what really happens when a server is told to stop. The operating system sends the program a signal named SIGTERM, a polite request to end. A program that does not know this signal ends at once, and all open requests break. A better program catches it, answers the next health checks with no, goes on working, and waits. Google has a name for this state, lame duck: the server can still serve, and it asks everyone to stop sending. After some seconds the balancer has seen the failed checks, no new requests arrive, the open ones are finished, and the program ends.</p>
<h3>Switched off against drained</h3>
<p>The next program plays a release with real servers. Eight users send requests without a pause, and each request takes 50 ms. After 0.4 seconds server B must go. In the first round it is simply switched off, and the balancer notices it only 0.3 seconds later, as with a health check. In the second round it is drained first.</p>
{real('drain', DRAIN, {16: 'The answer is ready, but the process is gone. The connection closes without a word.', 47: 'The balancer picks a server from the pool, in turn.', 55: 'A refused or broken connection is a failed request for the user.', 67: 'Step 1 of the polite way: leave the pool, so no new request comes.', 68: 'Step 2: wait until nothing is open on B.', 70: 'Step 3: now it can stop.', 74: 'The rude way: the pool is corrected only after the checks have noticed.'},
       why='It starts two web servers and eight users that send requests at the same time.', needs=('http',))}
<p>The first line shows a few dozen failed requests, about one in ten in this short test. They are of two kinds. Some were on B when it stopped, and their connection broke in the middle. The others were sent to B in the 0.3 seconds after, when the balancer still believed in it, and they were refused. The second line shows none. The number of requests is about the same, so the politeness did not cost any speed. If you make the health check slower by raising 0.3 to 0.6, the first line grows and the second stays at none.</p>
<h3>How long to wait</h3>
<p>There must be an end, or one slow download holds up the release. So every balancer has a limit. The application load balancer of AWS waits 300 seconds by default and calls the state draining. In Kubernetes, a system that runs programs in many copies, a copy gets 30 seconds after SIGTERM by default, and then it is killed with SIGKILL, a signal that no program can refuse.</p>
<p>Choose the time from your own requests. If 99.9 percent of them end within 4 seconds, then 10 seconds are enough, and 300 only make each release slower. With ten servers, one after another, 300 seconds each are 50 minutes. If a few requests take minutes, such as an export, they should not be requests at all. Give them to a queue, which a later chapter teaches.</p>
<p>In Kubernetes the two messages, stop and leave the pool, are sent at the same time. So for a moment new requests may still arrive at a program that is already closing. The usual remedy is to keep serving for some seconds after the signal, before the program closes its door. It looks like a waste, and it is exactly the time the news needs to reach every balancer.</p>
<h3>Connections that never end</h3>
<p>For WebSockets and other long connections there is no natural end. The server must ask the clients to connect again somewhere else. HTTP/2 has a message for this, GOAWAY, which says that no new requests will be accepted on this connection. For a chat the server sends its own message, and the client waits for a random time before it reconnects. The random time matters. If 50,000 clients return in the same second, they knock over the next server.</p>
<h3>A release, step by step</h3>
<p>Now we can describe a release without any broken request. The pool has five servers and may lose one, as we planned in the first lesson. Take server 1 out and let it drain. Stop it, install the new version, start it. Let it warm up. Let it pass several checks. Put it back, slowly if the balancer can do that. Look at its errors for a few minutes and compare them with the others. If they are worse, put the old version back, and only a fifth of the users ever met the mistake. If they are fine, go on with server 2.</p>
<p>This is a rolling release. During it, old and new versions run at the same time, so they must understand the same database and the same messages. The chapter on safe changes says how.</p>
{field('stopping servers', [
    ['Every release shows a small peak of errors', 'The program ends before the balancer knows. Fail the health check first, wait, then stop'],
    ['Releases take an hour', 'The draining time is far above the longest request. Measure and shorten it'],
    ['Some requests are cut after exactly 30 seconds', 'The platform kills what is left. Move long work to a queue'],
    ['After each release the first users of a server are slow', 'Warm up caches and connections before the server says it is ready']])}
<h3>Retrying is not a replacement</h3>
<p>Someone will say that the balancer can simply repeat a broken request on another server. For reading a page this is true, and it hides many small accidents. But when the broken request was a payment, nobody knows whether the server had already booked it before it died. Repeating may take the money twice. The balancer cannot know, so it must not repeat such requests by itself. Draining avoids the question.</p>
<p>So: announce it, finish, then leave. Three quiet steps, and a release becomes invisible.</p>
''', kw=['connection draining', 'deregistration delay', 'SIGTERM', 'lame duck', 'rolling release', 'graceful shutdown', 'in flight', 'GOAWAY'])

K.lesson('global', 'Who balances the balancer', f'''
<h3>A gate with one guard</h3>
<p>A factory has forty workers so that nobody is irreplaceable. But at the gate there is one guard with one key. When he oversleeps, forty workers stand in the rain. We have built the same thing. The pool can lose any server, and in front of it stands a single box. If it fails, everything behind it is healthy and unreachable. A part whose failure stops the whole is called a single point of failure.</p>
<p>The first answer is a second guard who has the same key and lives next door. The better answer, for a large factory, is several gates. This lesson climbs that stair, from two boxes to the whole world. The guards differ from machines in one point. Two guards see each other. Two machines that lose contact may each believe that the other one is dead.</p>
<h3>Two boxes and one address</h3>
<p>Clients know the balancer by its IP address. So the trick is to let an address move. An address that does not belong to one fixed machine is called a virtual IP. Two balancers run, one active and one waiting. They send each other a sign of life every second or so. If the waiting one hears nothing for some seconds, it announces to the local network that the address is now its own, and the next packets arrive there. The clients never learn about it.</p>
<p>This is called active and passive, and it is a good answer for medium sites. Its weakness is that half of what you paid for sits idle. When you rent a balancer from a cloud, the provider has solved this for you, usually with several machines in several buildings under one name.</p>
<h3>Many boxes that all work</h3>
<p>A very large site wants all boxes to work. Now the network itself helps. Routers, the machines that pass packets on, can know several equally good ways to the same address and spread the packets over them. This is named ECMP, equal cost multipath. So ten balancers can all say to the router: this address is reached through me. The router hashes the envelope of each packet and picks one of the ten, so that all packets of a connection normally take the same way.</p>
<p>But when one of the ten balancers disappears, the router spreads anew, and many packets suddenly arrive at a different balancer. It has never seen these connections. This is the moment for which Maglev was invented. Because each balancer calculates the same table from the same list of servers, the new one picks the same server as the old one did. They agree without ever having talked.</p>
<p>Behind this thin layer 4 stand the layer 7 balancers, and behind those the app servers. That is the usual shape of a large site: routers, then layer 4, then layer 7, then apps.</p>
<h3>The way back is shorter</h3>
<p>A request is often small and the answer large, for example 1 KB against 100 KB. If the answers pass through the layer 4 balancer as well, it carries a hundred times more than it needs to. With direct server return the server answers the client directly, and it writes the virtual address as the sender. The balancer sees only the small requests. This works on layer 4 only, because a layer 7 balancer has its own connection with the client and must give the answer itself.</p>
<h3>Choosing a country</h3>
<p>One building can burn down, and one building is far away from most people. So a big service has several regions, and something must decide where a user goes. This is global load balancing, and there are two tools for it.</p>
<p>The first is DNS. The DNS server looks at who asks and answers with the address of a near and healthy region. It is simple and works everywhere. We met its weakness in the first lesson. Answers are remembered. The DNS server also does not see the user but the resolver of his provider, which may stand in another city. And it cannot say how many users stand behind one resolver. With a TTL of 60 seconds you can move most of the users in a few minutes, and never all of them.</p>
<p>The second is anycast, which you know from the chapter on networking. Many places announce the same IP address, and the network leads each packet to the nearest one. If one place is switched off, the network finds the next within seconds to minutes, and no DNS answer has to change. The price is that you need your own network presence in many places, so most companies buy this from a CDN or a cloud provider.</p>
<p>Now do the sum of the first lesson for regions. Three regions share 90,000 requests per second, 30,000 each. If one fails, the other two get 45,000 each. So every region must be able to carry 45,000, and in normal times each is only 67 percent full. If you have only two regions, each must be able to carry everything, and half of all you pay for is reserve. More, smaller places make the reserve cheaper.</p>
{table(['Layer', 'What it decides', 'Reacts within', 'Typical tool'], [
    ['Global', 'Which region', 'Seconds to minutes', 'DNS with health checks, anycast'],
    ['Router', 'Which layer 4 balancer', 'About a second', 'ECMP'],
    ['Layer 4', 'Which layer 7 balancer, per connection', 'Seconds', 'Maglev, IPVS, a network load balancer'],
    ['Layer 7', 'Which app server, per request', 'Seconds, or at once with passive checks', 'NGINX, HAProxy, Envoy, an application load balancer'],
    ['Client', 'Which copy of an internal service', 'At once', 'A library in the calling program']])}
<p>You do not need all five rows. A shop in one country needs the fourth row, rented, and perhaps the first one for the day when a region fails. The third row is for companies with network engineers. The last row is used between services inside a data centre. There the calling program knows all the copies and picks one itself, for example with two choices, so that no box is needed at all.</p>
<h3>A real configuration</h3>
<p>This file makes NGINX a layer 7 balancer for a shop. Read it from the top. You can now explain each line, and that is the best test of this chapter.</p>
{cfg('shop.conf', NGINX, {3: 'Least connections. Without this line NGINX takes turns.', 4: 'Three failed attempts within 10 seconds take the server out for 10 seconds.', 15: 'TLS ends here, so the balancer can read the requests.', 20: 'Pictures go to their own pool: a choice by path, which only layer 7 can make.', 25: 'The address of the user. Overwritten, so nobody can fake it.', 26: 'A dead server is given up after one second.'}, lang='text')}
{setup('NGINX for the lab', [
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install nginx</code>. The configuration lives in <code>$(brew --prefix)/etc/nginx</code>.'),
    ('Linux', '<code>sudo apt install nginx</code> on Debian or Ubuntu. Test a configuration with <code>sudo nginx -t</code> and load it with <code>sudo nginx -s reload</code>, which lets old connections finish.')])}
{lab('Balance, break and drain', 'Start three small servers in three terminals with python3 -m http.server 8001, then 8002 and 8003, each in its own folder with an index.html that contains its number. Write an upstream block with the three, listen on port 8080, and run curl http://localhost:8080 ten times. Then stop one server and run curl twenty times. Count the errors. NGINX repeats a failed connection on the next server, so you should see none. Now set proxy_next_upstream off and do it again. At last take a server out of the list, reload, and stop it only then.')}
{grow('Put two copies of a small app behind NGINX and stop one of them while you reload the page.', 'Measure how many requests fail during a release of your service, and bring the number to zero.', 'Write down which parts of your system stand alone at the gate, and what happens in the first ten minutes when each one fails.')}
<h3>Rented does not mean unbreakable</h3>
<p>A balancer from a cloud provider is far better than one you build yourself, and still it is a part like any other. In the October 2025 event above, the rented balancers were themselves in trouble for hours. A design that must survive that needs a second region that does not depend on the first. Ask what your provider promises, and multiply it into your chain as you learned.</p>
<p>The point to carry on: every layer that removes a single point of failure stands behind a new one, and you may stop climbing when the failure that is left is rarer than your promise allows.</p>
''', kw=['single point of failure', 'virtual IP', 'active passive', 'ECMP', 'direct server return', 'global load balancing', 'GSLB', 'anycast', 'NGINX', 'regions'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The door</b>: one stable address in front of a pool. Plan N + 1, so that the pool survives the loss of one server.',
    '<b>Layers</b>: layer 4 chooses per connection and sees only the envelope. Layer 7 chooses per request and reads the letter.',
    '<b>Choosing</b>: count open requests and not sent ones. With many balancers, two random choices avoid the herd.',
    '<b>Pinning</b>: hash modulo N moves nearly everybody, a ring moves about 1 in N, and Maglev puts the answer into a table.',
    '<b>Health</b>: interval × threshold decides how long users suffer. Check the server itself and never let the checks empty the pool.',
    '<b>Draining</b>: leave the pool, finish, stop. Then a release breaks nothing.',
    '<b>The gate</b>: virtual IPs, ECMP, DNS and anycast remove the single box, one layer after another.'],
    'Next: Caching patterns and failures, how to answer most requests without asking the database at all.')}
{files('Two tasks: pick a server with two choices and an error penalty, and build a consistent hashing ring.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a load balancer do when one server of the pool fails its health checks?', ['It repairs the server', 'It stops sending requests to it and uses the others', 'It closes the site', 'It doubles the timeout'], 1, 'Think of the host at the door.', 'The balancer leaves the server out, and the users go to the healthy ones. It cannot repair anything. Closing the site is exactly what the pool is meant to avoid. A longer timeout would make users wait for a server that is not there.')
K.quiz('e', 'Which kind of balancer can send /images to one pool and /checkout to another?', ['Layer 4', 'Layer 7', 'Both', 'Neither'], 1, 'The path is inside the letter.', 'Only a layer 7 balancer reads the HTTP request with its path. Layer 4 sees addresses and ports. Both is tempting because both forward traffic, but the envelope does not contain the path.')
K.quiz('e', 'What does round robin look at when it chooses a server?', ['The processor use', 'The number of open requests', 'Nothing about the servers, only whose turn it is', 'The distance to the user'], 2, 'The strict manager with the tills.', 'It only counts turns. Open requests are the measure of least connections. Processor use would need a report from the server, and distance matters only for a choice between regions.')
K.quiz('e', 'What is connection draining?', ['Closing all connections at once', 'Giving a server no new requests and letting it finish the open ones before it stops', 'Deleting old log files', 'Lowering the TTL of a DNS record'], 1, 'The sign behind the last customer.', 'The order is leave the pool, finish, stop. Closing everything at once is what draining avoids. The TTL has to do with moving users between addresses and not with open requests.')
K.quiz('m', 'A check runs every 5 seconds and needs 3 failures in a row. About how long can a crashed server stay in the pool?', ['5 seconds', '8 seconds', '15 seconds', '1 minute'], 2, 'Interval × threshold.', 'In the worst case the crash comes just after a good check, so three full intervals pass, about 15 seconds plus the timeout of a check. 5 would be right for a threshold of one. 8 comes from adding the two numbers.')
K.quiz('m', 'Ten clients each keep one long connection open through a layer 4 balancer. You add a server to the pool. What happens?', ['It gets a fair share at once', 'It gets nothing until some client opens a new connection', 'All connections move to it', 'The balancer closes the oldest server'], 1, 'Think about the moment when layer 4 decides.', 'Layer 4 decides once, when a connection opens. The ten connections exist already and stay where they are. A fair share at once would need a decision per request, which is layer 7.')
K.quiz('m', 'You go from 4 to 5 cache servers with hash modulo N. About how many keys move?', ['A fifth', 'A quarter', 'Half', 'Four fifths'], 3, 'Compare h mod 4 with h mod 5.', 'The two remainders are equal for only 4 of 20 numbers, so 80 percent move. A fifth is what consistent hashing would give, and it is the tempting answer, because it sounds fair.')
K.quiz('m', 'Why does looking at two random servers work so much better than one?', ['Two servers can share a request', 'The comparison avoids full servers, and the randomness avoids a herd', 'It halves the work', 'It needs no network'], 1, 'Two dice and one comparison.', 'Chance alone sometimes hits a full server. One comparison removes nearly all of those cases, and because the pair is random, many balancers do not run to the same place. The amount of work stays the same.')
K.quiz('h', 'All ten servers check the database inside their health check. The database is slow for a minute. What happens?', ['Nothing, the check is only for logs', 'All ten servers may be removed together, and a slow site becomes a dead one', 'The database gets faster', 'Only one server is removed'], 1, 'Look for what the ten have in common.', 'A shared dependency makes all checks fail at once. Failing open may save you, but it is not something to rely on. Only one server would be removed if the problem belonged to that server alone, and this is what a check should test.')
K.quiz('h', 'A broken server answers every request with an error in 2 ms. Which rule hurts the users most, without error counting?', ['Round robin', 'Least connections', 'Hash of the user', 'All are the same'], 1, 'Look for the server with the fewest open requests.', 'The broken server is always empty, so least connections sends it nearly everything, 85 percent in the run of this chapter. Round robin gives it only its share. A hash hurts only the users who belong to that server.')
K.quiz('h', 'An app limits login attempts by X-Forwarded-For. An attacker is not stopped. What is the likely reason?', ['The header is encrypted', 'The outer balancer keeps the header that the client sent, so the attacker writes a new address each time', 'Layer 7 cannot add headers', 'The database is too slow'], 1, 'Think about who may write on this paper.', 'The first trusted box must overwrite the header, and the app must accept it only from that box. The header is plain text and any client can send it. Adding headers is exactly what layer 7 can do.')
K.quiz('x', 'A router spreads packets over ten layer 4 balancers. One disappears, and packets of open connections arrive at other balancers. Why do most connections survive with Maglev hashing?', ['The balancers copy their connection tables to each other all the time', 'Every balancer calculates the same table from the same server list, so it picks the same server', 'The clients reconnect without telling the user', 'The router keeps sending to the dead one'], 1, 'They agree without talking.', 'The table depends only on the list of servers, so all balancers have the same one. Copying tables would also work, but at this speed it is expensive, and the table makes it unnecessary. A TCP client does not reconnect by itself, the user would see an error.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'The peak is 2,300 requests per second and one server handles 400. How many servers do you need so that one may fail?', '7', 'First without reserve.', ['2,300 ÷ 400 = 5.75.', 'Round up to 6, since 5 servers bring only 2,000.', eq('6 + 1 = 7 servers')], check=7)
K.calc('e', 'Four equal servers share 1,200 requests per second. One fails. How many requests per second does each of the others get?', '400', 'Three are left.', ['Before: 1,200 ÷ 4 = 300 each.', 'After the failure 3 servers share the same traffic.', eq('1,200 ÷ 3 = 400')], check=400)
K.calc('m', 'A pool of 5 gets 2,000 requests per second, shared equally. One server crashes and is removed after 9 seconds. How many requests fail?', '3600', 'Only the share of the dead server is lost.', ['Share of one server: 2,000 ÷ 5 = 400 per second.', 'For 9 seconds nobody notices.', eq('400 × 9 = 3,600')], check=3600)
K.calc('m', 'You release 4 times a week for 50 weeks, with 8 servers. Each stop without draining breaks 30 requests. How many are broken in a year?', '48000', 'Count the stops first.', ['Releases: 4 × 50 = 200.', 'Stops: 200 × 8 = 1,600.', eq('1,600 × 30 = 48,000')], check=48000)
K.calc('m', 'A cache of 9 servers uses consistent hashing with many points. A tenth server joins. What percent of the keys move, about?', '10', 'The new server needs a fair share.', ['Ten servers share the keys, so each gets 1 ÷ 10.', 'Only the keys of the new server move.', eq('10 percent')], check=10)
K.calc('h', 'With hash modulo N you go from 3 to 4 servers. What percent of the keys stay where they are?', '25', 'Look at the numbers 0 to 11.', ['The pattern of both remainders repeats after 3 × 4 = 12 numbers.', 'Both are equal only for 0, 1 and 2, which are 3 numbers.', eq('3 ÷ 12 = 25 percent')], check=25)
K.calc('h', 'Three regions share 120,000 requests per second equally. Each must survive the loss of one region. How full is each region in normal times, in percent, to one decimal?', '66.7', 'First the load after the loss.', ['After a loss two regions share 120,000, so each must carry 60,000.', 'In normal times each gets 40,000.', eq('40,000 ÷ 60,000 = 66.7 percent')], check=66.7, tol=0.05)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('twochoice', 'e', 'Two choices that also see errors',
         '<p>Write <code>pick(a, b, open_now, errors, penalty)</code>. a and b are the numbers of two servers that chance has chosen. open_now[s] is the number of open requests on server s, and errors[s] is the number of its recent errors. The score of a server is open_now + errors × penalty. Return the server with the lower score. If the scores are equal, return a.</p>',
         '''
def pick(a, b, open_now, errors, penalty):
    # your code here
    return b
''', [('pick(0, 1, [3, 5], [0, 0], 10)', 0), ('pick(0, 1, [0, 5], [2, 0], 10)', 1), ('pick(1, 0, [4, 4], [0, 0], 10)', 1), ('pick(2, 0, [1, 9, 0], [0, 0, 1], 0)', 2)],
         '''
def pick(a, b, open_now, errors, penalty):
    score_a = open_now[a] + errors[a] * penalty
    score_b = open_now[b] + errors[b] * penalty
    return a if score_a <= score_b else b
''', 'Calculate the two scores first, then compare once.', '<p>In the second test server 0 has no open request, because it fails quickly. Without the penalty it would win every time and pull in all the traffic. With 2 errors at 10 points each it has a score of 20 against 5 and loses. In the last test the penalty is 0, so the broken server wins again, which is the trap of this chapter.</p>')
K.assign('ringfn', 'm', 'Find the server on the ring',
         '<p>Write <code>owner(ring, position)</code>. ring is a list of pairs <code>(point, server)</code> in any order, with different points. Return the server of the first point that is equal to or larger than position. If there is none, walk over the top of the ring and return the server of the smallest point. An empty ring returns None.</p>',
         '''
def owner(ring, position):
    # your code here
    return "?"
''', [('owner([(50, "A"), (150, "B"), (300, "C")], 60)', 'B'), ('owner([(300, "C"), (50, "A"), (150, "B")], 150)', 'B'), ('owner([(50, "A"), (150, "B"), (300, "C")], 310)', 'A'), ('owner([], 5)', None)],
         '''
from bisect import bisect_left

def owner(ring, position):
    if not ring:
        return None
    ring = sorted(ring)
    points = [p for p, s in ring]
    i = bisect_left(points, position)
    return ring[i % len(ring)][1]
''', 'Sort the ring, search for the position, and use the remainder to jump back to the start.', '<p>The third test is the one that people forget. Position 310 lies behind the last point, so the walk goes over the top and ends at A. The expression i % len(ring) turns the index 3 into 0. bisect_left is right here and bisect_right would be wrong for the second test, because a point that is equal to the position already counts. Real code sorts the ring once and not for every lookup.</p>')

K.must('N + 1', 'servers = round up(peak ÷ capacity) + 1. Without the reserve, one failure overloads the rest and the pool falls like dominoes.')
K.must('Layer 4 and layer 7', 'Layer 4: one decision per connection, sees the envelope. Layer 7: one decision per request, reads the request and usually ends TLS.')
K.must('Two choices', 'Pick two servers at random, take the one with fewer open requests. Nearly as good as full knowledge and no herd.')
K.must('Consistent hashing', 'hash mod N moves most keys when N changes. On a ring only about 1 in N moves. Many points per server make the shares equal.')
K.must('Health and draining', 'Time to notice ≈ interval × threshold. Check what belongs to the server alone. To stop: leave the pool, finish, end.')

T = K.topic(
    slug='sd-load-balancing', topic='sd-load-balancing', step=(1, 'In front of the servers', 'sd-b1', 'Load balancers, caches, the edge and object storage: the parts that carry most of the traffic of a large site.', 'Intermediate'),
    title='Load balancers, proxies and gateways', short='Load balancing', badge='2.1', minutes=115,
    lead='One stable address in front of many servers that may come, go and break. Layer 4 and layer 7, how a server is chosen with turns, open requests and two random choices, consistent hashing and the Maglev table, health checks that do not empty the pool, draining for silent releases, and who balances the balancer.',
    desc='load balancer, reverse proxy, API gateway, layer 4, layer 7, TLS termination, round robin, least connections, power of two choices, consistent hashing, Maglev, health checks, fail open, connection draining, virtual IP, ECMP, direct server return, global server load balancing',
    summary='From one door to the whole world: layers, rules for choosing, hashing, health checks, draining and global balancing, with real balancers and real releases.',
    keywords=['load balancer', 'reverse proxy', 'API gateway', 'round robin', 'consistent hashing', 'Maglev', 'health check', 'draining'],
    recap='<p>Leave room for one failure, count open requests, check only what belongs to the server, and let it finish before it stops.</p>',
    added='2026-12-25')
