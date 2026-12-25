# Foundations 1.2: networking that changes designs. Only the parts of the stack that move a design: TCP and UDP,
# handshake round trips, HTTP/1.1 keep alive, HTTP/2 multiplexing and TCP head of line blocking, HTTP/3 over QUIC
# (connection ids, 0-RTT and its replay risk), DNS records and TTLs, anycast and BGP. Checked against RFC 9293 (TCP),
# RFC 8446 (TLS 1.3: 1-RTT full handshake, 0-RTT early data is not protected against replay), RFC 9113 (HTTP/2,
# June 2022), RFC 9000 (QUIC, May 2021), RFC 9114 (HTTP/3, June 2022), RFC 1035 (DNS TTL), Meta's engineering post
# "More details about the October 4 outage" by Santosh Janardhan (5 October 2021: a command meant to assess backbone
# capacity took the backbone down, a bug in the audit tool did not stop it, DNS servers withdrew their BGP
# advertisements when they could not reach the data centres, engineers went onsite, storm drills helped), and Google
# Cloud's post of 10 October 2023 on the HTTP/2 Rapid Reset attack (CVE-2023-44487, peak 398 million requests per
# second). The basics of layers, addresses and TCP are taught in cy-networks and in the Linux networking chapter.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from sdkit import see, real, story, field, cfg, setup, lab

chapter('sd-networking')
K = Kit()

K.code('ttfb', r'''
# Round trips before the first byte, for four protocol stacks.
# Change rtt to your own: 10 ms in one city, 80 ms across a continent, 200 ms across the world.
rtt = 100            # ms
server_ms = 20       # time the server spends on the request

handshake_trips = {
    "HTTP/2, TCP + TLS 1.2": 3,      # TCP 1, TLS 1.2 2
    "HTTP/2, TCP + TLS 1.3": 2,      # TCP 1, TLS 1.3 1
    "HTTP/3, QUIC new": 1,           # transport and TLS 1.3 together
    "HTTP/3, QUIC 0-RTT": 0,         # the request rides in the first flight
}
for stack, hs in handshake_trips.items():
    trips = hs + 1                    # plus the request and its reply
    print(f"{stack:24s} {trips} round trips -> first byte after {trips * rtt + server_ms} ms")
''')

K.code('hol', r'''
# One lost packet. Packets of three files are interleaved on the wire: h1 c1 j1 h2 c2 j2 ...
# Packet h1 is lost and arrives again 4 moments later. When can each file be read?
wire = ["h1", "c1", "j1", "h2", "c2", "j2", "h3", "c3", "j3"]
arrive = {p: i + 1 for i, p in enumerate(wire)}
arrive["h1"] += 4                                   # lost, resent

def ready_tcp(file):
    # TCP hands bytes over strictly in order, so a packet waits for every earlier packet
    last = max(i for i, p in enumerate(wire) if p[0] == file)
    return max(arrive[p] for p in wire[: last + 1])

def ready_quic(file):
    # QUIC keeps each stream in order on its own
    return max(arrive[p] for p in wire if p[0] == file)

for f, name in (("h", "HTML"), ("c", "CSS"), ("j", "JS")):
    print(f"{name:4s} HTTP/2 over TCP ready at {ready_tcp(f)},  HTTP/3 over QUIC ready at {ready_quic(f)}")
''')

K.code('dnscache', r'''
# A resolver with a cache. Each lookup is (minute, name). The TTL says how long an answer may be kept.
ttl = 5                                   # minutes
lookups = [(0, "shop.example"), (1, "shop.example"), (3, "img.example"), (4, "shop.example"),
           (6, "shop.example"), (7, "img.example"), (12, "shop.example")]

cache = {}                                # name -> minute the cached answer expires
upstream = 0
for minute, name in lookups:
    if name in cache and minute < cache[name]:
        print(f"minute {minute:2d} {name:13s} from cache (expires at {cache[name]})")
    else:
        upstream += 1
        cache[name] = minute + ttl
        print(f"minute {minute:2d} {name:13s} asked the authoritative server")
print(f"{upstream} of {len(lookups)} lookups left the resolver")
''')

TLS_PROG = r'''
# TLS 1.2 against TLS 1.3 through a relay that adds 25 ms each way, so one round trip is 50 ms.
import os
import queue
import socket
import ssl
import subprocess
import tempfile
import threading
import time

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))   # the relay; the TLS server uses PORT + 1
ONE_WAY = 0.025                                       # seconds of delay in each direction

# 1. a throwaway certificate for localhost, made with the openssl command
d = tempfile.mkdtemp()
cert, key = os.path.join(d, "cert.pem"), os.path.join(d, "key.pem")
subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
                "-nodes", "-keyout", key, "-out", cert, "-days", "1", "-subj", "/CN=localhost",
                "-addext", "subjectAltName=DNS:localhost"], check=True, capture_output=True)

# 2. a tiny HTTPS server
server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
server_ctx.load_cert_chain(cert, key)
backend = socket.create_server(("127.0.0.1", PORT + 1))


def serve():
    while True:
        raw, _ = backend.accept()
        with server_ctx.wrap_socket(raw, server_side=True) as s:
            s.recv(1000)
            s.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")


# 3. the relay: every chunk is delivered ONE_WAY seconds after it was read, like a long cable
def pipe(src, dst):
    q = queue.Queue()

    def reader():
        while data := src.recv(65536):
            q.put((time.perf_counter() + ONE_WAY, data))
        q.put((0, b""))

    def writer():
        while True:
            due, data = q.get()
            if not data:
                dst.shutdown(socket.SHUT_WR)
                return
            time.sleep(max(0, due - time.perf_counter()))
            dst.sendall(data)

    threading.Thread(target=reader, daemon=True).start()
    threading.Thread(target=writer, daemon=True).start()


def relay():
    front = socket.create_server(("127.0.0.1", PORT))
    while True:
        c, _ = front.accept()
        b = socket.create_connection(("127.0.0.1", PORT + 1))
        pipe(c, b)
        pipe(b, c)


threading.Thread(target=serve, daemon=True).start()
threading.Thread(target=relay, daemon=True).start()
time.sleep(0.2)

# 4. the client: the same request with TLS 1.2 and with TLS 1.3
rtt_ms = 2 * ONE_WAY * 1000
print(f"one round trip through the relay: {rtt_ms:.0f} ms")
for top in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
    ctx = ssl.create_default_context(cafile=cert)
    ctx.maximum_version = top
    with socket.create_connection(("127.0.0.1", PORT)) as raw:
        t0 = time.perf_counter()
        s = ctx.wrap_socket(raw, server_hostname="localhost")     # the TLS handshake happens here
        t1 = time.perf_counter()
        s.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
        first = s.recv(1000).split(b"\r\n")[0].decode()
        t2 = time.perf_counter()
        hs, req = (t1 - t0) * 1000, (t2 - t1) * 1000
        print(f"{s.version()}: handshake {hs:4.0f} ms = {hs / rtt_ms:.1f} round trips, "
              f"request {req:3.0f} ms, got '{first}', cipher {s.cipher()[0]}")
        s.close()
'''

ZONE = '''$TTL 3600
shop.example.        3600  IN  A      203.0.113.10
shop.example.        3600  IN  AAAA   2001:db8::10
www.shop.example.     300  IN  CNAME  shop.example.
img.shop.example.      60  IN  CNAME  shop-img.cdn.example.
shop.example.        3600  IN  MX     10 mail.shop.example.
shop.example.       86400  IN  NS     ns1.dns-provider.example.
shop.example.         300  IN  TXT    "v=spf1 include:mail.example -all"'''

CURL3 = '''# Which HTTP version and how long each part took
curl -s -o /dev/null -w "http %{http_version}  connect %{time_connect}s  tls %{time_appconnect}s\\n" https://www.cloudflare.com

# Ask for HTTP/3 (needs a curl built with HTTP/3 support, check curl -V for HTTP3 in the feature list)
curl --http3 -s -o /dev/null -w "http %{http_version}\\n" https://www.cloudflare.com

# Servers advertise HTTP/3 in the Alt-Svc header of an HTTP/2 or HTTP/1.1 answer
curl -sI https://www.cloudflare.com | grep -i alt-svc

# Look up records and their remaining TTL
dig +noall +answer www.cloudflare.com A
dig +noall +answer example.com NS'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('stack', 'The stack in one picture, and what to keep from it', f'''
{talk('Sending a parcel uses several services stacked on top of each other. You write a letter, which is your message. You put it in an envelope with an address, which is like IP, and the postal service moves envelopes between towns without caring what is inside. If you want proof of delivery and pages kept in order, you pay for a tracked service, which is like TCP. If speed matters more than a missing page, you use plain post, which is like UDP. Encryption is a locked box around the letter, which is TLS. HTTP is the language the letter is written in. The security and Linux courses on this site teach every layer in detail. This chapter keeps only what changes the shape of a system.')}
{table(['Layer', 'What it does', 'What a designer must remember'], [
    ['IP', 'Moves packets between addresses, best effort, no promises', 'Packets can be lost, duplicated, reordered or delayed. Everything above deals with it'],
    ['TCP', 'A reliable, ordered byte stream between two ends', 'One round trip to open, ordered delivery means one lost packet stalls everything behind it'],
    ['UDP', 'Single datagrams with no order and no retries', 'No handshake. QUIC, DNS and video calls build what they need on top'],
    ['TLS', 'Encrypts and proves the server identity with a certificate', 'One extra round trip for a new TLS 1.3 session, certificates expire and must be renewed'],
    ['HTTP', 'Requests and responses: methods, paths, headers, status codes', 'Version 1.1, 2 or 3 changes how many requests share one connection']])}
{versus('TCP or UDP', ['', 'TCP', 'UDP'], [
    ['Set up', 'Handshake, one round trip', 'None, send at once'],
    ['Order and loss', 'In order, lost data is resent', 'No order, losses are the program\u2019s problem'],
    ['Used by', 'HTTP/1.1 and HTTP/2, databases, SSH', 'DNS, QUIC and HTTP/3, games, voice and video'],
    ['Load balancing', 'Follow the connection', 'No connection, so QUIC carries a connection id to follow']],
    'TCP when you want the network to take care of order. UDP when you want to decide yourself.')}
{note('The physical speed of light in fibre sets a floor on latency: roughly 200 km per millisecond, so a round trip between London and New York, about 5,600 km apart, can never be faster than about 56 ms. No protocol beats geography. Only moving servers closer does.', 'tip')}
{see('cyber-security', 'cy-networks', 'Networks for security', 'Layers, addresses, subnets, TCP flags and DNS from the ground up.')}
{see('linux', 'networking', 'Networking on Linux', 'Addresses, routes, DNS and sockets with ip, ss and dig on a real system.')}
''', kw=['network stack', 'IP', 'TCP', 'UDP', 'TLS', 'HTTP', 'speed of light', 'packet loss'])

K.lesson('handshake', 'Handshakes cost round trips', f'''
{talk('Imagine phoning a shop that is far away and the line has a delay, like a call to the moon. Before you can order you say hello and wait for hello back. Then you agree on a secret code word and wait again. Only then do you say what you want and wait for the answer. Every wait is one round trip. If the line has half a second of delay, three round trips cost a second and a half before the shop even starts. TCP, TLS and HTTP are exactly these hellos. On a short line nobody notices them. For users on the other side of the world, they are most of the waiting.')}
{viz('sdhandshake')}
{run('ttfb')}
{fx('Time to first byte', '<p>TTFB ≈ (handshake round trips + 1) × RTT + server time. TCP plus TLS 1.2 is 3 handshake round trips, TCP plus TLS 1.3 is 2, QUIC is 1, and QUIC with 0-RTT resumption is 0.</p>', key=True)}
<p>Here is the difference measured for real. A small relay delays every chunk by 25 ms in each direction, so one round trip is 50 ms. The same client then opens a TLS 1.2 and a TLS 1.3 connection through it.</p>
{real('tls_versions', TLS_PROG, {11: 'The relay listens on PORT and passes bytes to the TLS server on PORT + 1.', 12: 'Each direction adds 25 ms, so one round trip costs 50 ms.', 17: 'A throwaway certificate for localhost, made with the openssl command.', 22: 'The server side: an SSL context with the certificate and key.', 41: 'Each chunk is stamped with the moment it may be delivered, 25 ms later, like a long cable.', 75: 'The client caps the TLS version to compare the two.', 78: 'wrap_socket performs the whole TLS handshake. Its time is the handshake cost.', 80: 'The request and the reply take one more round trip in both versions.'},
       why='It opens real sockets, runs a real TLS server and needs the openssl command.', needs=('http',))}
{note('TLS 1.3 0-RTT early data is not protected against replay: an attacker who records the first flight can send it again. RFC 8446 says to use it only for requests that are safe to repeat, such as a GET with no side effect. Many servers turn it off for anything else.', 'warn')}
{table(['Way to save round trips', 'What it saves', 'Price'], [
    ['Keep connections open and reuse them', 'Every handshake after the first', 'Idle connections use memory on both sides and on every load balancer'],
    ['TLS 1.3 instead of 1.2', 'One round trip per new connection', 'Old clients may need 1.2 for a while'],
    ['HTTP/3 over QUIC', 'TCP and TLS in one round trip', 'UDP must be allowed through firewalls, more CPU on servers'],
    ['TLS session resumption and 0-RTT', 'All handshake round trips for returning clients', 'Replay risk, so only for safe requests'],
    ['Terminate TLS near the user (a CDN edge)', 'The handshake runs over a short distance', 'You trust the edge provider with decrypted traffic']])}
{see('cyber-security', 'cy-tls', 'TLS from the inside', 'Certificates, key exchange and cipher suites, the security side of the handshake.')}
''', kw=['handshake', 'round trip', 'RTT', 'TLS 1.2', 'TLS 1.3', '0-RTT', 'time to first byte', 'session resumption'])

K.lesson('versions', 'HTTP/1.1, HTTP/2 and head of line blocking', f'''
{talk('Picture a single checkout lane in a shop. With HTTP/1.1, one connection serves one request at a time, so a browser opens up to six lanes to the same site to get more done. HTTP/2 lets many requests share one lane at once by cutting every response into small frames and mixing them, like a cashier who scans items from several baskets in turn. That is much better, but it hides a trap. All those frames still travel inside one TCP connection, and TCP insists on delivering bytes in order. If one packet is lost, every basket waits until that packet is sent again, even the baskets whose items already arrived. That waiting is called head of line blocking.')}
{viz('sdhol')}
{run('hol')}
{versus('Three HTTP versions', ['', 'HTTP/1.1', 'HTTP/2', 'HTTP/3'], [
    ['Transport', 'TCP', 'TCP', 'QUIC over UDP'],
    ['Requests per connection at once', 'One (pipelining is unused in practice)', 'Many streams, multiplexed', 'Many streams, each ordered on its own'],
    ['Headers', 'Plain text, repeated on every request', 'Compressed with HPACK', 'Compressed with QPACK'],
    ['Effect of one lost packet', 'Stalls that connection', 'Stalls every stream on the connection', 'Stalls only the stream it belongs to'],
    ['Standard', 'RFC 9112', 'RFC 9113 (2022), first RFC 7540 in 2015', 'RFC 9114 (2022)']],
    'HTTP/2 wins on good networks. On lossy mobile networks HTTP/3 avoids the TCP stall.')}
{story('HTTP/2 Rapid Reset, the largest DDoS Google had seen', '10 October 2023', '<p>Google Cloud described a new attack that used HTTP/2 stream multiplexing. A client opens a stream and cancels it at once with a reset, then repeats this as fast as it can, so the server does work for requests that never finish. Google reported a peak of 398 million requests per second, and the flaw was named CVE-2023-44487. The lesson for designers is that every multiplexing feature is also a way to make a server do work cheaply, so servers and load balancers must limit streams and resets per connection.</p>', 'https://cloud.google.com/blog/products/identity-security/google-cloud-mitigated-largest-ddos-attack-peaking-above-398-million-rps')}
{field('HTTP versions', [
    ['A page loads dozens of small files over HTTP/1.1 and is slow', 'Move to HTTP/2 so they share one connection, or bundle files'],
    ['Mobile users on poor networks see stalls with HTTP/2', 'Offer HTTP/3 and measure with real user monitoring'],
    ['Internal services open a new connection per call', 'Use a pooled HTTP/2 client or gRPC, which multiplexes over one connection'],
    ['A load balancer is flooded with cancelled streams', 'Cap concurrent streams and reset rates per connection, keep the proxy patched']])}
{see('javascript', 'js-http-node', 'HTTP in Node.js', 'Making and serving HTTP requests in JavaScript, the client side of keep alive and pooling.')}
''', kw=['HTTP/1.1', 'HTTP/2', 'multiplexing', 'head of line blocking', 'HPACK', 'Rapid Reset', 'CVE-2023-44487', 'keep alive'])

K.lesson('quic', 'HTTP/3 and QUIC: what changes for the design', f'''
{talk('Imagine a phone call that does not drop when you walk out of your house and your phone switches from home Wi-Fi to mobile data. With TCP, a connection is tied to four numbers: your address, your port, the server address and the server port. Change any of them and the connection is gone, so every download starts again. QUIC gives each connection its own id instead, so it can survive the switch. QUIC also runs over UDP, sets up encryption and transport in one round trip, and keeps each stream in order on its own. These features are lovely for users, and they also change what your load balancers, firewalls and monitoring must do.')}
{table(['QUIC feature', 'What users get', 'What the design must handle'], [
    ['Runs over UDP port 443', 'Works through most networks', 'Firewalls must allow UDP 443, with fallback to HTTP/2 over TCP when they do not'],
    ['Connection ids', 'Downloads survive a network switch', 'Load balancers must route by connection id, not only by address and port'],
    ['Transport and TLS 1.3 together', 'One round trip to start, zero to resume', 'Only replay safe requests in 0-RTT'],
    ['Streams ordered on their own', 'One loss stalls one stream', 'More state per connection on the server'],
    ['Runs in user space', 'Faster changes, new congestion control', 'More CPU per byte than kernel TCP, so measure before you switch']])}
{steps('How a browser finds out it can use HTTP/3', [
    '<b>First visit</b>: it connects with HTTP/2 over TCP, because it does not know yet.',
    '<b>Alt-Svc</b>: the response carries a header such as <code>alt-svc: h3=":443"; ma=86400</code>, which means HTTP/3 is on UDP port 443 for a day.',
    '<b>Or DNS</b>: an HTTPS record in DNS can advertise h3 before the first connection.',
    '<b>Next request</b>: the browser tries QUIC and keeps TCP as a fallback if UDP is blocked.'])}
{cfg('See the versions with curl and dig', CURL3, {2: 'http_version prints 1.1, 2 or 3 for the connection curl used.', 5: 'Only curl builds with HTTP/3 support accept --http3. curl -V lists HTTP3 in its features when it has it.', 8: 'The Alt-Svc header is how a server says it also speaks HTTP/3.', 11: 'dig shows each record with its remaining TTL in seconds.'}, 'bash')}
{note('QUIC was standardised as RFC 9000 in May 2021 and HTTP/3 as RFC 9114 in June 2022. The big browsers and CDNs support it, but many company networks still block UDP. A design must always keep a TCP fallback.', 'exam')}
''', kw=['HTTP/3', 'QUIC', 'UDP', 'connection id', 'connection migration', 'Alt-Svc', '0-RTT', 'RFC 9000', 'RFC 9114'])

K.lesson('dns', 'DNS, records and the TTL', f'''
{talk('DNS is the phone book of the internet, but a phone book with photocopies everywhere. When you look up a name, a resolver near you asks the authoritative server that owns the name, and then keeps a copy of the answer for a while so the next person is quick. The time to live, or TTL, written on each answer says how long that copy may be kept. A long TTL means fewer lookups and faster pages, but when you change the address, people with an old copy keep going to the old place until their copy expires. A short TTL moves traffic quickly but costs more lookups. Choosing the TTL is a real design decision, especially before a migration.')}
{cfg('A small zone file', ZONE, {1: 'The default TTL for records that do not set their own: 3,600 seconds, one hour.', 2: 'A record: the IPv4 address of the name.', 3: 'AAAA record: the IPv6 address.', 4: 'CNAME: www is another name for shop.example. Five minute TTL so it can move quickly.', 5: 'Images point at a CDN. A 60 second TTL lets the CDN shift traffic fast.', 7: 'NS: which servers are authoritative. Long TTLs are normal here.'}, 'dns')}
{viz('sddnsttl')}
{run('dnscache')}
{table(['TTL', 'Good for', 'Cost'], [
    ['30 to 60 seconds', 'Records behind failover or a CDN that moves traffic', 'Many more queries, and some resolvers stretch very short TTLs anyway'],
    ['5 minutes', 'Most front door records', 'A change takes up to five minutes to reach everyone'],
    ['1 hour to 1 day', 'Records that almost never change: NS, MX', 'A mistake stays in caches for that long']])}
{steps('Moving a service to a new address without errors', [
    '<b>Days before</b>: lower the TTL of the record, for example from 1 hour to 60 seconds. Wait at least one old TTL so every cache has the short one.',
    '<b>Move</b>: run the new address alongside the old one, then change the record.',
    '<b>Wait</b>: keep the old address serving until a few short TTLs have passed and its traffic has stopped.',
    '<b>After</b>: switch the old one off and raise the TTL again.'])}
{note('DNS is not a load balancer you can steer by the second. Clients and resolvers cache answers, some keep them longer than the TTL, and a client that has an open connection does not look the name up again. Use DNS for coarse steering and a real load balancer for fine control.', 'warn')}
''', kw=['DNS', 'resolver', 'authoritative server', 'TTL', 'A record', 'CNAME', 'NS record', 'migration', 'cache'])

K.lesson('bgp', 'Anycast, BGP and the day Facebook vanished', f'''
{talk('The internet is made of tens of thousands of separate networks, run by phone companies, cloud providers and big websites. They tell each other which addresses they can reach using a protocol called BGP, a bit like neighbours telling each other which roads lead to which towns. Anycast uses this to give the same address to many sites around the world. Each network sends you to the nearest site that announces that address, so a user in Tokyo and a user in Paris type the same address and reach different buildings. CDNs and public DNS resolvers work this way. The flip side is that if a company stops announcing its routes, the rest of the internet simply forgets how to reach it.')}
{table(['Term', 'Meaning', 'Why a designer cares'], [
    ['Autonomous system (AS)', 'One network under one owner, with its own number', 'Your provider, your CDN and your cloud are each one or more'],
    ['BGP', 'How autonomous systems announce which address blocks they can reach', 'A wrong or missing announcement makes services unreachable for everyone'],
    ['Anycast', 'The same address announced from many sites', 'Users reach the nearest site, and a failed site drops out of routing'],
    ['Unicast', 'One address, one place', 'Simple, but far users pay the distance'],
    ['GSLB', 'DNS answers that differ by the user\u2019s location or site health', 'Steers users to regions, with the TTL caveats of DNS']])}
{story('The Facebook outage of 4 October 2021', '4 October 2021, told by Meta on 5 October 2021', '<p>Meta\u2019s engineering post explains that during routine maintenance a command was issued to assess the capacity of the global backbone, and it unintentionally took down the connections between its data centres. An audit tool should have stopped the command, but a bug in that tool let it through. Facebook\u2019s DNS servers are built to stop announcing their routes over BGP when they cannot reach the data centres, as a safety measure. So the DNS servers withdrew their BGP routes, the rest of the internet could no longer find Facebook\u2019s DNS, and Facebook, Instagram and WhatsApp disappeared. The loss of DNS also broke many of the internal tools engineers would normally use, so they were sent onsite to the data centres. Meta says bringing services back slowly, because of the sudden power and load swing, was helped by the storm drills it had practised for a long time.</p>', 'https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/')}
{steps('Design lessons from that day', [
    '<b>Separate the control plane from what it controls</b>: the tools to fix an outage must not depend on the system that is down.',
    '<b>A safety rule can make things worse</b>: withdrawing routes when unhealthy is wise for one site, and harmful when every site does it at once.',
    '<b>Changes need guardrails that are tested</b>: the audit tool was the guardrail, and its bug was the gap.',
    '<b>Practise recovery</b>: drills made the slow, careful restart possible.'])}
{field('anycast and routing', [
    ['One CDN site fails', 'With anycast it stops announcing, and users flow to the next nearest site within seconds'],
    ['Users in one country are sent to a far site', 'A routing quirk at an ISP. CDNs tune announcements, you report it with traceroutes'],
    ['Your status page is on the same network as your product', 'Host it with a different provider and DNS, so it stays up when you are down'],
    ['A config push changes routing for every site at once', 'Roll routing changes out site by site with automatic checks between waves']])}
{see('system-design', 'sd-cdn-edge', 'CDNs and the edge', 'How anycast CDNs cache and serve close to users, with real CDN outages.')}
{see('system-design', 'sd-multi-region', 'Multi-region and disaster recovery', 'Control plane against data plane and hidden dependencies, the deeper lesson of this outage.')}
''', kw=['anycast', 'BGP', 'autonomous system', 'GSLB', 'Facebook outage', '4 October 2021', 'control plane', 'routing'])

K.lesson('design', 'Network rules that shape a design', f'''
{talk('Builders of houses follow a few rules without thinking: water runs downhill, heat rises, doors must open outwards in a fire. Network rules work the same way for system designers. Every call over the network can be slow, can fail, or can succeed without you hearing back. Every new connection costs round trips. Distance is fixed by physics. A good design follows these rules from the first sketch, so that the clever parts are spent on the real problem and not on fighting the network.')}
{table(['Rule', 'Why', 'What you do'], [
    ['Every remote call needs a timeout', 'A call without one can wait forever and hold a thread', 'Set connect and read timeouts below the caller\u2019s own deadline'],
    ['Reuse connections', 'Each new one costs TCP and TLS round trips', 'Connection pools to databases and services, HTTP keep alive, HTTP/2'],
    ['Count the round trips', 'Ten sequential calls at 20 ms each are 200 ms', 'Batch calls, run independent calls in parallel, move chatty parts together'],
    ['Put data close to users', 'Physics sets the floor on latency', 'CDNs, edge caches, regions near your users'],
    ['Assume calls can be repeated', 'A timeout does not mean it did not happen', 'Make writes idempotent and retry with backoff'],
    ['Long lived connections need care', 'WebSockets and streams hold a server and a load balancer slot', 'Plan capacity per connection, drain them on deploys']])}
{fx('Sequential against parallel calls', '<p>In a row: total = t<sub>1</sub> + t<sub>2</sub> + ... + t<sub>n</sub>. In parallel: total = max(t<sub>1</sub>, ..., t<sub>n</sub>). Ten calls of 20 ms cost 200 ms in a row and about 20 ms in parallel.</p>', key=True)}
{deep('Bandwidth delay product', '<p>A fast link that is far away cannot be filled by a small window. TCP can have at most one window of unacknowledged bytes in flight, so throughput is at most window ÷ RTT. To fill a 1 Gbps link with a 100 ms round trip you need 1 Gbps × 0.1 s = 100 Mbit, about 12.5 MB, in flight. Modern systems scale the window automatically, but this is why a single file copy between continents is often slower than the link speed.</p>')}
{ladder(
    '<p>Computers talk in small packets. Opening a conversation takes a few hellos, and each hello has to travel there and back.</p>',
    '<p>TCP and TLS 1.3 cost two round trips before a request, HTTP/2 shares one connection, DNS answers are cached for their TTL, and anycast sends you to the nearest site.</p>',
    '<p>Head of line blocking in HTTP/2 over TCP, QUIC streams and connection ids, 0-RTT replay limits, TTL planning for migrations, and the bandwidth delay product decide real latency and throughput.</p>',
    '<p>At internet scale the network is a set of independent operators running BGP. Routing changes, control plane dependencies and protocol features such as stream resets become failure and attack surfaces, so designs isolate recovery tools and roll routing and config changes out in waves.</p>')}
{grow('Measure the round trip to three sites with curl.', 'Explain why HTTP/2 can stall on a lossy network and how HTTP/3 helps.', 'Plan a DNS migration with TTL steps and a rollback, and review it with your team.')}
{lab('Watch the protocols on a real site', 'Run the curl commands in the QUIC lesson against two large sites. Note the HTTP version, the Alt-Svc header and the TTL of their records. Then download tls_versions.py and change ONE_WAY to 0.1. Predict the handshake times for TLS 1.2 and 1.3 before you run it, and check your prediction.')}
{setup('curl, dig and openssl', [
    ('Windows 10 or 11', 'curl.exe is built in. For dig, install the BIND tools with <code>winget install ISC.Bind</code> or use <code>Resolve-DnsName</code> in PowerShell. openssl comes with Git for Windows (Git Bash).'),
    ('macOS', 'curl, dig and openssl (LibreSSL) are built in. <code>brew install curl openssl</code> gives versions with HTTP/3 and OpenSSL 3.'),
    ('Linux', '<code>sudo apt install curl dnsutils openssl</code> on Debian or Ubuntu, <code>sudo dnf install curl bind-utils openssl</code> on Fedora.')])}
''', kw=['timeouts', 'connection pool', 'round trips', 'parallel calls', 'bandwidth delay product', 'long lived connections', 'design rules'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Keep what changes designs</b>: packets can be lost or reordered, TCP gives order at the cost of a handshake, UDP gives freedom, physics sets the floor.',
    '<b>Round trips</b>: TCP plus TLS 1.2 costs 3 before the request, TLS 1.3 costs 2, QUIC 1 and 0-RTT 0. Reuse connections to pay once.',
    '<b>HTTP versions</b>: HTTP/2 multiplexes streams over one TCP connection, so one loss stalls all of them. HTTP/3 over QUIC stalls only one stream.',
    '<b>DNS TTL</b>: caches keep answers up to the TTL. Lower it days before a move, keep the old address serving, raise it after.',
    '<b>Anycast and BGP</b>: one address announced from many sites reaches the nearest. Withdrawn routes make a company vanish, as Facebook did on 4 October 2021.'],
    'Next: Latency numbers, percentiles and estimation, the numbers every design starts from.')}
{files('Two tasks: work out the time to first byte for each protocol stack, and count the lookups a caching resolver sends upstream.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which transport does HTTP/3 run on?', ['TCP', 'QUIC over UDP', 'IP only', 'SCTP'], 1, 'Not TCP.', 'HTTP/3 maps HTTP onto QUIC, which runs over UDP.')
K.quiz('e', 'What does a DNS TTL say?', ['How fast the server is', 'How long a cached answer may be kept', 'How many servers there are', 'The time to first byte'], 1, 'Time to live.', 'Resolvers may keep the answer for up to TTL seconds.')
K.quiz('e', 'How many round trips does a TCP handshake take before data can be sent?', ['0', '1', '2', '3'], 1, 'SYN, SYN-ACK, ACK.', 'One round trip, then data can go with the last ACK.')
K.quiz('m', 'Why can HTTP/2 be slower than expected on a lossy mobile network?', ['It sends larger headers', 'All streams share one TCP connection, so one lost packet stalls every stream', 'It needs more DNS lookups', 'It cannot use TLS'], 1, 'In order delivery.', 'TCP head of line blocking. HTTP/3 over QUIC keeps each stream in order separately.')
K.quiz('m', 'How many round trips before the first byte with TCP plus TLS 1.3 on a new connection, counting the request?', ['1', '2', '3', '4'], 2, 'TCP 1, TLS 1, request 1.', 'Two handshake round trips plus one for the request and response.')
K.quiz('m', 'Why must 0-RTT early data be limited to safe requests?', ['It is unencrypted', 'It can be replayed by an attacker who recorded it', 'It is slower', 'It only works over TCP'], 1, 'Recorded and sent again.', 'RFC 8446 warns that early data has no replay protection.')
K.quiz('m', 'What does anycast do?', ['Encrypts traffic', 'Announces the same address from many sites so users reach the nearest one', 'Caches DNS answers', 'Splits a request across servers'], 1, 'Same address, many places.', 'Routing picks the nearest site that announces the address.')
K.quiz('h', 'You will move shop.example to a new IP. Its TTL is 1 day. What should you do first?', ['Change the record now and switch off the old server', 'Lower the TTL a day or more ahead, then move with both addresses serving', 'Raise the TTL', 'Restart every resolver'], 1, 'Caches keep the old answer for up to the old TTL.', 'Lower the TTL well before, run both, then change and wait.')
K.quiz('h', 'In the 4 October 2021 outage, why did Facebook\u2019s DNS disappear from the internet?', ['A DDoS attack', 'The DNS servers withdrew their BGP announcements when they could not reach the data centres', 'An expired certificate', 'A DNS TTL of zero'], 1, 'A safety rule triggered everywhere at once.', 'Meta explains the backbone went down and the DNS servers stopped advertising their routes, as designed.')
K.quiz('h', 'A QUIC load balancer routes only by client IP and port. What breaks?', ['Nothing', 'Connections that migrate to a new network path land on the wrong server', 'TLS stops working', 'DNS caching'], 1, 'Connection ids.', 'QUIC connections survive address changes, so routing must follow the connection id.')
K.quiz('h', 'A service makes 8 calls of 25 ms one after another. If they are independent and run in parallel, about how long does it take?', ['200 ms', '25 ms', '100 ms', '8 ms'], 1, 'Parallel costs the slowest one.', 'max of the eight, about 25 ms, against 8 × 25 = 200 ms in a row.')
K.quiz('x', 'What did HTTP/2 Rapid Reset (CVE-2023-44487) abuse?', ['DNS TTLs', 'Opening and immediately cancelling many streams on one connection', 'Weak TLS ciphers', 'BGP hijacking'], 1, 'Multiplexing made cheap for the attacker.', 'Each cancelled stream still made the server work. Limits on streams and resets per connection are the defence.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The round trip is 80 ms and the server takes 20 ms. What is the time to first byte with TCP plus TLS 1.3, in ms?', '260', 'Two handshake round trips plus the request.', ['Round trips: 2 + 1 = 3.', '3 × 80 = 240 ms.', eq('240 + 20 = 260 ms')], check=260)
K.calc('e', 'Same 80 ms round trip and 20 ms server time with QUIC 0-RTT. What is the time to first byte in ms?', '100', 'Only the request round trip.', ['Handshake round trips: 0.', 'Request and reply: 1 × 80 = 80 ms.', eq('80 + 20 = 100 ms')], check=100)
K.calc('m', 'Light in fibre covers about 200 km per ms. What is the minimum round trip in ms for two cities 6,000 km apart?', '60', 'There and back.', ['Distance there and back: 12,000 km.', '12,000 ÷ 200.', eq('60 ms')], check=60)
K.calc('m', 'Users make 9,000 DNS lookups an hour for one name through one resolver, and the TTL is 300 seconds. At most how many queries per hour reach the authoritative server from that resolver?', '12', 'One query per expiry.', ['An hour has 3,600 seconds.', 'The cached copy expires every 300 s.', eq('3,600 ÷ 300 = 12 queries')], check=12)
K.calc('m', 'A record had a TTL of 3,600 s. You lower it to 60 s. How many minutes must you wait before every cache is sure to hold the short TTL?', '60', 'The old copies live up to the old TTL.', ['A cache may have fetched the old answer just before the change.', 'It keeps it for up to 3,600 s.', eq('3,600 s = 60 minutes')], check=60)
K.calc('h', 'TCP can have one 64 KB window in flight. The round trip is 100 ms. What is the maximum throughput in KB per second?', '640', 'Window ÷ RTT.', ['Throughput ≤ window ÷ RTT.', '64 KB ÷ 0.1 s.', eq('640 KB per second')], check=640)
K.calc('h', 'With 100 ms round trips, how many ms does a returning user save per new connection by moving from TCP plus TLS 1.2 to QUIC 0-RTT?', '300', 'Count handshake round trips.', ['TCP plus TLS 1.2: 3 handshake round trips.', 'QUIC 0-RTT: 0.', eq('3 × 100 = 300 ms saved')], check=300)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('ttfbfn', 'e', 'Time to first byte',
         '<p>Write <code>ttfb(stack, rtt, server_ms)</code>. stack is one of <code>"tls12"</code> (TCP plus TLS 1.2, 3 handshake round trips), <code>"tls13"</code> (2), <code>"quic"</code> (1) or <code>"0rtt"</code> (0). Add one round trip for the request and its reply and add the server time. Return the time to first byte in ms.</p>',
         '''
def ttfb(stack, rtt, server_ms):
    # your code here
    return 0
''', [('ttfb("tls12", 100, 20)', 420), ('ttfb("tls13", 80, 20)', 260), ('ttfb("quic", 50, 0)', 100), ('ttfb("0rtt", 80, 20)', 100)],
         '''
def ttfb(stack, rtt, server_ms):
    handshake = {"tls12": 3, "tls13": 2, "quic": 1, "0rtt": 0}[stack]
    return (handshake + 1) * rtt + server_ms
''', 'A dict maps the stack to its handshake round trips.', '<p>The same formula tells you how much a protocol upgrade is worth to far away users.</p>')
K.assign('resolver', 'm', 'A caching resolver',
         '<p>Write <code>upstream_queries(lookups, ttl)</code>. lookups is a list of <code>(second, name)</code> pairs in time order. The resolver keeps each answer for ttl seconds: a lookup at second t is served from cache if the name was fetched at second f with t &lt; f + ttl. Otherwise it asks the authoritative server and caches the answer from second t. Return how many lookups went upstream.</p>',
         '''
def upstream_queries(lookups, ttl):
    # your code here
    return 0
''', [('upstream_queries([(0, "a"), (1, "a"), (3, "b"), (4, "a"), (6, "a"), (7, "b"), (12, "a")], 5)', 4), ('upstream_queries([(0, "a"), (59, "a"), (60, "a")], 60)', 2), ('upstream_queries([], 30)', 0), ('upstream_queries([(0, "x"), (0, "y"), (0, "x")], 1)', 2)],
         '''
def upstream_queries(lookups, ttl):
    expires = {}
    count = 0
    for t, name in lookups:
        if name in expires and t < expires[name]:
            continue
        expires[name] = t + ttl
        count += 1
    return count
''', 'Keep the second each cached answer expires.', '<p>The same count shows how a TTL trades freshness against load on your DNS provider.</p>')

K.must('Round trips', 'Handshake round trips before the request: TCP plus TLS 1.2 is 3, TLS 1.3 is 2, QUIC 1, 0-RTT 0. TTFB ≈ (handshake + 1) × RTT + server time.')
K.must('Head of line blocking', 'HTTP/2 shares one TCP connection, so one lost packet stalls all streams. HTTP/3 over QUIC stalls only that stream.')
K.must('QUIC changes', 'UDP 443 with a TCP fallback, routing by connection id, 0-RTT only for replay safe requests.')
K.must('DNS TTL', 'Caches keep answers up to the TTL. Lower it at least one old TTL before a move, run both addresses, raise it after.')
K.must('Anycast and BGP', 'Many sites announce one address and users reach the nearest. Withdrawn routes make you vanish, so keep recovery tools independent.')

T = K.topic(
    slug='sd-networking', topic='sd-networking', step=(1, 'How the web works', 'sd-f1', 'Servers, the path of a request, the networking under it and the numbers every design starts from.', 'Beginner'),
    title='Networking that changes designs', short='Networking', badge='1.2', minutes=60,
    lead='Only the networking that moves a design: TCP against UDP, how many round trips TCP, TLS 1.2, TLS 1.3 and QUIC cost, HTTP/2 multiplexing and head of line blocking, what HTTP/3 changes for load balancers and firewalls, DNS records and TTLs for safe migrations, and anycast and BGP with the Facebook outage of 4 October 2021.',
    desc='networking for system design, TCP, UDP, handshake, round trip time, TLS 1.3, 0-RTT, HTTP/2, head of line blocking, HTTP/3, QUIC, connection id, Alt-Svc, DNS TTL, anycast, BGP, Facebook outage 2021, Rapid Reset',
    summary='TCP, TLS 1.3, HTTP/2, HTTP/3 and QUIC, DNS TTLs, anycast and BGP, kept to what changes a design, with a real TLS 1.2 against 1.3 measurement.',
    keywords=['TCP', 'TLS 1.3', 'HTTP/2', 'HTTP/3', 'QUIC', 'DNS TTL', 'anycast', 'BGP'],
    recap='<p>Count round trips, reuse connections, keep a TCP fallback for QUIC, plan TTLs before moves and keep recovery tools off the network they fix.</p>',
    added='2026-12-25')
