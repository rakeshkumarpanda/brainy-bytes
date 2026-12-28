# Interviews 8.8: video streaming and file sync. Checked against RFC 8216 (HTTP Live Streaming, August 2017: playlists, EXTINF,
# BANDWIDTH as the peak rate), "SVE: Distributed Video Processing at Facebook Scale" (SOSP 2017), "Per-Title Encode
# Optimization" (Netflix, 14 December 2015), the Open Connect overview of Netflix, "A Buffer-Based Approach to Rate
# Adaptation" (Huang et al., arXiv 1401.2209), "Streaming File Synchronization" (Dropbox, 10 July 2014), "Rewriting the heart
# of our sync engine" (Dropbox, 9 March 2020), "Testing our new sync engine" (Dropbox, 20 April 2020) and FastCDC (USENIX ATC
# 2016). All loads of the design are ours. The programs ran on Postgres 16, Python 3 and ffmpeg 6.1.1. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-media')
K = Kit()

HLS = r'''
# A tiny streaming service: cut a film into pieces, make three sizes, and play it over real HTTP.
import functools
import os
import pathlib
import re
import subprocess
import tempfile
import threading
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
home = pathlib.Path(tempfile.mkdtemp())
film = home / "upload.mp4"                                     # 12 seconds, drawn by ffmpeg itself
subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=12",
                "-c:v", "libx264", "-preset", "ultrafast", str(film)], check=True)

ladder = {"144p": (256, 144, 100), "240p": (426, 240, 250), "360p": (640, 360, 600)}        # width, height, kbit per second
main = ["#EXTM3U"]
for name, (w, h, kbps) in ladder.items():
    (home / name).mkdir()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(film), "-vf", f"scale={w}:{h}", "-c:v", "libx264", "-preset", "veryfast",
                    "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{kbps}k", "-g", "48", "-keyint_min", "48", "-sc_threshold", "0",
                    "-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod", str(home / name / "list.m3u8")], check=True)
    main += [f"#EXT-X-STREAM-INF:BANDWIDTH={kbps * 1200},RESOLUTION={w}x{h}", f"{name}/list.m3u8"]
(home / "film.m3u8").write_text("\n".join(main) + "\n")


class Files(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Files, directory=str(home)))
threading.Thread(target=server.serve_forever, daemon=True).start()


def get(path):
    return urllib.request.urlopen(f"http://127.0.0.1:{PORT}/{path}").read()


print(get("film.m3u8").decode())
print(get("144p/list.m3u8").decode())
for name in ladder:
    sizes = [len(get(f"{name}/{piece}")) for piece in re.findall(r"^\S+\.ts$", get(f"{name}/list.m3u8").decode(), re.M)]
    print(f"{name}: {len(sizes)} pieces, {sum(sizes) // 1000} KB")


def play(net):                                                 # net: kbit per second that the line gives for each piece
    speed, shown = net[0], []
    for n, now in enumerate(net):
        fits = [k for k, (_, _, kbps) in ladder.items() if kbps * 1.2 <= speed * 0.8]
        choice = fits[-1] if fits else "144p"
        get(f"{choice}/list{n}.ts")                            # any size can follow any other, the cuts are at the same second
        shown.append(choice)
        speed = now                                            # measured while loading, used for the next piece
    return shown


print("good line:    ", *play([2000] * 6))
print("train, tunnel:", *play([2000, 2000, 300, 150, 1500, 1500]))
server.shutdown()
'''

SYNC = r'''
# Two laptops share a folder. The server keeps blocks by their fingerprint, and a list of files with numbers.
import hashlib
import json
import os
import random
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

PORT, BLOCK = int(os.environ.get("SD_HTTP_PORT", "8601")), 4096
db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE block (hash text PRIMARY KEY, data bytea NOT NULL)")
db.execute("CREATE TABLE file (path text PRIMARY KEY, number bigint NOT NULL, blocks text[] NOT NULL)")
db.execute("CREATE SEQUENCE journal")
lock = threading.Lock()                                        # one connection for all requests


def commit(path, blocks, parent):
    have = {h for h, in db.execute("SELECT hash FROM block WHERE hash = ANY(%s)", (blocks,))}
    need = [h for h in dict.fromkeys(blocks) if h not in have]
    if need:
        return {"need": need}
    if parent == 0:                                            # a new file
        sql = "INSERT INTO file VALUES (%s, nextval('journal'), %s) ON CONFLICT DO NOTHING RETURNING number"
        row = db.execute(sql, (path, blocks)).fetchone()
    else:                                                      # only if nobody was faster than we
        sql = "UPDATE file SET blocks = %s, number = nextval('journal') WHERE path = %s AND number = %s RETURNING number"
        row = db.execute(sql, (blocks, path, parent)).fetchone()
    return {"number": row[0]} if row else {"conflict": True}


def changes(after):
    return db.execute("SELECT path, number, blocks FROM file WHERE number > %s ORDER BY number", (after,)).fetchall()


class Server(BaseHTTPRequestHandler):
    wbufsize = -1

    def do_POST(self):
        data = self.rfile.read(int(self.headers["Content-Length"]))
        with lock:
            if self.path == "/block":
                db.execute("INSERT INTO block VALUES (%s, %s) ON CONFLICT DO NOTHING", (hashlib.sha256(data).hexdigest(), data))
                answer = b"{}"
            elif self.path.startswith("/block/"):
                answer = db.execute("SELECT data FROM block WHERE hash = %s", (self.path[7:],)).fetchone()[0]
            else:
                answer = json.dumps({"/commit": commit, "/changes": changes}[self.path](*json.loads(data))).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(answer)

    def log_message(self, *a):
        pass


def call(path, data=b""):
    return urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", data).read()


def ask(path, *args):
    return json.loads(call(path, json.dumps(args).encode()))


class Laptop:
    def __init__(self, name):
        self.name, self.disk, self.synced, self.seen, self.store = name, {}, {}, 0, {}

    def cut(self, path):
        parts = [self.disk[path][i:i + BLOCK] for i in range(0, len(self.disk[path]), BLOCK)]
        self.store.update({hashlib.sha256(p).hexdigest(): p for p in parts})
        return [hashlib.sha256(p).hexdigest() for p in parts]

    def up(self, path):
        blocks, sent = self.cut(path), 0
        while "need" in (r := ask("/commit", path, blocks, self.synced.get(path, 0))):
            for h in r["need"]:
                call("/block", self.store[h])
                sent += 1
        if "conflict" in r:
            copy = path.replace(".", f" (copy of {self.name}).")
            self.disk[copy] = self.disk.pop(path)
            print(f"  {self.name}: somebody was faster, my version becomes '{copy}'")
            return self.up(copy)
        self.synced[path] = r["number"]
        print(f"  {self.name} up   {path}: {len(blocks)} blocks, {sent} sent, number {r['number']}")

    def down(self):
        for path, number, blocks in ask("/changes", self.seen):
            self.seen = number
            if self.synced.get(path) == number:
                continue
            missing = [h for h in dict.fromkeys(blocks) if h not in self.store]
            self.store.update({h: call("/block/" + h) for h in missing})
            self.disk[path], self.synced[path] = b"".join(self.store[h] for h in blocks), number
            print(f"  {self.name} down {path}: {len(missing)} blocks fetched, number {number}")


server = ThreadingHTTPServer(("127.0.0.1", PORT), Server)
threading.Thread(target=server.serve_forever, daemon=True).start()
asha, bela = Laptop("asha"), Laptop("bela")
text = bytearray(random.Random(7).randbytes(40_000))

print("a new file");           asha.disk["plan.doc"] = bytes(text); asha.up("plan.doc"); bela.down()
print("one word changed");     text[9000:9005] = b"hello";          asha.disk["plan.doc"] = bytes(text); asha.up("plan.doc"); bela.down()
print("a copy of the file");   bela.disk["old.doc"] = bela.disk["plan.doc"]; bela.up("old.doc")
print("both change it while they are offline")
asha.disk["plan.doc"] = bytes(text) + b"from asha";  bela.disk["plan.doc"] = bytes(text) + b"from bela"
asha.up("plan.doc"); bela.up("plan.doc"); bela.down(); asha.down()
print("  equal:", asha.disk == bela.disk, sorted(asha.disk))
print("one letter put in at the front"); asha.disk["plan.doc"] = b"X" + asha.disk["plan.doc"]; asha.up("plan.doc")
server.shutdown()
'''

K.code('abr', r'''
# Three players watch the same film over the same bad line. Each piece lasts 4 seconds.
LINE = [7, 7, 5, 1, 1, 1, 7, 7, 1, 1, 7]              # megabit per second while piece number n is loading
SIZES = [1, 2.5, 5]                                      # megabit for each second of film


def stubborn(speed, buffer):
    return 5


def by_speed(speed, buffer):
    return max([s for s in SIZES if s <= 0.8 * speed], default=SIZES[0])


def by_buffer(speed, buffer):
    return SIZES[0] if buffer < 8 else SIZES[1] if buffer < 14 else SIZES[2]


def watch(choose):
    buffer, speed, stop, shown = 0, 0, 0, []
    for n, line in enumerate(LINE):
        size = choose(speed, buffer)
        load = 4 * size / line                           # seconds until the piece is here
        if n:                                            # the wait before the first picture is not counted
            stop += max(0, load - buffer)
            buffer = max(0, buffer - load)
        buffer = min(buffer + 4, 20)
        speed = line
        shown.append(size)
    return stop, shown


for choose in (stubborn, by_speed, by_buffer):
    stop, shown = watch(choose)
    print(f"{choose.__name__:9} stands still {stop:4.1f} s, average {sum(shown) / len(shown):.1f} megabit")
    print("         ", *shown)
''')

CDC = r'''
# Cut a file into blocks in two ways, put one byte in at the front, and see how much must be sent again.
import hashlib
import random

dice = random.Random(1)
file = dice.randbytes(60_000)
gear = [dice.getrandbits(32) for _ in range(256)]        # one random number for each possible byte


def fixed(data, size=2048):
    return [data[i:i + size] for i in range(0, len(data), size)]


def by_content(data, low=512, high=8192):
    parts, start, h = [], 0, 0
    for i, byte in enumerate(data):
        h = ((h << 1) + gear[byte]) & 0xFFFFFFFF         # only the last 32 bytes have a say
        long_enough = i + 1 - start >= low
        if long_enough and h >> 21 == 0 or i + 1 - start == high:       # true for about 1 of 2,048 places
            parts.append(data[start:i + 1])
            start = i + 1
    if start < len(data):
        parts.append(data[start:])
    return parts


def again(cut, old, new):
    known = {hashlib.sha256(p).digest() for p in cut(old)}
    fresh = [p for p in cut(new) if hashlib.sha256(p).digest() not in known]
    return f"{len(cut(new))} blocks, {len(fresh)} to send, {sum(map(len, fresh))} bytes"


changes = {"one byte at the front": b"X" + file, "ten bytes in the middle": file[:30_000] + b"0123456789" + file[30_000:],
           "one byte replaced": file[:30_000] + b"X" + file[30_001:]}
for name, new in changes.items():
    print(name)
    print("   equal size:", again(fixed, file, new))
    print("   by content:", again(by_content, file, new))
'''

NOTES = '''Video service, agreed in the first five minutes

Users          people who upload, very many more people who watch
Functions      1. upload a video     2. watch it on any device and any line     3. see title, length and number of views
Not now        comments, recommendations, advertising, live (asked for later)
Load, watch    100 million people a day, 40 minutes each, three times the average in the evening
Load, upload   500,000 videos a day, 6 minutes each
Start          the first picture within 2 seconds
While playing  the film should almost never stand still, a softer picture is better than a turning wheel
After upload   to be seen within a few minutes in at least one size
Never          a lost original'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clarify', 'One film, a thousand kinds of screens', f'''
<h3>Sunday evening on the train</h3>
<p>Asha sits in the train and watches a film on her phone. Fields fly past, then a small town, then the train enters a tunnel. The picture becomes a little soft, as if somebody had breathed on the glass, and the film goes on. After the tunnel it is sharp again. She has not noticed anything. At home her father watches the same film on a screen as wide as his arms. Both get it from the same service, from the same second of the same file, and yet hardly a byte that goes to him is the same as the ones that go to her.</p>
<p>In the same train sits Bela with a laptop. He writes a report in a folder that he shares with a colleague. In the tunnel he goes on writing. When the train comes out, his sentences appear on the other laptop, 800 kilometres away, within seconds. The file is 200 megabytes large because of the pictures in it, and his poor line would need ten minutes for that. It takes one second.</p>
<p>These are two products, and we put them into one chapter on purpose. In both the bytes are huge and simple, while the truth about them is a small list. Both cut the large thing into pieces and give each piece a name that never changes its meaning. If you have understood this once, you have both cases in your hand. We begin with the video.</p>
<h3>The simple version, and where it hurts</h3>
<p>One server with one large disk. The uploader sends a file, the server stores it, and the viewer downloads it while watching. For a school with thirty films this is a fine solution, and you should say so in the interview.</p>
<p>First pain: the line of the server. A film in good quality needs about 4 megabit for each second. A server with a line of 10 gigabit per second can serve 10,000 ÷ 4 = 2,500 people at once. One popular film has more viewers than that on a Sunday evening. Notice that the processor has almost nothing to do. The pipe is full.</p>
<p>Second pain: the line of the viewer. In the tunnel Asha gets 1 megabit per second. A film of 4 megabit then needs four seconds of loading for each second of watching. No server in the world changes this. Somebody must make a smaller film for her.</p>
<p>Third pain: the format. A camera writes a file that it finds practical, and an old television cannot read it. And there is a fourth one, which people forget. A film of 4 gigabytes takes an hour to upload from a bad line. If the connection breaks after 55 minutes, the simple version begins again at zero.</p>
<h3>The picture that carries this chapter</h3>
<p>Think of a long novel and a printer who sends it to readers in the post. He could send the whole book, 800 pages, and if the parcel gets lost, everything is lost. Or he sends one chapter after the other, each in its own envelope, with a list of contents in front. If a reader has weak eyes, the next chapter comes in large print. If he moves house in the middle, the remaining chapters go to the new address. The chapters are the pieces, the list of contents is called a playlist, and the large print is another size of the same piece. The picture lacks one thing. A reader does not mind waiting for the next envelope until tomorrow. A viewer has four seconds.</p>
<p>The four pains also tell us that there is no single trick that solves the case. More servers help against the first one and do nothing for the tunnel. Smaller films help in the tunnel and do nothing for a dead disk. Whenever you add something in the interview, say which of the pains it takes away. We will do the same, and we will find that one decision, cutting the film into pieces, helps against all four of them.</p>
<h3>Clarify</h3>
<p>Following the method, ask first which side matters more, uploading or watching. For most services it is watching, by a factor of a thousand. Ask whether films are uploaded by everybody or made by a studio. With a studio there are few films, known in advance, so everything can be prepared at night. With everybody there are half a million a day, and most of them are seen by nine people. Ask how soon after the upload a video must be visible. Ask what is worse, a soft picture or a stop. Nearly everybody finds the stop worse, and this one answer decides the design of the player.</p>
<p>Live transmission is a case of its own, because nothing can be prepared. Put it on the list of things for later, and say that you will come back to it. We do so in the lesson about the way to the viewer.</p>
{tmpl('notes after five minutes', NOTES)}
<h3>What people get wrong at the start</h3>
<p>The usual wrong start is to talk about the database for the videos. Videos do not belong into a database. A database is good at small things that change and must fit together. A film never changes and nobody searches inside it with a query. So separate them in the first minute: large, unchanging bytes go into an object store, and the small list that says what they are goes into the database. The second mistake is to forget that the viewer has a computer too. In this design the cleverest decision, which piece to ask for next, is made on the phone.</p>
{see('system-design', 'sd-blob-storage', 'Object storage', 'How large files are stored so that no disk can take them along when it dies.')}
''', kw=['video streaming', 'file sync', 'requirements', 'bitrate', 'segments', 'playlist'])

K.lesson('numbers', 'Tiny lists and rivers of bytes', f'''
<h3>The library and its catalogue</h3>
<p>A big library has kilometres of shelves in the cellar and one small room with the catalogue. If the catalogue burns, the books are all still there and nobody finds anything. If you want to know which books exist, you never go into the cellar. The two parts are cared for by different people with different tools. Trucks for one, a careful hand for the other. We now measure both parts of our service, and you will see that they differ by a factor of hundreds of thousands.</p>
<h3>Estimate by hand</h3>
<p>Begin with watching. 100 million people watch 40 minutes a day each, which makes 4 billion minutes. A day has 1,440 minutes, so on average 4,000,000,000 ÷ 1,440, about 2.8 million people, are watching at any moment. In the evening it is three times as many, 8.3 million. At 4 megabit per second for each, this is 33 million megabit, or 33 terabit per second. A server that really sends 10 gigabit per second would have to stand there 3,300 times, and all of this traffic would have to leave through the walls of our data centre.</p>
<p>Now uploading. 500,000 videos with 6 minutes each are 3 million minutes of film a day. An original from a phone may have 8 megabit per second, which is 60 megabytes for a minute. So the originals take 180 terabytes a day. We make five sizes with 5, 2.5, 1.2, 0.6 and 0.3 megabit per second. Together that is 9.6 megabit, or 72 megabytes for a minute, and 216 terabytes a day. The sum is about 400 terabytes a day, and close to 145 petabytes a year, before any second copy.</p>
<p>And the catalogue. A video needs a title, an owner, a length, a state and a few links, perhaps 2 kilobytes. 500,000 × 2 kilobytes = 1 gigabyte a day. The bytes are 400,000 times larger than the list that describes them.</p>
{table(['What', 'Number', 'So'], [
    ['Watching in the evening', '8.3 million people, 33 Tbit/s', 'Not from our data centre, but from copies near the viewers'],
    ['New bytes', '400 TB per day', 'An object store, and rules for what may be moved to cheap storage'],
    ['Encoding', '3 million minutes of film a day in five sizes', 'Thousands of processors, so a queue and many workers'],
    ['List of videos', '1 GB per day', 'An ordinary database'],
    ['Requests to start a film', 'some thousand per second', 'App servers and a cache']])}
<p>How many processors does the encoding need. Say that one minute of film in all five sizes costs 5 minutes of one processor core. Then 15 million core minutes are needed each day, and 15,000,000 ÷ 1,440 is about 10,400 cores that never rest. This is a large bill, and it is why the lesson on encoding also speaks about work that one can leave out.</p>
<h3>The calls</h3>
{cfg('the calls of the video service', """POST /v1/videos                         {"title": "Goats in the snow", "size": 380000000}
201 Created   {"video": "v-71", "upload": {"id": "u-9", "part_size": 8000000, "urls": [...]}}

PUT  <signed address at the object store>          one part, sent past our servers, repeated alone if it fails
POST /v1/videos/v-71/complete           {"parts": [...]}
202 Accepted  {"state": "encoding"}

GET  /v1/videos/v-71
200 OK        {"state": "ready", "title": "Goats in the snow", "playlist": "https://cdn.example/v-71/film.m3u8?token=..."}

GET  https://cdn.example/v-71/film.m3u8            the list of sizes
GET  https://cdn.example/v-71/360p/list3.ts        one piece of 4 seconds""", None, 'text')}
<p>Our own servers see only small messages. The bytes go directly to the object store on the way in and come from the CDN on the way out. The addresses for the upload are signed. This means that the server puts a calculated mark into the address, and the store accepts it for one hour without asking us. The film is uploaded in parts of 8 megabytes, so a broken line costs one part and not 55 minutes.</p>
<p>There are good reasons for a video to have an address that nobody can guess and a state that everybody can ask for. The uploader wants to know how far the work is. The viewer who comes too early should read &ldquo;still being prepared&rdquo; and not find an error. So the state is a part of the answer from the first day, and the app asks again after some seconds as long as it says encoding.</p>
<h3>The data</h3>
<p>The table video has one row for each video with owner, title, length, state, and the place of the original. The state goes from uploading through encoding to ready, or to failed. A second table has one row for each size of each video with its state, so that the video can be shown as soon as the first size is done. The number of views does not belong into this row. A popular video would get thousands of changes per second on one row, the hot row from the ticket shop. Views are counted as a stream of events and added up each minute.</p>
<h3>Grow the drawing</h3>
<p>Let the design grow from one server to the full picture. Watch how the bytes move away from the app servers, first on the way in and then on the way out. Then switch boxes off and see that somebody who is watching hardly notices anything.</p>
{viz('sdygrowmedia')}
<p>When the encoders stand still, all finished films play as before. When the database is gone, a running film goes on to its end, because the player has the list and needs nobody else. This independence was not an extra effort. It is a result of the fact that pieces never change. A thing that never changes can be copied anywhere, and no copy can be out of date.</p>
<h3>One film, step by step</h3>
<p>Asha uploads a video about goats. The app server writes a row with the state uploading and gives back signed addresses. Her phone sends 48 parts to the object store. It reports that it is finished, the state becomes encoding, and tasks go into the queue. Workers cut and encode. After a minute the small size is ready, and the state allows people to watch. Bela opens the page. The app server gives him the address of the playlist. His player loads the list from the CDN, takes the first piece in a small size to begin quickly, measures the line, and changes to a better one.</p>
<p>There is a common belief that such a service needs an especially clever protocol for sending video. For films that lie ready, ordinary HTTP with small files is what most of it is made of. It is easy to underestimate how good this is. Every proxy, every cache and every CDN in the world already understands it.</p>
{see('system-design', 'sd-numbers', 'Numbers every engineer uses', 'Bits and bytes, and how a daily number becomes a peak.')}
''', kw=['estimation', 'bandwidth', 'signed URL', 'multipart upload', 'object store', 'metadata', 'view counter'])

K.lesson('encode', 'Cutting the film for many hands', f'''
<h3>Peeling potatoes for a wedding</h3>
<p>For a wedding there are three sacks of potatoes to be peeled. If you give each sack to one cook, three people work all morning and five others stand beside them. If the cook with the largest sack cuts his finger, somebody has to take over the whole sack. Now pour the potatoes into buckets. Everybody takes a bucket, brings it back and takes the next. All eight work, the kitchen is ready early, and a cut finger costs one bucket.</p>
<p>The potatoes are the minutes of film, the buckets are pieces of a few seconds or minutes, and the cooks are servers. Making a new version of a film in another size or format is called transcoding, and it is hard work for a processor. The picture hides one difficulty. Potatoes have nothing to do with each other, but pictures in a film do.</p>
<h3>Why a film cannot be cut anywhere</h3>
<p>A film shows 24 or more pictures per second, and two neighbours are almost equal. So a video format stores a whole picture only now and then, and for the others it stores what has changed since the last one. The whole picture is called a key frame. If you cut the film between two key frames, the second part begins with &ldquo;the same as before, and the ball a little to the left&rdquo;, and nobody knows what was before. So cuts are possible only at a key frame. When we encode, we force one at each cut, for example every four seconds, and at the same places in all sizes. Then each piece can be decoded alone, and piece 7 in a small size fits exactly behind piece 6 in a large one.</p>
<h3>Whole films and buckets</h3>
<p>Take a film of 12 minutes, three sizes and six workers. Let one worker need one minute for each minute of film in one size. As whole films there are three tasks of 12 minutes. Three workers are busy, three stand idle, and we wait for 12 minutes. In pieces of two minutes there are 18 tasks of 2 minutes, and 18 × 2 ÷ 6 = 6 minutes. Check it, and then let a worker die in minute 11.</p>
{viz('sdydag')}
<p>With whole films the accident cost 11 minutes of work, and the film was ready after 24 minutes in place of 12. With short pieces it cost one minute, and the film was ready after 14. So small tasks do two things at the same time. They fill all workers, and they make a failure cheap. In a system with thousands of machines a failure is an everyday event, and the second reason weighs as much as the first.</p>
<p>The line in which the tasks wait is a queue. A worker takes a task and has a limited time for it. If it does not report back, the task becomes visible again, and another worker takes it. So a task may be done twice. Here this is harmless without any trick, because the result is written under a name made from video, size and number of the piece, and the second result simply replaces an equal first one.</p>
<h3>Tasks that wait for others</h3>
<p>Encoding is only one step. The file is checked, sound and picture are separated, small preview pictures are made, somebody looks for forbidden content, and at the end the lists are written. Some steps need the result of others, and some can run side by side. You can draw it as boxes with arrows that never go in a circle. This drawing is called a directed acyclic graph, or DAG. The program that follows the arrows and starts each step as soon as its inputs are ready is a workflow engine, which we built in an earlier chapter.</p>
{story('Billions of small tasks', 'October 2017, Facebook at SOSP', '<p>The paper about SVE describes how Facebook processes uploaded videos. There were tens of millions of uploads a day, which made billions of tasks. A video post caused 153 tasks on average. The older system handled the file as a whole, one step after the other. The new one cuts the video into segments of, for example, 10 seconds and begins to work while the upload is still running. The time until a video was ready became 2.3 to 9.3 times shorter. Under too much load the system first puts off the tasks that nobody is waiting for.</p>', 'https://www.cs.princeton.edu/~wlloyd/papers/sve-sosp17.pdf')}
<p>Two ideas in it are worth stealing. Work can begin before the upload ends, because the first pieces are already there. And not all tasks are equal. The small size that lets people watch at all goes first, and the beautiful size for large screens can wait until the night.</p>
<h3>How large should each size be</h3>
<p>The list of sizes and their megabits per second is called the encoding ladder. A simple service uses the same ladder for everything. But a cartoon with flat colours looks perfect with very few bits, while a football match with rain and thousands of moving faces needs many. So you can measure each film with some trial runs and choose a ladder of its own.</p>
{story('A ladder for each film', '14 December 2015, Netflix', '<p>Netflix had used one fixed ladder for all titles, with 5,800 kilobit per second at the top. The team described that this was too much for simple titles and too little for difficult ones. It began to analyse each title. A cartoon such as BoJack Horseman needs far fewer bits. For an average episode of Orange is the New Black the highest stream in full HD went down to 4,640 kilobit per second, 20 percent less, at the same quality.</p>', 'https://netflixtechblog.com/per-title-encode-optimization-7e99442b62a2')}
<p>Do the sum for us. 20 percent of 33 terabit per second are 6.6 terabit that nobody has to carry. A little more work once for each film saves something each time that it is watched. For a video with nine viewers it is not worth it. So the popular ones get the careful treatment and the others a quick one. The number of views is known after some hours, so a job looks for the videos that are rising and encodes them again, better.</p>
<h3>What can go wrong in the kitchen</h3>
{field('the encoders', [
    ['One strange file kills each worker that touches it', 'Count the attempts for each task. After the third one put it aside and look at it, or one bad video stops the whole kitchen'],
    ['A flood of uploads after a big event', 'Encode only the smallest size first for all, and the others later. The queue may grow, the time until something can be watched may not'],
    ['Uploaded files try to attack the program that reads them', 'Run each encoder in a closed room without network and with little memory'],
    ['A new encoder version makes green pictures', 'Encode one percent with it and compare the quality by machine before all others follow']])}
<p>&ldquo;Encode when somebody asks for it&rdquo; sounds like a saving, and for rare sizes of rare films it is one. But the first viewer waits, and encoding in the moment of watching must be faster than the film itself. The usual mix is this: make the common sizes for all in advance, and the expensive ones only for films that people really watch.</p>
{see('system-design', 'sd-queues', 'Queues', 'Workers, time limits for tasks, and the place for tasks that always fail.')}
''', kw=['transcoding', 'key frame', 'GOP', 'DAG', 'workers', 'queue', 'encoding ladder', 'per title encoding', 'SVE'])

K.lesson('play', 'The clever part sits in the phone', f'''
<h3>Water in the desert</h3>
<p>A traveller walks from well to well. On good days he fills all his bottles, since he does not know what the next well will give. When the wells become poor, he drinks from the bottles, takes smaller sips and buys the cheaper, cloudy water. He must never stand in the sand with empty bottles. How pure the water is matters much less to him than that there is some.</p>
<p>The wells are the changing speed of the line, and the bottles are the buffer, a stock of film that is already loaded and not yet shown. The cloudy water is the small size. The traveller is the player, a program in the phone or in the browser. In one point he is better off than we are: he sees his bottles and can also ask other travellers about the next well. The player knows only the past.</p>
<h3>Why the server should not decide</h3>
<p>One could imagine a server that watches each viewer and sends the right quality. With 8.3 million viewers it would need a memory for each of them, and it would still learn about the tunnel later than the phone. So the service offers all sizes and a list, and the phone chooses for each piece anew. The server becomes a plain place with files. This is called adaptive streaming.</p>
<p>The list has a standard form. In HTTP Live Streaming, HLS for short, there is a main playlist that names the sizes, each with the highest speed that it needs, and for each size a playlist that names the pieces and how many seconds each one lasts. Both are small text files. The next program builds a real service from them. The tool ffmpeg draws a film of twelve seconds, encodes it in three sizes with a cut every two seconds, and a small player loads it over HTTP.</p>
{real('hls', HLS, {18: 'The encoding ladder, small enough for a quick test.', 23: 'A key frame every 48 pictures, so every 2 seconds, in all sizes at the same place.', 24: 'ffmpeg writes the pieces and the playlist of this size.', 25: 'The main playlist names the peak speed of each size. We add 20 percent for safety.', 52: 'Take the best size that needs at most 80 percent of the measured speed.', 54: 'The heart of adaptive streaming: the size changes, the number of the piece goes on.'},
       why='Besides your language you need the free tool ffmpeg.', needs=('http',))}
<p>Read the first two blocks of the output. This is all that a player gets, and you can read it with your own eyes. EXTINF gives the length of each piece, and ENDLIST says that nothing more will come. Then the three sizes with 192, 419 and 964 kilobytes for the same twelve seconds. On the good line the player takes the large size all the time. In the tunnel it reacts one piece too late, because it asks for piece 3 with the speed that it measured during piece 2. Then it takes two small ones and goes up again.</p>
<h3>How the buffer saves you</h3>
<p>Put numbers to it. A piece holds 4 seconds of film. In the size with 5 megabit per second it has 20 megabit. On a line with 2 megabit per second it takes 10 seconds to load. While it loads, the viewer watches 10 seconds from the buffer. If the buffer holds 6.3 seconds, the picture stands still for 3.7 seconds. After that the new piece adds 4 seconds. So there is a simple condition for a line that lasts: loading must take less than 4 seconds for each piece, or the stock shrinks.</p>
{fx('The condition of the player', '<p>time to load = length of a piece × size ÷ speed of the line</p>', 'If it is longer than the length of the piece, the buffer shrinks. If it is longer than the buffer, the film stops.', key=True)}
<p>Type your own line and compare three kinds of players. The last example is a line that jumps up and down, as when many people share one mast.</p>
{viz('sdyabr')}
<p>The first player always asks for the best size and stands still for almost a minute. The second one looks at the speed of the last piece. On the train it never stops. On the jumping line it is fooled each time: it measures 7, asks for the large size, and gets 1. It stands still for more than a minute. The past was a bad guide. The third one does not look at the speed at all. It looks at its bottles. Below 8 seconds it takes the small size, below 14 the middle one, and only then the large one. Try the jumping line with it.</p>
{run('abr')}
<p>The program sends the same three players through two tunnels. The stubborn one stands still for 76.6 seconds. The one that follows the speed goes through the first tunnel well, because the line became worse in two steps. At the second one it is surprised with the large size in its hands and stands still for 16.3 seconds. Its average is 2.6 megabit. The one that follows the buffer never stops, and it shows only 1.4 megabit on average, since it hardly dares to take more while its stock is small. Nobody wins in everything. More care costs sharpness. Change the limits 8 and 14 to 6 and 10 and see how the balance moves. Real players mix both signals: at the beginning there is no buffer to look at, so the speed counts, and later the buffer has the greater say.</p>
{story('Looking only at the buffer', 'January 2014, Netflix and Stanford', '<p>Huang and others studied players that estimate the speed of the line, and found that such estimates are often wrong when the line changes a lot. They proposed to choose the quality from the buffer alone and to use the speed only at the beginning. In a test with real viewers of Netflix the film stopped 20 percent less often than with the player used at that time, while the average quality stayed the same. Their pieces lasted 4 seconds, and the buffer held up to 240 seconds.</p>', 'https://arxiv.org/html/1401.2209')}
<h3>The first two seconds</h3>
<p>Before the first picture there is a small chain: ask the app server, get the playlist, get the list of one size, load a piece. Four trips at 50 milliseconds are 200 milliseconds before any film moves. Then a piece of 4 seconds in the smallest size has 0.3 × 4 = 1.2 megabit and needs a quarter of a second on a line of 5 megabit. So begin small and grow. A soft picture for four seconds after half a second is better than a sharp one after three. Many services load the first piece of the next video while you still watch this one.</p>
<h3>How long should a piece be</h3>
<p>Short pieces let the player react quickly. But each piece is a request, and each begins with an expensive whole picture. The standard from 2017 calls 10 seconds typical, and today many services use between 2 and 6. With 4 seconds our 8.3 million viewers send about 2 million requests per second. This is a job for a CDN, and it brings us to the next lesson.</p>
<p>Keep the traveller in mind when somebody says that streaming needs a fast line. It needs a line that is on average a little faster than the film, and enough bottles for the way between.</p>
''', kw=['HLS', 'adaptive bitrate', 'buffer', 'player', 'm3u8', 'rebuffering', 'startup time', 'segment length', 'ffmpeg'])

K.lesson('edge', 'A bakery in every street', f'''
<h3>Fresh rolls before breakfast</h3>
<p>A town could have one giant bakery at the edge of the motorway. At seven in the morning all people would drive there at the same time, and all of them would stand in the same jam. So there is a small shop in every street. A van fills them at four, when the roads are empty. The small shops do not have everything. They have rolls and the ten breads that everybody wants, and for the rare one with walnuts you wait until tomorrow or drive to the motorway.</p>
<p>Our giant bakery is the object store, the shops are servers in many cities, and the van is the copying at night. Together the shops are a CDN, a content delivery network. The picture fits well, with one difference: a film that is sold is still there. One copy in a city can serve a million people.</p>
<h3>What it takes away from us</h3>
<p>We calculated 33 terabit per second in the evening. If 97 of 100 bytes come from the shops, only 3 percent reach the object store, about 1 terabit per second. If the share falls to 94 percent, that is 2 terabit. It looks like a small change at the shops, and it is twice the load at the back. So the number to watch is not how many hits there are but how many misses.</p>
<p>What makes our bytes such good goods for a CDN is that they never change. The piece 360p/list3 of video 71 is the same tomorrow. So every copy may be kept as long as there is room, and nobody ever has to ask whether it is still fresh. If a film must be encoded anew, it gets a new address. Only the playlist may change. The bytes are forever, the list is small and young. This is the thought that you will meet again with the files.</p>
<h3>Which films lie in the shop</h3>
<p>People do not watch evenly. On a normal evening a small part of all films makes up most of the watching, and a very long tail is seen by a few each. Work with a small model. A shop has room for 100 terabytes. An hour of film in all sizes takes 4.3 gigabytes, so there is room for about 23,000 hours. If you choose the right ones, they may cover 90 percent of what a city watches. The art is in choosing.</p>
<p>There are two ways. The shop can wait until somebody asks, fetch the piece from the back and keep it, throwing out what has not been asked for in a long time. This needs no planning and suits a service where anybody uploads and nobody knows what will be loved tomorrow. Or somebody calculates each night what will be watched tomorrow in this city and brings it there in advance. This suits a studio with some thousand titles.</p>
{story('Filling the shelves at night', 'Open Connect overview, Netflix, read in December 2026', '<p>Netflix runs its own network of delivery servers. It places them at points where networks meet and offers them free of charge to internet providers, inside whose networks they then stand. Because the company knows well what its members will watch, it fills the servers in advance, during a time window with little traffic. The control, the choice of the server for each viewer and the programs around it run in the cloud of AWS, while the video itself comes from these servers.</p>', 'https://openconnect.netflix.com/Open-Connect-Overview.pdf')}
<h3>The minute when everybody comes</h3>
<p>A new episode appears at nine, and the shop does not have it yet. In the first second 10,000 people in one city ask for piece 1. If the shop passes each request on, 10,000 equal requests hit the object store. It should send one and let the others wait for this answer. The technique is called request collapsing, and a further layer of larger shops in between, called a shield, collapses the requests of many cities again. Even simpler is it to bring the first pieces of such an episode there the evening before.</p>
<h3>Who may watch</h3>
<p>A film behind a paid account must not be open to all, and the CDN does not know our users. So the app server signs the address of the playlist: this film, this viewer, valid for six hours. Every server of the CDN can check the signature without asking us. It is the same trick as the signed pass at the door of the waiting room. A person can still give the address to a friend for these hours. Films of studios are therefore encrypted as well, and the key is given out separately by a server that knows the account. This is called digital rights management. In the interview one sentence about it is enough.</p>
<h3>Live</h3>
<p>Now the promised question. A football match is happening right now. The camera sends one stream to us, over two separate lines if it matters. The encoder makes pieces as they come and adds each new one to the playlist. The players load the list again every few seconds and find a new line at its end. All else stays the same, the same pieces, the same CDN, the same player.</p>
<p>But the buffer becomes a delay. The encoder needs one whole piece of 4 seconds before it can send it. The way through the network takes a second or two. The player wants three pieces in stock, 12 seconds. So the goal arrives at the viewer some 18 seconds after it was scored, and the neighbour with an antenna cheers earlier. To shorten this, cut pieces into parts of a third of a second and pass on each part while the next is being made. Then the delay falls to a few seconds, and with it the stock. Every second of delay that you give up is a bottle that you leave at home.</p>
<p>If people have to talk to each other, a few seconds are already too many. A video call uses other tools: it sends pictures directly, mostly without repeating lost ones, and accepts a disturbed picture. So ask what live means before you design it. Watching together, betting and talking are three different systems.</p>
{versus('Three kinds of moving pictures', ['', 'Film', 'Live match', 'Call'], [
    ['Delay that is fine', 'none visible, all is ready', '5 to 20 seconds', 'below half a second'],
    ['Stock in the player', '30 seconds and more', 'some seconds', 'almost none'],
    ['Lost data', 'load again', 'load again if there is time', 'go on without it'],
    ['Copies in the cities', 'yes, for months', 'yes, for minutes', 'no, everybody sees something else']],
    'The delay that you allow decides what you can build.')}
<p>In words: with a film we have all the time in the world and use it for quality. With a match we trade some seconds of delay for a calm picture. In a call there is no time for a second attempt, and so everything that we built in this lesson is of no use there.</p>
<p>Some people think that a CDN is an extra for rich companies, added at the end. For video it is the first thing after the disk. You can rent it from the first day, and it costs money only for each byte that is watched.</p>
{see('system-design', 'sd-cdn-edge', 'CDNs and the edge', 'How a CDN finds the nearest server, what it keeps, and how misses are bundled.')}
''', kw=['CDN', 'Open Connect', 'cache hit rate', 'popularity', 'request collapsing', 'live streaming', 'latency', 'signed URL', 'DRM', 'WebRTC'])

K.lesson('chunk', 'A folder on two laptops: sending only the difference', f'''
<h3>Correcting a letter by telephone</h3>
<p>Your grandmother has a printed copy of a long letter of yours, and you have found a mistake on page 7. You would not read the whole letter to her on the telephone again. You say: page 7, third line, it should be Tuesday. This works because both of you hold the same pages with the same numbers. If you had added a paragraph on page 1, though, all following lines would have moved, and the talk about page 7 would lead you both astray.</p>
<p>This is the second case, and Bela from the train waits for it. A folder looks the same on several devices. The interviewer calls it file sync. The pages are blocks of the file, the telephone is the slow line, and the moved lines are the problem that we solve in this lesson. The comparison is too friendly in one respect. Your grandmother can say &ldquo;I do not find that line&rdquo;. A program needs an exact way to say which pages are equal.</p>
<h3>Clarify and count</h3>
<p>We ask our questions again. Files may be up to 50 gigabytes. People work without a network and expect everything to come together later. No change may ever be lost, even if two people change the same file. For the load we assume 50 million users who change 10 files a day each. That is 500 million changes a day, about 5,800 per second, and three times as many in the working hours. The simple version uploads the whole file after each change. For Bela&rsquo;s report with 200 megabytes on a line of 10 megabit per second this takes 1,600 ÷ 10 = 160 seconds for each time he saves. He saves every five minutes, and a single letter is new.</p>
<h3>Fingerprints</h3>
<p>Cut the file into blocks and calculate a hash of each one. A hash such as SHA-256 is a number with 256 bits made from the content. Equal content gives the equal number, and nobody has ever found two different contents with the same one. So the hash can serve as the name of the block. We keep blocks in the object store under this name. This is called content addressed storage.</p>
<p>A file is now a short list of names. If a block has changed, its name is another one, and the old block still exists under its old name. Three things come for free. Only blocks that the server does not know have to be sent. The same block in two files, or of two people, is stored once, which is called deduplication. And an old version of the file is just an old list, so &ldquo;go back to yesterday&rdquo; costs a few hundred bytes. You recognise the video case. Unchanging pieces, and a small list that gives them a meaning.</p>
{story('Four megabytes at a time', '10 July 2014, Dropbox', '<p>Dropbox described how files travel. A file is split into blocks of 4 megabytes, each named by its SHA-256 hash, and the list of hashes is called the blocklist. One kind of server keeps the information about files, another one the blocks. When a client wants to save a file, it sends the blocklist, and the server either accepts it or answers which blocks it still needs. Each change gets a number in a journal that only grows, and other clients ask for everything after the last number that they have seen. The post adds an idea: a second client may fetch blocks before the first one has finished sending. Sending a file of 500 megabytes to another computer took 293 instead of 383 seconds in this way.</p>', 'https://dropbox.tech/infrastructure/streaming-file-synchronization')}
<h3>Where to cut</h3>
<p>Blocks of equal length are easy, and for many files they are right. A photo is written once. A database file is changed in the middle without becoming longer. But put one word at the front of a text, and every block behind it contains other letters than before. Try it. Then use the other way of cutting, in which the content decides where a cut goes.</p>
{viz('sdychunk')}
<p>The two versions are almost the same sentence, yet with fixed cuts all 41 letters had to be sent. With a cut after every letter e only the first piece was new, 6 letters, and all others were recognised. The cuts hang on the text and move along with it. Try also the change without a new length. There the fixed cuts are perfect.</p>
<p>A cut after the letter e is a toy. The real rule works in the same spirit. Slide over the file and calculate a small number from the last 32 or 64 bytes. Where this number has a certain form, for example eleven zeros at its front, make a cut. This happens by chance at about every 2,048th place, so the blocks are about 2 kilobytes long. Because the number depends only on the bytes nearby, an insertion far ahead changes nothing here. The method is called content defined chunking.</p>
{real('cdc', CDC, {10: 'The usual way: a cut after every 2,048 bytes.', 17: 'The sliding number. Old bytes are pushed out on the left, so only the last 32 count.', 19: 'Cut where the first eleven bits are zero, but not too early and not too late.'}, why='It walks over some hundred thousand bytes one by one.')}
<p>A file of 60,000 bytes. After one byte at the front, blocks of equal size must send everything, 60,001 bytes. Blocks by content send one block, 3,424 bytes. With ten bytes in the middle it is about half against 10,687 bytes. But look at the third change, in which a byte is only replaced. Equal blocks send 2,048 bytes, and blocks by content send 8,192. These blocks differ in length, and the change happened to hit a very long one. So it is no miracle, only a better choice when things are inserted. If you download it, play with low and high, the limits for the length of a block. Without the lower limit you get many tiny blocks and a long list.</p>
<h3>The price of being clever</h3>
<p>Someone has to run the sliding calculation over each byte. A phone pays for it with its battery. A paper on a method called FastCDC reports in 2016 that it cuts about ten times as fast as the classic way with almost the same saving, by making the calculation simpler and by jumping over the minimum length. The size of the blocks is another trade. With 4 kilobytes, a file of 50 gigabytes has more than 12 million blocks, and the list alone is 400 megabytes long. With 4 megabytes there are 12,500 blocks, and each small change sends 4 megabytes, unless one sends only the difference inside of a block. So choose large blocks for a general folder, and content defined ones for backups and text, where insertions are common.</p>
<h3>A wrong comfort</h3>
<p>&ldquo;We compress the files, so we need no blocks.&rdquo; Compression makes the first upload smaller. It does harm to the second one, since one changed letter at the front often changes all compressed bytes behind it. So cut first and compress each block afterwards. The same holds for encryption with a random start. What you take along from the telephone is this: before you can talk about a difference, both sides need the same names for the same parts.</p>
{see('system-design', 'sd-sketches', 'Hashes and sketches', 'What a hash is and what it can promise.')}
''', kw=['file sync', 'chunking', 'SHA-256', 'content addressed storage', 'deduplication', 'content defined chunking', 'rolling hash', 'blocklist', 'FastCDC'])

K.lesson('sync', 'Who has changed what', f'''
<h3>Two people and one shopping list</h3>
<p>In the morning there was one list on the fridge. You copied it into your pocket. In the evening your paper has eggs on it, and the paper on the fridge does not. Either you wrote down eggs during the day, or somebody crossed them out on the fridge because he had bought them. If you look only at the two papers, you cannot know. If you had kept a photo of the list from the morning, one glance would tell you. No eggs in the photo means that you added them. Eggs in the photo means that somebody removed them.</p>
<p>This photo is the most important idea of file sync. The program on the laptop keeps three pictures of the folder: what is on this laptop now, what is on the server now, and what both had when they last agreed. The third one is often called the base or the synced state. The weak point of the picture is that a person can call somebody and ask. The program must decide alone, at three in the morning, for ten thousand files.</p>
<h3>Three states</h3>
<p>Whoever differs from the base has changed something. That gives four cases. Nobody changed, nothing to do. Only the laptop changed, so send it up. Only the server changed, so bring it down. Both changed, and this is a conflict. Try all of them, first with a program that remembers nothing.</p>
{viz('sdysync')}
<p>In the first example a file was deleted on the server, and the laptop without a memory brought it back. Perhaps you know programs in which deleted files rise from the dead. They have no base. With the base the same situation was clear. When both sides had changed the file, we kept both versions, one of them as a second file with a name that says where it comes from. It is not elegant, and it has a great merit: nobody has lost an hour of work. A program may join two texts if it understands them, as in the chapter on working together in one document. For any file whatever, it understands nothing, and so it must not guess.</p>
<h3>The server side</h3>
<p>The heart of the server is a commit with a condition. The laptop says: the file plan.doc shall now consist of these blocks, and I began from version 2. First the server looks at which blocks it lacks, and answers with their names. The laptop sends them and asks again. Then comes the change, in one statement: set the new list where the version is still 2. If somebody else was faster, no row is changed, and the laptop hears that there is a conflict. It is the seat from the ticket shop once more, with a version number in the role of the word free.</p>
<p>Each accepted change gets the next number from a journal. Another laptop remembers the last number that it has seen and asks for everything after it. It does not matter whether it was away for a second or for three weeks. There is no second method for catching up. The next program has all of this: a server with real HTTP and Postgres, and two laptops.</p>
{real('sync', SYNC, {21: 'Which blocks do we have already. Never ask for a block twice.', 24: 'The answer that saves the line: only these are missing.', 29: 'The change is made only if the version is still the one that the laptop began with.', 35: 'All that a returning laptop needs: everything after the last number it has seen.', 83: 'Conflict: keep both. Our own version gets another name.', 95: 'Fetch only blocks that this laptop does not have, from whatever file they come.'},
       why='The blocks are 4 kilobytes here so that the output stays short.', needs=('pg', 'http'))}
<p>Go through the output line by line. The new file has 10 blocks, all are sent, and Bela fetches all. After one changed word 1 block travels up and 1 down. The copy of the file under another name needs 0 blocks, only a new list. Then both change the end of the file while they are offline. Asha comes first and gets number 4. Bela began from version 2, which is no longer the newest, so his version becomes a copy with his name. Its block had already been sent before the conflict was found, so this costs nothing more. At the end both laptops hold the same three files. The last line repeats what we saw in the previous lesson: with one letter at the front all 10 blocks have to be sent.</p>
<h3>The trap in the journal</h3>
<p>Our small server handles one request after the other. A real one has many at the same time, and then the journal has a hidden trap. Two commits take the numbers 7 and 8. The one with 8 finishes first. A laptop asks at this moment, gets number 8 and remembers it. Now number 7 becomes visible, and the laptop never asks for it again, because it is smaller than 8. A change is lost without any error.</p>
<p>The cure is to give out the numbers in the same order in which the changes become visible. Keep one counter for each shared folder, a row that the commit locks and raises as its last step. Then two commits in the same folder wait for each other for a few milliseconds, and different folders do not disturb one another. For one folder a few hundred commits per second are plenty. It also tells us how to split the database: by folder, so that the counter, the files and the journal of a folder lie together.</p>
<h3>How the other laptop hears about it</h3>
<p>If 30 million devices asked for news every five seconds, that would be 6 million requests per second, nearly all for nothing. So each device keeps one connection open to a small notification service, and hears only one sentence: something is new in folder 88. Then it asks for the changes after its number. The notice may get lost without harm. The next one, or a slow question every few minutes, brings everything. The chapter on realtime showed how such connections are held. Notice the division of work. The notice makes it quick, and the journal makes it right.</p>
<h3>Moves, and names that stay</h3>
<p>Bela renames a folder with 40,000 files. If a file is known by its path, this looks like 40,000 deletions and 40,000 new files. The blocks need not be sent again, but the lists do, and if the network breaks in the middle, half of the files are in each place. So give each file and each folder a number of its own that never changes, and store name and parent folder as properties. Then a rename is a change of one row.</p>
{story('Rewriting the heart', '9 March and 20 April 2020, Dropbox', '<p>Dropbox told how it wrote its sync engine anew. In the old one files had no lasting identity when they were moved, which made whole kinds of errors possible. In the new one each file has an identifier that is unique in the whole system. The engine keeps three trees: what is on the server, what is on the local disk, and what was last known to be in agreement. The third one is needed to tell in which direction a change went. For testing, the team lets an artificial world run with random actions and random failures. The start number of the random generator is stored, so each error that is found can be repeated exactly.</p>', 'https://dropbox.tech/infrastructure/rewriting-the-heart-of-our-sync-engine')}
<h3>Rules that a laptop forces on you</h3>
<p>A disk on a laptop is not a tidy place. A program may still be writing a file when we read it, so wait until it has been quiet for a second, and check at the end whether it has changed during the reading. One system treats Plan.doc and plan.doc as the same file, and another one does not. When we bring a file down, write it under a temporary name first and rename it at the end, since a rename happens completely or not at all. None of this will impress anyone on a drawing. In a real project most of the time goes into it, and an interviewer who has built such a thing will smile if you mention it.</p>
<p>&ldquo;The newer version wins&rdquo; is what many answer to the question about conflicts. It needs two clocks that agree, and the laptops of two people do not. And even with perfect clocks the older version contained work. Take the shopping list with you: to know who has changed something, you must remember how it was.</p>
{see('system-design', 'sd-case-collab', 'Working together in one document', 'How two people type into the same sentence, when the program understands the content.')}
''', kw=['three way merge', 'conflict', 'base state', 'journal', 'cursor', 'compare and set', 'notification', 'rename', 'file id', 'long polling'])

K.lesson('fail', 'What breaks, and the next questions', f'''
<h3>The librarian and the fire drill</h3>
<p>Once a year the bell rings in the library, and everybody walks out. The librarian then goes through the rooms with a list. Which door stuck, who could not hear the bell, where was the key of the cellar. Nothing burned, and still she has learned what would have happened. We do the same with our two designs. For each box we ask three things: who notices first when it fails, what still works, and what brings it back.</p>
<h3>One CDN stops answering at nine in the evening</h3>
<p>A third of all viewers get their pieces from this company. Their buffers hold 30 seconds. So we have 30 seconds in which nobody notices anything, and that is a luxury which few systems have. The playlist names each piece at two CDNs. When three requests fail one after the other, the player goes to the second one, without asking us. Now the second CDN gets more traffic and has not all films in its shops, so its misses rise and hit our object store. If the store cannot take it, we lower the highest size for everybody for an hour. A soft picture for all is better than none for a third of them.</p>
<h3>A video becomes famous in ten minutes</h3>
<p>Somebody uploads a goat that sneezes, and an hour later 5 million people want to see it. The bytes are no problem, because the CDN loves few things that are asked for often. What suffers is the small part. Each start asks the app server for the title, the state and the address, 5 million times for the same row, so this answer must lie in a cache, for some seconds at least. And the count of views grows by thousands per second, which we collect as events. If the video existed only in the smallest size until now, it moves to the front of the queue for the encoders.</p>
<h3>A block is missing</h3>
<p>In the file sync a list names a block that is not in the store. This must never happen, because somebody has lost a part of a file. So the order of writing is fixed: first the blocks, and only then the list that names them. If the program dies in between, some blocks lie around that no list names. They are rubbish and cost a little money. The opposite order would leave a list with a hole.</p>
<p>The rubbish has to be removed at some time, and this is the most dangerous job in the whole system. A cleaner sees a block that no list names, and at the same moment a laptop hears &ldquo;this block we already have&rdquo; and saves a list with it. Then the cleaner deletes it. The cure is patience. Mark blocks that nobody names, wait for a week, look again, and delete only then. If a commit uses a marked block, the mark is taken off in the same step.</p>
<h3>Whose block is it</h3>
<p>If blocks are shared among all users, a nice trick turns into a hole. Somebody who knows only the hash of a secret file sends a list with this hash. The server says that it has the block already, and the stranger can now download a file that he never had. So before the server says &ldquo;I have it&rdquo;, it must check whether this user has it. Share blocks only inside one account or one company, or ask for a proof, namely a hash over a part of the block that the server chooses at random. Most of the saving comes from versions of the same file anyway.</p>
{field('what is measured', [
    ['Share of the watching time in which the film stands still', 'The best single number for a video service. Measured in the player, since our servers do not see it'],
    ['Time to the first picture, for the slowest 5 of 100', 'Rises first in far away countries. Look at it for each country and each kind of device'],
    ['Age of the oldest task in the encoding queue', 'Shows a jam earlier than the number of tasks'],
    ['Share of bytes that do not come from the CDN', 'If it doubles, the load on the object store doubles'],
    ['Time from saving on one laptop to appearing on the other', 'For file sync. Use two test devices that write a small file every minute, day and night'],
    ['Number of conflict copies per thousand changes', 'If it jumps, a new version has probably lost its base']])}
<h3>Three questions with weak and strong answers</h3>
<p><b>Why not send video over a protocol without repeats, it is faster.</b> A weak answer agrees, because a lost picture does not matter. A strong answer asks for the delay. A film has 30 seconds in stock, so there is plenty of time to load a lost packet again, and the files work with every cache in the world. In a call there are 200 milliseconds, so there it is right to go on without the lost part. The protocol follows from the time that you have.</p>
<p><b>How do you save storage, 145 petabytes a year is a lot.</b> A weak answer compresses more. A strong answer asks who watches what. Most videos are hardly seen after the first weeks. For those keep the original and one middle size, and make the others again if somebody asks. Move the original to a slower and cheaper class of storage. Our five sizes together have 72 megabytes for a minute, and the middle one has 9 of them, so 63 can go. If this happens for 80 percent of the videos, then 0.8 × 189 = 151 of the 216 terabytes a day are saved. I would then check the price of encoding again, because it could eat up a part of it.</p>
<p><b>Two people edit the same presentation offline for a day.</b> A weak answer lets the last one win. A strong answer keeps both and says why no program may decide here. Then it goes a step further to the product: show early that a colleague has the file open, offer a lock for files that cannot be joined, and for the few formats that we understand, offer to join them. The best conflict is one that people see coming.</p>
<h3>What the levels add</h3>
<p>A beginner stores the films in an object store and puts a CDN in front. With experience come sizes, pieces and the queue of encoders. A senior engineer knows that the player decides, counts misses and not hits, and can explain the base in file sync. A staff engineer reads the bill: traffic, storage and encoding have different prices, and each can be traded for another one. More encoding for popular films saves traffic, less for rare ones saves storage. And this person asks who is responsible when a film must be taken down within an hour in one country, from all shops at once.</p>
{ladder('The film is cut into small pieces, and each piece exists in sharp and in soft. When the line is slow, your phone takes the soft ones, so the film does not stop.',
 'Uploads go directly to an object store. A queue feeds encoders that make pieces in several sizes. The player reads a playlist and picks the size of each next piece. For files, blocks are named by their hash, and only unknown blocks are sent.',
 'Immutable data plus a small mutable list is the pattern behind both. The list changes with a condition on its version, and the bytes can be cached anywhere. Rate choice uses buffer and speed. Sync needs three states, a journal per folder, and garbage collection with a waiting time.',
 'Rate adaptation is a control problem with a delayed and noisy signal, where the buffer is the state that one can observe exactly. Content defined chunking gives cut points that do not change under a shift. Sync is a three way merge, and without knowledge of the content conflicts have no correct automatic answer.', title='Pieces and a list, at four depths')}
<h3>The last four minutes</h3>
<p>Say it calmly. Bytes that never change go into an object store and from there to a CDN, and our servers handle only small lists. Encoders take pieces from a queue, the most useful size first. The player chooses each piece from its buffer and its speed. With 33 terabit in the evening the weak point is the CDN, so there are two. For the file sync, blocks are named by their content, a commit has a condition, and a journal for each folder tells everybody what is new. Both designs stand on the same sentence: large things never change, and the small thing that changes is guarded well.</p>
{see('system-design', 'sd-observability', 'Observability', 'How numbers from millions of players become one curve that somebody looks at.')}
''', kw=['failure modes', 'multi CDN', 'garbage collection', 'deduplication attack', 'rebuffer ratio', 'interview questions', 'storage tiering'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Two parts</b>: huge bytes that never change, and a tiny list that gives them a meaning. Different tools for each.',
    '<b>Small tasks</b>: cut at key frames, encode pieces side by side. All workers are busy, and a failure costs one piece.',
    '<b>Player</b>: time to load = 4 × size ÷ speed. The phone chooses each piece from its buffer and the measured speed.',
    '<b>CDN</b>: pieces can lie anywhere for as long as you like. Watch the misses, and have a second one.',
    '<b>Blocks</b>: named by their hash, only unknown ones are sent. Cuts that follow the content survive an insertion.',
    '<b>Three states</b>: without the last common state nobody can tell new from deleted. If both changed, keep both.'],
    'Next: A web crawler and a job scheduler, two systems that work while nobody is looking.')}
{files('Two tasks: a player that decides which size to load, and the decision table of a sync program.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why is a film cut into pieces of a few seconds?', ['So that it takes less space', 'So that the player can change the size at each piece, and each piece can be copied and repeated alone', 'Because files must be small on every disk', 'To protect it from copying'], 1, 'The novel sent chapter by chapter.', 'Each piece is a small file of its own, so the next one may come in another size or from another server. The pieces together take a little more space than the whole film, since each begins with a full picture. Protection is done by encryption.')
K.quiz('e', 'Where do the bytes of a video belong?', ['Into a column of the video table', 'Into an object store, with only the address in the database', 'Into the memory of the app servers', 'Into the queue'], 1, 'The cellar and the catalogue.', 'A film never changes and is read as a whole or in pieces, which is what an object store is made for. In the database it would make backups and memory huge. A queue carries short tasks, not gigabytes.')
K.quiz('e', 'Who decides in which size the next piece is loaded?', ['The CDN', 'The database', 'The player on the device', 'The uploader'], 2, 'Who sees the tunnel first.', 'The player knows its buffer and the speed of its own line. The servers only offer all sizes. If the CDN had to decide, it would need to remember every viewer.')
K.quiz('m', 'A film is encoded as a whole by one worker, which dies shortly before the end. What would pieces have changed?', ['Nothing', 'Only the current piece would be lost, and others could have worked at the same time', 'The worker would not have died', 'The film would have better quality'], 1, 'Sacks and buckets.', 'Small tasks fill all workers and make a failure cheap. In our example the loss fell from 11 minutes to 1. The number of failures does not change, only their price.')
K.quiz('m', 'The buffer holds 6 seconds. The next piece (4 s of film, 5 Mbit/s) loads over a line of 2 Mbit/s. What happens?', ['Nothing, the buffer is enough', 'The film stops for 4 seconds', 'The film stops for 10 seconds', 'The player goes back'], 1, '4 × 5 ÷ 2, minus the buffer.', 'Loading takes 10 seconds, and 6 of them are covered by the stock. So 4 seconds are missing. A wait of 10 seconds would happen only with an empty buffer.')
K.quiz('m', 'The share of bytes that come from the CDN falls from 98 to 96 percent. What happens at the object store?', ['Its load falls by 2 percent', 'Its load rises by 2 percent', 'Its load doubles', 'Nothing'], 2, 'Count the misses.', 'Before, 2 of 100 bytes came from the store, and now 4 do. A change that looks tiny at the front is a doubling at the back. This is why one watches the misses.')
K.quiz('m', 'You insert one letter at the front of a large text. Blocks have a fixed length. What is sent?', ['One block', 'Nearly all blocks, because everything behind has moved', 'Nothing', 'Only the letter'], 1, 'The lines of the letter have moved.', 'Each block now contains slightly different bytes, so each gets another hash. With cuts that follow the content only the first block would be new. Sending only the letter would need a comparison of the bytes themselves.')
K.quiz('m', 'A file exists on the laptop and not on the server. The last common state has it. What has happened?', ['It is new on the laptop', 'It was deleted on the server, so delete it on the laptop too', 'A conflict', 'It cannot be known'], 1, 'Look at the photo from the morning.', 'It was there when both agreed, so the server side removed it. If it were missing in the common state, it would be new on the laptop. Without the common state it really could not be known.')
K.quiz('h', 'Why must blocks be written before the list that names them?', ['Because lists are smaller', 'If the program dies in between, unused blocks remain, which is harmless, and not a list with a hole', 'Because the database is slower', 'The order does not matter'], 1, 'Which half would you rather have.', 'Rubbish can be removed later. A list that names a missing block is a damaged file, and nobody may be able to mend it. So when two writes cannot be done together, choose the order whose first half does no harm.')
K.quiz('h', 'A laptop has seen change 8 and asks for all changes after 8. Change 7 became visible a moment later. What is the cure?', ['Ask twice', 'Raise a counter for each folder inside the commit, so that numbers become visible in their order', 'Use random numbers', 'Use the clock of the laptop'], 1, 'Numbers were given out before the commits were finished.', 'If the commit locks the counter of the folder, number 7 is visible before 8 is given out. Asking twice makes the loss rarer and does not remove it. Clocks of laptops are no order at all.')
K.quiz('h', 'A live match arrives 18 seconds late. What shortens the delay most?', ['More CDN servers', 'Shorter pieces that are passed on in parts, and a smaller stock in the player', 'A better camera', 'A larger size'], 1, 'Where do the seconds sit.', 'Most of the delay is one whole piece in the encoder and three pieces in the player. More servers make the way a bit shorter, which is only a second or two. The price is less protection when the line gets worse.')
K.quiz('x', 'A server answers "I have this block already" to everyone who names its hash. What is the danger?', ['The hash could be too long', 'Someone who knows only the hash gets access to a file that he never had', 'Two blocks have the same hash', 'The block is stored twice'], 1, 'Whose block is it.', 'The answer turns knowledge of a short number into possession of the content. Check whether this user has the block, or ask for a proof made from the content. Equal hashes for different contents are practically impossible with SHA-256.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A piece holds 4 seconds of film at 2.5 megabit per second. The line gives 5 megabit per second. How many seconds does it take to load?', '2', 'Length times size, divided by speed.', ['The piece has 4 × 2.5 = 10 megabit.', '10 ÷ 5.', eq('2 seconds, so the buffer grows by 2 seconds')], check=2)
K.calc('e', 'A server sends 20 gigabit per second. Each viewer needs 4 megabit per second. How many viewers can it serve?', '5000', '1 gigabit is 1,000 megabit.', ['20 gigabit are 20,000 megabit.', '20,000 ÷ 4.', eq('5,000 viewers')], check=5000)
K.calc('m', '30 million people watch 48 minutes a day each. How many are watching at the same time on average?', '1000000', 'All minutes divided by the minutes of a day.', ['30,000,000 × 48 = 1,440,000,000 minutes.', 'A day has 1,440 minutes.', eq('1,000,000 people at any moment')], check=1000000)
K.calc('m', 'A video of 10 minutes is made in 4 sizes. A worker needs 1 minute for each minute of film and size. The film is cut into pieces of 1 minute. How many minutes do 8 workers need?', '5', 'All the work divided by the workers.', ['Work: 10 × 4 = 40 minutes, in 40 tasks of 1 minute.', '40 ÷ 8.', eq('5 minutes. As whole films it would take 10')], check=5)
K.calc('m', 'In the evening 20 terabit per second are watched. 95 percent come from the CDN. How many terabit per second must the object store deliver?', '1', 'Only the misses.', ['Misses: 100 − 95 = 5 percent.', '20 × 0.05.', eq('1 terabit per second')], check=1)
K.calc('h', 'A file of 2 gigabytes is stored in blocks of 4 megabytes. Two words in different blocks are changed. How many percent of the file must be sent?', '0.4', 'Count the blocks first.', ['2,000 ÷ 4 = 500 blocks.', '2 blocks are new.', eq('2 ÷ 500 = 0.4 percent, 8 megabytes')], check=0.4)
K.calc('h', 'The buffer holds 12 seconds. From now on each piece of 4 seconds needs 6 seconds to load. After how many pieces is the buffer empty?', '6', 'How much does the buffer lose with each piece?', ['While a piece loads, 6 seconds are watched and 4 are added.', 'The buffer loses 2 seconds with each piece.', eq('12 ÷ 2 = 6 pieces. The player has 6 chances to change to a smaller size')], check=6)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('player', 'm', 'A player that never stands still if it can',
         '<p>Write <code>player(line, sizes)</code>. line is a list with the speed of the line in megabit per second while each piece is loading. sizes is a list of sizes in megabit for each second of film. Each piece lasts 4 seconds. For the first piece take the smallest size. For every further piece take the largest size that is at most 80 percent of the speed measured during the piece before, or the smallest size if none fits. Return a pair: the list of the chosen sizes, and the time that the film stood still, rounded to one digit. The buffer begins with 4 seconds after the first piece, whose loading time is not counted. For each further piece the loading time is taken from the buffer, what is missing is added to the time of standing still, and then the buffer grows by 4 seconds. There is no upper limit for the buffer.</p>',
         '''
def player(line, sizes):
    # your code here
    return [], 0.0
''', [('player([7, 7, 1], [1, 2.5, 5])', ([1, 5, 5], 14.9)), ('player([5, 5, 2, 1], [1, 2.5, 5])', ([1, 2.5, 2.5, 1], 0.0)), ('player([1, 1, 1], [2, 4])', ([2, 2, 2], 8.0))],
         '''
def player(line, sizes):
    chosen, still, buffer = [], 0.0, 0.0
    for n, speed in enumerate(line):
        fits = [s for s in sizes if n and s <= 0.8 * line[n - 1]]
        size = max(fits) if fits else min(sizes)
        chosen.append(size)
        if n:
            load = 4 * size / speed
            still += max(0, load - buffer)
            buffer = max(0, buffer - load)
        buffer += 4
    return chosen, round(still, 1)
''', 'Two things change from piece to piece, the buffer and the last measured speed.', '<p>In the first test the third piece is asked for with the old speed of 7 and takes 20 seconds on a line of 1. The buffer covers a little more than 5 of them. In the third test even the smallest size is too large for the line, so the film stops again and again. No rule for choosing can help there, only a smaller size in the list.</p>')
K.assign('decide', 'm', 'The decision of a sync program',
         '<p>Write <code>decide(laptop, base, server)</code>. Each argument is a dictionary from path to content, and a missing path means that the file does not exist there. base is the last state on which both agreed. Return a dictionary from path to action, for all paths where something must be done. The actions are "up" (the laptop has changed the file or made it), "down" (the server has), "delete on server", "delete on laptop", and "conflict" if both have changed it to different contents. If one side deleted the file and the other one changed it, the change wins, so the action is "up" or "down". If both sides are equal, there is nothing to do.</p>',
         '''
def decide(laptop, base, server):
    # your code here
    return {}
''', [('decide({"a": "1"}, {"a": "1"}, {})', {'a': 'delete on laptop'}), ('decide({"a": "1"}, {}, {})', {'a': 'up'}), ('decide({"a": "2", "b": "x"}, {"a": "1", "b": "x"}, {"a": "3", "b": "y"})', {'a': 'conflict', 'b': 'down'}), ('decide({}, {"a": "1", "c": "1"}, {"a": "2", "c": "1"})', {'a': 'down', 'c': 'delete on server'})],
         '''
def decide(laptop, base, server):
    actions = {}
    for path in sorted(laptop.keys() | base.keys() | server.keys()):
        here, old, there = laptop.get(path), base.get(path), server.get(path)
        if here == there:
            continue
        if there == old:                                  # only the laptop has changed it
            actions[path] = "up" if here is not None else "delete on server"
        elif here == old:                                 # only the server has changed it
            actions[path] = "down" if there is not None else "delete on laptop"
        elif here is None:
            actions[path] = "down"
        elif there is None:
            actions[path] = "up"
        else:
            actions[path] = "conflict"
    return actions
''', 'Compare each side with the base before you compare the sides with each other.', '<p>The first two tests have the same laptop and the same server. Only the base differs, and the right action is the opposite. This is the whole reason why a sync program must remember something. In the last test the laptop deleted both files, but the server had changed one of them, so the work of the other person comes back.</p>')

K.must('Bytes and list', 'Large data never changes and may be copied anywhere. The small list changes with a condition.')
K.must('Pieces', 'Cut at key frames, at the same second in all sizes. Then sizes can be mixed and work can be shared.')
K.must('Buffer', 'Time to load = length × size ÷ speed. Longer than the buffer means that the film stops.')
K.must('Misses', '98 to 96 percent from the CDN means twice the load behind it.')
K.must('Hash as a name', 'Ask which blocks are missing and send only those. First the blocks, then the list.')
K.must('Three states', 'Compare each side with the last common state. If both have changed, keep both.')

T = K.topic(
    slug='sd-case-media', topic='sd-case-media', step=(1, 'Case studies: products people use', 'sd-i1', 'Eight products designed from the first question to the last failure.', 'Advanced to staff'),
    title='Design video streaming and file sync', short='Video and file sync', badge='8.8', minutes=160,
    lead='A film goes on in a tunnel, and a report of 200 megabytes appears on another laptop in a second. You cut a real film into pieces and play it over HTTP in three sizes, steer a player through a bad line, let workers die in the middle of the encoding, and build a file sync with Postgres that sends one block when one word has changed and loses nothing when two people write at once.',
    desc='design YouTube, design Netflix, video streaming, transcoding pipeline, HLS, adaptive bitrate, buffer, CDN, Open Connect, live streaming, design Dropbox, design Google Drive, file sync, chunking, content defined chunking, deduplication, conflict copy, three way merge, journal',
    summary='Video streaming and file sync: pieces that never change and a small list, encoding in parallel, a player that adapts, and a folder that is equal on every device.',
    keywords=['video streaming', 'transcoding', 'adaptive bitrate', 'HLS', 'CDN', 'file sync', 'chunking', 'deduplication', 'conflict'],
    recap='<p>Large things never change, and the small list that changes is guarded well. The phone chooses its pieces, and a sync program remembers how it was.</p>',
    added='2026-12-25')
