# Foundations 1.2: networking that changes designs. Only the parts of the stack that move a design: TCP and UDP,
# handshake round trips, HTTP/1.1 keep alive, HTTP/2 multiplexing and TCP head of line blocking, HTTP/3 over QUIC
# (connection ids, 0-RTT and its replay risk), DNS records and TTLs, anycast and BGP. Checked against RFC 9293 (TCP),
# RFC 8446 (TLS 1.3: 1-RTT full handshake, 0-RTT early data is not protected against replay), RFC 9113 (HTTP/2,
# June 2022), RFC 9000 (QUIC, May 2021), RFC 9114 (HTTP/3, June 2022), RFC 1035 (DNS TTL), Meta's engineering post
# "More details about the October 4 outage" by Santosh Janardhan (5 October 2021: a command meant to assess backbone
# capacity took the backbone down, a bug in the audit tool did not stop it, DNS servers withdrew their BGP
# advertisements when they could not reach the data centres, engineers went onsite, storm drills helped), and Google
# Cloud's post of 10 October 2023 on the HTTP/2 Rapid Reset attack (CVE-2023-44487, peak 398 million requests per
# second). Google's
# companion post on how Rapid Reset works, RFC 6928 (initial window of 10 segments, at most 14,600 bytes), RFC 8470
# (only safe methods in early data, status 425), RFC 7838 (Alt-Svc, ma), RFC 9460 (HTTPS records), RFC 1034 and 2308
# (CNAME rule, negative caching), RFC 8767 (stale answers), the Chromium source (6 connections per host), the QUIC paper
# of SIGCOMM 2017 (CPU 3.5 times and later 2 times TLS over TCP, 4.4 percent of clients blocked, search latency 8.0 and
# 3.6 percent lower, desktop rebuffering 18.0 percent lower), and Corning's data sheet (group index about 1.468, so
# light in fibre covers about 204,000 km per second). The basics of layers, addresses and TCP are taught in cy-networks and in the Linux networking chapter.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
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
# One lost packet. Packets of three files are mixed on the wire: h1 c1 j1 h2 c2 j2 ...
# Packet h1 is lost, and its second copy arrives some moments later. When can each file be read?
delay = 10
wire = ["h1", "c1", "j1", "h2", "c2", "j2", "h3", "c3", "j3"]
arrive = {p: i + 1 for i, p in enumerate(wire)}
arrive["h1"] += delay                               # lost, sent again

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

K.code('calls', r'''
# A checkout page makes six calls. Each needs some milliseconds and the results of other calls.
calls = {                       # name: (ms, calls it needs first)
    "user": (20, []),
    "cart": (30, ["user"]),
    "stock": (40, ["cart"]),
    "prices": (25, ["cart"]),
    "tax": (15, ["prices"]),
    "recommend": (60, ["user"]),
}

done = {}
for name, (ms, needs) in calls.items():
    start = max([done[n] for n in needs], default=0)   # wait for the slowest thing it needs
    done[name] = start + ms
    print(f"{name:10s} starts at {start:3d} ms, ready at {done[name]:3d} ms")
in_a_row = sum(ms for ms, _ in calls.values())
print(f"one after another {in_a_row} ms, as early as possible {max(done.values())} ms")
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
<h3>How a letter really travels</h3>
<p>You write a letter to a friend in another country. You put it in an envelope and write an address on the outside. You drop it in a box. From then on you know nothing. A van takes it to a sorting office, a plane takes it further, and another van brings it to the door. No postal worker opens the envelope, and none of them knows the whole route. Each one only looks at the address and passes the letter one step closer.</p>
<p>Most letters arrive. Some are late, a few are lost, and two letters posted on the same day can arrive in the wrong order. If that matters to you, you do something about it yourself. You number the pages, you ask your friend to confirm each one, and you send a page again if no confirmation comes. If the content is private, you put it in a locked box before it goes into the envelope.</p>
<p>The internet is built in the same way, and each part of the story has a name. The envelope with an address is IP, the Internet Protocol. The habit of numbering pages and asking for confirmation is TCP, the Transmission Control Protocol. A postcard thrown in the box with no numbering and no confirmation is UDP, the User Datagram Protocol. The locked box is TLS, Transport Layer Security. The language in which the letter is written is HTTP, which you met in the last chapter.</p>
<p>The comparison stops being true in one place. A lost letter is a rare accident. Lost data on the internet is normal life. When a road on the network gets full, the machines along it simply throw some of the data away. That is not a fault. It is how the network says that it is busy, and the layers above are built to expect it.</p>
<h3>Why nobody built one perfect network</h3>
<p>It would seem easier to build a network that never loses anything, so that no program has to worry. The old telephone network worked a little like that. When you made a call, a path was reserved for you from end to end, and it stayed yours even when both people were silent. This gives steady quality, and it wastes most of the wire, because people and computers are silent most of the time.</p>
<p>The internet took the other road. It cuts everything into small pieces called packets, and every packet finds its own way, sharing the wires with the packets of everybody else. On most networks a packet carries at most about 1,500 bytes. After the addresses and page numbers are written on it, about 1,460 bytes are left for your data. So a photo of 1 MB, which is one million bytes, becomes 1,000,000 ÷ 1,460, or about 685 packets.</p>
<p>Now imagine that the network loses one packet in every hundred, as a weak mobile signal may do. About seven of the 685 packets never arrive. If nobody noticed, your photo would have seven holes in it. So we need somebody who counts the packets, notices the holes and asks for the missing pieces again. The network itself does not do this. It would have to remember every packet of every person. The two computers at the ends do it, because only they know which letter the pages belong to. This decision is the root of everything in this chapter: the middle of the network stays simple, and the ends do the clever work.</p>
<h3>Building the layers one at a time</h3>
<p>We start with IP. It gives every machine an address, and it promises only to try. A packet may be lost, may arrive twice, may arrive late, or may arrive before one that was sent earlier. That is already useful, but it is painful to write a shop on top of it.</p>
<p>So the next layer repairs the damage. TCP runs inside the operating system of both computers. It numbers the bytes, so the receiver can put them back in order. The receiver confirms what it has, and this confirmation is called an acknowledgement, or ACK. If the sender waits too long without an ACK, it sends the data again. To the program above, a TCP connection looks like a clean pipe. Bytes go in at one end and come out at the other end, complete and in the same order. The price is that both sides must first agree to begin, and that a missing piece holds up everything behind it. We will meet both of these costs again.</p>
<p>But now think of a video call. A piece of sound that was lost half a second ago is worthless. Nobody wants to hear it late, and nobody wants the whole call to freeze while it is fetched again. For such a program the repairs of TCP are harmful. That is why UDP exists. UDP adds almost nothing to IP except the port number, so that the packet finds the right program. It has no opening conversation, no order and no second try. The program decides for itself what to do about a loss.</p>
<p>So far anybody who can watch the wire can read everything. That is why TLS sits on top. It proves who the server is and scrambles the content. At the very top is HTTP, the language of requests and answers. Each layer uses the one below it and does not care how that one works. This is why the same website runs over a cable, over Wi-Fi and over a mobile phone without changing a line of code.</p>
<h3>One small request, wrapped layer by layer</h3>
<p>Follow the text <code>GET /menu</code> on its way down. HTTP writes it out with a few headers, perhaps 200 bytes. TLS scrambles these 200 bytes and adds a small label. TCP puts a number on them, for example byte 1 to byte 220, and writes the port of the server, 443. IP writes the two addresses on the outside. Then the packet leaves.</p>
<p>At the other end the same steps happen in reverse. IP sees that the packet is for this machine. TCP looks at the port and at the number, puts the bytes in their place and sends an ACK. TLS unlocks them. The web server reads <code>GET /menu</code>, as if it had been sitting next to you. Every layer took off exactly the wrapping that its partner had put on.</p>
<p>The table lists the layers once more, with the one thing about each that a designer must not forget.</p>
{table(['Layer', 'What it does', 'What a designer must remember'], [
    ['IP', 'Moves packets between addresses, best effort, no promises', 'Packets can be lost, duplicated, reordered or delayed. Everything above deals with it'],
    ['TCP', 'A reliable, ordered byte stream between two ends', 'One round trip to open, and one lost packet holds up everything behind it'],
    ['UDP', 'Single packets with no order and no second try', 'No opening conversation. QUIC, DNS and video calls build what they need on top'],
    ['TLS', 'Encrypts and proves the identity of the server with a certificate', 'One more round trip for a new TLS 1.3 connection, and certificates expire'],
    ['HTTP', 'Requests and responses: methods, paths, headers, status codes', 'Version 1.1, 2 or 3 changes how many requests can share one connection']])}
{versus('TCP or UDP', ['', 'TCP', 'UDP'], [
    ['Before the first data', 'A handshake, one round trip', 'Nothing, it sends at once'],
    ['Order and loss', 'In order, lost data is sent again', 'No order, and a loss is the problem of the program'],
    ['Used by', 'HTTP/1.1 and HTTP/2, databases, SSH', 'DNS, QUIC and HTTP/3, games, voice and video'],
    ['For a load balancer', 'It can follow the connection from its start to its end', 'There is no connection to follow, so the program must put its own label on packets']],
    'Choose TCP when every byte matters. Choose UDP when a late answer is as bad as no answer.')}
<p>To choose between the two, ask what your program would do with a piece of data that arrives two seconds late. A bank transfer or a web page still needs it, so TCP is right. A voice call or the position of a player in a game would throw it away, because a newer value has already come, so UDP is right. If you are not sure, choose TCP. Most programs that start with UDP end up writing their own poor copy of TCP.</p>
<h3>The one limit that no protocol can beat</h3>
<p>Signals in a glass fibre travel at about two thirds of the speed of light in empty space, because glass slows light down. That is about 200,000 km in a second, or 200 km in a millisecond. It sounds endless, but the planet is large.</p>
<p>London and New York are about 5,570 km apart. A question and its answer must cover that distance twice, which is 11,140 km. At 200 km per millisecond this takes about 56 ms. That is the best that is physically possible, with a perfectly straight cable and computers that need no time at all. Real cables bend around coasts and pass through many machines, so real round trips are longer. If a user in New York makes six round trips to a server in London before the page appears, at least 334 ms have passed, and no programmer in the world can remove them. There are only two cures. Make fewer trips, or move the server closer. Almost everything in the rest of this chapter is one of these two.</p>
{note('Distance sets a floor on delay: roughly 1 ms for every 100 km between you and the server, there and back. No faster computer changes it. Fewer trips or a closer server does.', 'tip')}
<h3>A fast line is not a near line</h3>
<p>People often say that a slow site needs a faster internet connection. Speed in megabits says how much data can flow in one second. It says nothing about how long the first byte takes to arrive. Think of a lorry full of hard disks. It moves an enormous amount of data in a day, and you would still not want to use it for a phone call. How much fits through is called bandwidth. How long one piece takes is called latency. A web page that needs ten small answers one after another suffers from latency, and buying more bandwidth does not help it at all. A film download is the opposite case.</p>
<p>The lesson in short: the network only promises to try, the two ends repair what is lost, and distance can be avoided but never defeated.</p>
{see('cyber-security', 'cy-networks', 'Networks for security', 'Layers, addresses, subnets, TCP flags and DNS from the ground up.')}
{see('linux', 'networking', 'Networking on Linux', 'Addresses, routes, DNS and sockets with ip, ss and dig on a real system.')}
''', kw=['network stack', 'IP', 'TCP', 'UDP', 'TLS', 'HTTP', 'packet', 'speed of light', 'packet loss', 'latency', 'bandwidth'])

K.lesson('handshake', 'Handshakes cost round trips', f'''
<h3>Talking to someone on the moon</h3>
<p>Imagine a phone line to a friend who works on the moon. Your voice needs more than a second to get there, and the reply needs as long to come back. You say hello and wait. After a while you hear hello. Since anybody could be on the line, you agree on a secret word and wait again. Only then do you ask your question, and you wait a third time. The question took two seconds to say. The call took far longer, and almost all of it was silence.</p>
<p>On a call to your neighbour the same hellos would pass without your noticing them. The politeness did not become longer. The distance did. TCP and TLS are exactly these polite openings. On your own laptop they take no time you could feel. Between Sydney and Virginia they are most of what the user waits for.</p>
<p>In this picture you are the browser, your friend is the server, the first hello is TCP, the secret word is TLS, and the question is the HTTP request. The difference from a phone call is that computers never forget the politeness and never get bored. They will pay for a full opening a thousand times a day if you let them.</p>
<h3>Why the two sides cannot simply start</h3>
<p>You could ask why the browser does not send its request straight away. For TCP, the reason is the numbering. Each side starts counting its bytes from a number of its own, and the other side must know this number before it can put anything in order. The official description of TCP gives a second reason. A packet that wandered around the network for a long time could arrive late and look like a new hello. The three messages of the handshake, called SYN, SYN-ACK and ACK, let both sides check that the hello is fresh.</p>
<p>For TLS, the reason is trust. The two sides need a secret key that nobody else knows, and they have to agree on it over a line that anybody may be watching. There is mathematics that makes this possible, as long as each side sends the other one a public piece. That exchange needs at least one message in each direction. The server must also show its certificate, so the browser knows that it is talking to the real shop.</p>
<h3>How one round trip was removed in 2018</h3>
<p>TLS 1.2, the older version, needs two round trips. In the first one the browser says which kinds of mathematics it knows, and the server picks one. Only then does the browser know what kind of public piece to send, so the pieces travel in a second round trip.</p>
<p>The authors of TLS 1.3, which was published in August 2018, looked at this and saw that the browser can nearly always guess. There are few good methods left, and nearly every server knows the common ones. So in TLS 1.3 the browser sends its public piece in the very first message, together with the list. If the guess is right, the server has all it needs, and one round trip is enough. A wrong guess costs an extra trip, and that is rare. No computer became faster. Two questions were simply asked in one breath.</p>
<p>Now the same thought can be used again. TCP and TLS are two separate openings, one after the other, because they were invented by different people at different times. If one protocol did both jobs, both hellos could travel together. That is what QUIC does, the new transport under HTTP/3, and a new connection needs one round trip in total. A browser that has spoken to the server before can even keep a key from last time and send its request in the very first packet. This is called 0-RTT, zero round trips, and it has a danger that we will come to.</p>
<h3>Send the messages yourself</h3>
<p>In the animation, every Step sends one message between the client and the server. Choose the oldest combination first, TCP with TLS 1.2, and count how many times a message has gone across and come back before the word GET appears. Then choose the newer ones from the list and count again.</p>
{viz('sdhandshake')}
<p>In the first run six messages passed before the request left, which is three complete round trips. The request and its answer made the fourth. With TLS 1.3 one pair of messages was gone, with QUIC another pair was gone, and with 0-RTT the request sat inside the first message. The server did the same work every time. Only the number of polite silences changed.</p>
<h3>The sum for a user far away</h3>
<p>Take a round trip of 100 ms and a server that needs 20 ms to prepare its answer. With TLS 1.2 the opening costs 1 trip for TCP and 2 for TLS, which is 3 × 100 = 300 ms. The request and its answer cost one more trip, 100 ms, and the server works for 20 ms. The first byte arrives after 420 ms. With TLS 1.3 one trip disappears, and we get 2 × 100 + 100 + 20 = 320 ms. With QUIC it is 100 + 100 + 20 = 220 ms. With 0-RTT only 100 + 20 = 120 ms are left.</p>
<p>The time until the first byte of the answer arrives has a name, time to first byte, written TTFB. The next program computes it for the four combinations, so you can try the distance of your own users.</p>
{run('ttfb')}
<p>The four lines show the four sums we just did, 420, 320, 220 and 120 ms. Now change rtt to 10, which is a server in the same region. The results become 60, 50, 40 and 30 ms, and nobody would notice the difference. Change it to 200, and they become 820, 620, 420 and 220 ms. The oldest and the newest are now 600 ms apart, which everybody notices. So the value of a better protocol depends on how far away your users are. For a company tool used in one building it is worth nothing. For a shop with customers on every continent it is worth more than any tuning of the code.</p>
{fx('Time to first byte', '<p>TTFB ≈ (handshake round trips + 1) × RTT + server time. TCP plus TLS 1.2 is 3 handshake round trips, TCP plus TLS 1.3 is 2, QUIC is 1, and QUIC with 0-RTT is 0.</p>', key=True)}
<h3>Measuring it on a line that is really slow</h3>
<p>A formula can be wrong, so we measure it too. The next program starts a real TLS server on one machine. Between the client and the server it places a relay, a small program that holds every piece of data for 25 ms before it passes it on. In both directions together that is 50 ms, so the client feels as if the server were in another country. The same client then connects twice, once with TLS 1.2 and once with TLS 1.3. If our story is right, the first handshake should take about 100 ms and the second about 50.</p>
{real('tls_versions', TLS_PROG, {11: 'The relay listens on PORT and passes bytes to the TLS server on PORT + 1.', 12: 'Each direction adds 25 ms, so one round trip costs 50 ms.', 17: 'A throwaway certificate for localhost, made with the openssl command.', 22: 'The server side: an SSL context with the certificate and key.', 41: 'Each chunk is stamped with the moment it may be delivered, 25 ms later, like a long cable.', 75: 'The client caps the TLS version to compare the two.', 78: 'wrap_socket performs the whole TLS handshake. Its time is the handshake cost.', 80: 'The request and the reply take one more round trip in both versions.'},
       why='It opens real sockets, runs a real TLS server and needs the openssl command.', needs=('http',))}
<p>The first line confirms that one trip through the relay costs 50 ms. The TLS 1.2 handshake took a little more than 100 ms, about 2.1 round trips, and the TLS 1.3 handshake took a little more than 50 ms, about 1.1. The extra tenth is the time both sides spend on the mathematics of the keys. The request itself took the same 51 ms in both cases, because the version of TLS changes only the opening. The last word on each line is the name of the encryption method the two sides agreed on. You do not see the cost of TCP here, because the program starts its clock after TCP is already open. If you set ONE_WAY to 0.1 and run it again, expect about 400 ms against 200 ms.</p>
<h3>What a new connection costs even after the handshake</h3>
<p>There is a second, quieter cost. TCP does not know how much the road can carry, so a new connection starts carefully. It sends a small amount, waits for the ACKs, and then roughly doubles the amount with every round trip. This is called slow start. The official starting amount is ten packets, at most 14,600 bytes.</p>
<p>Say the answer is a page of 100 KB. The first trip brings 14.6 KB, the second 29.2 and the third 58.4, together 102.2 KB. So the page needs three round trips although the line may be able to carry it in one. On a connection that has already been used, the careful start is over and the same page can come in a single trip. This is why keeping connections open helps twice. You skip the handshake, and you skip the shy beginning.</p>
<h3>The ways to save trips, and what each one costs</h3>
<p>The simplest and strongest way is to keep a connection open and use it again. You pay the opening once and send a hundred requests through it. The price is memory, since both machines must remember every open connection, even the silent ones. There is also a trap that hits real systems. A server closes connections that were silent for some time. If the client sends a request at the very moment the server is closing, the request is lost and the user sees an error. The usual cure is to let the client side give up an idle connection a little earlier than the server would.</p>
<p>The next way is to use newer protocols, which needs no change in your code, only in the settings of the server. Then you can let the opening happen close to the user. A company with machines in many cities can do the TCP and TLS handshakes in the city of the user, over a few milliseconds, and then pass the request along a connection to the main data centre that is already open. This is one of the main reasons why companies use a CDN, which has a chapter of its own.</p>
<p>The last way is 0-RTT, and it deserves care. Because the request travels in the first packet, the server has had no chance to add anything fresh of its own. An attacker who records that packet can send it again, and the server cannot tell the copy from the original. If the packet says show me the home page, no harm is done. If it says pay 500 rupees, the harm is obvious. The rule written for HTTP is therefore strict. A client may put only safe requests into this early data, such as a GET. A server that does not want to take the risk can answer with status 425, Too Early, and the client asks again in the normal way.</p>
{table(['Way to save round trips', 'What it saves', 'Price'], [
    ['Keep connections open and reuse them', 'Every handshake after the first, and slow start', 'Idle connections use memory on both sides and on every load balancer'],
    ['TLS 1.3 instead of 1.2', 'One round trip per new connection', 'Very old clients may still need 1.2'],
    ['HTTP/3 over QUIC', 'TCP and TLS in one round trip', 'UDP must be allowed through firewalls, and servers use more CPU'],
    ['0-RTT for returning visitors', 'All handshake round trips', 'The request can be replayed, so only for safe requests'],
    ['Finish TLS near the user, at a CDN', 'The handshake runs over a short distance', 'The CDN can read the traffic, so you must trust it']])}
<p>Work through the table from the top. Reuse costs little and helps everybody, so start there. Turn on TLS 1.3 next, since it is only a setting. Move the opening closer to users when many of them are far away. Leave 0-RTT for last, and only for pages that change nothing.</p>
{note('Data sent with 0-RTT can be recorded and sent again by an attacker. Allow it only for requests that change nothing.', 'warn')}
<h3>It is not the encryption that is slow</h3>
<p>An old belief says that https makes a site slow because encryption is heavy work. Look at the measurement again. The mathematics took a few milliseconds, and the waiting took 50 to 100. Turning encryption off would give away the safety of your users to save the small part. Reusing the connection saves the large part and keeps the safety.</p>
<p>To keep: every new connection begins with silence that grows with distance, so open few, keep them, and open them close to the user.</p>
{see('cyber-security', 'cy-tls', 'TLS from the inside', 'Certificates, key exchange and cipher suites, the security side of the handshake.')}
''', kw=['handshake', 'round trip', 'RTT', 'TLS 1.2', 'TLS 1.3', '0-RTT', 'time to first byte', 'slow start', 'keep alive', '425 Too Early'])

K.lesson('versions', 'HTTP/1.1, HTTP/2 and head of line blocking', f'''
<h3>A shop with one checkout</h3>
<p>Picture a small shop with a single checkout. One customer has a full trolley, and three people with one bottle of milk each stand behind. The milk people need ten seconds each, but they wait six minutes, because the trolley is in front. The cashier is not slow. The order of the line is the problem. Engineers call this head of line blocking: the first thing in the line holds up all the others.</p>
<p>The shop has two ways out. It can open more checkouts, so that one trolley blocks only one line. Or it can teach the cashier to take one item from each customer in turn, so that the milk is finished quickly while the trolley is still being scanned. The web tried the first way, then the second. Then it discovered a second line, hidden in the back room, that had been there all the time.</p>
<p>In this picture a checkout is a connection, a customer is a request for one file, and the items are the pieces of the answer. The comparison fails on one point. In a shop the customers take their things and go. On the network every item must also travel over a road where it can get lost, and that will matter a lot.</p>
<h3>What a page asks for</h3>
<p>A normal page is not one file. The browser first receives the HTML, and the HTML mentions style files, scripts and pictures. Say there are 30 of them. With HTTP/1.1, one connection carries one request at a time. The browser asks, waits for the whole answer, and only then asks for the next file.</p>
<p>With a round trip of 100 ms, 30 files one after another take 30 × 100 = 3,000 ms, even if the server answers in no time and the files are tiny. Three seconds of waiting, and the line was silent for almost all of it.</p>
<p>HTTP/1.1 did have an idea against this. It was called pipelining, and it allowed the browser to send several requests without waiting. But the answers had to come back in the same order as the requests. If the first answer was slow, the ready ones stood behind it, like the milk behind the trolley. In practice browsers do not use it.</p>
<p>So browsers opened more checkouts. Chrome opens up to six connections to the same site. Thirty files over six connections make five rounds, and 5 × 100 = 500 ms. That is much better, but every connection needs its own handshake, its own shy start and its own memory on the server. Developers also began to glue many small files into one large file to save requests, which made caching worse, because one changed line meant downloading everything again.</p>
<h3>Many conversations in one connection</h3>
<p>HTTP/2 took the other way out. It keeps one connection and cuts every request and every answer into small pieces called frames. Each frame carries a number that says which conversation it belongs to. One such conversation is called a stream. Now pieces of 30 answers can be mixed on the same connection, and the browser sorts them by their numbers. This is called multiplexing.</p>
<p>All 30 requests can leave at once, so the waiting shrinks to about one round trip, 100 ms in place of 500 or 3,000. HTTP/2 also stops repeating itself. In HTTP/1.1 every request carries the same long headers again and again. HTTP/2 remembers the headers it has already sent and mentions them with a short number. This method is called HPACK.</p>
<p>It seems that the line is gone. It is not. All these streams travel inside one TCP connection, and TCP knows nothing about streams. It sees one long row of bytes, and it has promised to deliver them in order. So if one packet is lost, TCP keeps everything that came after it in a waiting room until the lost packet has been sent again. The later packets may belong to other files and may be complete. The browser is not even told that they have arrived. The line has moved from the shop to the back room.</p>
<h3>Lose one packet and watch who waits</h3>
<p>The animation sends three files, an HTML page, a style file and a script, in nine packets. Packet number 1, which belongs to the HTML, gets lost and comes again later. Play it with HTTP/2 and watch the style file and the script. All their packets are there, and yet they are not ready. Then change the protocol to HTTP/3 and play the same loss.</p>
{viz('sdhol')}
<p>With HTTP/2, all three files became ready at the same late moment. Two of them had lost nothing. They paid for the loss of a neighbour. With HTTP/3 only the HTML waited, because there each stream keeps its own order. The number of lost packets was the same. The difference is only in who was allowed to go on.</p>
<h3>The same loss, traced by hand</h3>
<p>Write the nine packets in the order in which they are sent: h1 c1 j1 h2 c2 j2 h3 c3 j3. The letter is the file, HTML, CSS or JS. One packet arrives in each moment, so h1 should arrive in moment 1 and j3 in moment 9. But h1 is lost, and its second copy arrives ten moments later, in moment 11.</p>
<p>First take TCP. The program can read a packet only when every earlier packet is there. Everything is behind h1, so nothing at all can be read before moment 11. At that moment the gap closes, and all nine packets are handed over together. HTML, CSS and JS are all ready at 11.</p>
<p>Now let every file have its own order. The last packet of CSS is c3, which arrives in moment 8, and nothing is missing in CSS, so it is ready at 8. The last one of JS is j3, so JS is ready at 9. The HTML is missing h1 and is ready at 11. The program does the same count.</p>
{run('hol')}
<p>The output has one line for each file. In the HTTP/2 column every file says 11, and in the HTTP/3 column the numbers are 11, 8 and 9, exactly as in our count. Now change the delay from 10 to 4 and run it again. The second copy of h1 arrives in moment 5, before the other packets have finished arriving anyway. The two columns are now the same. So a loss hurts only when the repair takes longer than the rest of the transfer. The repair takes at least a round trip. That is why this problem is large for far users and for poor mobile networks, and hardly visible in an office with a good cable.</p>
<h3>Why six lines can beat one</h3>
<p>This explains a fact that surprises many people. On a very bad network, HTTP/2 can be slower than the old HTTP/1.1. The browser has six separate TCP connections in the old version. A lost packet stops one of them, and the other five go on. With HTTP/2 all files share one connection, so a single loss stops the whole page. Putting everything in one basket is efficient until the basket falls.</p>
{versus('Three HTTP versions', ['', 'HTTP/1.1', 'HTTP/2', 'HTTP/3'], [
    ['Runs on', 'TCP', 'TCP', 'QUIC over UDP'],
    ['Requests at once on one connection', 'One in practice', 'Many streams', 'Many streams, each with its own order'],
    ['Headers', 'Plain text, repeated on every request', 'Compressed with HPACK', 'Compressed with QPACK'],
    ['One lost packet stops', 'The one file on that connection', 'Every stream on the connection', 'Only the stream it belongs to'],
    ['Current standard', 'RFC 9112 (June 2022)', 'RFC 9113 (June 2022), first RFC 7540 in 2015', 'RFC 9114 (June 2022)']],
    'HTTP/2 is the good default. HTTP/3 pays off for users who are far away or on weak networks.')}
<p>To choose, look at your users and not at the version number. Between your own servers in one building, losses are rare and the distance is nothing, so HTTP/2 is a fine choice, and gRPC uses it. For a public site, offer HTTP/2 and HTTP/3 together and let the browser pick. For a tiny internal page with three files, HTTP/1.1 is still perfectly good.</p>
<h3>When a strength becomes an attack</h3>
<p>Multiplexing means that one connection can ask for a great many things very cheaply. In August 2023 attackers found out how to abuse that. HTTP/2 lets a server limit how many streams may be open at the same time, and it also lets a client cancel a stream with a small message called a reset. The attackers opened a stream and cancelled it at once, again and again. A cancelled stream no longer counts as open, so the limit was never reached. But the server had already begun to work on each request before the cancellation came.</p>
<p>Look at the two sides of that bargain. The attacker pays for a few bytes. The server pays for reading the request, unpacking the headers and perhaps asking another server. When asking is cheap and answering is expensive, somebody will ask a lot.</p>
{story('HTTP/2 Rapid Reset, the largest DDoS Google had seen', 'Attacks from August 2023, published on 10 October 2023', '<p>A DDoS, a distributed denial of service attack, tries to make a site unusable by flooding it with traffic from many machines. Google Cloud reported a peak of 398 million requests per second, against 46 million in the largest attack of the year before. The attack lasted about two minutes and used the open and cancel trick described above. The weakness was given the number CVE-2023-44487, and makers of web servers and proxies released fixes together. Google advises closing the whole connection when it shows this behaviour, for example when a connection has made more than 100 requests and more than half of them were cancelled.</p>', 'https://cloud.google.com/blog/products/identity-security/google-cloud-mitigated-largest-ddos-attack-peaking-above-398-million-rps')}
<p>The lesson for a designer is wider than HTTP. Whenever a client can start work and walk away without paying, count how often it does so, and put a limit on the attempts and not only on the work that is open right now.</p>
{field('HTTP versions', [
    ['A page loads dozens of small files over HTTP/1.1 and is slow', 'Turn on HTTP/2 so they share one connection, and stop gluing files together only to save requests'],
    ['Mobile users on poor networks see the page freeze', 'Offer HTTP/3 and compare real user timings by network type before and after'],
    ['Internal services open a new connection for every call', 'Use a client that keeps connections open, or gRPC, which sends many calls over one connection'],
    ['A load balancer is flooded with cancelled streams', 'Install the fixed version, limit streams and resets per connection, and close connections that misbehave']])}
<p>To remember: HTTP/2 removed the line between requests and left the line between packets. HTTP/3 removed that one too, by leaving TCP behind.</p>
{see('javascript', 'js-http-node', 'HTTP in Node.js', 'Making and serving HTTP requests in JavaScript, the client side of keep alive and pooling.')}
''', kw=['HTTP/1.1', 'HTTP/2', 'multiplexing', 'stream', 'head of line blocking', 'HPACK', 'Rapid Reset', 'CVE-2023-44487', 'pipelining'])

K.lesson('quic', 'HTTP/3 and QUIC: what changes for the design', f'''
<h3>The call that ends when you leave the house</h3>
<p>You are at home on Wi-Fi and a large file is coming down to your phone. You put on your shoes and walk out of the door. The Wi-Fi gets weak and the phone switches to the mobile network. To you, nothing has changed. It is the same phone, the same app and the same file. Yet the download stops and starts again from a new connection.</p>
<p>Think of a hotel where the reception knows you only by the number of your room. You move to another room on a higher floor, and when you call down for the dinner you ordered, nobody knows you. The hotel would have done better to give you a booking number. Then it would not matter which room you call from.</p>
<p>TCP is the hotel with room numbers. It recognises a connection by four values: your address, your port, the address of the server and the port of the server. When your phone changes network it gets a new address, one of the four values changes, and the old connection means nothing any more. QUIC is the hotel with booking numbers. Each connection gets an identifier of its own, called a connection id, and it stays the same when the address changes.</p>
<p>One part of the picture is too simple. In a hotel the guest has one booking number for the whole stay. QUIC lets both sides prepare several ids for the same connection and change between them, so that somebody who watches the network cannot easily follow a person from one place to the next.</p>
<h3>Why TCP itself was not repaired</h3>
<p>By now you have seen three weaknesses of TCP. Its handshake is separate from the one of TLS. Its single order holds up all the streams. And it forgets you when your address changes. The natural question is why nobody improved TCP.</p>
<p>TCP lives inside the operating system. To change it, billions of phones, laptops and servers would need an update of their system, and some of them never get one. It is worse in between. The network is full of boxes that look into TCP packets, such as firewalls and home routers. Many of them drop a packet that looks unusual. A new kind of TCP would work in the laboratory and fail in half of the cafés.</p>
<p>So the designers went around the problem. They took UDP, which every network already knows and which promises nothing, and built a new transport on top of it. The new transport lives inside the browser and inside the web server, as normal program code. It can be improved with every browser update. This transport is QUIC. It became a standard as RFC 9000 in May 2021. HTTP/3, published in June 2022, is HTTP spoken over QUIC.</p>
<h3>What QUIC puts together</h3>
<p>UDP has no order and no second try, so QUIC brings its own. It numbers packets, confirms them and sends lost data again, as TCP does. But it knows about streams, so the order is kept inside each stream and not across all of them. That solves the problem of the last lesson.</p>
<p>It contains TLS 1.3 from the start. There is no QUIC without encryption. The opening of the transport and the opening of the encryption share the same messages, which is why a new connection costs one round trip. Even most of the control information is encrypted. This has a deeper purpose. Boxes in the middle cannot depend on what they cannot read, so they cannot freeze the protocol again.</p>
<p>And it has the connection id. When your phone moves to a new network, it goes on sending with the same connection, from the new address. The server recognises it and the download continues.</p>
<h3>A phone changes network, step by step</h3>
<p>Let the phone have the address 198.51.100.7 at home, and let it download a file of 80 MB. After 50 MB it leaves the house and gets the address 203.0.113.44 from the mobile network. Say a round trip is 60 ms.</p>
<p>With TCP and TLS 1.3 the old connection is dead, but nobody says so. The phone usually notices only after some seconds of silence. Then it opens a new connection, which costs 60 ms for TCP and 60 ms for TLS. Then the app must ask again, and if it was written carefully it asks only for the last 30 MB. A careless app starts from zero.</p>
<p>With QUIC the phone sends its next packet from the new address with a connection id that the server knows. The server continues with byte 50 million and one. There is no new handshake and no lost work. The user sees a short dip in speed.</p>
<h3>How a browser finds out that it may use HTTP/3</h3>
<p>The address bar says https and nothing about versions, so the browser has to discover it. On the first visit it does not know, and it uses TCP to be safe. The answer of the server carries a header named Alt-Svc, short for alternative service, which says that the same site can also be reached over HTTP/3 and for how long the browser may remember this. The next connection can then try QUIC.</p>
<p>Newer sites can say it even earlier. A special DNS record of the type HTTPS can carry the same message, so that the browser knows before the first connection. And because some networks block UDP, the browser keeps the TCP way ready. If QUIC gets no answer, the page still loads.</p>
{steps('The discovery, in order', [
    '<b>First visit</b>: the browser connects with HTTP/2 over TCP, because it does not know better yet.',
    '<b>The hint</b>: the response carries a header such as <code>alt-svc: h3=":443"; ma=86400</code>. It means that HTTP/3 is available on UDP port 443, and that this may be remembered for 86,400 seconds, one day.',
    '<b>Or an earlier hint</b>: an HTTPS record in DNS can announce h3 before the first connection.',
    '<b>Next connection</b>: the browser tries QUIC and falls back to TCP if UDP is blocked.'])}
<p>You can watch this from the command line. The first command prints the version that curl used. The second insists on HTTP/3. The third shows the Alt-Svc header. The last two read DNS records, which the next lesson explains.</p>
{cfg('See the versions with curl and dig', CURL3, {2: 'http_version prints 1.1, 2 or 3 for the connection curl used.', 5: 'Only curl builds with HTTP/3 support accept --http3. curl -V lists HTTP3 in its features when it has it.', 8: 'The Alt-Svc header is how a server says it also speaks HTTP/3.', 11: 'dig shows each record with its remaining TTL in seconds.'}, 'bash')}
<p>If the second command complains that the option is unknown or that the feature is missing, nothing is wrong with your network. Your copy of curl was built without HTTP/3. In the browser you can see the same thing in the Network tab. Show the column named Protocol, load a large site twice, and look for h2 on the first load and h3 on the second.</p>
<h3>What your own machines must learn</h3>
<p>For the user QUIC is only faster. For the people who run the servers it changes several things, and this is the part that matters in a design.</p>
<p>Start with the load balancer. It stands in front of, say, ten servers and must send all packets of one connection to the same server, because only that server knows the keys. With TCP it can look at the four values. With QUIC it must not, because the address can change in the middle. If it still does, the phone that left the house will be sent to server 7 while its connection lives on server 3, and server 7 will not understand a word. So the load balancer must read the connection id, and the servers must write into the id a hint about where the connection lives.</p>
<p>Next are the firewalls. Many companies open TCP port 443 and forget UDP port 443. Then every visitor quietly falls back to TCP, and the team wonders why HTTP/3 brings nothing. Tools that watch the network also lose their view, because they can no longer read the packets. The measurements must come from the servers and the browsers themselves.</p>
<p>Last is the cost of computing. The operating system and the network cards have been tuned for TCP for decades, and QUIC does much of that work in normal program code. Google measured this when it introduced the first version of QUIC. At the beginning its servers needed about 3.5 times the processor time of TLS over TCP, and after a lot of tuning about twice as much. Software has improved since that report of 2017, so measure your own case, and do not assume that the change is free.</p>
{table(['QUIC feature', 'What users get', 'What the design must handle'], [
    ['Runs over UDP port 443', 'A new transport that works on most networks', 'Open UDP 443 in firewalls and keep HTTP/2 over TCP as a fallback'],
    ['Connection ids', 'Downloads survive a change of network', 'Load balancers must route by connection id and not only by address and port'],
    ['Transport and TLS 1.3 together', 'One round trip to start, zero to come back', 'Accept only safe requests in 0-RTT'],
    ['Each stream has its own order', 'One loss stops one stream', 'More state to keep for every connection'],
    ['Lives in the program, not in the system', 'Improvements arrive with normal updates', 'More processor time on servers, so measure before and after']])}
<h3>Whether it is worth it</h3>
<p>The same report gives honest numbers for the gain. Google search answers came back 8.0 percent sooner on average for desktop users and 3.6 percent sooner on mobile. Videos on desktop stopped to load 18.0 percent less often. It also says that 4.4 percent of the clients could not use QUIC at all, mostly in company networks. These gains are real, and for a site with millions of users they are large. They are not a miracle. If your page is slow because the database needs two seconds, HTTP/3 will deliver the slow page a tiny bit faster.</p>
<p>A sensible order is this. Turn it on where it costs you nothing, which is usually a switch at your CDN. Compare real users before and after. Leave the connections between your own servers as they are, since they do not change networks and rarely lose packets.</p>
{note('HTTP/3 always needs a second way. Some networks block UDP, so a site that speaks only HTTP/3 would be unreachable for part of its users.', 'exam')}
<h3>UDP does not mean unreliable here</h3>
<p>Many people hear that HTTP/3 uses UDP and conclude that pages may arrive with holes. That would be true if UDP were the last word. QUIC repairs losses on top of it, as carefully as TCP does. UDP is only the envelope that every network agrees to carry. Reliability was never removed. It was moved from the operating system into the program, where it could be built better.</p>
<p>What to keep: QUIC names a connection by an id and not by an address, it keeps each stream in its own order, and it asks load balancers and firewalls to learn something new.</p>
''', kw=['HTTP/3', 'QUIC', 'UDP', 'connection id', 'connection migration', 'Alt-Svc', '0-RTT', 'RFC 9000', 'RFC 9114', 'HTTPS record'])

K.lesson('dns', 'DNS, records and the TTL', f'''
<h3>The phone number on a sticky note</h3>
<p>You want to call a plumber. You ask the phone company for the number, they tell you, and you write it on a sticky note beside the phone. Next month you need the plumber again. You do not ask the phone company. You read the note. It is quick, and it works, until the plumber moves and gets a new number. Your note does not know this. It still shows the old number, and it will show it until you throw it away.</p>
<p>DNS, the Domain Name System, works with sticky notes everywhere. A name such as shop.example must be turned into an address before a browser can connect. The answer is written down by your computer, by the office network and by your internet provider, so the next person does not have to ask again. The phone company in the story is the authoritative server, the one that really knows the answer because the owner of the name put it there. The helper who asks for you and keeps the notes is the resolver.</p>
<p>Real sticky notes have no date on them. DNS answers do, and this is the one big difference. Each answer comes with a number of seconds called the time to live, or TTL. When this time is over, the note must be thrown away and the question asked again.</p>
<h3>Why there cannot be one big phone book</h3>
<p>In the early days of the internet there really was one list. It was a single file with all names, and every computer copied it from one place. This worked while there were some hundreds of machines. With thousands of new names every day, one file would be out of date before it had been copied, and everybody in the world would depend on one machine.</p>
<p>So the list was cut into pieces, and each piece was given to the people it belongs to. The owner of shop.example keeps the names under shop.example. Somebody else keeps the list of who owns what under .example. At the very top are the root servers, which know only who is responsible for each ending, such as .com or .in.</p>
<p>That solves the updates, but a lookup now needs several questions. Suppose nobody has asked for www.shop.example yet. The resolver asks a root server, which says that it does not know, but that the servers for .example are over there. It asks one of those and hears that shop.example has its own servers over there. It asks one of them and finally gets the address. If each question takes 30 ms, the answer needs 90 ms. If that happened for every picture on every page, the web would be unbearable, and the root servers would drown. That is why every step keeps notes. With notes, nearly all lookups are answered by the nearest resolver in a few milliseconds.</p>
<h3>What is written in the book</h3>
<p>One name can have several kinds of entries, called records. An A record holds an IPv4 address, and an AAAA record holds a newer, longer IPv6 address. A CNAME record holds no address at all. It says that this name is only another name for that one, so please look there. An MX record says where email for the name should go. An NS record says which servers are the authoritative ones. A TXT record holds free text, often used to prove that you own the name.</p>
<p>Here is a part of the file that the owner of shop.example might keep. Such a file is called a zone. Read each line as name, TTL in seconds, the letters IN for internet, the type, and the value.</p>
{cfg('Part of a small zone file', ZONE, {1: 'The default TTL for records that do not set their own: 3,600 seconds, one hour.', 2: 'A record: the IPv4 address of the name.', 3: 'AAAA record: the IPv6 address.', 4: 'CNAME: www is another name for shop.example. Its TTL is five minutes so it can move quickly.', 5: 'Images point at a CDN. A TTL of 60 seconds lets the CDN shift traffic fast.', 7: 'NS: which servers are authoritative. Long TTLs are normal here.'}, 'dns')}
<p>Look at the TTL column, because the owner made a decision in every line. The addresses may be remembered for an hour. The name for the images may be remembered for only one minute, because the CDN wants to be able to move visitors quickly. The names of the DNS servers may be remembered for a whole day, since they almost never change. There is also a rule that catches many people. A name that has a CNAME may not have any other record. So the bare name shop.example, which needs MX and NS records, cannot be a CNAME. DNS providers offer their own special records to get around this.</p>
<h3>Moving house while people hold old notes</h3>
<p>Now to the situation where the TTL decides whether customers see an error. At minute 0 you change the address of your site and switch off the old server at once. Five resolvers in the world had asked for the old address shortly before, at different moments. In the animation, watch how long each of them keeps sending people to a server that no longer exists.</p>
{viz('sddnsttl')}
<p>With a TTL of 60 minutes, one resolver had asked just six minutes before the change, so its note was good for another 54 minutes. During all that time its users got errors, although you had done your work correctly and your own computer showed the new site. The resolvers did nothing wrong either. You had told them, with the TTL, that the answer would be good for an hour. When you tick the box that lowers the TTL the day before, the same move is over in about a minute.</p>
<h3>A resolver at work, minute by minute</h3>
<p>Let one resolver use a TTL of 5 minutes and watch seven lookups. At minute 0 someone asks for shop.example. There is no note, so the resolver asks the authoritative server and writes a note that is good until minute 5. At minute 1 the note is still good. At minute 3 someone asks for img.example, a different name with no note, so the resolver asks and keeps that one until minute 8. At minute 4 the first note is used again. At minute 6 it has expired, so the resolver asks and the new note is good until minute 11. At minute 7 the image note is still good. At minute 12 the shop note has expired again.</p>
<p>That makes four questions to the authoritative server, at minutes 0, 3, 6 and 12, and three answers from the notes.</p>
{run('dnscache')}
<p>The program prints the same seven lines, and the last one says that 4 of 7 lookups left the resolver. Now change ttl to 60 and run it again. Only two lookups leave the resolver, one for each name. Change it to 1, and all seven leave. This is the whole bargain in one number. A long TTL makes lookups quick and rare. A short TTL makes changes quick, and you pay with more questions.</p>
<h3>How to choose the number</h3>
<p>Think about the day when you will need to change the record in a hurry, and ask how long you could bear the wrong answer. For the front door of a shop, perhaps five minutes. For a record that has to jump to a healthy place when something breaks, one minute or less. For the list of your DNS servers, a day is fine, because you will plan that change weeks ahead.</p>
<p>Very short values bring less than they promise. Some programs keep an answer for as long as they run, whatever you allowed, and since 2020 a standard, RFC 8767, even permits a resolver to use an expired note for a while when it cannot reach the authoritative server. An old answer is often better than none. So treat the TTL as a strong wish and not as a guarantee.</p>
{table(['TTL', 'Good for', 'Cost'], [
    ['30 to 60 seconds', 'Records behind an automatic failover, or a CDN that moves traffic', 'Many more queries, and some programs keep answers longer anyway'],
    ['5 minutes', 'Most front door records', 'A change takes up to five minutes to reach everyone'],
    ['1 hour to 1 day', 'Records that almost never change, such as NS and MX', 'A mistake stays in the notes of the world for that long']])}
<h3>The safe way to move</h3>
<p>A careful team begins days before the move. First it lowers the TTL. This alone does nothing at once, because notes with the old long TTL are still out there. So the team waits until the old TTL has passed, and only then can it be sure that every note in the world is short. After that the move itself is quick, and going back is quick too, if something is wrong.</p>
{steps('Moving a service to a new address without errors', [
    '<b>Days before</b>: lower the TTL of the record, for example from 1 hour to 60 seconds. Wait at least one old TTL, so every note is a short one.',
    '<b>Move</b>: start the new address next to the old one, check it, then change the record.',
    '<b>Wait</b>: keep the old address running until its traffic has really stopped. Look at its request count and do not trust the clock alone.',
    '<b>After</b>: switch the old one off and raise the TTL again.'])}
<h3>How DNS hurts in production</h3>
<p>The most common accident is the mistake with a long life. Someone types a wrong address into a record with a TTL of one day. The error is found and corrected after five minutes, and a part of the world sees the wrong address until tomorrow. Nothing you do on your side can remove the notes from other people's resolvers.</p>
<p>A quieter one is the remembered no. If somebody asks for a name before you have created it, the resolver learns that the name does not exist, and it remembers that as well. How long is decided by a value in the zone. So create the record first and share the link afterwards.</p>
<p>And DNS steers only new connections. A program that already has an open connection does not look the name up again. After you change the record, busy clients with long connections may stay on the old server for hours. DNS is good for coarse steering, such as sending a country to another region. For fine control you need a real load balancer, which has the next chapters to itself.</p>
{note('Before every DNS change, look at the TTL that is live right now, not at the one you are about to set. The old one decides how long you must wait.', 'warn')}
<h3>Changes do not spread through the internet</h3>
<p>You will often read that a DNS change needs up to 48 hours to spread. This gives a wrong picture, as if the news were slowly travelling from server to server. Nothing travels. Your authoritative server has the new answer at once and gives it to everyone who asks. The delay comes only from old notes that have not expired. That is good news, because it means the delay is in your hands. You choose it when you write the TTL.</p>
<p>In short: DNS is a system of dated notes, the date is the TTL, and the time to think about it is before you need to move.</p>
''', kw=['DNS', 'resolver', 'authoritative server', 'root server', 'TTL', 'A record', 'CNAME', 'NS record', 'negative caching', 'migration', 'cache'])

K.lesson('bgp', 'Anycast, BGP and the day Facebook vanished', f'''
<h3>Signposts painted by the neighbours</h3>
<p>Imagine a country with no central map office. Every village knows only its own streets and its direct neighbours. When a village wants visitors, it tells the neighbours: whoever is looking for me can come through my gate. The neighbours paint a signpost and tell their own neighbours: we know the way to that village, through us. After a while the whole country has signposts, and a traveller who starts anywhere finds the way by following them. Nobody ever drew the complete map.</p>
<p>The internet is such a country. The villages are networks that belong to phone companies, cloud providers, universities and large websites. Each of them is called an autonomous system, because it runs itself. Telling the neighbours which addresses can be reached is called announcing a route, and the protocol for it is BGP, the Border Gateway Protocol.</p>
<p>The picture is honest about the most surprising part. There is no authority in the middle that checks every signpost. If a village takes its own signposts down, travellers can no longer find it, even though its houses stand and its lights are on. The picture fails in speed. Signposts are painted in days, and routes on the internet change within seconds or minutes, everywhere.</p>
<h3>One address in many places</h3>
<p>Up to now one address meant one machine in one place. A user in Tokyo who needs a server in Paris has to pay the distance on every round trip, and we know that no protocol can remove it. We could build a second site in Tokyo with another address. Then somebody must decide which address each user gets.</p>
<p>BGP allows a neat trick. Let the site in Tokyo and the site in Paris announce the same address. A network in Japan now hears of two ways to reach it, a short one and a long one, and picks the short one. A network in France does the same and ends in Paris. Both users type the same address and reach different buildings. This is called anycast. The ordinary case, one address in one place, is called unicast.</p>
<p>You use it every day without knowing. Large DNS services and CDNs work this way. It has a second advantage. If the site in Tokyo breaks, it stops announcing the address. The signposts to Tokyo disappear, and the packets of the Japanese users flow to the next site. They pay more distance, but the service is alive, and nobody had to change a DNS record or wait for a TTL.</p>
<h3>Counting what it saves</h3>
<p>Take a user in Tokyo with a round trip of 220 ms to Paris and 5 ms to a site in Tokyo. A new connection with TLS 1.3 needs two round trips for the opening and one for the request. From Paris that is 3 × 220 = 660 ms. From Tokyo it is 3 × 5 = 15 ms.</p>
<p>Of course the Tokyo site may not have the answer. Then it must ask Paris. But it can do so over a connection that is already open, so it needs one long trip and not three. The total is 15 + 220 = 235 ms. Even when nothing is stored near the user, the near site saves 425 ms, only because the opening happens over a short distance.</p>
<h3>Near on the map of the network</h3>
<p>The word nearest needs care. BGP does not measure kilometres or milliseconds. It mostly counts how many networks lie on the way, and it follows contracts, because networks pay each other for carrying traffic. A user can live next door to your site and be sent to another country, because the local provider has no direct link to you. When a CDN customer complains about this, the answer is usually found in the agreements between two companies and not in any server.</p>
<p>There is a second subtle point. If the routes change while a TCP connection is open, the next packet may arrive at another site, and that site has never heard of the connection. For a short DNS question this does not matter. For a long download it means a broken connection and a new start. Companies that run anycast work hard to keep their routes stable.</p>
{table(['Term', 'Meaning', 'Why a designer cares'], [
    ['Autonomous system (AS)', 'One network under one owner, with a number of its own', 'Your provider, your CDN and your cloud are each one or more'],
    ['BGP', 'How these networks tell each other which addresses they can reach', 'A wrong or missing announcement makes a service unreachable for everyone'],
    ['Unicast', 'One address, one place', 'Simple, but far users pay the distance'],
    ['Anycast', 'The same address announced from many sites', 'Users reach a near site, and a failed site drops out by itself'],
    ['GSLB, global server load balancing', 'DNS gives different addresses depending on place or health', 'Finer control than anycast, but slow to change because of the TTL']])}
<p>Both anycast and GSLB bring users to a near site, so you may wonder which to pick. Anycast reacts in seconds and needs your own network or a provider that has one. GSLB needs only a good DNS service and lets you decide exactly who goes where, but old notes slow it down. Many companies use both. Anycast brings the user to a near edge site, and the edge chooses a region.</p>
<h3>A safety rule that emptied the map</h3>
<p>With this you can understand one of the most famous failures of the internet. On 4 October 2021, Facebook, Instagram and WhatsApp disappeared for the whole world. Not slow, not showing errors. The names could not be found.</p>
<p>Facebook has its own worldwide network that connects its data centres, called the backbone. During routine maintenance someone gave a command that was meant to find out how much backbone capacity was available. By accident it took down all the connections of the backbone. A checking tool should have stopped such a command, but the tool had a bug. Now all the data centres were cut off from each other.</p>
<p>The DNS servers of the company sit in smaller sites, and they announce their addresses to the internet with BGP. They had a sensible rule. If a DNS site cannot reach the data centres, it is probably broken, so it should stop announcing its address and let another site take over. For one broken site this is exactly right. But on that day every site lost the data centres at the same moment, and every site followed the rule. All of them took their signposts down. The DNS servers were running and healthy, and nobody could reach them any more.</p>
{story('The Facebook outage of 4 October 2021', '4 October 2021, explained by Meta on 5 October 2021', '<p>Meta described the chain in its engineering blog: the maintenance command, the bug in the audit tool, and the DNS servers that withdrew their BGP announcements. The engineers then met two more problems. They could not reach the data centres over the network because it was down, and the loss of DNS had broken many of the internal tools they would normally use. People had to drive to the data centres, where the strict physical security took time to pass. At the end they could not switch everything on at once, because a sudden jump in power use and traffic could have caused new failures. Meta says its practice drills for large failures, which it calls storms, helped it to bring the services back step by step.</p>', 'https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/')}
<h3>What a designer takes from that day</h3>
<p>The first command was a human mistake, and those will always happen. The design is where the lessons are. One command could reach everything. The health rule of a single site had no idea that all the others were failing too. And the tools for repairing the network needed the network.</p>
<p>Engineers separate two parts of a system. The data plane does the daily work, here carrying the traffic. The control plane decides and changes how the work is done. The painful lesson is that the control plane, and the people who use it, need a way in that does not depend on the data plane being healthy. In a house you would say: do not keep the only key to the fuse box in a room with an electric door.</p>
{steps('Four rules from one outage', [
    '<b>Keep a separate way in</b>: the tools for fixing an outage must not depend on the thing that is down.',
    '<b>Limit the health rule</b>: a site may remove itself when it is ill. If most sites want to do so at once, the check is probably wrong or the problem is shared, and staying visible is better.',
    '<b>Test the guard as well</b>: the checking tool was the protection, and its bug was the hole.',
    '<b>Practise starting from zero</b>: switching a whole company on again is a different skill from repairing one server.'])}
{field('anycast and routing', [
    ['One CDN site fails', 'With anycast it stops announcing its address and users flow to another site'],
    ['Users in one country are sent to a far site', 'Collect traceroutes from those users and talk to the CDN and the provider, since routes follow contracts'],
    ['Your status page runs on the same network as your product', 'Host it with another provider and under another DNS service, so it stays up when you are down'],
    ['A routing change goes to every site at once', 'Change one site, check it automatically, then continue in waves']])}
<h3>More copies would not have helped</h3>
<p>A common reaction to such a story is to ask for more redundancy, which means more copies. Facebook had plenty of copies: many DNS sites, many data centres, many cables. Copies protect you when one of them fails. They do not protect you when the same command, the same bug or the same rule hits all of them together. Always look for what the copies have in common. The next chapters call this a shared failure, and a later one shows how it spoils the mathematics of availability.</p>
<p>So the internet finds you only while you announce yourself, and a rule that is wise for one site can be a disaster when all sites follow it at the same time.</p>
{see('system-design', 'sd-cdn-edge', 'CDNs and the edge', 'How anycast CDNs cache and serve close to users, with real CDN outages.')}
{see('system-design', 'sd-multi-region', 'Multi-region and disaster recovery', 'Control plane against data plane and hidden dependencies, the deeper lesson of this outage.')}
''', kw=['anycast', 'unicast', 'BGP', 'autonomous system', 'GSLB', 'Facebook outage', '4 October 2021', 'control plane', 'data plane', 'routing'])

K.lesson('design', 'Network rules that shape a design', f'''
<h3>What a builder knows before drawing a house</h3>
<p>Someone who builds houses does not discover on each new site that water runs downhill. The roof is drawn sloped from the first sketch. Doors of a cinema open outwards, because in a fire people push. These rules are never the clever part of a building. They are what must be right so that the clever part can exist.</p>
<p>Networks have such rules too, and by now you have met the facts behind all of them. A message can be lost, and so can its answer. A new connection costs trips. Distance cannot be bought away. This lesson turns the facts into habits for your own services. Here the client is often not a browser. It is one of your servers calling another one, a hundred times in a second.</p>
<h3>A call that never comes back</h3>
<p>Inside one program, calling a function has two results. It returns, or it fails with an error. A call over the network has a third result: nothing. The request is gone, no answer comes, and no error comes either. The other side may be switched off, or it may be thinking, or the answer may have been lost on the way back. From your side all of these look the same, like a letter without a reply.</p>
<p>See what this does to a shop. The shop server has 20 workers, and a worker is one line of work that handles one visitor at a time. It asks a small service for product recommendations, and there are 40 visitors every second. One day the recommendation service hangs. It accepts calls and never answers. The first visitor takes one worker, and that worker waits. After half a second 20 visitors have come, and all 20 workers are waiting. The visitor who only wants to pay finds nobody free. A decoration on the page has stopped the whole shop, and no error was written anywhere.</p>
<p>So every call over the network needs a timeout, a longest time you are willing to wait. If the shop gives up after 200 ms, each visitor holds a worker for at most 0.2 seconds because of this call. By Little's law from the last chapter, 40 × 0.2 = 8 workers are busy waiting on average, and 12 are free. The page appears without recommendations, and people can pay.</p>
<p>The right length comes from what you know about the service. Look at how long nearly all good answers take, add some room, and stop there. A service that normally answers in 30 ms and sometimes in 100 may get 200 ms. Many libraries wait forever or for a very long time when you do not set anything, so check this for every client you use. The timeout must also be shorter than the patience of whoever is waiting for you. If the browser gives up after 10 seconds, an answer after 12 is work for nobody.</p>
<h3>You cannot know whether it happened</h3>
<p>A timeout brings the next question. You asked the payment service to charge 500 rupees and heard nothing for 2 seconds. You may not assume that it failed. Perhaps the money was taken, and only the answer was lost. If you simply try again, the customer may pay twice.</p>
<p>The way out is to make the request safe to repeat. You write a number of your own on it, for example order 88, payment attempt 1. The payment service remembers the numbers it has already handled. If the same number comes again, it does not charge again. It repeats the old answer. This is the idea of idempotent requests from the last chapter, now built by hand. Later chapters build it completely. For the moment, take the habit: before you add a retry, make sure that doing it twice is the same as doing it once.</p>
<h3>Ten small questions or one big one</h3>
<p>Imagine you cook dinner and send a child to the shop for salt. The child comes back, and you send them for rice. Then for onions. Every trip takes ten minutes, and the shopping itself takes one. Nobody would do that. You write a list.</p>
<p>Programs do it all the time, because in the code a remote call looks like any other line. A page with 20 products asks for the price of each one, in a loop. Each call takes 20 ms, and the page needs 400 ms for prices alone. On the laptop of the developer the same service was on the same machine and a call took 0.2 ms, so nobody noticed. The list in this case is one call that asks for 20 prices at once. It takes perhaps 25 ms. This is called batching.</p>
<p>Often the calls are different and cannot be put in one list. Then ask which of them really depend on each other. The cart must be read before you can check the stock of the things in it. But the stock and the prices do not need each other, so they can be asked at the same time. The waiting times overlap, and only the longest one counts.</p>
<h3>Which chain decides the time</h3>
<p>A checkout page makes six calls. The user record takes 20 ms. The cart takes 30 ms and needs the user. The stock takes 40 ms and the prices take 25 ms, and both need the cart. The tax takes 15 ms and needs the prices. The recommendations take 60 ms and need only the user.</p>
<p>One after another they take 20 + 30 + 40 + 25 + 15 + 60 = 190 ms. Now start every call as soon as the things it needs are there. The user is ready at 20. The cart starts then and is ready at 50, and the recommendations also start at 20 and are ready at 80. At 50 the stock and the prices start. The stock is ready at 90 and the prices at 75. The tax starts at 75 and is ready at 90. The last things finish at 90 ms. The same six calls, less than half of the time.</p>
{run('calls')}
<p>The program follows the same rule. For each call it takes the latest finish among the calls it needs and adds its own time. The lines show the start and the finish, and the last line compares 190 ms with 90 ms. Now make the recommendations twice as fast by changing 60 to 30. The total stays 90, because that call was not on the longest chain. Change the cart from 30 to 10, and the total falls to 80. The chain that decides the total is called the critical path. When you want to make a page faster, find this chain first. Work on anything else is invisible to the user.</p>
{fx('In a row or at the same time', '<p>In a row: total = t<sub>1</sub> + t<sub>2</sub> + ... + t<sub>n</sub>. All at the same time: total = max(t<sub>1</sub>, ..., t<sub>n</sub>). Ten calls of 20 ms cost 200 ms in a row and about 20 ms together.</p>', key=True)}
<p>Doing things at the same time has its own price. Six calls at once are six connections and a higher peak of work for the services behind you. And if you wait for all of them, you wait for the slowest. The next chapter shows how strong this effect becomes with a hundred calls.</p>
<h3>Keep connections and look after them</h3>
<p>Every handshake you do not make is a gift, so services keep a small set of open connections to their database and to each other. This is called a connection pool. A request borrows a connection, uses it and gives it back. Give the pool a maximum size, so that a rush of visitors cannot open thousands of connections to a database that can serve only a hundred.</p>
<p>Connections that live long need care. A chat service holds one open connection for every person who is online. A server with 50,000 of them cannot simply be restarted for an update. All 50,000 would come back in the same second. So you ask the clients to leave in small groups, and you let each wait a random moment before it connects again.</p>
<p>The table collects the habits.</p>
{table(['Rule', 'Why', 'What you do'], [
    ['Every remote call has a timeout', 'A call without one can hold a worker forever', 'Set it from the times you measured, shorter than the patience of your own caller'],
    ['Assume that a call may have worked', 'A timeout does not mean that nothing happened', 'Give each write a number, so that repeating it is harmless'],
    ['Count the trips', 'Twenty calls of 20 ms in a loop are 400 ms', 'Ask for a list, and run independent calls at the same time'],
    ['Reuse connections', 'Each new one costs TCP and TLS round trips', 'Use a pool with a maximum size, and HTTP/2 between services'],
    ['Bring data near the users', 'Distance sets the floor', 'CDN, caches at the edge, regions'],
    ['Look after long connections', 'They hold memory and return all at once after a restart', 'Drain them slowly and add a random wait before reconnecting']])}
<h3>Why a fast line stays half empty over a long distance</h3>
<p>One more effect surprises even experienced people. A company copies backups from Mumbai to London over a line of 1 Gbit per second. The copy runs at a small part of that. The line is not broken.</p>
<p>TCP sends data and must keep it until the ACK comes back, because it may have to send it again. So there is a limit on how much may be under way without an answer. This amount is called the window. After one full window the sender must stop and wait. With a window of 64 KB and a round trip of 100 ms it can send 64 KB every 0.1 seconds, which is 640 KB per second. The line could carry 125 MB per second. The sender spends nearly all of its time waiting.</p>
<p>To fill the line, the window must be as large as everything that fits on the way: 1 Gbit per second × 0.1 seconds = 100 Mbit, which is 12.5 MB. This product of speed and round trip is called the bandwidth delay product. Modern systems let the window grow by themselves. When a single copy over a long distance is still slow, tools open several connections side by side, and each one brings its own window.</p>
<h3>The local network is also a network</h3>
<p>Many teams follow these rules for calls to other companies and forget them inside their own data centre, because there everything is fast and nothing seems to fail. A round trip there is well under a millisecond, and most days this trust is rewarded. But the cable, the switch and the other server are just as able to go silent. The shop in our example was stopped by a service of its own, one metre away. A call that leaves your process is a network call, however short the cable is.</p>
<p>The habit to carry on: for each arrow in a drawing, say how long you will wait, what happens if no answer comes, and what happens if the same request arrives twice.</p>
{ladder(
    '<p>Computers talk in small packets. Opening a conversation takes a few hellos, and each hello has to travel there and back.</p>',
    '<p>TCP and TLS 1.3 cost two round trips before a request, HTTP/2 shares one connection, DNS answers are cached for their TTL, and anycast sends you to a near site.</p>',
    '<p>Head of line blocking in HTTP/2 over TCP, QUIC streams and connection ids, the replay limits of 0-RTT, TTL planning for migrations, and the bandwidth delay product decide real latency and throughput.</p>',
    '<p>At internet scale the network is a set of independent operators running BGP. Routing changes, control plane dependencies and protocol features such as stream resets become ways to fail and to be attacked, so designs isolate recovery tools and roll routing and config changes out in waves.</p>')}
{grow('Measure the round trip to three sites with curl.', 'Explain why HTTP/2 can stall on a lossy network and how HTTP/3 helps.', 'Plan a DNS migration with TTL steps and a rollback, and review it with your team.')}
{setup('curl, dig and openssl', [
    ('Windows 10 or 11', 'curl.exe is built in. For DNS lookups use <code>Resolve-DnsName</code> in PowerShell, or run dig inside WSL. openssl comes with Git for Windows (Git Bash).'),
    ('macOS', 'curl, dig and openssl (LibreSSL) are built in. <code>brew install curl openssl</code> gives newer versions.'),
    ('Linux', '<code>sudo apt install curl dnsutils openssl</code> on Debian or Ubuntu, <code>sudo dnf install curl bind-utils openssl</code> on Fedora.')])}
{lab('Watch the protocols on a real site', 'Run the curl commands of the QUIC lesson against two large sites. Note the HTTP version, the Alt-Svc header and the TTL of their records. Then download tls_versions.py and change ONE_WAY to 0.1. Predict the handshake times for TLS 1.2 and 1.3 before you run it, and check your prediction.')}
''', kw=['timeout', 'connection pool', 'batching', 'parallel calls', 'critical path', 'bandwidth delay product', 'window', 'long lived connections', 'design rules'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The network only tries</b>: packets can be lost, late or out of order. TCP repairs that and costs a handshake. UDP leaves it to the program. Distance sets a floor under every round trip.',
    '<b>Round trips</b>: TCP plus TLS 1.2 costs 3 before the request, TLS 1.3 costs 2, QUIC 1 and 0-RTT 0. Reuse connections to pay once.',
    '<b>HTTP versions</b>: HTTP/2 mixes many streams on one TCP connection, so one lost packet stops all of them. HTTP/3 over QUIC stops only one stream.',
    '<b>DNS</b>: answers are notes with an expiry time. Lower the TTL at least one old TTL before a move, keep the old address running, raise it after.',
    '<b>Anycast and BGP</b>: one address announced from many sites brings users to a near one. When all announcements stop, you vanish, as Facebook did on 4 October 2021.',
    '<b>Habits</b>: a timeout on every call, writes that can be repeated, lists in place of loops, and independent calls at the same time.'],
    'Next: Latency numbers, percentiles and estimation, the numbers every design starts from.')}
{files('Two tasks: work out the time to first byte for each protocol stack, and count the lookups a caching resolver sends upstream.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which transport does HTTP/3 run on?', ['TCP', 'QUIC over UDP', 'IP only', 'SCTP'], 1, 'Not TCP.', 'HTTP/3 runs on QUIC, and QUIC travels in UDP packets. TCP is tempting because HTTP/1.1 and HTTP/2 both use it. IP alone has no ports, no order and no repair, so nothing on the web runs on it directly. SCTP is a real transport, but the web does not use it here.')
K.quiz('e', 'What does a DNS TTL say?', ['How fast the server is', 'How long a cached answer may be kept', 'How many servers there are', 'The time to first byte'], 1, 'The date on the sticky note.', 'The TTL is the number of seconds a resolver may keep the answer before it must ask again. It says nothing about the speed of the server or the number of servers. TTFB looks similar as an abbreviation, but it measures how long a page takes to begin.')
K.quiz('e', 'How many round trips does a TCP handshake take before data can be sent?', ['0', '1', '2', '3'], 1, 'SYN, SYN-ACK, then the client may send.', 'The client sends SYN and waits for SYN-ACK. That is one round trip, and then it may send data together with its ACK. Three is tempting because there are three messages, but the third one does not have to be waited for.')
K.quiz('m', 'Why can HTTP/2 be slower than expected on a lossy mobile network?', ['It sends larger headers', 'All streams share one TCP connection, so one lost packet stalls every stream', 'It needs more DNS lookups', 'It cannot use TLS'], 1, 'Look for the line in the back room.', 'TCP hands over bytes strictly in order, so everything behind a lost packet waits, also the data of other files. Headers are smaller in HTTP/2, not larger. One connection needs fewer lookups, not more, and browsers use HTTP/2 only with TLS.')
K.quiz('m', 'How many round trips pass before the first byte with TCP plus TLS 1.3 on a new connection, counting the request?', ['1', '2', '3', '4'], 2, 'TCP 1, TLS 1, request 1.', 'One for TCP, one for TLS 1.3 and one for the request with its answer, so 3. Answering 2 forgets the request itself. Answering 4 uses the older TLS 1.2, which needs two trips.')
K.quiz('m', 'Why must 0-RTT early data be limited to safe requests?', ['It is unencrypted', 'It can be replayed by an attacker who recorded it', 'It is slower', 'It only works over TCP'], 1, 'A recording can be played again.', 'The first packet contains nothing fresh from the server, so a copy looks as good as the original. The data is encrypted, so the first answer is wrong: the attacker does not need to read it in order to send it again. 0-RTT is the fastest option, and it works with QUIC and with TLS over TCP.')
K.quiz('m', 'What does anycast do?', ['Encrypts traffic', 'Announces the same address from many sites so users reach a near one', 'Caches DNS answers', 'Splits a request across servers'], 1, 'Same address, many buildings.', 'Many sites announce one address, and routing brings each user to a site that is near on the network. Encryption is the job of TLS, keeping answers is the job of a resolver, and one request still goes to one site only.')
K.quiz('h', 'You will move shop.example to a new address. Its TTL is 1 day. What should you do first?', ['Change the record now and switch off the old server', 'Lower the TTL a day or more ahead, then move with both addresses serving', 'Raise the TTL', 'Restart every resolver'], 1, 'Old notes live as long as the old TTL.', 'Notes with the old TTL stay good for up to one day, so lower it at least that long before the move and keep both addresses running. Changing the record at once sends some users to a dead server for a day. Raising the TTL makes it worse, and the resolvers of other companies are not yours to restart.')
K.quiz('h', 'In the 4 October 2021 outage, why did Facebook\u2019s DNS disappear from the internet?', ['A DDoS attack', 'The DNS servers withdrew their BGP announcements when they could not reach the data centres', 'An expired certificate', 'A DNS TTL of zero'], 1, 'A sensible rule followed by every site at once.', 'The backbone went down, every DNS site believed itself to be broken, and all of them stopped announcing their addresses, as they were built to do. An attack or a certificate is a common first guess, but the servers were healthy and only unreachable.')
K.quiz('h', 'A load balancer routes QUIC packets only by client address and port. What breaks?', ['Nothing', 'Connections that move to a new network land on the wrong server', 'TLS stops working', 'DNS caching'], 1, 'Room number or booking number.', 'After a phone changes network its address is new, so the balancer picks a new server, which does not know the connection. It must route by the connection id. In a test at a desk nothing breaks, which is why the first answer is tempting. TLS and DNS are not involved.')
K.quiz('h', 'A service makes 8 calls of 25 ms one after another. They do not depend on each other. About how long do they take when started together?', ['200 ms', '25 ms', '100 ms', '8 ms'], 1, 'Only the slowest one counts.', 'Independent waits overlap, so the total is the longest one, about 25 ms. 200 ms is the time in a row, 8 × 25. Nothing can be faster than the slowest single call, so 8 ms is impossible.')
K.quiz('x', 'What did HTTP/2 Rapid Reset (CVE-2023-44487) abuse?', ['DNS TTLs', 'Opening and immediately cancelling many streams on one connection', 'Weak TLS ciphers', 'BGP hijacking'], 1, 'Cheap to ask, expensive to begin.', 'A cancelled stream no longer counts against the limit of open streams, but the server has already started to work on it. So the attacker could start unlimited work on one connection. The other three are real kinds of attack on other layers.')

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
    title='Networking that changes designs', short='Networking', badge='1.2', minutes=110,
    lead='Only the networking that moves a design: TCP against UDP, how many round trips TCP, TLS 1.2, TLS 1.3 and QUIC cost, HTTP/2 multiplexing and head of line blocking, what HTTP/3 changes for load balancers and firewalls, DNS records and TTLs for safe migrations, and anycast and BGP with the Facebook outage of 4 October 2021.',
    desc='networking for system design, TCP, UDP, handshake, round trip time, TLS 1.3, 0-RTT, HTTP/2, head of line blocking, HTTP/3, QUIC, connection id, Alt-Svc, DNS TTL, anycast, BGP, Facebook outage 2021, Rapid Reset',
    summary='TCP, TLS 1.3, HTTP/2, HTTP/3 and QUIC, DNS TTLs, anycast and BGP, kept to what changes a design, with a real TLS 1.2 against 1.3 measurement.',
    keywords=['TCP', 'TLS 1.3', 'HTTP/2', 'HTTP/3', 'QUIC', 'DNS TTL', 'anycast', 'BGP'],
    recap='<p>Count round trips, reuse connections, keep a TCP fallback for QUIC, plan TTLs before moves and keep recovery tools off the network they fix.</p>',
    added='2026-12-25')
