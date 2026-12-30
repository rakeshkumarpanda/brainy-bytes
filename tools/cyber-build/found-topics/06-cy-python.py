# Foundations 2.3: Python for security. Checked against the Python 3.14 documentation (str.encode, bytes.hex,
# base64, hashlib including file_digest from 3.11, hmac.compare_digest, re, struct, secrets and PEP 506, random and
# its Mersenne Twister warning, subprocess and the shell=True warning, shlex.quote, posixpath, pickle's security
# warning, tarfile extraction filters from PEP 706), RFC 3629 (UTF-8), RFC 4648 (base64), RFC 1071 (internet
# checksum), RFC 1035 (DNS header), FIPS 180-4 (SHA-256) and Webster and Tavares (1985) on the avalanche criterion.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack
from mlkit import link

chapter('cy-python')
K = Kit()

K.code('text_bytes', r'''
# Text and bytes: what a security tool really reads
import base64

word = "café"
data = word.encode("utf-8")            # text (str) to bytes
print("text      :", word, "has", len(word), "characters")
print("bytes     :", data, "has", len(data), "bytes")
print("hex       :", data.hex())
print("numbers   :", list(data))      # every byte is a number from 0 to 255

bits = ""
for b in data:
    bits = bits + format(b, "08b") + " "
print("bits      :", bits)

encoded = base64.b64encode(data)
print("base64    :", encoded.decode("ascii"))
print("back again:", base64.b64decode(encoded).decode("utf-8"))

# bytes.fromhex reads a hex dump back into bytes
packet = bytes.fromhex("48 54 54 50")
print("from hex  :", packet, "is the text", packet.decode("ascii"))
''')

K.code('hash_demo', r'''
# Hashes: a fixed size fingerprint of any data
import hashlib
import hmac
import io

a = hashlib.sha256(b"pay 100 to Riya").hexdigest()
b = hashlib.sha256(b"pay 900 to Riya").hexdigest()
print("A:", a)
print("B:", b)

def bits_different(hex1, hex2):
    x = int(hex1, 16) ^ int(hex2, 16)    # XOR keeps a 1 where the bits differ
    return bin(x).count("1")

print("bits that differ:", bits_different(a, b), "of 256")

# Hash a big file piece by piece, so even a 50 GB file needs little memory
fake_file = io.BytesIO(b"A" * 100000)     # stands in for open("big.iso", "rb")
h = hashlib.sha256()
pieces = 0
while True:
    chunk = fake_file.read(8192)
    if not chunk:
        break
    h.update(chunk)
    pieces = pieces + 1
print("file read in", pieces, "pieces, hash starts", h.hexdigest()[:16])

# Compare secrets with compare_digest, not ==
published = h.hexdigest()
print("download is genuine:", hmac.compare_digest(published, h.hexdigest()))
print("MD5 is", len(hashlib.md5(b"x").hexdigest()) * 4, "bits and broken: never use it for security")
''', long=True)

K.code('log_regex', r'''
# Find failed SSH logins in a log and count them per address
import re

log = """Nov 14 09:00:01 web1 sshd[811]: Failed password for root from 203.0.113.7 port 51022 ssh2
Nov 14 09:00:03 web1 sshd[811]: Failed password for root from 203.0.113.7 port 51023 ssh2
Nov 14 09:00:04 web1 sshd[812]: Accepted password for riya from 198.51.100.4 port 50110 ssh2
Nov 14 09:00:06 web1 sshd[813]: Failed password for invalid user admin from 203.0.113.7 port 51030 ssh2
Nov 14 09:00:09 web1 sshd[814]: Failed password for amit from 198.51.100.23 port 40001 ssh2
Nov 14 09:00:11 web1 sshd[815]: Failed password for root from 203.0.113.7 port 51041 ssh2
Nov 14 09:00:15 web1 CRON[900]: pam_unix(cron:session): session opened for user root
Nov 14 09:00:20 web1 sshd[816]: Failed password for amit from 198.51.100.23 port 40007 ssh2"""

pattern = re.compile(r"Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>[\d.]+)")

counts = {}
for line in log.splitlines():
    m = pattern.search(line)
    if m:
        ip = m.group("ip")
        counts[ip] = counts.get(ip, 0) + 1
        print("failed:", m.group("user"), "from", ip)

LIMIT = 3
for ip in counts:
    if counts[ip] >= LIMIT:
        print("BLOCK", ip, "after", counts[ip], "failures")
''', long=True)

K.code('packet_parse', r'''
# Reading binary data with struct: a DNS header and the internet checksum
import struct

# A DNS query header is six 16 bit numbers in network byte order ("!" means big endian)
header = struct.pack("!HHHHHH", 0x1A2B, 0x0100, 1, 0, 0, 0)
print("header bytes:", header.hex(), "=", len(header), "bytes")

ident, flags, questions, answers, authority, extra = struct.unpack("!HHHHHH", header)
print("id", hex(ident), " flags", hex(flags), " questions", questions)
print("recursion desired bit:", (flags >> 8) & 1)

# The internet checksum (RFC 1071), used in IPv4, TCP and UDP headers
def checksum(data):
    total = 0
    for i in range(0, len(data), 2):
        total = total + (data[i] << 8) + data[i + 1]
    while total > 0xFFFF:                       # fold the carries back in
        total = (total & 0xFFFF) + (total >> 16)
    return 0xFFFF - total                        # ones complement

ip = bytes.fromhex("450000730000400040110000c0a80001c0a800c7")   # checksum field is 0000 for now
value = checksum(ip)
print("IPv4 header checksum:", hex(value))

fixed = ip[:10] + struct.pack("!H", value) + ip[12:]
print("check the fixed header:", checksum(fixed), "(0 means it is correct)")
''', long=True)

K.code('random_vs_secrets', r'''
# random is for games and simulations. secrets is for passwords, tokens and keys.
import random
import secrets

random.seed(2026)
first = []
for i in range(6):
    first.append(random.randint(0, 9))

random.seed(2026)
second = []
for i in range(6):
    second.append(random.randint(0, 9))

print("random with the same seed:", first, second, "same:", first == second)

token = secrets.token_hex(16)            # 16 random bytes from the operating system
print("secrets token:", token)
print("length:", len(token), "hex digits =", len(token) * 4, "bits")
print("URL safe token:", secrets.token_urlsafe(16))
''', long=True)

K.code('safe_input', r'''
# Two classic mistakes with user input: path traversal and command injection
import posixpath
import shlex

BASE = "/srv/files"

def safe_join(base, name):
    full = posixpath.normpath(posixpath.join(base, name))   # turns a/../b into b
    if full == base or full.startswith(base + "/"):
        return full
    return None                                                # outside the folder: refuse

for name in ["report.pdf", "2026/nov.csv", "../../etc/passwd", "/etc/shadow", "a/../../files2/x"]:
    print(repr(name), "->", safe_join(BASE, name))

user_input = "report.pdf && rm -rf ~"
unsafe = "ls -l " + user_input           # a shell would run TWO commands
safer = ["ls", "-l", user_input]         # subprocess.run(safer) passes ONE argument, no shell
print("unsafe string:", unsafe)
print("safe list    :", safer)
print("quoted       :", "ls -l " + shlex.quote(user_input))
''', long=True)

K.code('port_check', r'''
# Is a TCP port open? Checked only on this computer (127.0.0.1), never on someone else's.
import socket

def is_open(host, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1)
    result = s.connect_ex((host, port))      # 0 means the handshake worked
    s.close()
    return result == 0

server = socket.socket()
server.bind(("127.0.0.1", 0))                 # port 0: let the OS pick a free port
server.listen()
open_port = server.getsockname()[1]

spare = socket.socket()
spare.bind(("127.0.0.1", 0))
closed_port = spare.getsockname()[1]
spare.close()                                 # nothing listens here any more

print("port with a listener open:", is_open("127.0.0.1", open_port))
print("port with no listener open:", is_open("127.0.0.1", closed_port))
server.close()
''', long=True)

K.lesson('idea', 'Why security people learn Python', f'''
<h3>The pocket knife</h3>
<p>A forester has a chainsaw in the car, an axe, and a large machine at the depot. And in his trouser pocket is a knife. If you ask him what he used most today, it is the knife. Cutting a string, tightening a screw, splitting an apple. For none of these things would he have gone to the car.</p>
<p>Python is this knife. For large things there are large tools. But the day of somebody in security consists of small things: what does this strange text say? How often does this address appear? Are these two files the same? Whoever has the knife in their pocket has the answer in two minutes. Whoever does not writes a request to somebody who does.</p>
{wwh('<b>Python for security</b> means using a few standard modules to handle bytes, hashes, text patterns, binary formats, randomness and network sockets, and writing code that cannot be tricked by bad input.',
     'Security jobs are full of repeated small tasks. A 15 line script that reads 10,000 log lines beats reading them by eye, and it does the same thing every time.',
     'Learn the core language first. Then learn the security modules: <code>bytes</code> and <code>base64</code>, <code>hashlib</code> and <code>hmac</code>, <code>re</code>, <code>struct</code>, <code>secrets</code>, <code>socket</code>, and the safe ways to use <code>subprocess</code> and files.')}
{src('Python 3.14 documentation for bytes, base64, hashlib, hmac, re, struct, secrets, subprocess and pickle, RFC 3629, RFC 4648, RFC 1071, RFC 1035 and FIPS 180-4.')}
{link('python', 'Complete Python', 'New to Python, or need a refresher? The Complete Python subject teaches the whole language from print() to classes, files, regular expressions, sockets and web apps, with runnable code and downloads.')}
{table(['Security task', 'Python module', 'Lesson'], [
    ['Decode a strange string from a log or email', 'bytes, base64, binascii', 'Text and bytes'],
    ['Check a download or store a fingerprint', 'hashlib, hmac', 'Hashes'],
    ['Find failed logins or attack patterns in logs', 're', 'Regular expressions'],
    ['Read packet headers or file formats', 'struct', 'Binary data'],
    ['Make passwords, tokens and keys', 'secrets', 'Safe code'],
    ['Handle file names and commands from users', 'pathlib, posixpath, subprocess, shlex', 'Safe code'],
    ['Check your own services', 'socket', 'Sockets']])}
<h3>Seven rows, seven afternoons</h3>
<p>Every row of this table is something that really lands on your desk. You do not have to read the chapter in one go. If today somebody sends you a file with a fingerprint and asks if it is the right one, read the lesson on fingerprints. Tomorrow you will need another.</p>
{term(['$ python3 -m venv sec-env            # a private folder for this project\'s packages', '$ source sec-env/bin/activate        # on Windows: sec-env\\Scripts\\activate', '(sec-env) $ python --version', 'Python 3.14.0', '(sec-env) $ python -m pip install pip-audit', '(sec-env) $ pip-audit                # lists installed packages with known vulnerabilities'], 'A clean Python setup for security scripts')}
<h3>A drawer of its own</h3>
<p>The first two lines set up a folder of its own for the tools. It seems pedantic. The reason is the last command: it checks whether one of the packages you have installed has known holes. If everything lies in one big drawer, you no longer know after a year what belongs to what, and nobody tidies up.</p>
{note('Every program in this chapter uses only the standard library, so it runs on any Python 3.11 or newer with nothing to install. Each one has a download link under it.', 'tip')}
''', kw=['Python for security', 'why Python', 'Scapy', 'Volatility', 'sqlmap', 'Impacket', 'fail2ban', 'venv', 'pip-audit', 'standard library'])

K.lesson('bytes', 'Text and bytes: UTF-8, hex and base64', f'''
<h3>Four letters, five boxes</h3>
<p>You want to send the word café in small boxes. For c, a and f one box each is enough. The é does not fit into one, it needs two. So the word has four letters and five boxes.</p>
<p>If somebody at the other end counts four boxes and puts the rest aside, then the é is broken. This is a harmless example of something from which serious holes have come about: one part of a program counts letters and the other counts boxes.</p>
{wwh('A Python <code>str</code> holds text (code points). A <code>bytes</code> object holds raw numbers from 0 to 255. <code>encode()</code> turns text into bytes and <code>decode()</code> turns bytes back into text. <b>Hex</b> and <b>base64</b> are two ways to write bytes using only printable characters.',
     'Hashes, keys, packets and files are bytes. If you mix up text and bytes you get wrong hashes, broken parsers and security checks that can be bypassed with strange characters.',
     'UTF-8 uses 1 byte for code points below 128, 2 bytes up to 2,047, 3 bytes up to 65,535 and 4 bytes above that. Hex uses 2 digits per byte. Base64 cuts each group of 3 bytes (24 bits) into four 6 bit numbers and maps each to one of 64 letters, adding = padding at the end when needed.')}
{viz('cybytes')}
<h3>What the animation unpacks</h3>
<p>c is 63, a is 61, f is 66. These are the box numbers in hexadecimal. The é becomes c3 a9, two boxes. The first of the two says: &ldquo;One more belongs to me.&rdquo; So the reader always knows where a letter ends.</p>
<p>Then the five boxes are repacked. Base64 takes three at a time and turns them into four harmless signs. At the end one box is missing for a full group of three, and an equals sign is put there instead. You will recognise this for the rest of your life: a row of letters and digits, and at the end one or two equals signs.</p>
<p>Try it with Hi! in the box. Three boxes, exactly one group, no equals sign.</p>
{run('text_bytes')}
{table(['Code points', 'UTF-8 bytes', 'Example'], [
    ['0 to 127', '1', 'A (65), 7 (55)'],
    ['128 to 2,047', '2', 'é (233) becomes c3 a9'],
    ['2,048 to 65,535', '3', '₹ (8,377) becomes e2 82 b9'],
    ['65,536 to 1,114,111', '4', 'emoji such as the thumbs up sign (128,077)']])}
<h3>Five views of the same thing</h3>
<p>In the output the same word stands there five times: as text, as hexadecimal, as numbers, as bits, as Base64. It has not changed. It is one cup, photographed from five sides. When you see something strange in a record, your first question should be: which side am I looking at?</p>
{fxs(fx('Hex length', 'hex digits = 2 &times; bytes', 'One byte is 8 bits, one hex digit is 4 bits. A 32 byte SHA-256 hash is 64 hex digits.', key=True),
     fx('Base64 length', 'L = 4 &times; ceil(n / 3)', 'n bytes become L characters. 5 bytes: 4 &times; 2 = 8. Base64 makes data about 33% bigger.', key=True),
     fx('Bits per base64 character', 'log<sub>2</sub>(64) = 6', 'Each character carries 6 bits, so 4 characters carry 24 bits = 3 bytes.'))}
{note('Base64 is an encoding, not encryption. Anyone can decode it. Seeing a password "protected" by base64 in a config file is a finding to report.', 'warn')}
{scene('the base64 command in a phishing email', '<p>A help desk analyst opens a suspicious email attachment in a safe sandbox and finds a script that runs PowerShell with <code>-EncodedCommand</code> followed by a long base64 string. Instead of running it, the analyst decodes it with Python: <code>base64.b64decode(s).decode("utf-16-le")</code>, because PowerShell encodes commands as UTF-16 little endian. The decoded text shows a command that downloads a file from a strange address. The analyst blocks that address for the whole company in minutes. Knowing which encoding to try was the whole job.</p>')}
<h3>The three minutes in which it was decided</h3>
<p>Read this story again with regard to what the analyst did not do. They did not double-click. They did not start it &ldquo;to see what happens&rdquo;. They only turned the cup round. For this one line was enough, and one piece of knowledge: that this program writes each letter in two boxes and not in one.</p>
<p>If the text had been decoded in the usual way, there would have been an empty box between all the letters. If you ever see that, then you know that it is this second way of writing.</p>
''', kw=['bytes', 'str', 'encode', 'decode', 'UTF-8', 'Unicode', 'code point', 'ASCII', 'hex', 'base64', 'padding', 'EncodedCommand'])

K.lesson('hashing', 'Hashes in Python: hashlib and hmac', f'''
<h3>The baker&rsquo;s scales</h3>
<p>A baker weighs every loaf before it goes out. 750 grams. If one has 740, something has happened: a piece has been broken off, or somebody has swapped it. The scales do not know what is wrong. They only say that it is not the same.</p>
<p>A fingerprint of a file is a pair of scales that react to the smallest crumb, and for which nobody can bake a second loaf with the same weight.</p>
{wwh('<code>hashlib</code> computes hashes such as SHA-256. <code>hmac</code> adds a secret key to a hash, and <code>hmac.compare_digest</code> compares two secret values safely.',
     'A hash proves data was not changed: if one bit changes, the hash changes completely. Malware databases, file integrity monitors and software downloads all rely on this.',
     'Call <code>hashlib.sha256(data).hexdigest()</code> for small data. For big files, read pieces and call <code>update()</code> on each, or use <code>hashlib.file_digest(f, "sha256")</code> (Python 3.11 and newer). Compare secret values with <code>hmac.compare_digest</code>, which takes the same time whether the first byte or the last byte differs.')}
{viz('cyavalanche')}
<h3>From 100 to 900</h3>
<p>In the animation one digit is changed. &ldquo;pay 100 to Riya&rdquo;, &ldquo;pay 900 to Riya&rdquo;. Of the 64 signs of the fingerprint 61 are different. Of the 256 bits 134.</p>
<p>The number 134 is not special. It is about half, and precisely this is what is good about it. If a small change only changed a little, one could approach the target step by step: warmer, colder. With half of all bits there is no warmer and no colder. Every attempt starts from the beginning.</p>
{run('hash_demo')}
{fxs(fx('Expected bits that flip', 'E = n &times; 1/2 = 256 &times; 1/2 = 128', 'Each output bit of a good hash flips with probability 1/2 when the input changes.', key=True),
     fx('Spread', '&sigma; = &radic;(n &times; p &times; (1 &minus; p)) = &radic;(256 &times; 1/4) = 8', 'So nearly every change flips between 104 and 152 bits (three spreads either side).'),
     fx('Finding a collision', 'about 2<sup>n/2</sup> tries', 'The birthday bound. For SHA-256 that is 2<sup>128</sup> tries, far beyond any computer. For MD5 better attacks need only seconds.'))}
<h3>Three habits from this program</h3>
<p>First: it reads the large file in 13 pieces and not all at once. A fingerprint can be calculated while something is flowing past. So it also works with a film of 50 gigabytes on a small computer.</p>
<p>Second: &ldquo;download is genuine: True&rdquo;. For this you need the right fingerprint from somewhere else, not from the same page as the file. If someone has swapped the file, they have also swapped the number next to it.</p>
<p>Third: it does not compare with two equals signs. We are coming to that.</p>
{table(['Hash', 'Output', 'Status for security'], [
    ['MD5', '128 bits (32 hex digits)', 'Broken (collisions since 2004). Only for non security checks'],
    ['SHA-1', '160 bits (40 hex digits)', 'Broken (public collision in 2017). Being removed everywhere'],
    ['SHA-256, SHA-512', '256 or 512 bits', 'Safe. The standard choice'],
    ['SHA3-256', '256 bits', 'Safe. A different design, a good backup'],
    ['bcrypt, scrypt, Argon2', 'Password hashes', 'Deliberately slow. Use these for passwords, never plain SHA-256']])}
<h3>The clock on the wall</h3>
<p>You are guessing a four-digit code, and a person checks it. They compare the first digit. Wrong: &ldquo;No!&rdquo;, at once. If the first is right, they look at the second, and the &ldquo;No&rdquo; comes a tiny bit later. If you have a good watch, you do not have to guess all four at the same time. You only need to guess one after another.</p>
<p>This is how two equals signs compare. For this reason there is a comparison that always takes the same time, no matter how much was right. You only have to remember that it exists: compare_digest, whenever something secret is being compared.</p>
{note('Never compare a secret token or MAC with ==. Python stops comparing at the first different character, so the time taken leaks how many leading characters were right. An attacker can measure that and guess one character at a time.', 'exam')}
''', kw=['hashlib', 'sha256', 'hexdigest', 'update', 'file_digest', 'hmac', 'compare_digest', 'timing attack', 'MD5', 'SHA-1', 'avalanche effect', 'birthday bound'])

K.lesson('regex', 'Regular expressions for logs', f'''
<h3>The gold washer&rsquo;s sieve</h3>
<p>A gold washer stands in a stream. If the sieve is too coarse, the small nuggets fall through. If it is too fine, he has a pan full of sand. And if he has never looked at what is lying in the stream behind him, he will never know what he has lost.</p>
<p>A regular expression is a sieve for text. You describe what a line looks like, and what does not look like it falls through.</p>
{wwh('A <b>regular expression</b> describes a set of strings. <code>re.search(pattern, text)</code> finds the first match. Round brackets make <b>groups</b> that capture text, and <code>(?P&lt;name&gt;...)</code> gives a group a name.',
     'Logs from servers, firewalls and apps are the main evidence of attacks. Patterns turn thousands of free text lines into counts and alerts.',
     'Build the pattern from a real line, test it on lines that should match and lines that should not, then count matches per key in a dictionary.')}
{viz('cyregex')}
<h3>The fourth line</h3>
<p>The animation goes through eight lines from the record of a server. The sieve: &ldquo;Failed password for&rdquo;, then a name, then &ldquo;from&rdquo;, then an address. Line 1, 2, 5, 6 and 8 fit. Line 3 is a successful login and rightly falls through.</p>
<p>And line 4 is a failure too. But in it stands &ldquo;invalid user admin&rdquo;, two words more. The sieve does not know them. Everything falls through, and nobody notices, for there is no error message for &ldquo;I have overlooked something&rdquo;.</p>
<p>At the end the address has three failures. In truth there were four. Now change the pattern as is suggested in the second tip, and line 4 is caught.</p>
{run('log_regex')}
<p>The program already has the better sieve: four failures, &ldquo;BLOCK&rdquo;. Compare the two results. One extra piece in the pattern, and the difference between &ldquo;just under the limit&rdquo; and &ldquo;blocked&rdquo;.</p>
{table(['Pattern piece', 'Matches', 'Example'], [
    ['<code>\\d</code>', 'One digit', '<code>\\d+</code> matches 51022'],
    ['<code>\\S</code>', 'One character that is not a space', '<code>\\S+</code> matches root or 203.0.113.7'],
    ['<code>[\\d.]+</code>', 'Digits and dots', 'An IPv4 address'],
    ['<code>(?:...)?</code>', 'An optional part that is not captured', '<code>(?:invalid user )?</code>'],
    ['<code>(?P&lt;ip&gt;...)</code>', 'A named group (Python syntax)', '<code>m.group("ip")</code>'],
    ['<code>^</code> and <code>$</code>', 'Start and end of the text', 'Anchor a full match for input checks']])}
<h3>Always look in the stream too</h3>
<p>From this comes a habit that distinguishes experienced people from beginners. They do not only print what fitted. They also count what did not fit, and look at ten of these lines. If there is something in there which belongs in the pan, the sieve is repaired.</p>
{fx('ReDoS cost model', 'steps &asymp; 2<sup>n</sup>', 'A pattern such as (a+)+$ on n letters a followed by one b can try about 2<sup>n</sup> ways to split the a letters before it fails. 30 letters already means about a billion steps.', key=True)}
<h3>The sieve that never finishes</h3>
<p>There are patterns that go crazy with certain texts. In a pattern such as &ldquo;one or more groups of one or more a&rdquo;, 30 letters a followed by a b can be divided up in a billion ways, and the computer dutifully tries them all before it says &ldquo;No&rdquo;. One single line in an input field, and the server stands still.</p>
<p>This is not theory. In 2019 one such pattern paralysed a large part of the internet for half an hour, and nobody had attacked anything. The rule for it is short: no repetition inside a repetition, and limit how long the text may be.</p>
{attack([
    ['Writes "Failed password for invalid user ..." lines that a careless pattern misses', 'Test patterns on every known variant of the line, and alert when lines match nothing at all'],
    ['Puts a fake log line inside a user name, for example a name containing a new line', 'Log libraries should escape new lines, and patterns should be anchored with ^ and $'],
    ['Sends text designed to make a nested pattern backtrack for minutes (ReDoS)', 'Avoid nested repeats such as (a+)+, limit input length, and use a time limit or a linear time engine such as RE2']])}
{note('Use raw strings for patterns: <code>r"\\d+"</code>. Without the r, Python reads the backslash first and some patterns change meaning.', 'tip')}
''', kw=['regular expression', 're', 'search', 'groups', 'named groups', 'raw string', 'log parsing', 'fail2ban', 'ReDoS', 'backtracking', 'RE2', 'grep'])

K.lesson('struct', 'Binary data with struct: headers and checksums', f'''
<h3>The form at the authorities</h3>
<p>&ldquo;Surname: boxes 1 to 20. Postcode: boxes 21 to 25.&rdquo; On a form like this there are no words that say what is what. Only the place counts. If somebody begins one box too far to the right, then the postcode is part of the street, and nothing makes sense.</p>
<p>Network packets and many files are such forms. The first two bytes are the number, the next two the settings. If you know the form, you can read it with a ruler.</p>
{wwh('<code>struct.pack(format, values)</code> turns numbers into bytes, and <code>struct.unpack(format, data)</code> turns bytes back into numbers. "!" means network byte order (big endian). B is 1 byte, H is 2 bytes, I is 4 bytes and Q is 8 bytes.',
     'Every network protocol and many file formats are fixed layouts of numbers. To read a packet capture, check a header or study a malware file, you need to read bytes as numbers.',
     'Write down the layout from the standard (for DNS that is RFC 1035: six 16 bit numbers), build the format string, unpack, and check each value. Check lengths before you trust them.')}
{show('The DNS header layout (RFC 1035)', '''offset 0   ID        16 bits  matches a reply to its question
offset 2   FLAGS     16 bits  QR, opcode, AA, TC, RD, RA, rcode
offset 4   QDCOUNT   16 bits  number of questions
offset 6   ANCOUNT   16 bits  number of answers
offset 8   NSCOUNT   16 bits  number of authority records
offset 10  ARCOUNT   16 bits  number of additional records''', {1: 'A random ID makes it harder for an attacker to fake a reply (DNS cache poisoning).', 2: 'RD (recursion desired) is the bit with value 0x0100. Our query sets it.', 3: 'Unpack all six at once with the format "!HHHHHH", 12 bytes.'}, lang='text')}
{run('packet_parse')}
<h3>Twelve bytes, one question</h3>
<p>The program first writes such a form itself: number 1a2b, one setting, one question. Twelve bytes. Then it reads it again. Anyone who has once done this in both directions loses their respect for the word &ldquo;binary&rdquo;.</p>
<p>Then comes the check figure. The field is at first empty, the program calculates b861, enters it, and checks: 0, &ldquo;correct&rdquo;.</p>
{fxs(fx('Header size', 'size = sum of field sizes', '"!HHHHHH" = 6 &times; 2 = 12 bytes. struct.calcsize gives it for you.', key=True),
     fx('Internet checksum', 'checksum = NOT( sum of 16 bit words, carries folded back in )', 'Adding the header with its checksum in place gives 0xFFFF, so the check function returns 0.', key=True))}
<h3>The form that lies</h3>
<p>&ldquo;Number of pages: 60,000.&rdquo; Attached is one. What does a careless clerk do? They set up shelves for 60,000 pages and copy 60,000 pages from wherever they are, even from their colleague&rsquo;s desk. In programs in C this has been one of the most frequent serious mistakes for decades.</p>
<p>Python stops at this point and complains. This is one reason for writing such readers in it. But the thought behind it applies everywhere: a number in a packet is a claim by somebody whom you do not know. First count for yourself.</p>
{note('A checksum catches accidents, not attackers. Anyone who changes a packet can compute a new checksum. Protection against deliberate changes needs a MAC or a signature, covered in Cryptography.', 'exam')}
''', kw=['struct', 'pack', 'unpack', 'network byte order', 'big endian', 'little endian', 'DNS header', 'RFC 1035', 'checksum', 'RFC 1071', 'parser bugs'])

K.lesson('safecode', 'Writing safe Python: randomness, paths, commands and untrusted data', f'''
<h3>The locksmith who leaves his own door open</h3>
<p>Somebody writes a script that looks for security holes. The script takes a file name from outside, sticks it into a command and starts it. Now it is a security hole itself, and one with full rights, since it is supposed to look everywhere.</p>
<p>It happens to good people, because these scripts are &ldquo;only for us&rdquo; and written quickly. So here are the four places at which it goes wrong.</p>
{wwh('<b>Safe Python</b> means using <code>secrets</code> for anything secret, checking that file paths stay inside the folder you expect, calling <code>subprocess</code> with a list and no shell, and never running <code>pickle.load</code>, <code>yaml.load</code> or <code>eval</code> on untrusted data.',
     'Attackers do not attack your idea. They attack your input handling. These four mistakes cause a large share of real vulnerabilities in Python code.',
     'For paths: join, normalise, then check the result still starts with the base folder plus a slash. For commands: pass a list such as <code>["ls", "-l", name]</code> so the name is one argument. For data: use <code>json</code> or <code>yaml.safe_load</code>.')}
{run('random_vs_secrets')}
<h3>The dice that remember</h3>
<p>The program has two boxes roll the dice six times. Both show the same row: 1, 5, 8, 8, 1, 3. These are not dice. It is a film of dice. If you know where the film starts, you know every throw.</p>
<p>For a game this is perfect. For a password it is a disaster: whoever sees a few of them can calculate the next ones. For everything secret there is the module secrets. The name was chosen so that nobody forgets it.</p>
{run('safe_input')}
<h3>Two dots and a slash</h3>
<p>Somebody is allowed to fetch files from a folder. He asks for &ldquo;../../etc/passwd&rdquo;. Two dots mean &ldquo;one folder up&rdquo;. Whoever simply sticks the name to the end of the folder has just handed out something quite different.</p>
<p>The program first works out where the path really leads and then checks whether it is still inside the folder. For the third, fourth and fifth request there is None. Look closely at the fifth: &ldquo;files2&rdquo; begins with the same letters as &ldquo;files&rdquo;. A check without the slash at the end would have let it through.</p>
<p>Then the command. &ldquo;report.pdf && rm -rf ~&rdquo;. Stuck together into one row, these are two commands, and the second deletes everything. As a list there are three pieces, and the third is simply a file with a very odd name that does not exist.</p>
{attack([
    ['Predicts a password reset token made with random.randint', 'Make tokens with secrets.token_urlsafe(32)'],
    ['Downloads ../../etc/passwd through a file download page', 'Normalise the path and check it stays inside the base folder'],
    ['Adds "&& rm -rf ~" to a file name passed to a shell', 'subprocess.run with a list and shell=False (the default)'],
    ['Sends a pickle file that runs a command when loaded', 'Use JSON for data from outside. pickle only for data you made yourself'],
    ['Uploads a tar file with ../ names that overwrite files', 'tarfile extraction filters (filter="data", the default from Python 3.14)'],
    ['Publishes a package named like a popular one on PyPI (typosquatting)', 'Pin versions with hashes (pip install --require-hashes) and run pip-audit']])}
<h3>The pattern behind all four</h3>
<p>Dice, path, command, unpacked file. Each time the same thing happens: something from outside is taken for something from inside. A name becomes a path. A text becomes a command. A file becomes a program.</p>
<p>So with every script ask one question: which of my variables could a stranger have written? Draw a circle round them. Everything in the circle is checked before it is used.</p>
{note('The check <code>full.startswith(base)</code> without the trailing slash is a classic bug: /srv/files2/secret starts with /srv/files. The program above shows it.', 'exam')}
{safe('Every example here works on made up names and strings. Nothing deletes or reads real system files.')}
''', kw=['secrets', 'random', 'Mersenne Twister', 'token', 'path traversal', 'normpath', 'command injection', 'subprocess', 'shell=False', 'shlex.quote', 'pickle', 'yaml safe_load', 'eval', 'tarfile', 'typosquatting', 'require-hashes'])

K.lesson('sockets', 'Sockets: checking your own services', f'''
<h3>Knocking on your own doors</h3>
<p>In the evening an innkeeper goes round the house and presses down every handle. He is not trying to break in. He wants to know what somebody would find who tried. The cellar door is open. The delivery boy was here at four.</p>
<p>The program in this lesson does this with a computer, and only with your own. It knocks at a door, and either somebody answers or not.</p>
{wwh('A <b>socket</b> is an endpoint for sending and receiving data. <code>connect_ex((host, port))</code> tries a TCP handshake and returns 0 when something is listening.',
     'Knowing which ports are open on your own machines is basic hygiene. Every open port is a door that needs a reason to exist.',
     'Create a socket, set a short timeout, call <code>connect_ex</code>, close it. A result of 0 means open. Anything else means closed or filtered.')}
{local('port_check', 'It opens real network sockets. It only talks to 127.0.0.1, your own computer.')}
{term(['$ ss -tlnp              # Linux: list listening TCP ports and their programs', 'State   Local Address:Port   Process', 'LISTEN  127.0.0.1:5432       postgres', 'LISTEN  0.0.0.0:22           sshd', '$ netstat -ano | findstr LISTENING     # Windows'], 'See what listens on your own computer')}
<h3>One digit decides who can hear it</h3>
<p>Look at the second and third line of the output. 127.0.0.1:5432. The database only listens to somebody who is sitting in the same computer. 0.0.0.0:22. This one listens to the whole world.</p>
<p>Four zeros instead of 127.0.0.1. Many of the big data leaks in the last ten years consisted of nothing else. Someone could not get in from their second computer, looked on the internet for an answer, found &ldquo;write 0.0.0.0&rdquo;, and it worked. For everybody.</p>
{note('A service bound to 127.0.0.1 can only be reached from the same computer. One bound to 0.0.0.0 can be reached from any network the computer is on. Many database leaks came from a single 0.0.0.0.', 'warn')}
<h3>Make a list and compare</h3>
<p>A single check tells you little. A list that you make once a month and compare with the last one tells you a lot. You are not looking for doors. You are looking for doors that were not there in October.</p>
{safe('Scan only computers you own or have written permission to test. Practise on your own machine or a lab you build yourself.')}
''', kw=['socket', 'connect_ex', 'TCP', 'port check', 'localhost', '127.0.0.1', '0.0.0.0', 'ss', 'netstat', 'BSD sockets', 'permission'])

K.lesson('versus', 'Python compared with other security languages', f'''
<h3>The kitchen drawer</h3>
<p>In the drawer there are a small knife, a bread knife, a pair of scissors and a cleaver. With the small knife you can cut bread as well, somehow. But if you often cut bread, you will be glad about the other one. No one says that the bread knife is better.</p>
{versus('Languages for security work', ['', 'Python', 'Bash', 'PowerShell', 'Go', 'C and Rust'], [
    ['Best for', 'Parsing, analysis, glue, quick tools, data and ML', 'Chaining Linux tools in one line', 'Windows and Active Directory administration', 'Fast network tools shipped as one file', 'Operating systems, exploits, very fast code'],
    ['Learning effort', 'Low', 'Low for basics, high for safe scripts', 'Medium', 'Medium', 'High'],
    ['Speed', 'Slow, fine for most jobs', 'Slow', 'Medium', 'Fast', 'Fastest'],
    ['Memory safety', 'Yes', 'Yes', 'Yes', 'Yes', 'C no, Rust yes'],
    ['Security weak spot', 'pickle, eval, shell=True', 'Unquoted variables split into many arguments', 'Abused by attackers, so heavily logged', 'Large binaries are hard to inspect', 'C: buffer overflows']],
    'Use Python as the default for scripts and analysis, Bash for one liners on Linux, PowerShell on Windows, and Go or Rust when the tool must be fast and shipped to many machines.')}
<h3>Which one when</h3>
<p>If you have to join three existing tools on a Linux computer, a line of Bash is right. If it becomes 20 lines, then stop and take Python, for from there on nobody can read it any more, including you. In a Windows company there is no way round PowerShell. And if something has to run on 500 machines without anybody installing anything there first, then Go.</p>
<p>There is one row that is worth looking at again: every language has its weak spot. In Bash it is a missing pair of quotation marks. In Python it is a file that is unpacked. It is not about finding the language without a weak spot. You should know that of your own.</p>
''', kw=['Python vs Bash', 'PowerShell', 'Go', 'Rust', 'C', 'memory safety', 'comparison', 'security languages'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The first whistle</h3>
<p>One child carves a stick. A few years later a whistle, and it makes a sound. Later somebody builds a violin. All with a knife at the start. There is no point at which one is told: &ldquo;Now you can do it.&rdquo;</p>
{ladder(
    '<p>Python can turn text into bytes and back, make a fingerprint of a file, find words in a log and make strong random passwords. Base64 is not a secret code.</p>',
    '<p>Use encode, decode, hex and base64 fluently, hash files in chunks, compare secrets with compare_digest, write and test regular expressions with named groups, parse headers with struct, use secrets for tokens, and call subprocess with a list.</p>',
    '<p>Build tools: Scapy for packets, Volatility plugins for memory, log pipelines into a SIEM, fuzzers for parsers. Understand ReDoS and linear time regex engines, timing attacks on comparisons, pickle and YAML deserialisation risks, and software supply chain controls such as pinned hashes, signed packages and pip-audit.</p>',
    '<p>Program analysis in Python: symbolic execution with angr, coverage guided fuzzing with Atheris and libFuzzer, taint analysis of Python web apps, and research on PyPI supply chain attacks (typosquatting, dependency confusion, malicious install scripts) and their detection with static and dynamic analysis.</p>')}
<h3>Write ten small ones, not one big one</h3>
<p>If you want to learn this, do not plan a big tool. Solve one small thing a week with ten lines. What does this text say? Which address appears most often? Which files have changed since yesterday? After three months you have twelve small programs, and you use four of them all the time. This is worth more than a course.</p>
<p>And keep them where others can find them. The second person who uses it finds the mistake.</p>
{grow('Turn text into bytes, decode base64, hash a file and make secure tokens.',
      'Parse logs with regular expressions, read packet headers with struct, and avoid path traversal and command injection.',
      'Build packet, memory and fuzzing tools, and analyse code and packages for supply chain risks.')}
''', kw=['beginner', 'expert', 'Scapy', 'Volatility plugin', 'fuzzing', 'Atheris', 'angr', 'symbolic execution', 'supply chain', 'PyPI', 'dependency confusion'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What ten lines are worth</h3>
<p>One example. Every Monday somebody looks through the login records of the weekend by hand, for an hour and a half. With the sieve from this chapter it takes one minute, and it was written in an afternoon, four hours.</p>
<p>After three weeks the afternoon is paid back. In a year it is a good 70 hours, nearly two working weeks. And by hand they had overlooked line 4 every time.</p>
<h3>A second example: the bird ringers of Heligoland</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On Heligoland, a small island in the North Sea, there is an ornithological station. Birds are caught, get a tiny ring with a number, and fly on. The numbers come in from all over Europe, by email, as tables, sometimes as a photo. Jule Petersen was there for a voluntary year, and since she was 19, everybody believed that she knew about computers.</p>
<p>In September a file came from a station in the south. In the middle of the names of the birds there was gibberish: &ldquo;Mönchsgrasmücke&rdquo; had turned into something with a capital A and a small cross. &ldquo;Broken&rdquo;, said the head. Jule looked at it with four lines of Python. Where one letter should be, there were two. She thought of the é. Somebody had written it with two boxes and read it with one. One line, and 4,000 blackcaps had their name back.</p>
<p>After that she was given more. One evening an email came to the station, from an address that looked like that of the ringing centre in Wilhelmshaven. &ldquo;New list of numbers, please open the program attached.&rdquo; The head already had his finger on the mouse. She asked if she could look first.</p>
<p>She did not open it. She took its fingerprint. Then she telephoned the centre the next morning and asked them to read her the first eight signs of theirs. The woman at the other end laughed and said: &ldquo;We do not send programs.&rdquo; Jule wrote both down in the station&rsquo;s diary, next to the weather.</p>
<p>What gave her the most trouble was a small thing. She had written a script that sorted the incoming files into folders by the name of the station. It worked for weeks. Then a file came from Portugal, and the name of the station was &ldquo;Sagres/Cabo&rdquo;. The script created a folder within a folder and wrote the numbers somewhere where nobody was looking for them.</p>
<p>A slash in a name. No one had wanted anything bad. But she could not get the thought out of her head that somebody could also write two dots there. She read this chapter, or one like it, and drew a circle around the variable.</p>
<p>When she left in August, there were eleven small programs on the station&rsquo;s computer. The longest had 40 lines. Over each one stood what it was for and who it had last annoyed.</p>
<h3>A wrong belief: to be allowed to have a say in security I must first become a proper programmer</h3>
<p>People put it off. First a course, then a second, then a big project, and then they will start.</p>
<p>But look at what was written in this chapter. Turn a word into bytes. Take a fingerprint. A sieve with two holes. Read a form with a ruler. Each fits on half a page. Nobody at the station asked Jule if she had a certificate. They asked what the text said.</p>
<p>You will learn by there being something that you want to know. Then it is no longer practice, it is curiosity. And with that one stays with it longer than with any course.</p>
<h3>What you should take with you</h3>
<p>The knife belongs in the trouser pocket and not in the car. Count boxes, not letters. Two equals signs at the end mean: turn it round and read it. Half the bits change, and for secrets there is a comparison of its own. Always look at what fell through the sieve. A number in a packet is only a claim. And draw a circle round everything that a stranger could have written.</p>
<p>Something for today: take any file on your computer and calculate its fingerprint. Change one letter, calculate it again. Then change it back. Then you will have seen it with your own eyes, and that stays.</p>
{recap([
    'A <code>str</code> holds text, <code>bytes</code> holds numbers 0 to 255. <code>encode()</code> and <code>decode()</code> convert, using UTF-8 (1 to 4 bytes per character).',
    'Hex uses 2 digits per byte. Base64 uses 4 characters per 3 bytes: L = 4 &times; ceil(n / 3). Base64 is an encoding, not encryption.',
    '<code>hashlib.sha256(data).hexdigest()</code> gives 64 hex digits. Hash big files in chunks with <code>update()</code>. MD5 and SHA-1 are broken.',
    'One input change flips about 128 of 256 bits (spread 8). Compare secrets with <code>hmac.compare_digest</code>, never with ==.',
    'Regular expressions with groups turn logs into counts. Test patterns on every line variant, use raw strings, and avoid nested repeats that cause ReDoS.',
    '<code>struct</code> reads binary layouts. "!" means network byte order. B = 1, H = 2, I = 4, Q = 8 bytes. A checksum catches accidents, not attackers.',
    'Use <code>secrets</code> for tokens, never <code>random</code>. Check paths stay inside the base folder plus a slash. Call subprocess with a list. Never unpickle untrusted data.',
    'Check ports only on your own machines. <code>connect_ex</code> returns 0 when a port is open.'],
    'Cryptography starts next with classical ciphers and the maths of breaking them, then moves to AES, hashing, number theory and RSA.')}
{files('Three tasks: text to hex, counting failed logins with a regular expression, and a safe path check.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does "hello".encode() return?', ['A str', 'A bytes object', 'A list of letters', 'A hash'], 1, 'encode goes from text to ...', 'encode() turns text into bytes, here b"hello".')
K.quiz('e', 'How many hex digits does one byte need?', ['1', '2', '4', '8'], 1, 'A byte is 8 bits, a hex digit 4 bits.', '8 / 4 = 2 hex digits.')
K.quiz('e', 'Which module should make a password reset token?', ['random', 'secrets', 'math', 'time'], 1, 'Made for secrets.', 'secrets uses the operating system’s secure random source.')
K.quiz('e', 'Is base64 a form of encryption?', ['Yes, it hides data', 'No, anyone can decode it', 'Only with a key', 'Only for passwords'], 1, 'No key is involved.', 'Base64 is a public encoding with no key.')
K.quiz('m', 'How many bytes is "é" in UTF-8?', ['1', '2', '3', '4'], 1, 'Its code point is 233.', 'Code points 128 to 2,047 take 2 bytes: c3 a9.')
K.quiz('m', 'What does the "!" mean in struct.unpack("!HH", data)?', ['Ignore errors', 'Network byte order (big endian)', 'Little endian', 'Signed numbers'], 1, 'Networks have one order.', '"!" selects network byte order, which is big endian.')
K.quiz('m', 'Which call is safe when the file name comes from a user?', ['os.system("cat " + name)', 'subprocess.run("cat " + name, shell=True)', 'subprocess.run(["cat", name])', 'eval("cat " + name)'], 2, 'No shell.', 'A list with no shell passes the name as one argument.')
K.quiz('m', 'In a regular expression, what does (?:invalid user )? do?', ['Captures the words', 'Makes the words optional without capturing them', 'Requires them twice', 'Ends the pattern'], 1, '?: and ? together.', '(?:...) groups without capturing, and ? makes it optional.')
K.quiz('m', 'Why read a big file in chunks before hashing it?', ['It is more secure', 'It keeps memory use small', 'SHA-256 needs chunks', 'It changes the hash'], 1, 'Think of a 50 GB file.', 'update() on chunks gives the same hash with little memory.')
K.quiz('h', 'safe_join checks full.startswith(base) with base = "/srv/files". Which path wrongly passes?', ['/srv/files/a.txt', '/srv/files2/secret', '/srv/files', '/srv/files/x/y'], 1, 'Missing slash.', '"/srv/files2" starts with "/srv/files", so check base + "/".')
K.quiz('h', 'Why is pickle.load on a file from the internet dangerous?', ['It is slow', 'A pickle can make Python call any function, so it can run commands', 'It loses data', 'It only works on Linux'], 1, 'Read the pickle docs warning.', 'Pickles can call functions such as os.system while loading.')
K.quiz('h', 'A pattern for "Failed password for USER from" captures one word after "for". Which failed logins does it miss?', ['Accepted password lines', 'Failed password for invalid user ... lines', 'Lines with IPv6', 'Lines at midnight'], 1, 'What follows "for"?', 'After "for" come the words "invalid user", so one word followed by "from" no longer fits.')
K.quiz('x', 'In the style of a Stanford CS 155 question: why does comparing a secret token with == leak information?', ['== is random', 'It stops at the first different character, so the time reveals how many leading characters are right', 'It changes the token', 'It logs the token'], 1, 'Time depends on the data.', 'Early exit makes time depend on the matching prefix, which allows a character by character attack.')
K.quiz('x', 'In the style of an MIT 6.858 exam: after seeing 624 consecutive 32 bit outputs of Python random, an attacker can', ['Learn nothing', 'Rebuild the Mersenne Twister state and predict every future output', 'Read the seed file', 'Only predict the next one'], 1, 'The state is 624 words.', 'MT19937 output is a reversible function of its 624 word state, so it can be rebuilt exactly.')

K.calc('e', 'How many bytes is "café" in UTF-8?', '5', 'c, a and f take 1 byte each.', ['c, a, f: 3 bytes.', 'é: 2 bytes.', eq('3 + 2 = 5')], check=len('café'.encode('utf-8')))
K.calc('e', 'What is the hex byte 0x41 in decimal?', '65', '4 sixteens and 1.', ['4 &times; 16 = 64.', 'Plus 1.', eq('64 + 1 = 65 (the letter A)')], check=0x41)
K.calc('e', 'How many hex digits does a SHA-256 hash have?', '64', '256 bits, 4 bits per digit.', ['256 bits.', 'Each hex digit holds 4 bits.', eq('256 / 4 = 64')], check=256 // 4)
K.calc('m', 'How many base64 characters encode 10 bytes?', '16', 'L = 4 &times; ceil(n / 3).', ['ceil(10 / 3) = 4 groups.', 'Each group gives 4 characters.', eq('4 &times; 4 = 16')], check=4 * -(-10 // 3))
K.calc('m', 'How many characters does secrets.token_hex(16) return?', '32', '2 hex digits per byte.', ['16 bytes.', '2 digits each.', eq('16 &times; 2 = 32')], check=2 * 16)
K.calc('m', 'What is struct.calcsize("!HHI")?', '8', 'H = 2, I = 4.', ['Two H: 2 + 2 = 4.', 'One I: 4.', eq('4 + 4 = 8 bytes')], check=__import__('struct').calcsize('!HHI'))
K.calc('m', 'What is 0x5A XOR 0x3C in decimal?', '102', 'XOR bit by bit.', ['0x5A = 0101 1010, 0x3C = 0011 1100.', 'XOR = 0110 0110 = 0x66.', eq('6 &times; 16 + 6 = 102')], check=0x5A ^ 0x3C)
K.calc('m', 'How many output bits do you expect to flip in SHA-256 when one input bit changes?', '128', 'Each bit flips with probability 1/2.', ['n = 256 bits.', 'p = 1/2.', eq('E = 256 &times; 1/2 = 128')], check=256 // 2)
K.calc('h', 'What is the standard deviation of the number of flipped bits in SHA-256?', '8', '&sigma; = &radic;(n p (1 &minus; p)).', ['n p (1 &minus; p) = 256 &times; 1/2 &times; 1/2 = 64.', 'Square root.', eq('&sigma; = &radic;64 = 8')], check=int((256 * 0.25) ** 0.5))
K.calc('h', 'A 128 bit token is guessed at 10<sup>9</sup> tries per second. On average half the space is searched. About how many years is that? Answer the power of ten (k in 10<sup>k</sup>).', '21', 'Half of 2<sup>128</sup> is 2<sup>127</sup>.', ['2<sup>127</sup> &asymp; 1.7 &times; 10<sup>38</sup> tries.', 'Divide by 10<sup>9</sup> per second and 3.16 &times; 10<sup>7</sup> seconds per year.', eq('&asymp; 5.4 &times; 10<sup>21</sup> years, so k = 21')], check=__import__('math').floor(__import__('math').log10(2 ** 127 / 1e9 / (365.25 * 86400))))
K.calc('x', 'In the style of a Stanford CS 155 problem: a regex engine tries about 2<sup>n</sup> paths on a ReDoS input with n = 30, at 10<sup>8</sup> steps per second. How many seconds, rounded?', '11', '2<sup>30</sup> is about a billion.', ['2<sup>30</sup> = 1,073,741,824 steps.', 'Divide by 10<sup>8</sup> per second.', eq('1,073,741,824 / 100,000,000 &asymp; 10.7, about 11 seconds')], check=round(2 ** 30 / 1e8))

K.assign('tohex', 'e', 'Text to hex',
         '<p>Write <code>to_hex(text)</code> that returns the UTF-8 bytes of the text as a lower case hex string with no spaces. For example "Hi" gives "4869".</p>',
         '''
def to_hex(text):
    # your code here
    pass
''', [('to_hex("Hi")', '4869'), ('to_hex("é")', 'c3a9'), ('to_hex("")', ''), ('to_hex("A1")', '4131')],
         '''
def to_hex(text):
    data = text.encode("utf-8")
    return data.hex()
''', 'Encode the text to bytes first, then call .hex() on the bytes.', '<p>Hashes, keys and packet dumps are shown as hex. Remember that text must become bytes before any hash or hex step.</p>')
K.assign('failed', 'm', 'Count failed logins per address',
         '<p>Write <code>failed_ips(lines, limit)</code>. lines is a list of sshd log lines. Count lines that contain "Failed password for", with or without "invalid user", and capture the address after "from". Return a sorted list of addresses with at least limit failures.</p>',
         '''
import re

def failed_ips(lines, limit):
    # your code here
    pass
''', [('failed_ips(["Failed password for root from 1.2.3.4 port 1", "Failed password for invalid user x from 1.2.3.4 port 2", "Accepted password for a from 5.6.7.8 port 3"], 2)', ['1.2.3.4']),
      ('failed_ips([], 1)', []),
      ('failed_ips(["Failed password for a from 9.9.9.9 port 1", "Failed password for b from 8.8.8.8 port 1"], 1)', ['8.8.8.8', '9.9.9.9'])],
         '''
import re

def failed_ips(lines, limit):
    pattern = re.compile(r"Failed password for (?:invalid user )?\\S+ from ([\\d.]+)")
    counts = {}
    for line in lines:
        m = pattern.search(line)
        if m:
            ip = m.group(1)
            counts[ip] = counts.get(ip, 0) + 1
    found = []
    for ip in counts:
        if counts[ip] >= limit:
            found.append(ip)
    return sorted(found)
''', 'Use the optional part (?:invalid user )? and one group for the address. Count in a dictionary.', '<p>The first test only passes if the "invalid user" line is counted, which is the trap from the lesson.</p>')
K.assign('safepath', 'm', 'A safe path check',
         '<p>Write <code>is_safe(base, name)</code>. Join base and name with posixpath.join, normalise with posixpath.normpath, and return True only when the result equals base or starts with base + "/".</p>',
         '''
import posixpath

def is_safe(base, name):
    # your code here
    pass
''', [('is_safe("/srv/files", "a.txt")', True), ('is_safe("/srv/files", "../../etc/passwd")', False), ('is_safe("/srv/files", "/etc/shadow")', False), ('is_safe("/srv/files", "x/../../files2/y")', False), ('is_safe("/srv/files", "x/../y.txt")', True)],
         '''
import posixpath

def is_safe(base, name):
    full = posixpath.normpath(posixpath.join(base, name))
    return full == base or full.startswith(base + "/")
''', 'Normalise first, then compare with base + "/" so that /srv/files2 does not pass.', '<p>Joining with an absolute name such as /etc/shadow throws away the base completely, which is why the check must come after the join.</p>')

K.must('Text and bytes', 'str is text, bytes is 0 to 255. encode() and decode() with UTF-8 (1 to 4 bytes per character). Hex = 2 digits per byte.')
K.must('Base64', 'L = 4 &times; ceil(n / 3), = padding. An encoding, not encryption. PowerShell -EncodedCommand is base64 of UTF-16 LE.')
K.must('Hashes', 'hashlib.sha256(data).hexdigest(), 64 hex digits. Chunks with update(). MD5 and SHA-1 broken. compare_digest for secrets.')
K.must('Regex', 'Raw strings, groups, (?P&lt;name&gt;...), (?:...)? optional. Test every line variant. Avoid (a+)+ (ReDoS).')
K.must('struct', '"!" network byte order. B 1, H 2, I 4, Q 8 bytes. Checksums catch accidents only.')
K.must('Safe code', 'secrets not random. Path check with base + "/". subprocess with a list, no shell. No pickle, yaml.load or eval on untrusted data.')

T = K.topic(
    slug='cy-python', topic='cy-python', step=(2, 'How computers and networks work', 'cy-f2', 'How operating systems keep users apart, how data moves across networks, and the Python every security person needs.', 'Beginner'),
    title='Python for security: bytes, hashes, logs, packets and safe code', short='Python for security', badge='2.3', minutes=60,
    lead='The Python a security person uses every day: text and bytes with UTF-8, hex and base64, hashing with hashlib and hmac, regular expressions for logs, binary headers with struct and the internet checksum, secrets versus random, path traversal and command injection, and checking your own ports with sockets.',
    desc='Python for security, bytes, str, encode, decode, UTF-8, hex, base64, hashlib, sha256, hmac compare_digest, avalanche effect, regular expressions, log parsing, named groups, ReDoS, struct, network byte order, DNS header, internet checksum, secrets, random Mersenne Twister, path traversal, command injection, subprocess, shlex, pickle, tarfile, sockets, connect_ex, port check, pip-audit',
    summary='bytes, UTF-8, hex and base64, hashlib and hmac, regular expressions for logs, struct and checksums, and safe Python habits.',
    keywords=['Python', 'bytes', 'base64', 'hashlib', 'regex', 'struct', 'secrets', 'path traversal', 'subprocess', 'socket'],
    recap='<p>Turn text into bytes before hashing, read logs with tested patterns, parse binary layouts with struct, and never trust input.</p>',
    added='2026-11-14')
