# Building blocks 2.4: object storage. Checked against the Amazon S3 user guide (multipart limits: 10,000 parts of 5 MiB to
# 5 GiB, 48.8 TiB for an object, 100 MB as the advice for multipart, parts are billed until the upload is completed or
# stopped, presigned URLs up to 7 days and usable many times, conditional writes with If-None-Match and If-Match and status
# 412, strong read-after-write consistency, updates of one key are atomic, latest timestamp wins, nothing atomic across
# keys), the page on storage classes (eleven nines, minimum duration of 30, 90 and 180 days), "The Google File System"
# (SOSP 2003: chunks of 64 MB, three replicas, checksums per 64 KB, metadata from the master and bytes from the chunk
# servers), "Finding a needle in Haystack" (OSDI 2010: three disk operations down to one, 10 bytes of memory per photo),
# "f4" (OSDI 2014: 65 PB, factor 3.6 down to 2.8 or 2.1, Reed-Solomon 10+4), Microsoft Research on local reconstruction
# codes (12 fragments down to 6), Werner Vogels, "Root Cause" (25 July 2008) and the AWS report on 28 February 2017.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-blob-storage')
K = Kit()

K.code('presign', r'''
# A signed address: the app writes a permission into the URL, and the store checks it without asking the app.
import hashlib
import hmac

SECRET = b"known to the app and the store only"


def sign(method, key, max_bytes, expires):
    text = f"{method} {key} {max_bytes} {expires}"
    return hmac.new(SECRET, text.encode(), hashlib.sha256).hexdigest()[:16]


def make_url(method, key, max_bytes, now, seconds):
    expires = now + seconds
    return {"method": method, "key": key, "max": max_bytes, "expires": expires,
            "sig": sign(method, key, max_bytes, expires)}


def store_check(url, method, size, now):
    good = sign(method, url["key"], url["max"], url["expires"])
    if not hmac.compare_digest(good, url["sig"]):
        return "403 wrong signature"
    if now > url["expires"]:
        return "403 too late"
    if size > url["max"]:
        return "413 too large"
    return "200 stored"


url = make_url("PUT", "users/17/cat.jpg", 5_000_000, now=1000, seconds=300)
print("signature", url["sig"])
print("as agreed        ", store_check(url, "PUT", 2_000_000, now=1100))
print("ten minutes later", store_check(url, "PUT", 2_000_000, now=1600))
print("a huge file      ", store_check(url, "PUT", 9_000_000, now=1100))
print("DELETE instead   ", store_check(url, "DELETE", 0, now=1100))
print("other user's file", store_check({**url, "key": "users/18/cat.jpg"}, "PUT", 2_000_000, now=1100))
print("longer time      ", store_check({**url, "expires": 9999}, "PUT", 2_000_000, now=1600))
''')

PARTS = r'''
# A small object store that accepts a file in parts. The connection breaks once, and only one part is sent again.
import hashlib
import http.client
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
MB = 1024 * 1024
PART = 5 * MB
objects, uploads = {}, {}                                   # finished objects, and uploads that are still open
received = 0
break_once = {3}                                            # part 3 breaks the first time


class Store(BaseHTTPRequestHandler):
    def reply(self, status, data=b""):
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def ask(self):
        u = urlparse(self.path)
        return u.path, {k: v[0] for k, v in parse_qs(u.query, keep_blank_values=True).items()}

    def do_POST(self):
        path, q = self.ask()
        if "uploads" in q:                                  # step 1: open an upload
            uploads["u1"] = {}
            return self.reply(200, b"u1")
        listed = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        parts = uploads[q["uploadId"]]                      # step 3: put the parts together
        if any(n not in parts or hashlib.md5(parts[n]).hexdigest() != tag for n, tag in listed):
            return self.reply(400, b"a part is missing or different")
        objects[path] = b"".join(parts[n] for n, _ in listed)
        del uploads[q["uploadId"]]
        self.reply(200, hashlib.sha256(objects[path]).hexdigest().encode())

    def do_PUT(self):                                       # step 2: one part, in any order
        global received
        path, q = self.ask()
        n, size = int(q["partNumber"]), int(self.headers["Content-Length"])
        if n in break_once:
            break_once.discard(n)
            received += len(self.rfile.read(size // 2))
            self.close_connection = True
            return self.connection.close()                  # half of the part has arrived, then silence
        data = self.rfile.read(size)
        received += len(data)
        if hashlib.md5(data).hexdigest() != self.headers["X-MD5"]:
            return self.reply(400, b"damaged on the way")
        uploads[q["uploadId"]][n] = data
        self.reply(200, hashlib.md5(data).hexdigest().encode())

    def do_GET(self):
        path, q = self.ask()
        self.reply(200 if path in objects else 404, objects.get(path, b"no such object"))

    def log_message(self, *args):
        pass


def call(method, path, body=b"", headers={}):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10)
    c.request(method, path, body=body, headers=headers)
    r = c.getresponse()
    return r.status, r.read()


server = ThreadingHTTPServer(("127.0.0.1", PORT), Store)
threading.Thread(target=server.serve_forever, daemon=True).start()
video = b"".join(hashlib.sha256(str(i).encode()).digest() for i in range(22 * MB // 32))
print(f"the video has {len(video) // MB} MB")
upload = call("POST", "/video.mp4?uploads")[1].decode()
tags = []
for n in range(1, -(-len(video) // PART) + 1):
    piece = video[(n - 1) * PART:n * PART]
    for attempt in (1, 2, 3):
        try:
            status, tag = call("PUT", f"/video.mp4?partNumber={n}&uploadId={upload}", piece, {"X-MD5": hashlib.md5(piece).hexdigest()})
            print(f"  part {n}, {len(piece) // MB} MB, attempt {attempt}: {status}")
            tags.append((n, tag.decode()))
            break
        except (OSError, http.client.HTTPException):
            print(f"  part {n}, attempt {attempt}: the connection broke")
print("before the last step:", call("GET", "/video.mp4")[0])
status, digest = call("POST", f"/video.mp4?uploadId={upload}", json.dumps(tags).encode())
print("complete:", status, " after it:", call("GET", "/video.mp4")[0])
print("same content:", digest.decode() == hashlib.sha256(video).hexdigest())
print(f"sent {received / MB:.1f} MB for a file of {len(video) // MB} MB")
server.shutdown()
server.server_close()
'''

K.code('ifmatch', r'''
# Two people edit the same object. Without a condition the later one silently wins.
import hashlib


class Store:
    def __init__(self):
        self.data = {}

    def get(self, key):
        body = self.data[key]
        return body, hashlib.md5(body.encode()).hexdigest()[:6]

    def put(self, key, body, if_match=None, if_none_match=None):
        if if_none_match == "*" and key in self.data:
            return 412
        if if_match and self.get(key)[1] != if_match:
            return 412                                      # precondition failed: somebody was faster
        self.data[key] = body
        return 200


def both_edit(careful):
    store = Store()
    store.put("list", "milk")
    asha, tag_a = store.get("list")
    ben, tag_b = store.get("list")
    first = store.put("list", asha + ", eggs", if_match=tag_a if careful else None)
    second = store.put("list", ben + ", rice", if_match=tag_b if careful else None)
    print("  Asha", first, " Ben", second)
    while second == 412:                                    # read again, change again, try again
        ben, tag_b = store.get("list")
        second = store.put("list", ben + ", rice", if_match=tag_b)
        print("  Ben tries again:", second)
    print("  the list:", store.get("list")[0])


print("no condition")
both_edit(False)
print("only if nobody changed it")
both_edit(True)
s = Store()
print("create if new:", s.put("job-7.lock", "worker 1", if_none_match="*"), s.put("job-7.lock", "worker 2", if_none_match="*"))
''')

CODING = r'''
# Erasure coding with numbers you can follow: 4 pieces of data, 2 extra pieces, and any 4 of the 6 are enough.
from itertools import combinations

P = 257                                                     # all sums are taken modulo this prime
K, N = 4, 6


def at(points, x):
    # The one curve of degree K-1 through K points, read off at position x (Lagrange).
    total = 0
    for xi, yi in points:
        top = bottom = 1
        for xj, _ in points:
            if xj != xi:
                top = top * (x - xj) % P
                bottom = bottom * (xi - xj) % P
        total += yi * top * pow(bottom, -1, P)
    return total % P


def encode(data):
    points = list(enumerate(data))                          # positions 0 to 3 carry the data itself
    return data + [at(points, x) for x in range(K, N)]


def repair(pieces):
    alive = [(x, y) for x, y in enumerate(pieces) if y is not None][:K]
    if len(alive) < K:
        return None
    return [at(alive, x) for x in range(N)]


text = b"photo-01"
rows = [encode(list(text[i:i + K])) for i in range(0, len(text), K)]
for r in rows:
    print("data", r[:K], " extra", r[K:])
broken = [None if i in (1, 4) else y for i, y in enumerate(rows[0])]
print("machines 1 and 4 are gone:", broken)
print("repaired:                 ", repair(broken))
for lost in (1, 2, 3):
    ways = list(combinations(range(N), lost))
    good = sum(all(repair([None if i in w else y for i, y in enumerate(r)]) == r for r in rows) for w in ways)
    print(f"{lost} machines lost: {good} of {len(ways)} cases repaired")
print(f"space: {N / K} times the data, three copies need 3.0 times")
'''

K.code('nines', r'''
# How likely is it to lose one object in a year? All disks fail independently here, which is too kind.
from math import comb, log10

FAIL = 0.02                                                 # 2 of 100 disks die in a year


def loss(pieces, may_lose, repair_hours):
    window = FAIL * repair_hours / 8760                     # chance that one given disk dies during a repair
    first = pieces * FAIL                                   # some disk of the group dies first
    return first * comb(pieces - 1, may_lose) * window ** may_lose


print("way to store     space  repair 1 day  repair 1 hour")
for name, pieces, may_lose, space in (("one copy", 1, 0, 1.0), ("two copies", 2, 1, 2.0), ("three copies", 3, 2, 3.0),
                                      ("4 + 2 pieces", 6, 2, 1.5), ("10 + 4 pieces", 14, 4, 1.4)):
    day, hour = loss(pieces, may_lose, 24), loss(pieces, may_lose, 1)
    print(f"{name:16s} {space:5.1f}  {day:12.0e}  {hour:13.0e}   about {int(-log10(day))} nines")
''')

K.code('scrub', r'''
# Silent damage: a bit flips on a disk, nobody notices, and a patrol finds and repairs it.
import zlib


def write(text):
    return {"data": bytearray(text.encode()), "sum": zlib.crc32(text.encode())}


def healthy(copy):
    return zlib.crc32(copy["data"]) == copy["sum"]


disks = [write("salary 5000") for _ in range(3)]
disks[0]["data"][7] ^= 0b0000100                            # one single bit on disk 0 changes
print("disk 0 now says:", disks[0]["data"].decode())


def careless_read():
    return disks[0]["data"].decode()


def careful_read():
    for number, copy in enumerate(disks):
        if healthy(copy):
            return f"{copy['data'].decode()} (from disk {number})"


def patrol():
    good = next(c for c in disks if healthy(c))
    fixed = 0
    for copy in disks:
        if not healthy(copy):
            copy["data"] = bytearray(good["data"])
            fixed += 1
    return fixed


print("no check:       ", careless_read())
print("with a checksum:", careful_read())
print("patrol repaired:", patrol())
print("after the patrol:", careful_read())
''')

LIFE = '''{
  "Rules": [
    { "ID": "clean-broken-uploads", "Status": "Enabled", "Filter": {},
      "AbortIncompleteMultipartUpload": { "DaysAfterInitiation": 7 } },
    { "ID": "old-originals", "Status": "Enabled", "Filter": { "Prefix": "originals/" },
      "Transitions": [ { "Days": 90, "StorageClass": "GLACIER_IR" } ],
      "NoncurrentVersionExpiration": { "NoncurrentDays": 30 } },
    { "ID": "temporary-exports", "Status": "Enabled", "Filter": { "Prefix": "exports/" },
      "Expiration": { "Days": 3 } }
  ]
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'A place for things that are only looked at', f'''
<h3>The left luggage office</h3>
<p>At a large railway station you hand in a suitcase and get a ticket with a number. You do not learn on which shelf it stands. You cannot ask the clerk to take the blue shirt out and put a red one in. You can bring a suitcase, fetch it, or have it thrown away. Because the clerk offers so little, he can work for a whole city. He may move the suitcases at night, use a second building or a third, and no ticket changes.</p>
<p>An object store is such an office for data. The suitcase is a file, here called an object or a blob. The word blob comes from binary large object. The ticket is the key, a text such as <code>users/17/cat.jpg</code>. The counter is an HTTP interface with PUT, GET and DELETE. The station hall is called a bucket. In one point the store is better than the office: fetching does not take the suitcase away. A million people can fetch the same one.</p>
<h3>What was wrong with a folder on the server</h3>
<p>The first version of nearly every website saves uploaded pictures in a folder next to the program. It works well until there is a second server. A visitor uploads a picture through the load balancer to server 1. The next page comes from server 2, whose folder is empty. The picture is there on every second click.</p>
<p>So the team tries the database. A picture of 3 MB goes into a column. It works on every server now. But the database keeps its hot data in expensive memory, and a few pictures push out thousands of useful rows. Each backup grows from 5 GB to 5 TB. Every copy of the database must receive every picture as well. And a slow phone that needs a minute to load a video blocks a database connection for that minute.</p>
<p>Both ideas fail for the same reason. Pictures are large and simple, and rows are small and full of relations. They need different houses. The row stays in the database and keeps only the key. The bytes move to a store that can do nothing except keep bytes.</p>
<h3>Three kinds of storage</h3>
<p>A block device is a bare disk, perhaps connected over the network. It offers numbered blocks, and you can change any one of them. A database needs this, since it changes small pieces all the time. A file system sits on top of it. It offers folders, names, locks, and the possibility to write in the middle of a file. Programs on one machine, or a few machines that share it, need this.</p>
<p>An object store takes nearly all of that away. There are no real folders. The slash in <code>users/17/cat.jpg</code> is a letter like any other, and tools only draw folders from it. You cannot change bytes 500 to 600. You replace the whole object. You cannot rename one either. A tool that offers it makes a copy and deletes the old one.</p>
<h3>Why giving up so much is worth it</h3>
<p>Each thing you give up makes the store easier to spread over machines. If nobody changes the middle of an object, all copies are the same without any discussion about the order of changes. If keys are only text with no tree above them, a list of a billion keys can be cut anywhere into ranges for different machines. If the interface is HTTP, then every browser, every phone and every CDN can speak it without a special driver.</p>
<p>The result is a storage with no size that you have to plan. You never add a disk, and you never see the word full. You pay for what lies there and for each request. A single object can be very large. Amazon S3, the best known of these stores, allows about 50 TB for one.</p>
{wwh('An object store keeps whole files under a text key and offers them over HTTP. An object is written once, read often, and replaced as a whole.',
     'Local folders tie a file to one server, and a database is too expensive and too busy for large bytes. Pictures, videos, backups and logs need a home that grows without planning.',
     'The app keeps the key in a database row. The bytes go to the store. The store places them on several machines, keeps an index from key to place, and hands them out to browsers and to the CDN.')}
<h3>What an object carries besides its bytes</h3>
<p>Three things belong to each object: the key, the bytes, and a small set of labels called metadata. One label is the content type, such as <code>image/jpeg</code>, which tells the browser what to do with the bytes. If it is missing, the browser may offer a picture as a download. Another is the Cache-Control header from the last chapter. You set it at the upload, and the store sends it with every answer, so the CDN and the browser know how long they may keep the object. You can add a few labels of your own, too. They are fixed like the bytes. To change one, you write the object again.</p>
<h3>A photo in numbers</h3>
<p>Take a site with 2 million photos of 3 MB. That is 6 TB. The rows that describe them, with owner, title and time, have perhaps 500 bytes each, which gives 1 GB. The whole description of six terabytes fits in the memory of a laptop. Search, sort and count there, and touch the large bytes only when somebody really wants to see a photo. This split between a small description and large bytes will come back inside the store itself.</p>
<h3>When you should not use it</h3>
<p>The first byte of an object usually takes some tens of milliseconds, up to 100 or 200. A local disk is a hundred times faster. So it is a bad place for data that a program reads in many tiny steps. It is bad for a counter that changes each second, since every change replaces the object. And it is no place for questions like all photos from May with more than ten likes. It knows keys and nothing else.</p>
<p>A small tool that runs on one server and has 200 pictures can keep them in a folder. Back up the folder and be happy.</p>
<h3>It is not a network drive</h3>
<p>There are programs that show a bucket as a drive on your computer. They are handy, and they lead to a wrong idea. A program that opens a file, adds a line and closes it does a tiny thing on a disk. On a bucket it downloads the whole object, adds the line and uploads everything again. With a log file of 2 GB each new line costs 4 GB of traffic. Write a new object every minute instead, with the time in its key.</p>
<p>What stays: small things with relations live in the database, large things that are only looked at live in the object store, and the key connects them.</p>
''', kw=['object storage', 'blob', 'bucket', 'key', 'block storage', 'file system', 'S3', 'immutable'])

K.lesson('signed', 'Uploads that go past your server: signed addresses', f'''
<h3>The voucher at the warehouse gate</h3>
<p>A furniture shop has a small counter in the town and a large warehouse outside. In the beginning every sofa passed through the shop. It came in at the back door, stood in the way, and went out at the front. Then somebody had a better idea. The clerk writes a voucher: the bearer may bring one sofa to gate 5, today before six. He signs it. The customer drives to the warehouse. The guard at the gate does not phone the shop. He knows the signature of the clerk, looks at the clock, and opens gate 5.</p>
<p>The shop is your app server. The warehouse is the object store. The voucher is a presigned URL, an address that carries a permission and a signature. There is one difference you must keep in mind. A paper voucher is taken away at the gate. A signed address can be copied, and as long as its time is not over, everybody who has it can use it.</p>
<h3>The sofa in the shop</h3>
<p>Let us see what happens without vouchers. A thousand phones upload a video of 100 MB each over slow connections, 1 MB per second. Each upload keeps your server busy for 100 seconds, only to receive bytes and to send the same bytes on to the store. The server pays with memory, with open connections and with twice the traffic, 100 GB in and 100 GB out. If you release a new version in the middle, all uploads break. The server did not do anything useful in all this time. It carried sofas.</p>
<p>The simplest way out would be to give the phone the password of the store. Then it could upload directly. It could also delete everything. Whatever is inside an app on a phone can be read by its owner. So the phone needs a permission that is small: this one key, this one action, for five minutes.</p>
<h3>How a signature can replace a phone call</h3>
<p>Your app and the store share a secret. The app writes down what it allows: PUT, the key, the largest size, the end time. Then it calculates an HMAC over this text and the secret. An HMAC is a fingerprint that can only be made by somebody who knows the secret. The phone gets the text and the fingerprint, and never the secret.</p>
<p>When the phone comes to the store, the store calculates the fingerprint again from the text it was given. If they are equal, the text was written by the app and nobody changed a letter. If the phone replaces 17 by 18 in the key, the fingerprints differ. The store needs no list of permissions and no question to the app. The proof travels with the request.</p>
{run('presign')}
<p>The first request keeps to the agreement and is accepted. Ten minutes later the same address is too late. Nine million bytes are too many. The three lines after that are the interesting ones. DELETE in place of PUT, another key, and a longer time all end with a wrong signature, because each of these words is part of the signed text. If you leave <code>{{max_bytes}}</code> out of the text in <code>sign</code>, anybody could raise the limit and nobody would notice. The rule follows from this: what is not signed is not protected.</p>
<h3>The whole conversation</h3>
<p>First the phone tells your app: I want to upload a photo, 2 MB, a JPEG. The app checks who is asking and whether this user may still store something. It invents a key by itself, for example with a random number, writes a row with the state <code>waiting</code> into the database, and returns the signed address. That takes 5 ms. Second, the phone sends the 2 MB straight to the store. Third, somebody has to tell your app that it worked. The phone can say it. But phones lose their connection, and users close the app. So the store can also send a message for each new object, and the app sets the row to <code>ready</code>. Use both, or use the message alone. Never trust only the phone.</p>
<h3>Downloads work in the same way</h3>
<p>A private invoice lies in a bucket that is closed to the world. When the user clicks on it, your app checks that it is his invoice and answers with a signed address for GET that is valid for one minute. The browser follows it. For S3 the longest possible life of such an address is seven days. The download only has to begin in time, and it may finish later.</p>
<p>For a page with fifty private pictures, fifty signatures that change with each visit would ruin the browser cache, since every address is new. Many CDNs offer a signed cookie for this case, one permission for a whole path. The addresses stay the same.</p>
<h3>What the signature does not check</h3>
<p>The store checks the permission and not the content. A file called cat.jpg may contain anything. So treat a new object as a stranger. It goes into a waiting area with its own prefix or its own bucket. A worker opens it, checks that it really is a picture, makes a clean copy in the sizes you need, and only this copy is shown to others. Serve uploaded files from a different domain than your app, so that a page with a script hidden in an upload cannot act in the name of your site.</p>
<p>And never build the key from a name that the user typed. Two users will both have a file named photo.jpg, and one would replace the other. Keep the typed name in the database, and use a random key in the store.</p>
{versus('Which way should an upload take', ['', 'Through your app', 'Signed address'], [
    ['Load on your servers', 'Every byte, twice', 'One small request'],
    ['Check of the content', 'While it arrives', 'Afterwards, by a worker'],
    ['Number of steps for the client', 'One', 'Three'],
    ['A release during the upload', 'Breaks it', 'Does not touch it'],
    ['Fits', 'Small files, simple tools', 'Photos, videos, anything with many users']],
    'Up to about a megabyte and with few users, the simple way is fine. For anything larger or for many users take the signed address.')}
<p>In words: the three steps cost you a day of work and an extra state in the database. In return your app servers forget that large files exist. As soon as uploads show up in your memory or traffic graphs, it is time to change.</p>
<h3>A long secret name is not a permission</h3>
<p>Some teams leave the bucket open and rely on keys that nobody can guess. But addresses leak. They stand in the history of browsers, in chat messages and in the logs of other sites. A name that works for ever for everybody cannot be taken back. A signed address leaks just as easily, and five minutes later it is worthless.</p>
<p>The lesson in short: the app gives permission, the store takes the bytes, and everything that matters is inside the signature.</p>
''', kw=['presigned URL', 'HMAC', 'signature', 'direct upload', 'signed cookie', 'expiry', 'quarantine', 'bearer'])

K.lesson('parts', 'Large files in small pieces: multipart upload', f'''
<h3>Moving house with one trip or many</h3>
<p>You move to a new flat and could rent a giant lorry that takes everything at once. If it breaks down halfway, everything goes back to the start. Or you drive ten times with a small van. If the van breaks down on trip seven, you lose trip seven. Six loads already stand in the new flat. And three friends with vans can drive at the same time.</p>
<p>Multipart upload is the second plan. The file is cut into parts, each part travels alone, and at the end the store puts them together. The loads are the parts, and the list of boxes that you tick off is the list of confirmed parts. In the real move you can already use the kitchen after trip two. With a multipart upload you cannot. Until the last step the object does not exist for anybody, and this is on purpose.</p>
<h3>Why large files fail so often</h3>
<p>Suppose a connection breaks on average once for every 500 MB that it carries. A photo of 3 MB almost never notices. For a video of 2 GB the chance to come through without any break is tiny, about 2 percent, because four breaks are expected on the way. If each break means starting from zero, the user looks at a progress bar that jumps back again and again and at last gives up.</p>
<p>The obvious repair is to ask the store how much has arrived and to go on from there. Then the store must keep half files in memory for clients that may never come back, and one connection is still the limit for speed. Parts solve both. Each part is a complete small upload with a clear yes or no.</p>
<h3>Watch the breaks</h3>
<p>In the animation a file of 60 MB travels over a connection that breaks after every 35 MB. First it goes in one piece. Look at the counter of sent megabytes. Then switch to parts. The third example shows a trap.</p>
{viz('sdblobup')}
<p>In one piece the file never arrived. 140 MB were sent, and the store has nothing. With parts of 10 MB one break cost 5 MB, and the file was complete after 65 MB. In the third example the parts had 50 MB, more than the connection can carry, and we were back at the start. So it is not the word multipart that helps. The size of the part must be small compared with what the connection can carry.</p>
<h3>Three steps</h3>
<p>The client opens an upload and gets a number for it. Then it sends the parts, each with its own number, in any order and also at the same time. The store answers each one with a tag, a fingerprint of what it received. If a part is sent twice under the same number, the second replaces the first, so trying again is always safe. At the end the client sends the list of all parts with their tags. The store compares, joins them, and makes the object visible in one moment.</p>
<p>The program below is a small store of this kind on a real socket. Part 3 breaks in the middle on its first attempt.</p>
{real('parts', PARTS, {31: 'Step one. The store opens an upload and remembers which parts arrive.', 46: 'The accident: half of the part is read, and then the connection is closed.', 53: 'The client sends a fingerprint along. A damaged part is refused at once.', 55: 'The part is kept under its number. The same number again replaces it.', 38: 'The one moment in which the object begins to exist.', 81: 'Only this one part is tried again.'},
       why='It sends 24 MB through a real socket.', needs=('http',))}
<p>Part 3 failed once and was accepted on the second attempt. The others were sent a single time. Before the last step a GET gives 404, although all bytes are already there. After it the answer is 200, and the content is the same as the original. 24.5 MB were sent for a file of 22, so the accident cost 2.5 MB. If you set <code>PART</code> to 22 MB, there is only one part. To see the accident with it, change the 3 in <code>break_once</code> to 1.</p>
<h3>How large should a part be</h3>
<p>S3 allows at most 10,000 parts for one object, and each has between 5 MiB and 5 GiB, except for the last, which may be smaller. So the size has a lower limit that grows with the file. A file of 500 GB cut into 10,000 parts gives 50 MB each. With parts of 5 MB you would run out of numbers at about 50 GB.</p>
{fx('Smallest part that works', '<p>part size ≥ file size ÷ 10,000, and at least 5 MiB</p>', 'Take 8 to 16 MB for phones, 64 to 128 MB for fast servers, and more when the file demands it.')}
<p>Amazon advises to use parts from about 100 MB of file size on. On a phone it is worth it much earlier.</p>
<h3>Several parts at the same time</h3>
<p>One connection over a long distance is often slower than the line itself. TCP waits for confirmations, and each takes a round trip. Four connections with four parts wait at the same time and use the line better. If one connection reaches 10 MB per second and the line can carry 60, then six parallel parts are about six times faster than one. More than that only creates queues. On a phone two or three are enough, since the user also wants to do other things.</p>
<p>Reading works the same way in the other direction. With the header <code>Range: bytes=0-8388607</code> a client asks for one piece of an object. A video player uses it to jump to minute 40 without loading what comes before. A fast download fetches ten ranges at once.</p>
<h3>The parts that nobody sees</h3>
<p>Here is a cost that surprises many teams. A user starts an upload, sends 3 GB and closes the laptop. The object does not exist, and a listing of the bucket does not show it. But the parts lie in the store, and you pay for them, for ever. S3 never deletes them by itself. The cure is one rule in the settings of the bucket that removes unfinished uploads after some days. Set it on the day on which you create the bucket.</p>
<h3>Together with signed addresses</h3>
<p>A phone without a password can still send parts. Your app opens the upload and signs one address for each part. The phone sends the parts, collects the tags and gives them to the app, and the app finishes the upload. If the phone was switched off for an hour, it asks the app which parts have arrived. The app asks the store, signs new addresses for the missing ones, and the upload goes on. This is how a user can close the train door on Monday and finish the upload on Tuesday.</p>
<h3>The tag is not always the fingerprint of the file</h3>
<p>For a simple upload the ETag is often the MD5 of the content, and people build comparisons on this. After a multipart upload it is something else, a fingerprint made from the fingerprints of the parts. The same file sent with parts of 8 MB and with parts of 16 MB gets two different tags. If you want to know later whether two files are equal, calculate your own SHA-256 and store it with the object.</p>
<p>Remember: cut large files into parts that are much smaller than what the connection survives, make each one repeatable, and clean up what was never finished.</p>
''', kw=['multipart upload', 'part', 'resume', 'range request', 'ETag', 'incomplete upload', 'parallel upload', 'MD5'])

K.lesson('inside', 'Inside the store: an index and a lot of bytes', f'''
<h3>The catalogue and the shelves</h3>
<p>A great library has two parts. The catalogue is a room full of small cards. The stacks are endless shelves with heavy books. A card says on which shelf a book stands. Nobody carries books through the catalogue room. And when a new edition arrives, a good librarian first puts the book on the shelf and then changes the card. If she did it the other way round and then fell ill, readers would walk to an empty place.</p>
<p>Every large object store is built like this. The catalogue is the index, a database of keys with the places of the bytes. The shelves are thousands of machines full of disks. The librarian is the program that handles a PUT. But a library has one catalogue room and one book for each card. An object store has an index that is itself spread over many machines, and each book stands in several buildings.</p>
<h3>Google writes it down</h3>
<p>In 2003 Google published a paper about its file system, GFS. It became the model for many others. A file was cut into chunks of 64 MB. Each chunk lay on three machines. One machine, the master, knew which chunk was where, and nothing else. A program asked the master once: where is chunk 7 of this file. Then it talked directly to the machines with the bytes. So the master never touched large data, and it could keep its whole knowledge in memory, less than 64 bytes for each chunk.</p>
<p>Do the sum. A petabyte is 1,000,000 GB, which makes about 16 million chunks of 64 MB. With 64 bytes each this is about 1 GB of memory. One machine could direct a petabyte. The paper also contains a sentence that was new at the time: failures of parts are the normal case and not the exception. With thousands of cheap disks one is broken every day, so the repair must be part of the design.</p>
<h3>Bytes first, card last</h3>
<p>Now a PUT arrives that replaces cat.jpg. The store chooses three places. It writes the bytes there, next to the old ones, not over them. When all three are safe, it changes one small entry in the index. At last it answers with 200. Play it through in the animation. Then let the store crash after two disks, and after that turn the order around.</p>
{viz('sdblobwrite')}
<p>With the right order a crash can happen at any point, and the reader gets either the old version or the new one, always complete. The change of the entry is the moment of truth. It is tiny, so it can be made in one piece. With the wrong order the index made a promise that the disks could not keep. The half written bytes that a crash leaves behind are no problem. No entry points to them, and a cleaner finds and removes them later. You will meet this pattern again and again in system design: prepare something large in secret, then make it valid with one small step.</p>
<h3>Small files, and a needle in a haystack</h3>
<p>Facebook had another problem. It had billions of small photos. Each was a normal file, and to read one, the disk had to move about three times: for the folder, for the description of the file, and for the content. The description alone needs over 500 bytes in the Linux file system that they looked at, far too much to keep in memory for all photos. Their system Haystack, described in 2010, wrote millions of photos one after another into one huge file. Memory held only the start position of each, about 10 bytes per photo. Now one movement of the disk was enough for nearly every photo. Many stores do this today. Small objects are packed together, large ones are cut into pieces, and the shelves only know boxes of a comfortable size.</p>
<h3>What you may expect when you read after writing</h3>
<p>For many years object stores had a warning in their manuals. After you replaced an object, you could still read the old one for a while. S3 has now a strong promise. As soon as a PUT was answered with success, every GET and every listing sees the new state. This is called strong read after write consistency. A program that writes a file and tells another program about it does not need to wait any more.</p>
<p>Read the promise carefully, because it covers one key. If you replace index.html and app.js one after the other, a reader may see the new one and the old one together. There is no way to change two objects in one step. The answer is the trick from above. Write all new files under new names, and change one small object at the end that points to them.</p>
<h3>Two writers</h3>
<p>If two programs replace the same key at the same time, the later one wins, and the store tells neither of them. Think of a list that two people extend. Both read it, both add a line, both write it back. One line is lost. A conditional write helps. The writer says: replace it only if the tag is still the one I have read. The program shows both.</p>
{run('ifmatch')}
<p>Without the condition both got 200, and the eggs of Asha have vanished without any error. With the condition Ben got 412, which means that his picture of the world was old. He read again, added his line to the new list, and nothing was lost. The last line uses the other condition, only if the key does not exist yet. Two workers want job 7, and exactly one gets it. If you call <code>both_edit(True)</code> with a third person, the loop does the right thing for this one, too.</p>
<p>This works for a few writers. If a hundred programs fight for one key, ninety nine of them fail in each round. Then the data belongs in a database, or each writer gets a key of its own.</p>
{story('When the catalogue has to start again', '28 February 2017, Amazon S3 in Northern Virginia', '<p>At 9:37 in the morning, Pacific time, an engineer wanted to take a few servers out of operation. One input of the command was wrong, and a much larger group was removed. Among them were the servers of two important parts. One was the index, which knows the metadata and the place of every object in the region. The other one chooses places for new objects. The bytes were all safe on their disks, but without the index nobody could find them. Both parts had to be restarted completely, which had not been done for years, and in this time they had grown enormously. The index was fully back at 1:18 pm, and at 1:54 pm everything worked again. Amazon then changed the tool, so that it removes servers slowly and never below a safe number.</p>', 'https://aws.amazon.com/message/41926/')}
<h3>Names and speed</h3>
<p>The index is cut into ranges of keys, and each range is served by some machines. A range can answer thousands of requests per second, and the store cuts a busy range into two by itself after some minutes. If a job writes all its files under <code>logs/2026-12-25/</code>, everything lands in one range on that day. The store may answer 503, slow down, until it has divided the range. For normal sites this never matters. For very large jobs, put something well mixed at the front of the key, for example two letters of a hash.</p>
<h3>A listing is not a search</h3>
<p>It is tempting to use the store as its own database: list everything under <code>users/17/</code> and count. A listing comes in pages of up to a thousand keys. For ten million objects these are 10,000 requests, one after another, and you pay for each. Keep the facts about your objects in your own database, and use the listing for repairs.</p>
<p>In two sentences: the index is small and precious, the bytes are large and patient. A write is finished when the index says so, and only for one key at a time.</p>
''', kw=['GFS', 'index', 'metadata', 'chunk', 'Haystack', 'strong consistency', 'conditional write', 'If-Match', 'atomic', '412'])

K.lesson('nines', 'Surviving broken disks: copies and coded pieces', f'''
<h3>The recipe in three pockets</h3>
<p>Your grandmother gives you a secret recipe. You can copy it three times and hide the copies in three houses. Then two houses may burn down. Or you do something smarter. The recipe is made of four numbers. You hide each number in a different house, and in two more houses you hide a sum of a special kind. If any two of the six houses burn down, the other four are enough to calculate the missing numbers. You used the paper of one and a half recipes and are as safe as with three.</p>
<p>The houses are machines, better still machines in different buildings. The fire is a broken disk. The first plan is replication, the second one is erasure coding. The picture has a limit. A fire is noticed. With disks, the danger is the time between the failure and the repair, and we will see that this time decides nearly everything.</p>
<h3>Durable and available are two promises</h3>
<p>Availability asks: can I get my photo now. Durability asks: does it still exist. During the outage in the last lesson, no photo could be read for hours, and not one was lost. S3 is designed for a durability of 99.999999999 percent in a year, eleven nines. With 10 million objects this means one lost object in 10,000 years on average. The availability that a store promises has far fewer nines. A user forgives an hour. Nobody forgives a lost wedding.</p>
<h3>How four numbers can be saved with two more</h3>
<p>Start with the smallest case. Two numbers, 5 and 9, and their sum, 14. Lose any one of the three, and you get it back: 14 − 5 = 9. One extra piece protects against one loss. Many simple systems do this with bits.</p>
<p>For two losses we need two different sums. School geometry helps. Through two points there is exactly one straight line. Take a third and a fourth point on the same line, and any two of the four points give you the line back, and with it all the others. For four numbers we take a curve of the next higher kinds. Four points fix exactly one curve of degree three. Put the four numbers of our data on positions 0 to 3, draw the curve, and read it off at positions 4 and 5. These are the extra pieces. Any four of the six points give the same curve. This is the idea of Reed-Solomon codes from 1960, which also protect the data on a CD.</p>
<p>The next program does this with a word of eight letters. All sums are taken modulo the prime number 257, so the numbers stay small and no rounding can occur.</p>
{real('coding', CODING, {15: 'The formula of Lagrange: each known point gets a weight that depends only on the positions.', 17: 'Division modulo a prime: multiply by the inverse.', 23: 'Two more points on the same curve are the extra pieces.', 27: 'It does not matter which four are left.', 42: 'Every possible combination of lost machines is tested.'},
       why='It tries every combination of lost machines.', needs=())}
<p>The letters p, h, o, t have the numbers 112, 104, 111 and 116, and the extra pieces are 102 and 52. Machines 1 and 4 are lost, and the repair finds both numbers again. The table below it is complete proof for this small case: all 6 single losses, all 15 double losses, and none of the 20 triple losses. It needs 1.5 times the space. If you set <code>N = 7</code>, all triple losses are repaired, too, for 1.75 times the space.</p>
<p>Real systems do the same with bytes and another kind of arithmetic, in which all 256 values of a byte fit exactly.</p>
<h3>Copies against pieces</h3>
<p>The animation compares both. Three copies lose machines 2 and 3. Then the coded version loses the same two. In the last example one failure too many arrives.</p>
{viz('sdblobec')}
<p>The object of 12 MB took 36 MB as copies and 18 MB in pieces, and both survived two failures. Now look at the field about the repair. To replace a lost copy of 12 MB you read 12 MB. To replace a lost piece of only 3 MB you also read 12 MB, four pieces from four machines. This is the price of coding. The disks save space, and the network pays when something breaks. Reading is also slower when a piece is missing, since the store must calculate.</p>
<p>So many systems use both. New and popular photos are kept as copies. When they are some months old and rarely viewed, they are changed into pieces. Facebook described this in 2014 for its system f4. It cuts data into 10 pieces with 4 extra ones, 1.4 times the space for one place. With everything needed to survive the loss of a whole data centre, the factor went down from 3.6 to 2.8 and later to 2.1, for more than 65 petabytes of photos and videos. Microsoft attacked the repair. With 12 data pieces a normal code must read 12 of them to repair one. Its local codes add extra pieces for small groups, so that most repairs read only 6.</p>
<h3>Where the nines come from</h3>
<p>Assume that 2 of 100 disks die in a year. With three copies, an object is lost only when a second and a third disk die before the first is replaced. The program calculates it for several ways to store and for two speeds of repair.</p>
{fx('Chance to lose an object in a year', '<p>n × p × C(n − 1, m) × (p × repair time ÷ year)<sup>m</sup></p>', 'n pieces, m of them may be lost, p is the yearly failure rate of a disk.', key=True)}
{run('nines')}
<p>Two copies reach about five nines, three copies nine. The coded version with 10 + 4 pieces has the best value of all and needs less than half the space of three copies. Look along the lines, too. When the repair takes one hour and not a day, three copies become 576 times safer, because 24 × 24 = 576. Nobody bought a better disk. This is why large stores spread the pieces of each disk over hundreds of others. When it dies, hundreds of machines repair a little each, and the work is done in minutes.</p>
<h3>Why you must not believe the sum too much</h3>
<p>The formula assumes that disks fail independently. In real life they share a power line, a building, a delivery from the same factory, and the same software. A mistake in a program can delete all copies in a second, and no code protects against that. So a good store puts the pieces into different buildings. And you, as its user, add something that the store cannot give: older versions, and a copy under another account. The nines protect you against broken machines. They do not protect you against yourself.</p>
<h3>More copies are not a backup</h3>
<p>If you delete a photo by mistake, the store deletes all three copies, quickly and reliably. That is its job. A backup is a copy from another time that your mistake of today cannot reach. The next lesson shows how to get one.</p>
<p>Take along: copies are simple and fast to repair, pieces are cheap in space, and the speed of the repair is worth more nines than a better disk.</p>
''', kw=['durability', 'eleven nines', 'replication', 'erasure coding', 'Reed-Solomon', 'f4', 'LRC', 'repair', 'availability'])

K.lesson('rot', 'Silent damage, deleted files and old data', f'''
<h3>The archive that nobody visits</h3>
<p>A town keeps its old papers in a cellar. The keeper counts the boxes each year, and all are there. After thirty years somebody opens one, and the paper has turned to dust. The box was there and the content was not. A better keeper opens some boxes every day, compares the pages with a list, and copies a damaged page from the second archive while the second archive still has a good one.</p>
<p>Disks have the same illness. It is called bit rot. A bit changes, and no error appears. The daily walk of the good keeper is called scrubbing. The list for comparing is a checksum. A page that turns to dust looks like dust, and this is where the picture ends. A number with one changed bit looks like a perfectly good number.</p>
<h3>One bit</h3>
<p>The next program stores the line salary 5000 on three disks. On disk 0 one single bit changes.</p>
{run('scrub')}
<p>5000 became 1000. No program would find this strange. The careless reader took the first copy and believed it. The careful one calculated the checksum, saw that disk 0 was damaged, and took the copy from disk 1. Then the patrol repaired the bad copy from a good one, and the last line reads from disk 0 again. If you change the bits on all three disks, <code>careful_read</code> returns None. The patrol came too late. So each piece must be checked often enough that a second one does not go bad in between.</p>
<p>Google did this in GFS with a checksum of 32 bits for every 64 KB, checked at each read, and with a slow walk through data that nobody asked for. The checksum must be made as early as possible. If the server calculates it, damage on the way from the phone to the server is already included and gets confirmed as correct. So the client calculates it, sends it along, and every station compares. You saw this in the upload with the header X-MD5.</p>
{story('A single wrong bit in the internal messages', '20 July 2008, Amazon S3', '<p>On a Sunday S3 stopped serving requests for hours. Werner Vogels, the technical head of Amazon, named the cause a few days later. The servers tell each other about their state by gossip, in which each one passes messages on to a few others. A single bit was damaged in some of these messages. The message still looked valid, so it was believed and passed on, and the wrong state spread through the system. Customer data had been protected against such damage for a long time. The internal messages had not. The lesson goes far beyond storage: check everything that travels, also the small messages that you send to yourself.</p>', 'https://www.allthingsdistributed.com/2008/07/root_cause.html')}
<h3>Protection against your own hand</h3>
<p>Now the more frequent danger. A script with a wrong prefix deletes the pictures of last year. The store does it at once, and all copies are gone. Object stores have a simple protection that is called versioning. When it is on, a PUT does not replace the old object. It adds a version. A DELETE writes only a small mark that says deleted. The older versions are still there, and the mistake can be undone.</p>
<p>It costs space. An object of 1 GB that is replaced each day takes 30 GB after a month. So old versions get an end date, for example 30 days. The number is the answer to the question how long it takes until somebody notices a mistake.</p>
<p>Against somebody who has stolen a password this is not enough, since he can also delete versions. A lock helps, a rule that nobody can delete an object before a certain date, not even the owner. Or you copy important data into a second account whose password is known to other people. Try to get something back once in a while. A backup that nobody ever read is the box in the cellar.</p>
<h3>Old data belongs in a cheaper room</h3>
<p>Most objects are popular for some days and then nearly forgotten. Yet they must stay. Stores offer classes for this. The normal class costs most for lying there and nothing extra for reading. The next ones cost less for the space, but you pay for each gigabyte you read, and there is a minimum time. In S3 it is 30 days for the class for rare access, 90 days for the faster archives, and 180 days for the deepest one. If you delete earlier, you pay for the rest anyway. From the deep archive the first byte takes hours, not milliseconds.</p>
<p>Calculate with invented prices. The normal class costs 20 per TB and month, the rare class 10, and reading from the rare class costs 10 per TB. You have 50 TB. If you read a tenth of it each month, the rare class costs 50 × 10 + 5 × 10 = 550, and the normal one 1,000. If you read all of it once a month, the rare class costs 500 + 500 = 1,000, and there is no gain. If you read it twice, it is more expensive. So look first how often old objects are really read.</p>
{table(['Kind of data', 'Good place', 'Watch out for'], [
    ['Pictures of this month', 'Normal class, behind a CDN', 'The traffic costs more than the space'],
    ['Pictures from two years ago', 'Rare access, or an archive with fast reading', 'A price for each read gigabyte, 30 or 90 days minimum'],
    ['Logs that the law wants for ten years', 'Deep archive', 'Hours until the first byte, 180 days minimum'],
    ['Exports for one download', 'Normal class with an end date of 3 days', 'Without the end date they stay for ever'],
    ['Unfinished uploads', 'Nowhere', 'They are invisible and you pay for them']])}
<p>How to choose in words: ask how often it will be read and how long you can wait for it. If you do not know, leave it in the normal class and measure for some months. Moving many tiny objects to an archive can cost more than it saves, because each object has a fee of its own. Pack them together first.</p>
<h3>Rules in place of good intentions</h3>
<p>Nobody remembers to delete exports by hand. So the bucket gets rules, called lifecycle rules, and the store carries them out every day.</p>
{cfg('lifecycle rules for one bucket', LIFE, {4: 'Parts of uploads that were never finished disappear after a week.', 6: 'Originals older than 90 days move to a cheaper class that can still be read at once.', 7: 'Versions that were replaced or deleted stay for 30 more days.', 9: 'Exports are deleted after three days.'}, lang='json')}
<h3>Deleting must also work</h3>
<p>Sometimes the opposite is needed. A user leaves and asks you to delete everything. Then old versions, copies in the second account, small preview pictures and copies at the CDN must go as well. You can only do this if you know where they are. Keep a list for each user in the database, and let one job work through it and repeat what failed. A clever way for backups: encrypt the data of each user with a key of its own. When the key is destroyed, all copies are unreadable at once, wherever they lie.</p>
<h3>A store that is never full still has to be cleaned</h3>
<p>Because the bucket has no end, nobody feels that it grows. The bill feels it. After some years half of a typical bucket is things that no one can explain. Give each prefix an owner and an end date from the beginning, and look once a month at the size of each.</p>
<p>So the store protects you against broken disks, checksums protect against silent damage, versions protect against yourself, and rules protect your budget.</p>
''', kw=['bit rot', 'checksum', 'scrubbing', 'versioning', 'lifecycle', 'storage class', 'archive', 'backup', 'object lock', 'deletion'])

K.lesson('build', 'Putting it together: a photo service', f'''
<h3>From the camera to the friend</h3>
<p>Let us follow one photo through everything you have learned in these four chapters. Asha takes a picture of 4 MB in Pune. A second later her friend Ben in Berlin should see it. Between the two there is a restaurant kitchen in full work: one person takes the order, one brings the raw goods in through the back door, one cooks, and a waiter carries small plates to the tables. Nobody carries raw potatoes through the dining room.</p>
<p>The order taker is your app. The back door is the signed address. The cook is a worker that makes small pictures. The waiter is the CDN. In a kitchen the raw goods are used up. Here the original stays in the cellar, since next year we may want to cook something else from it.</p>
<h3>The way in</h3>
<p>Asha's phone asks the app for permission. The app writes a row: photo 881, owner 17, state waiting. It returns a signed address for the key <code>incoming/7f3a9c</code>. The phone uploads directly to the store. The store sends a message about the new object into a queue. A worker takes the message, opens the file, checks that it is a picture, and removes the place where it was taken from the hidden data. Then it writes three sizes under new keys and sets the row to ready.</p>
<p>Every step can happen twice. Messages arrive twice now and then, and workers die in the middle. Because the keys of the results are calculated from the number of the photo, a second run writes the same objects again and does no harm. This property is called idempotence, and it has its own place later in the course.</p>
<h3>The way out</h3>
<p>Ben opens the page. The app reads 30 rows and returns 30 addresses of small pictures at the CDN. The pictures are never changed. A new crop gets a new key. So they carry the label for one year, and the edge in Berlin answers for nearly all visitors. The store sees only the first reader of each picture in each region. The original of 4 MB is never sent to a page. A small picture of 40 KB is a hundred times less, and it is there a hundred times sooner on a bad connection.</p>
<h3>What it adds up to</h3>
<p>Calculate for a million new photos per day. The originals take 4 TB per day, and the three small sizes together perhaps 0.4 TB. In a year this is about 1,600 TB, or 1.6 PB. The rows take 500 bytes × 365 million = 180 GB, which one database can hold. A million uploads per day are only 12 per second on average, perhaps 60 at the peak. The app is hardly busy, because it only signs. Each picture is seen 50 times, so there are 50 million views, 580 per second. If the CDN answers 97 percent, the store gets 17 per second.</p>
<p>Look at how the difficult number, 1.6 PB, went to the part that is made for it, and how all other parts became small. This is what good building blocks do.</p>
<h3>Make the sizes early or late</h3>
<p>The worker above makes three sizes right after the upload. That is simple, and every picture is ready before anybody asks. But if the designers want a fourth size next year, a job must read all 365 million originals again. The other way is to make a size at the moment when it is first requested. The address contains the width, the edge does not have the picture, a small service makes it from the original, and the CDN keeps the result. Nothing is made that nobody looks at. The price is a slow first visitor, and an address that a stranger can play with. If he asks for width 401, 402, 403 and so on, he gives your service endless work. So allow only a short list of widths, or sign the address. Many teams mix both: the sizes that every page needs are made early, and rare ones late.</p>
<h3>Two houses, no common transaction</h3>
<p>There is a gap that no store can close. The row and the object live in two systems, and you cannot change both in one step. If the app dies in between, one exists without the other. An object without a row is an orphan. It costs a little money and nobody sees it. A row without an object is a broken picture on the page, and everybody sees it.</p>
<p>So choose the order in such a way that only the harmless accident can happen. When you add something: first the row in the state waiting, then the object, then ready. Pages show only what is ready. When you delete: first set the row to deleted, so that the photo disappears from all pages, and then remove the objects. Once a day a cleaner compares both sides. It removes objects without a row that are older than a day, and reports rows that have been waiting for too long. It is the same principle as in the store itself, where the bytes come first and the entry comes last.</p>
{field('a bucket in production', [
    ['Pictures are missing on some pages', 'Rows say ready and the object is not there. Check the order of the steps, and let the cleaner report the gap'],
    ['The bill grows and the number of photos does not', 'Look for unfinished uploads, old versions and exports without an end date'],
    ['Many answers 503 during a large job', 'All keys begin with the same letters. Slow down, wait longer after each error, or mix the start of the keys'],
    ['A private file was found by a search engine', 'Close public access for the whole account, use signed addresses, purge the CDN and check the logs'],
    ['The store is slow for thousands of tiny files', 'Pack them into larger objects and read ranges, or keep them in a database']])}
<h3>Closed by default</h3>
<p>Many of the large data leaks that you read about were not clever attacks. A bucket was open to the world, because somebody wanted to test something quickly. Close public access for the whole account, and let only the CDN read from the bucket. Give each program only the prefix and the action it needs. The worker may read incoming and write pictures, and it may not delete originals. Write a log of accesses. And remember that signed addresses are permissions, so keep them out of your log files.</p>
{setup('An object store on your own computer', [
    ('With Docker', '<code>docker run -p 8333:8333 chrislusf/seaweedfs server -s3</code> starts SeaweedFS, an open source store that speaks the same language as S3. It listens on port 8333. Many older guides use MinIO, whose free edition is not maintained any more.'),
    ('Python', '<code>pip install boto3</code>. Give the client the address of your own store with <code>endpoint_url="http://localhost:8333"</code>, and the same code later works with S3 and with many others.'),
    ('No Docker', 'Download parts.py from this chapter. It is a complete small store with multipart upload, and it needs only Python.')])}
{lab('Build the way in', 'Take parts.py and add the check from presign.py: the store accepts a part only with a valid signature that is not too old. Then kill the client after two parts and write a second client that asks which parts exist and sends only the missing ones. For this the store needs a new route that lists the parts of an open upload. At last add a cleaner that removes uploads older than one minute, and show with a test that it never removes a finished object.')}
{ladder(
    '<p>Large files live in their own big store, and the app only remembers their names.</p>',
    '<p>The app signs a permission, the client uploads directly, in parts if the file is large. The object appears when the last step is done.</p>',
    '<p>The store separates a small consistent index from large bytes. Erasure codes give the safety of copies for half the space, and repair time decides the nines.</p>',
    '<p>The open questions are repair traffic, correlated failures and moving data between hot and cold layouts. Local codes trade a little space for cheaper repair, and the index has become the hardest part to scale and to restart.</p>')}
{grow('Move the uploads of a small app from a folder to a bucket.', 'Add signed multipart uploads that survive a lost connection, and the lifecycle rules.', 'Write down what happens at every possible crash between the row and the object, and prove it with a cleaner that finds the gap.')}
<h3>The store does not know your business</h3>
<p>It is easy to think that a service with eleven nines keeps your data right. It keeps your bytes. Whether they belong to the right user, whether the row is still true, and whether somebody may see them, is your part. Most real losses happen there.</p>
<p>The last thought of this chapter: keep the bytes in the store, the truth in the database, the copies at the edge, and let only harmless accidents be possible in between.</p>
''', kw=['photo service', 'orphan', 'cleaner', 'state machine', 'thumbnails', 'SeaweedFS', 'boto3', 'public bucket', 'least privilege'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Object store</b>: whole files under a text key, over HTTP. The row stays in the database, the bytes do not.',
    '<b>Signed address</b>: the app permits one action on one key for a short time, and the bytes go past the app.',
    '<b>Parts</b>: a break costs one part and not the file. Clean up what was never finished.',
    '<b>Inside</b>: a small index and large bytes. Bytes first, entry last. Strong consistency for one key.',
    '<b>Durability</b>: copies or coded pieces. Fast repair brings more nines than better disks.',
    '<b>Damage</b>: checksums against rot, versions against mistakes, rules against growing costs.',
    '<b>Together</b>: choose the order of steps so that only orphans can happen, never broken pictures.'],
    'Next: databases as a building block, how to choose one for the small and precious part of the data.')}
{files('Two tasks: plan the parts of an upload, and find orphans and broken rows.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which part of a photo belongs in the database?', ['The bytes in full size', 'The key, the owner, the title and the state', 'Nothing at all', 'Only the small preview'], 1, 'Small things with relations.', 'You search and sort by these facts, and they are tiny. The bytes would fill the memory and the backups of the database. A preview is also only bytes, so it goes to the store like the original.')
K.quiz('e', 'What can you NOT do with an object in an object store?', ['Read it from many places at once', 'Read a range of it', 'Change 100 bytes in the middle', 'Delete it'], 2, 'Think of the closed suitcase.', 'An object is replaced as a whole. Reading a range is possible, which is why the third answer looks harmless, but a range works only for reading.')
K.quiz('e', 'Who checks a presigned URL when the phone uploads a file?', ['Your app, which the store asks each time', 'The store itself, by calculating the signature again', 'The browser', 'The DNS server'], 1, 'The guard does not phone the shop.', 'App and store share a secret, so the store can check alone. If it had to ask your app each time, the app would be a bottleneck again.')
K.quiz('e', 'When does an object from a multipart upload become visible?', ['After the first part', 'After half of the parts', 'When the final request puts the parts together', 'After one hour'], 2, 'A GET before it gives 404.', 'Until then the parts belong to an open upload. This protects readers from half a video. You pay for the parts already, although nobody can see them.')
K.quiz('m', 'A user can change the key in a signed address from 17 to 18. What stops him from reading the other file?', ['The address is encrypted', 'The key is part of the signed text, so the signature does not fit any more', 'The browser refuses', 'Nothing'], 1, 'What is signed is protected.', 'He cannot make a new signature without the secret. The address is not encrypted, everybody can read it, and that is not needed for this protection.')
K.quiz('m', 'A store writes the index entry first and the bytes afterwards. What can go wrong?', ['Nothing', 'After a crash the index points to bytes that do not exist', 'The bytes are stored twice', 'The checksum is slower'], 1, 'The card in the catalogue and the empty shelf.', 'Readers are sent to something that is not there. The other order leaves unused bytes after a crash, which only cost some space until the cleaner comes.')
K.quiz('m', 'Three copies or 4 + 2 coded pieces: which statement is right?', ['The copies survive more failures', 'Both survive two failures, and the pieces need half the space', 'The pieces are faster to repair', 'The pieces survive four failures'], 1, '36 MB against 18 MB.', 'Two of three copies or two of six pieces may be lost. The repair is the weak side of the pieces, since four of them must be read to rebuild one. Four failures would leave two pieces, and four are needed.')
K.quiz('m', 'Two programs read the same object, change it and write it back. How do you avoid a lost change?', ['Write twice', 'Write only if the ETag is still the one you read, and otherwise read again', 'Use a longer key', 'Wait one second before writing'], 1, 'Status 412.', 'The condition makes the store refuse the later writer, who then repeats with the new content. Waiting only makes the accident rarer. Strong consistency does not help here, because both reads were correct when they happened.')
K.quiz('h', 'The bill for a bucket is twice as high as the sum of all listed objects suggests. What is the likely cause?', ['The keys are too long', 'Unfinished multipart uploads and old versions that a normal listing does not show', 'The CDN stores copies', 'Checksums'], 1, 'Things that are there and invisible.', 'Both take space and cost money until a rule removes them. Copies at the CDN are on the bill of the CDN. Keys and checksums take a few bytes.')
K.quiz('h', 'By what factor does the risk of losing an object with three copies fall if the repair takes 6 hours and not 24?', ['4', '8', '16', '24'], 2, 'Two more disks must fail in the window.', 'The window enters twice, so (24 ÷ 6)² = 16. The answer 4 would be right for two copies, where only one more failure is needed.')
K.quiz('h', 'You delete a photo in your app. The app may crash between the two steps. Which order is better?', ['First the object, then the row', 'First mark the row as deleted, then remove the object', 'Both at the same time', 'Only the row'], 1, 'Which half finished state would a user see.', 'After a crash there is an object that nobody sees, and the cleaner removes it. The other order leaves a row without a picture on every page. There is no common transaction, so the same time does not exist.')
K.quiz('x', 'A team says that it needs no backup, because the store has eleven nines. What do they overlook?', ['The nines are wrong', 'The number covers broken hardware, and not a wrong delete, a program error or a stolen password', 'Backups are required for speed', 'Nothing'], 1, 'Who deletes most files.', 'The store carries out a wrong delete with the same care on all copies. Against that only older versions, locks and a second account help. The nines themselves can be right and still be the answer to another question.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A site has 5 million photos of 2 MB. How many TB do they take? Use 1 TB = 1,000,000 MB.', '10', 'Multiply first.', ['5,000,000 × 2 MB = 10,000,000 MB.', 'Divide by 1,000,000 MB per TB.', eq('10 TB')], check=10)
K.calc('e', 'An object of 60 MB is stored with 6 data pieces and 3 extra pieces. How many MB does it take in total?', '90', 'Size of one piece times all pieces.', ['One piece: 60 ÷ 6 = 10 MB.', 'Pieces: 6 + 3 = 9.', eq('9 × 10 = 90 MB')], check=90)
K.calc('m', 'A file has 800 GB, and at most 10,000 parts are allowed. How large must a part be at least, in MB? Use 1 GB = 1,000 MB.', '80', 'Divide by the number of parts.', ['800 GB = 800,000 MB.', '800,000 ÷ 10,000.', eq('80 MB')], check=80)
K.calc('m', 'A file of 200 MB is sent in parts of 20 MB. Three times a part breaks after exactly half of it. How many MB are sent in total?', '230', 'Each break wastes half a part.', ['Useful bytes: 200 MB.', 'Waste: 3 × 10 = 30 MB.', eq('200 + 30 = 230 MB')], check=230)
K.calc('m', 'A store is designed so that an object is lost with a chance of 1 in 100,000,000,000 per year. You have 500 million objects. How many years pass on average until one is lost?', '200', 'Expected losses per year first.', ['Losses per year: 500,000,000 ÷ 100,000,000,000 = 0.005.', 'Years for one loss: 1 ÷ 0.005.', eq('200 years')], check=200)
K.calc('h', 'With the invented prices of 20 per TB and month in the normal class, 8 in the rare class and 15 per TB read from the rare class: you store 100 TB and read 30 TB of it each month. How much do you save per month with the rare class?', '750', 'Two bills.', ['Normal: 100 × 20 = 2,000.', 'Rare: 100 × 8 + 30 × 15 = 1,250.', eq('2,000 − 1,250 = 750')], check=750)
K.calc('h', 'An index needs 64 bytes for each chunk of 64 MB. How many GB of memory does it need for 2 PB? Use 1 PB = 1,000,000,000 MB and 1 GB = 1,000,000,000 bytes.', '2', 'Number of chunks times 64 bytes.', ['Chunks: 2,000,000,000 ÷ 64 = 31,250,000.', 'Memory: 31,250,000 × 64 = 2,000,000,000 bytes.', eq('2 GB')], check=2)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('planparts', 'm', 'Plan the parts of an upload',
         '<p>Write <code>plan(size, wanted, done)</code>. All sizes are whole MB. size is the size of the file and wanted the part size you would like. A part has at least 5 MB, and there may be at most 10,000 parts, so make the part size larger if you must (whole MB, rounded up). done is a list of part numbers that have already arrived. Return the list of missing parts as tuples <code>(number, start, length)</code>, with numbers from 1. The last part may be shorter.</p>',
         '''
def plan(size, wanted, done):
    # your code here
    return []
''', [("plan(22, 10, [])", [(1, 0, 10), (2, 10, 10), (3, 20, 2)]), ("plan(22, 10, [1, 3])", [(2, 10, 10)]), ("plan(12, 1, [])", [(1, 0, 5), (2, 5, 5), (3, 10, 2)]), ("plan(200000, 5, range(2, 10001))", [(1, 0, 20)]), ("plan(10, 5, [1, 2])", [])],
         '''
def plan(size, wanted, done):
    part = max(wanted, 5, -(-size // 10000))
    have = set(done)
    out = []
    number, start = 1, 0
    while start < size:
        if number not in have:
            out.append((number, start, min(part, size - start)))
        number += 1
        start += part
    return out
''', 'The part size is the largest of three numbers.', '<p>The fourth test has a file of 200 GB. With parts of 5 MB it would need 40,000 parts, so the size grows to 20 MB. The list of finished parts makes the same function useful for the first start and for going on after a break. One warning: the part size must stay the same when you continue, or the numbers mean other pieces of the file. So store it together with the upload.</p>')
K.assign('cleaner', 'm', 'Find orphans and broken rows',
         '<p>Write <code>audit(rows, objects, now)</code>. rows is a dictionary from key to a tuple <code>(state, time)</code>, where the state is <code>waiting</code>, <code>ready</code> or <code>deleted</code>. objects is a dictionary from key to the time at which the object was written. Times are in hours. Return a tuple of two sorted lists: the keys of objects that may be removed, and the keys of rows that must be reported. An object may be removed if its row is deleted, or if it has no row and is more than 24 hours old. A row must be reported if it is ready and has no object.</p>',
         '''
def audit(rows, objects, now):
    # your code here
    return [], []
''', [("audit({'a': ('ready', 0), 'b': ('ready', 0)}, {'a': 1}, 50)", ([], ['b'])), ("audit({}, {'x': 10, 'y': 40}, 50)", (['x'], [])), ("audit({'d': ('deleted', 45)}, {'d': 1}, 50)", (['d'], [])), ("audit({'w': ('waiting', 49)}, {}, 50)", ([], []))],
         '''
def audit(rows, objects, now):
    remove = []
    for key, written in objects.items():
        if key in rows:
            if rows[key][0] == "deleted":
                remove.append(key)
        elif now - written > 24:
            remove.append(key)
    report = [key for key, (state, _) in rows.items() if state == "ready" and key not in objects]
    return sorted(remove), sorted(report)
''', 'Go through the objects first and then through the rows.', '<p>The 24 hours are the important detail. An object without a row may be brand new, with its row about to be written or not yet visible to your reader. If the cleaner removed it at once, it would destroy healthy uploads. A cleaner that deletes needs a waiting time that is much longer than any normal process. In real life let it only report for the first weeks, and read its lists before you let it delete.</p>')

K.must('Split', 'Small facts in the database, large bytes in the object store, connected by a random key.')
K.must('Presigned URL', 'Method, key, limits and end time are signed with a shared secret. What is not signed is not protected.')
K.must('Multipart', 'Part size ≥ file ÷ 10,000 and at least 5 MiB in S3. Repeat single parts. Add a rule that removes unfinished uploads.')
K.must('Write order', 'Bytes first, index entry last. In your app: waiting, object, ready. For deleting: row first, object after.')
K.must('Erasure coding', 'k + m pieces survive m losses with (k + m) ÷ k times the space. A repair reads k pieces.')

T = K.topic(
    slug='sd-blob-storage', topic='sd-blob-storage', step=(1, 'In front of the servers', 'sd-b1', 'Load balancers, caches, the edge and object storage: the parts that carry most of the traffic of a large site.', 'Intermediate'),
    title='Object and blob storage', short='Object storage', badge='2.4', minutes=120,
    lead='The home of pictures, videos and backups. Why large files leave the database, how a signed address lets a phone upload past your server, how parts survive a broken connection, what an object store looks like inside, how coded pieces are as safe as copies for half the space, and how to protect data from rot and from yourself.',
    desc='Object storage, blob, bucket, S3, presigned URL, HMAC, multipart upload, range request, ETag, GFS, Haystack, index and data, strong consistency, conditional write, durability, eleven nines, erasure coding, Reed-Solomon, f4, checksum, scrubbing, versioning, lifecycle, storage classes, orphans',
    summary='From a folder on a server to an object store: signed and multipart uploads, the inside of the store, erasure coding, bit rot and a complete photo service.',
    keywords=['object storage', 'S3', 'presigned URL', 'multipart upload', 'erasure coding', 'durability', 'GFS', 'checksum'],
    recap='<p>Give permission with a signature, send large files in parts, write the bytes before the entry, spread pieces over buildings, and keep older versions against your own mistakes.</p>',
    added='2026-12-25')
