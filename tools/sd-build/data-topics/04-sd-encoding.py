# Data and storage 3.4: how data becomes bytes and how old and new programs understand each other. JSON, Protocol
# Buffers and Avro by hand, a small schema registry, a rename on a real Postgres. Checked against RFC 8259 (JSON, whole
# numbers agree between -(2**53)+1 and (2**53)-1), the X documentation page "X IDs" (64 bit ids, id_str), the Python
# documentation of pickle (not secure, Python specific), the Protocol Buffers documentation sources (encoding: 150 is
# 96 01, tag = field number << 3 | wire type, one byte tags for 1 to 15, zigzag, 19000 to 19999 reserved, reserve
# removed numbers, unknown fields are kept and get lost through JSON), the Avro specification (writer's and reader's
# schema, a=27 b="foo" is 36 06 66 6f 6f, match by name, defaults, aliases, single object encoding), the Confluent
# documentation on schema evolution (BACKWARD is the default and not transitive, order of upgrades) and on the wire
# format (byte 0 is 0, then 4 bytes of schema id, big endian), the PostgreSQL 16 source alter_table.sgml (a new column
# needs no rewrite with a non volatile default), and for Knight Capital the SEC press release 2013-222 and order (one of
# eight servers without the new code, more than 4 million orders in about 45 minutes, more than 460 million dollars).
# Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, pg, story, field, cfg, setup, lab, tmpl

chapter('sd-encoding')
K = Kit()

K.code('jsontrap', r'''
# JSON looks harmless. Four small surprises, and what each format weighs.
import json
import struct

order = {"id": 9007199254740993, "price": 0.1, "tags": ("new", "gift"), 7: "seven"}
text = json.dumps(order)
print(text)
print("same again?", json.loads(text) == order, "->", json.loads(text))

# JavaScript keeps every number as a 64 bit float. We let Python read whole numbers in the same way.
browser = json.loads(text, parse_int=float)
print(f"a browser reads the id as {browser['id']:.0f}")
print("sent as text it is safe:", json.loads('{"id": "9007199254740993"}')["id"])

try:
    json.dumps({"photo": b"\x89PNG"})
except TypeError as e:
    print("bytes:", e)

reading = {"sensor": 1201, "at": 1766620800, "celsius": 21.5}
as_text = json.dumps(reading, separators=(",", ":")).encode()
as_bytes = struct.pack("<iif", 1201, 1766620800, 21.5)       # two whole numbers and a float, 4 bytes each
print(len(as_text), "bytes as JSON,", len(as_bytes), "bytes packed:", as_bytes.hex(" "))
''')

K.code('proto', r'''
# The wire format of Protocol Buffers by hand: numbers and texts, each with a tag in front.
def varint(n):
    out = bytearray()
    while n > 127:
        out.append(n & 127 | 128)              # seven bits, and the top bit says: more follows
        n >>= 7
    out.append(n)
    return bytes(out)

def read_varint(data, at):
    n = shift = 0
    while True:
        byte = data[at]
        n |= (byte & 127) << shift
        at, shift = at + 1, shift + 7
        if byte < 128:
            return n, at

def encode(message, schema):                   # schema: name -> field number
    out = b""
    for name, value in message.items():
        if isinstance(value, int):
            out += varint(schema[name] << 3 | 0) + varint(value)
        else:
            raw = value.encode()
            out += varint(schema[name] << 3 | 2) + varint(len(raw)) + raw
    return out

def decode(data, schema):
    names = {number: name for name, number in schema.items()}
    message, unknown, at = {}, b"", 0
    while at < len(data):
        start = at
        tag, at = read_varint(data, at)
        number, kind = tag >> 3, tag & 7
        value, at = read_varint(data, at)
        if kind == 2:                          # the number was a length, the text follows
            value, at = data[at:at + value].decode(), at + value
        if number in names:
            message[names[number]] = value
        else:
            unknown += data[start:at]          # not in my schema: keep the bytes as they are
    return message, unknown

print("150 as a varint:", varint(150).hex(" "))
old = {"id": 1, "name": 2}
new = {"id": 1, "full_name": 2, "city": 4}     # renamed field 2, new field 4
data = encode({"id": 150, "full_name": "Asha", "city": "Pune"}, new)
print(len(data), "bytes:", data.hex(" "))
message, unknown = decode(data, old)
print("old program sees", message, "and keeps", unknown)
again = encode(message, old) + unknown
print("passed on, the new program reads", decode(again, new)[0])
print("new program reads old data:", decode(encode({"id": 7, "name": "Bilal"}, old), new)[0])
wrong = {"id": 1, "phone": 2}                  # somebody gives number 2 to another field
print("number 2 used again:", decode(data, wrong)[0])
''', long=True)

K.code('avro', r'''
# A small Avro: no names and no tags in the data. The reader needs the schema of the writer.
def number(n):                                 # zigzag, then seven bits at a time
    n = n << 1 if n >= 0 else (-n << 1) - 1
    out = bytearray()
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    return bytes(out) + bytes([n])

def read_number(data, at):
    n = shift = 0
    while True:
        byte = data[at]
        n |= (byte & 127) << shift
        at, shift = at + 1, shift + 7
        if byte < 128:
            return (n >> 1 if n % 2 == 0 else -(n + 1 >> 1)), at

def write(record, schema):
    out = b""
    for name, kind, *_ in schema:              # the order of the schema is the order of the bytes
        value = record[name]
        out += number(value) if kind == "int" else number(len(value.encode())) + value.encode()
    return out

def read(data, writer, reader):
    found, at = {}, 0
    for name, kind, *_ in writer:              # walk through the bytes with the writer's schema
        value, at = read_number(data, at)
        if kind == "string":
            value, at = data[at:at + value].decode(errors="replace"), at + value
        found[name] = value
    result = {}
    for name, kind, *default in reader:        # then answer in the shape that the reader expects
        if name in found:
            result[name] = found[name]
        elif default:
            result[name] = default[0]
        else:
            raise ValueError(f"no value and no default for {name}")
    return result

print("spec example:", write({"a": 27, "b": "foo"}, [("a", "int"), ("b", "string")]).hex(" "))
v1 = [("id", "int"), ("name", "string")]
v2 = [("id", "int"), ("name", "string"), ("city", "string", "unknown")]
v3 = [("name", "string"), ("id", "int"), ("age", "int")]
old, new = write({"id": 27, "name": "Asha"}, v1), write({"id": 27, "name": "Asha", "city": "Pune"}, v2)
print("old data, new reader:", read(old, v1, v2))
print("new data, old reader:", read(new, v2, v1))
try:
    read(old, v1, v3)
except ValueError as e:
    print("a new field without a default:", e)
swapped = [("name", "string"), ("id", "int")]
print("read with the wrong schema:", read(write({"id": 2, "name": "Asha"}, v1), swapped, v1))
''', long=True)

K.code('compat', r'''
# Which programs must be updated first? We try every pair of writer and reader.
def problem(writer, reader):
    for name, (kind, has_default) in reader.items():
        if name not in writer and not has_default:
            return f"{name} is missing and has no default"
        if name in writer and writer[name][0] != kind:
            return f"{name} was {writer[name][0]}, now {kind}"
    return None

v1 = {"id": ("int", False), "email": ("string", False)}
changes = {
    "add city with a default":     {**v1, "city": ("string", True)},
    "add city without a default":  {**v1, "city": ("string", False)},
    "remove email":                {"id": ("int", False)},
    "rename email to mail":        {"id": ("int", False), "mail": ("string", False)},
    "change id to a string":       {**v1, "id": ("string", False)},
}
for change, v2 in changes.items():
    backward = problem(writer=v1, reader=v2) is None         # new reader, old data
    forward = problem(writer=v2, reader=v1) is None          # old reader, new data
    name = {(1, 1): "full", (1, 0): "backward", (0, 1): "forward", (0, 0): "none"}[backward, forward]
    first = {"full": "any order", "backward": "readers first", "forward": "writers first", "none": "needs a plan"}[name]
    print(f"{change:27s} {name:9s} {first}")
''', long=True)

REGISTRY = r'''
# A small schema registry over HTTP: it gives every schema a number and refuses changes that break readers.
import json
import os
import struct
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
schemas, history = [], []                                       # all schemas, and the numbers in order


def breaks(old, new):                                           # can a new reader read old data?
    known = {f["name"] for f in old["fields"]}
    return [f["name"] for f in new["fields"] if f["name"] not in known and "default" not in f]


class Registry(BaseHTTPRequestHandler):
    def answer(self, status, body):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_POST(self):
        new = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if new in schemas:                                      # known already: the same number again
            return self.answer(200, {"id": schemas.index(new)})
        if history and (bad := breaks(schemas[history[-1]], new)):
            return self.answer(409, {"error": f"not backward compatible: {', '.join(bad)} has no default"})
        schemas.append(new)
        history.append(len(schemas) - 1)
        self.answer(200, {"id": len(schemas) - 1})

    def do_GET(self):
        self.answer(200, schemas[int(self.path.rsplit("/", 1)[1])])

    def log_message(self, *args):
        pass


def call(path, body=None):
    data = json.dumps(body).encode() if body else None
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", data) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


server = HTTPServer(("127.0.0.1", PORT), Registry)
threading.Thread(target=server.serve_forever, daemon=True).start()

v1 = {"name": "Order", "fields": [{"name": "id", "type": "int"}, {"name": "item", "type": "string"}]}
v2 = {"name": "Order", "fields": v1["fields"] + [{"name": "city", "type": "string"}]}
v3 = {"name": "Order", "fields": v1["fields"] + [{"name": "city", "type": "string", "default": "unknown"}]}
for name, schema in (("version 1", v1), ("city, no default", v2), ("city, default", v3)):
    print(f"{name:17s}", *call("/schemas", schema))

# A message carries one marker byte, the number of its schema in 4 bytes, and then the data.
number = call("/schemas", v3)[1]["id"]
message = b"\x00" + struct.pack(">I", number) + b"\x36\x08rice\x08Pune"
print("message:", message.hex(" "))
marker, found = struct.unpack(">bI", message[:5])
print("the reader asks for schema", found, "->", [f["name"] for f in call(f"/schemas/{found}")[1]["fields"]])
server.shutdown()
'''

ROLLOUT = r'''
# Renaming a column while an old and a new version of the program are running at the same time.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)


def old_program(name):                                          # knows only the column name
    db.execute("INSERT INTO person (name) VALUES (%s)", (name,))
    return [r[0] for r in db.execute("SELECT name FROM person ORDER BY id")]


def new_program(name):                                          # knows only the column full_name
    db.execute("INSERT INTO person (full_name) VALUES (%s)", (name,))
    return [r[0] for r in db.execute("SELECT full_name FROM person ORDER BY id")]


def attempt(label, program, name):
    try:
        print(f"  {label}: {program(name)}")
    except psycopg.Error as e:
        print(f"  {label}: {str(e).splitlines()[0]}")


START = "DROP TABLE IF EXISTS person; CREATE TABLE person (id serial, name text); INSERT INTO person (name) VALUES ('Asha')"

print("rename in one step")
db.execute(START)
db.execute("ALTER TABLE person RENAME COLUMN name TO full_name")
attempt("old program", old_program, "Bilal")
attempt("new program", new_program, "Chen")

print("expand, copy, contract")
db.execute(START)
db.execute("ALTER TABLE person ADD COLUMN full_name text")      # expand: nobody is disturbed
db.execute("""
    CREATE FUNCTION keep_both() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        NEW.full_name := coalesce(NEW.full_name, NEW.name);
        NEW.name := coalesce(NEW.name, NEW.full_name);
        RETURN NEW;
    END $$;
    CREATE TRIGGER keep_both BEFORE INSERT ON person FOR EACH ROW EXECUTE FUNCTION keep_both();
""")
db.execute("UPDATE person SET full_name = name WHERE full_name IS NULL")         # copy the old rows
attempt("old program", old_program, "Bilal")
attempt("new program", new_program, "Chen")
attempt("old program", old_program, "Dina")
db.execute("DROP TRIGGER keep_both ON person; ALTER TABLE person DROP COLUMN name")      # contract: only when
attempt("new program", new_program, "Emil")                                     # no old program is left
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('json', 'From objects to bytes, and what JSON forgets', f'''
<h3>Moving house in boxes</h3>
<p>A family moves to another town. In the flat, the lamp stands on the table, the table stands by the window, and everybody knows where the spoons are. None of this fits into a lorry. The table is taken apart, the lamp is wrapped, and all of it goes into boxes. On each box somebody writes what is inside. At the other end strangers open the boxes. They have only the labels, and from these they must put the flat together again.</p>
<p>The flat is the data in the memory of your program: objects that point to other objects at addresses that mean something only inside this one process. The lorry is a file, a network connection or a queue, and it carries nothing but a row of bytes. Taking apart and packing is called encoding, or serialization. Unpacking is decoding. The labels are the field names and the types. One thing about the move is kinder than real life. The family can phone the strangers and explain. A program that reads a file from three years ago can ask nobody.</p>
<p>So encoding has two sides. One is how small and how quick it is. The other one matters more in the long run: will the program at the other end, which may be older or newer than yours, understand the boxes? This chapter begins with the first question and spends most of its time on the second.</p>
<h3>Why not simply copy the memory</h3>
<p>Every language offers a way to turn its objects into bytes directly. In Python it is called pickle. It is tempting, because one line stores everything. There are three reasons to keep it away from anything that leaves your process. Only Python can read it, so the next service in Go cannot. The bytes depend on your classes, so after the class has been moved or renamed, old files may no longer open. The third reason is the most serious. The documentation of pickle warns in its first lines that it is not secure, because reading manipulated data can run any code. Whoever is able to put a pickle into your queue owns your server.</p>
<p>What we want in its place is a format that is described independently of any language. JSON is the best known one.</p>
<h3>What JSON gives you</h3>
<p>JSON is text. An object is written with names and values, such as a sensor with its number and its temperature. A person can read it in a log. Every language can read it, and so can every browser. It carries the names along, so a reader finds a field without knowing anything beforehand. If a field is added, an old reader usually passes over it. For the public side of a service these are strong points, and that is why most web interfaces speak it.</p>
<p>You pay for this in three ways. The names are repeated in each object, a million times for a million objects. Numbers are written as digits, so 1,766,620,800 takes 10 bytes and not 4. And JSON knows only a handful of types: text, number, true and false, null, lists and objects. There is no date, no whole number as a type of its own, and no raw bytes. Let us see what this does to a harmless order.</p>
{run('jsontrap')}
<p>The first line is the text. Look at the end of it: the key 7 has become the text 7 in quotes, because names in JSON are always text. The second line says that the result is not the same as before. The tuple of tags has come back as a list, and the number 7 as a key is gone. Nobody reported an error.</p>
<p>The next line is the famous trap. In a browser, every number in JavaScript is a floating point number with 64 bits. It has room for 53 bits of digits, so whole numbers are exact only up to 9,007,199,254,740,991. Our id ends in 993 and arrives as 992. That is another order. The standard for JSON says it clearly: only in the range up to 2<sup>53</sup> minus 1 can you expect all programs to agree on a whole number. If you change the id to 12, everything is fine, and this is why the error does not appear in tests. It appears years later, when the ids have grown.</p>
{story('Why the ids of X come twice', 'documentation of the X API, read in December 2026', '<p>X, formerly Twitter, gives every post an id of 64 bits, made from the time, the number of a machine and a counter. Such numbers are far beyond 2<sup>53</sup>. The documentation shows what a browser makes of one of them: 10765432100123456789 is printed as 10765432100123458000. So the older version of the interface sends each id twice, as the number id and as the text id_str, and it tells programmers always to use the text. In the newer version, ids are sent as text by default. The lesson for your own interface is simple. An id is a name and not a quantity. Nobody adds two ids. Send it as text from the first day.</p>', 'https://docs.x.com/fundamentals/x-ids')}
<p>Then came the raw bytes, which JSON refused. People turn them into text with a method called Base64, which uses four letters for three bytes, so a photograph becomes a third larger. In the last line you see the weight. The same measurement takes 46 bytes as JSON and 12 bytes when it is packed. A sensor that reports ten thousand times per second sends 460 KB each second in the one form and 120 KB in the other.</p>
<h3>Packing without names</h3>
<p>Those 12 bytes contain only three values, 4 bytes for each. There is no name and no type in them. Whoever finds these bytes cannot do anything with them. The meaning has moved out of the data and into an agreement between the writer and the reader. Such an agreement is called a schema: which fields there are, in which order, and of which type.</p>
<p>And here is the seed of all later trouble. If the agreement is changed on one side only, say by placing a fourth value between the first two, the other side reads nonsense, and it does not even notice. The binary formats of the next two lessons are two clever answers to this one problem.</p>
{field('JSON in daily work', [
    ['Ids arrive with the wrong last digits', 'They are larger than 2^53 and were sent as numbers. Send them as text'],
    ['Amounts of money are off by a cent', 'They went through a floating point number. Send whole cents, or text'],
    ['A date is shown one day too early', 'JSON has no dates. Agree on one form with the time zone, such as 2026-12-25T09:30:00Z'],
    ['The answer is 5 MB', 'Look at the repeated names first. General compression helps a lot, and so does sending only the fields that are needed']])}
<h3>Is JSON slow, then</h3>
<p>You will often hear that a serious system must not use JSON because it is slow. Look at your own numbers before you believe it. If a request spends 20 ms in the database and 0.2 ms with JSON, a binary format saves you a hundredth. Compression removes most of the repeated names on the way. JSON hurts when there are very many small messages, when data is stored for years, and when phones with weak networks receive large lists. In those cases the schema pays off twice, because it also protects you against misunderstandings.</p>
<p>What to take along: bytes mean nothing without an agreement. JSON carries a part of the agreement in every message, and that makes it large, readable and a little forgetful.</p>
''', kw=['encoding', 'serialization', 'JSON', 'pickle', 'Base64', '2^53', 'id_str', 'schema', 'binary', 'text format'])

K.lesson('protobuf', 'Protocol Buffers: numbers in place of names', f'''
<h3>The form with numbered boxes</h3>
<p>Think of the form for a tax return. Every line has a number. Line 12 is the rent, line 40 is the donations. If you phone the office, you do not say the rent for the flat in which I lived until May. You say line 12, and both sides look at the same form. Next year the office may print another text next to line 12, perhaps housing costs, and your number still arrives at the right place. If a line is abolished, a wise office never uses its number again, because somebody will certainly send in last year's form.</p>
<p>The form is the schema. The line numbers are field numbers. The printed text beside them is the field name, which helps people and is never sent. Protocol Buffers, a format from Google, are built on this idea. In one respect they are more patient than the tax office. An unknown line is not sent back to you with a complaint. It is simply carried along.</p>
<h3>What we want to save</h3>
<p>From the last lesson we know both ends of the scale. JSON sends the name with each value, large and robust. Bare packing sends only values, small and fragile. If a program with the old agreement gets data with one more field, it reads everything after it wrongly. We need something in the middle, a mark in front of each value that is tiny and still tells the reader which field comes next and where it ends.</p>
<h3>The schema</h3>
<p>You write the agreement in a small file of its own. A tool, the compiler protoc, makes classes for Python, Java, Go and other languages from it, so nobody writes the reading and writing by hand.</p>
{cfg('order.proto', """syntax = "proto3";

message Order {
  int64  id        = 1;
  string full_name = 2;
  reserved 3;
  reserved "phone";
  string city      = 4;
}""", {4: 'The number 1 stands for this field in every message, for ever.', 5: 'The name may be changed. It is not in the data.', 6: 'Number 3 was used once. This line makes sure that nobody takes it again.', 8: 'A new field gets a new number.'}, 'text')}
<h3>One number, by hand</h3>
<p>Take the value 150. In binary it is 10010110, eight bits. A varint, a whole number of variable length, stores seven bits in each byte. The eighth bit, the top one, is a flag: 1 means that another byte follows. So we cut 150 into groups of seven from the right: 0010110, and then 1. The lowest group is sent first. With the flag it is 10010110, which is 96 in the hexadecimal way of writing. The second byte is 00000001, or 01. So 150 becomes 96 01.</p>
<p>In front of it goes the tag, one more varint. It holds the field number, shifted by three bits, and in the three free bits the kind of the value. Kind 0 is a varint. Kind 2 is something with a length in front, such as a text. For field 1 with a varint, the tag is 1 × 8 + 0 = 8. The whole message is 08 96 01, three bytes. As JSON, with the name id, it would be ten.</p>
<p>The animation does the same for any number. Try 5, then 127, then 128, and look at the moment when a second byte becomes necessary. Then raise the number of the field to 16.</p>
{viz('sdvarint')}
<p>With field number 16 the tag needs two bytes, since 16 × 8 = 128 does not fit into seven bits. So the numbers 1 to 15 are the cheap ones, and you should keep them for the fields that are in nearly every message. Negative numbers are a special case. Written directly they would always take ten bytes. The types sint32 and sint64 therefore use a trick called zigzag. They number the values 0, -1, 1, -2, 2 as 0, 1, 2, 3, 4, so that small negative numbers stay small as well.</p>
<h3>Old and new programs</h3>
<p>Now comes the real purpose. The next program writes and reads this format in about forty lines. The old program knows the fields 1 and 2. The new one has given field 2 another name and has added field 4 for the city.</p>
{run('proto')}
<p>The first line confirms 96 01. The second shows the whole message of 15 bytes. You can read it: 08 96 01 is the number, 12 is the tag of field 2, 04 is the length, and then come the four letters of Asha. Then the old program reads the new message. It finds the tag of field 4, which it does not know. Because the tag also tells how long the value is, it can step over it without understanding it. It sees id and name and keeps the rest as bytes. When it passes the message on, these bytes are added again, and the new program at the end of the chain gets the city back.</p>
<p>The other direction works too. The new program reads an old message without a city, and the city is just missing. In real Protocol Buffers of version 3 you would get an empty text. This is a small weakness. You cannot tell whether the city was empty or was never sent, unless you mark the field as optional.</p>
<p>The last line shows the accident. A third program has given number 2 to the field phone. It reads the message without any error and stores Asha as a telephone number. This is why a removed field number is written into reserved, so that the compiler refuses to use it again.</p>
<h3>The rules that follow</h3>
{table(['Change', 'Allowed?', 'Why'], [
    ['Add a field with a new number', 'Yes', 'Old programs step over it, new ones find it missing in old data'],
    ['Rename a field', 'Yes, in the binary form', 'The name is not sent. In the JSON form of the message it is, and there it breaks'],
    ['Remove a field', 'Yes, and reserve its number', 'Old data still contains it'],
    ['Change the number of a field', 'Never', 'It is the same as removing one field and adding another'],
    ['Change the type', 'Only between a few related types', 'The bytes would be read in another way']])}
<p>To say it in words: adding is always possible, names are free, and numbers are holy.</p>
<h3>Where unknown fields get lost</h3>
<p>Keeping unknown fields works only as long as the message stays in its binary form. If a program in the middle turns it into JSON and back, they are lost. The same happens when it reads each known field and copies it into a new object. The documentation names exactly these two cases. You notice it by a strange effect: a new field works in tests and vanishes in production, because there an old service stands in between.</p>
<p>A second trouble has nothing to do with the format. The bytes cannot be read without the schema. Somebody who finds the message 08 96 01 in a log at three in the morning cannot do much with it. Teams that use binary formats need tools that decode messages, and a place where the schemas can be found.</p>
<h3>Small is not the main reason</h3>
<p>Many teams choose Protocol Buffers because the messages are small. In many systems this saving is not even noticeable. The more valuable gift is the file with the schema. It is short, it lies in the version control, it is checked at every change, and it is the same for the team with Python and the team with Go. The remote calls of gRPC, which you will meet in the chapter on interfaces, use the same files to describe whole services.</p>
<p>Hold on to this: a number in front of each value says which field it is and how to step over it. Numbers are given once and never again.</p>
''', kw=['Protocol Buffers', 'protobuf', 'varint', 'field number', 'tag', 'wire type', 'zigzag', 'unknown fields', 'reserved', 'protoc', 'gRPC'])

K.lesson('avro', "Avro: the writer's schema and the reader's schema", f'''
<h3>The lecture notes of a friend</h3>
<p>You missed a lecture, and a friend lends you his notes. He uses abbreviations and never writes headings. On the first page he explains his habits: first the date, then the topic, then the homework, always in this order. With this page you can read all the others. In your own folder you like another order, and you also keep a column for the room, which your friend never noted. So you read with his page beside you and write into your own form. For the room you put a question mark.</p>
<p>The first page is the writer's schema. Your own form is the reader's schema. The question mark is a default. Copying one into the other is called schema resolution. The picture holds as long as you have his first page. If you lose it, his notes are only letters and digits. This is the great dependence of Avro, a format that comes from the world of Hadoop and is used a lot for large files and for messages in Kafka.</p>
<h3>Even the tags can go</h3>
<p>Protocol Buffers put a tag before each value. For a file with a billion rows and forty fields that is at least 40 GB of tags, and all rows have the same forty tags in the same order. Avro leaves them out. The values stand one after another in the order of the schema, and the schema stands once at the beginning of the file. For a large file it weighs nothing.</p>
<p>Now a reader cannot step over anything it does not know, because there is nothing in the data that says where a field begins. It must know exactly how the writer has written. So Avro asks for two schemas at every reading. With the schema of the writer the bytes are taken apart. With the schema of the reader the result is put together.</p>
{cfg('The two schemas, in JSON', """{"type": "record", "name": "Person", "fields": [
  {"name": "id",   "type": "int"},
  {"name": "name", "type": "string"}
]}
{"type": "record", "name": "Person", "fields": [
  {"name": "id",   "type": "int"},
  {"name": "name", "type": "string"},
  {"name": "city", "type": "string", "default": "unknown"}
]}""", {1: 'The schema of the writer, an older program.', 5: 'The schema of the reader, a newer one.', 8: 'The default is used when the writer did not know this field.'}, 'text')}
<h3>By hand</h3>
<p>The specification contains a tiny example. A record has a field a, a whole number with the value 27, and a field b, a text with the value foo. Avro always writes whole numbers with zigzag, so 27 becomes 54, which is 36 in hexadecimal. The text has the length 3, which becomes 6, and then come the three letters, 66 6f 6f. The record is 36 06 66 6f 6f, five bytes. Nowhere in it is an a or a b, and no number of a field.</p>
<p>In the animation the writer's schema is on the left. First the left side is filled from the bytes, in the order of the writer. Then the right side is filled from the left one, by name. Try all five schemas of the reader. One of them fails.</p>
{viz('sdavro')}
<p>With the field city, the default stepped in. With the other order nothing happened at all, because the fields are matched by name and not by position. When the reader wanted only the name, the id was read and dropped, since otherwise the reader would not have known where the name begins. And the field age without a default ended in an error. The error is a good thing. The reader does not invent an age.</p>
<h3>The same in code</h3>
{run('avro')}
<p>The first line gives exactly the bytes of the specification. Then old data is read by a new program, and the city is unknown. New data is read by an old program, and the city, which it does not know, disappears. Compare this with Protocol Buffers, where the old program could have kept it. After that comes the refusal for the field without a default.</p>
<p>The last line deserves a long look. We gave the reader a wrong schema for the writer, with the two fields exchanged. No error was raised. The program reported an id of -58 and a name that begins with an invisible character. The bytes had been read in the wrong rhythm, and this looks like data. In a larger record there would sooner or later be an error, somewhere far from the cause. So the most important question with Avro is always the same: from where does the reader know the right schema of the writer?</p>
<h3>Three places for the schema of the writer</h3>
{steps('Where the reader finds it', [
    '<b>In the file.</b> An Avro file begins with its schema. This fits perfectly to large files with millions of equal rows.',
    '<b>In a registry.</b> A single message is too small to carry a schema. It carries a number, and a service gives the schema for this number. That is the subject of the next but one lesson.',
    '<b>As a fingerprint.</b> The specification also describes a form for single objects: two marker bytes, then 8 bytes calculated from the schema, then the data. The reader looks up the fingerprint in a list that it has.'])}
<h3>Renaming and unions</h3>
<p>Names have power here, so a rename is dangerous. If name becomes full_name, a new reader finds no full_name in old data. Avro has a cure for one direction. The reader's schema can give a field aliases, a list of older names under which it also accepts the field. An old reader of new data does not have this help.</p>
<p>A field that may be empty is described as a union, for example of null and string. In the bytes, the number of the chosen branch comes first. The usual way to add an optional field is a union with null and the default null. Then old data gives null, and both directions stay readable.</p>
{versus('Protocol Buffers or Avro', ['', 'Protocol Buffers', 'Avro'], [
    ['In front of a value', 'A tag with the number of the field', 'Nothing'],
    ['What the reader needs', 'Its own schema', "Its own schema and the writer's"],
    ['Fields are matched by', 'Number', 'Name'],
    ['Rename', 'Free', 'With an alias, for new readers'],
    ['Unknown fields', 'Can be kept and passed on', 'Are read and dropped'],
    ['Typical place', 'Calls between services, gRPC', 'Large files, streams with a registry']],
    'Between services that call each other, take Protocol Buffers. For long rows of equal records, in files or in a stream with a registry, Avro is the smaller and more flexible one.')}
{field('Avro in daily work', [
    ['A reader reports an invalid length or a strange character', "It uses the wrong writer's schema. Compare the number of the schema in the message"],
    ['Reading fails right after a release', 'A new field has no default, and old data is still being read'],
    ['A field is always unknown', 'The writer has not been updated yet, or the field was renamed without an alias'],
    ['Single messages are larger than expected', 'Somebody packs the whole schema into each of them. Use a registry']])}
<h3>The reader does not need the same schema</h3>
<p>Many people hear that Avro needs a schema on both sides and conclude that both must be equal. It is the other way round. The whole design exists so that the two may differ. What must be known is the difference. Data that was written ten years ago can be read with today's schema, as long as the schema of that time has been kept. So never throw an old schema away. Without it the data is lost, although every byte is still there.</p>
<p>In one line: Avro writes only values. The reader takes them apart with the schema of the writer, matches the names, and fills gaps with defaults.</p>
''', kw=['Avro', "writer's schema", "reader's schema", 'schema resolution', 'default', 'alias', 'union', 'fingerprint', 'Kafka', 'Hadoop'])

K.lesson('compatibility', 'Backward, forward and the order of updates', f'''
<h3>Grandmother's recipes</h3>
<p>Your grandmother's recipe book says: a pound of flour, bake in a hot oven. You are a modern cook, and you can still use it. You know what a pound is, and hot means about 200 degrees to you. New reader, old text. Now take the other direction. You send your grandmother a recipe with a programme for a combination oven in it. She shrugs, passes over the line, and bakes the cake anyway. Old reader, new text. It works if she can do without the line. If your recipe says only programme 7, she is lost.</p>
<p>The first direction is called backward compatibility: new programs can read old data. The second is forward compatibility: old programs can read new data. If both hold, one speaks of full compatibility. The words are easy to confuse. It helps to look from the position of the new version. It looks back at old data. For the forward case, the old version looks ahead at data from the future. Recipes differ from programs in one point. Your grandmother uses her common sense, and a program only has what somebody has written into it.</p>
<h3>Why both directions are needed so often</h3>
<p>In a small project you stop the program, install the new version and start it again. There is never more than one version. In a larger system that is not possible. Twenty servers are updated one after another, so that the service stays reachable. This is a rolling update, and it takes from minutes to hours. During this time old and new servers work side by side. A new one writes a message, an old one reads it. The next minute it is the other way round.</p>
<p>And data lives longer than programs. A row in a database may have been written five years ago by a version that nobody can start any more. A message in a queue waits while you deploy. An app on a telephone is updated by its owner, perhaps never. The time in which different versions meet is not a short accident. For stored data it lasts for ever. This condition is called version skew.</p>
<h3>Nine pairs</h3>
<p>The animation has three writers and three readers and updates them one at a time. Each line is a pair of a writer and a reader. As long as all pairs are green, nobody notices the update. Begin with the field that has a default. Then take the one without a default and compare the two orders.</p>
{viz('sdrollout')}
<p>A field with a default never turned red. A field without a default turned red at once when the readers came first, because a new reader insisted on something that old writers do not send. With the writers first, the old readers just passed over the new field, and by the time the readers changed, all writers were already sending it. For removing it was the other way round. The rename was red in every order. For an old reader a rename looks like a removal, and for a new reader like an addition without a default. It is both of these changes at once.</p>
<p>The picture leaves out the messages that are still in the queue. Think of the second case again, writers first. The last writer has been updated, and the readers follow. If old messages without the field are still waiting, the new readers will fail on them. So before the readers change, the old messages must have been used up. With a queue that keeps everything for seven days, this means waiting for seven days.</p>
<h3>A table that you can calculate</h3>
<p>You do not have to learn these rules by heart. They follow from one single question, asked twice: can this reader build its record from the data of this writer? The program asks it for five changes in both directions.</p>
{run('compat')}
<p>Adding with a default is fully compatible. Adding without a default is only forward compatible, so the writers go first. Removing a field without a default is only backward compatible, so the readers go first, and they stop needing the field before it disappears. Renaming and changing the type are neither. If you give email a default in v1 and then remove it, the line changes from backward to full, since an old reader can now live without it. A default makes a field easy to add today and easy to remove one day.</p>
{table(['Change', 'Backward', 'Forward', 'Who is updated first'], [
    ['Add a field with a default', 'yes', 'yes', 'Any order'],
    ['Remove a field with a default', 'yes', 'yes', 'Any order'],
    ['Add a field without a default', 'no', 'yes', 'Writers, then wait until old data is used up'],
    ['Remove a field without a default', 'yes', 'no', 'Readers'],
    ['Rename, or change the type', 'no', 'no', 'Not in one step']])}
<p>If you want to remember only one line, take the first. Give every new field a default, and most of the other questions never come up.</p>
<h3>How to rename all the same</h3>
<p>A change that fits in neither direction is taken apart into changes that do. To turn name into full_name, first add full_name with a default, and let the writers fill both fields. When every writer does this, change the readers so that they use full_name. When no reader asks for name any more, remove it. Three small updates, and each of them is harmless. It takes longer, and nobody has to get up at night. The last lesson of this chapter shows the same pattern in a database.</p>
<h3>Compatible bytes and different meaning</h3>
<p>All of this is about reading. Whether the meaning is right is another matter, and no tool checks it. Suppose the field price held rupees, and the new version writes paise. The name is the same, the type is the same, every test of compatibility is green, and all prices are a hundred times too high. The same goes for a status that gets a new value. An old program that knows only paid and open does something with refunded, and probably the wrong thing. Give a new meaning a new field, price_paise, and let the old one die slowly.</p>
{field('when versions meet', [
    ['Errors begin with an update and stop when it is finished', 'The change was not compatible in both directions. Look at the pairs of old and new'],
    ['Errors remain after the update', 'Old data is still in the queue or in the table'],
    ['Taking the update back makes it worse', 'The old version cannot read what the new one has already written. Test forward compatibility before each release'],
    ['A field is there but empty for some users', 'Their app is old. Count which versions are still in use before you rely on a field']])}
<p>The third line surprises many teams. Going back to the previous version is the usual rescue when something goes wrong. But after an hour in use, the new version has written an hour of new data. Rolling back is a case of forward compatibility: the old program must read data from the future. If you never tested that, you have no way back.</p>
<h3>The test that everybody forgets</h3>
<p>Teams test the new version with new data, and all tests are green. The errors sit between the versions. The remedy is cheap. Keep a few real messages of the last version as files in your tests, and let the new program read them. Then let the last version read messages of the new one. These two small tests catch most of what this lesson is about.</p>
<p>A common belief says that version numbers in the address, such as /v2/, make all of this unnecessary. They help at the edge of a system, where strangers call you. They do not help with rows in a table or with two servers in the middle of an update. There, compatible changes are the only way.</p>
<p>So the sentence to keep is this one: during an update and for as long as the data lives, each writer must fit each reader, and defaults are what makes them fit.</p>
''', kw=['backward compatibility', 'forward compatibility', 'full compatibility', 'rolling update', 'version skew', 'rollback', 'default', 'schema evolution'])

K.lesson('registry', 'A registry for schemas', f'''
<h3>The office that keeps the forms</h3>
<p>In a large town every department has forms, and citizens fill them in at many counters. In one room sits an archivist. When a department designs a new form, she compares it with the last one. If the new form asks for something that old applications do not contain, and gives no hint what to do then, she sends it back. If it is fine, she stamps it with a number. From then on every application carries only this number in its corner. Whoever finds an application, ten years later, goes to her and asks for form 4711.</p>
<p>The archivist is a schema registry, a small service that stores all versions of the schemas. The stamp is the schema id. Sending a form back is a compatibility check. The difference from a real office is the queue at the counter. There is none, because a schema with a certain number never changes, so every program asks only once and then remembers the answer.</p>
<h3>What goes wrong without it</h3>
<p>Ten teams write into a stream of messages, and thirty programs read from it. In spring the shipping team removes a field that it no longer needs. It asks around, and nobody seems to use it. On Monday the monthly report is empty, because a program of the finance team used the field, once a month, and nobody had thought of it. The writers cannot know all their readers. That is the very reason why streams are popular, and it is their danger as well.</p>
<p>A wiki page with rules does not prevent this. What helps is a door that does not open. If a change breaks the rules, it must fail before the first message has been sent, best of all in the test run of the team that makes the change.</p>
<h3>How a message finds its schema</h3>
<p>The writer sends its schema to the registry and receives a number. If the schema is already known, it gets the same number as before. The writer puts this number in front of each message. The best known registry, from the company Confluent, uses five bytes for it: one marker byte with the value 0, then the number in four bytes. A reader takes the number, asks the registry for the schema, keeps it in memory and decodes the message. Now it knows the schema of the writer, and this answers the open question from the lesson on Avro.</p>
<p>Let us build one. The next program starts a real small server that stores schemas, checks each new one against the last one, and gives out numbers. Then it registers three versions and sends one message.</p>
{real('registry', REGISTRY, {14: 'The rule for backward compatibility: a new field needs a default, or a new reader cannot read old data.', 30: 'Status 409 means conflict. The schema is not stored.', 31: 'The number is the place in the list. It never changes.', 57: 'Version 1, then a careless change, then the same change with a default.', 62: 'Four bytes, the largest part first.', 64: 'The reader takes the first five bytes apart and asks for this number.'}, why='It starts a real HTTP server on your machine.', needs=('http',))}
<p>Version 1 received the number 0. The careless change was refused with status 409 and a sentence that names the field, so the programmer knows at once what to do. With a default, the same change was accepted and got the number 1. Then you see the message: 00 is the marker, 00 00 00 01 is the number of the schema, and after it follow the values in the way of Avro. The reader found the number and learned from the registry that the fields are id, item and city.</p>
<p>If you run the program and remove item from the third version, it is accepted. Our rule looks only in one direction, from new readers to old data. An old reader would miss the field. Which directions are checked is a decision, and the real products let you choose it.</p>
<h3>Choosing the rule</h3>
{table(['Mode', 'What it promises', 'You may', 'Update first'], [
    ['BACKWARD', 'New readers can read data of the last version', 'Remove fields, add fields with a default', 'Readers'],
    ['FORWARD', 'Readers of the last version can read new data', 'Add fields, remove fields with a default', 'Writers'],
    ['FULL', 'Both', 'Add and remove fields with a default', 'Any order'],
    ['NONE', 'Nothing', 'Everything', 'You have to know it yourself']])}
<p>In Confluent's registry BACKWARD is the default. It suits streams, because a reader is often started again from the beginning and then meets old messages. When you do not know your readers, or cannot tell them when to update, choose FULL. It costs only the habit of giving every field a default.</p>
<p>There is a trap in the word last. The default mode compares a new schema only with the version directly before it. Suppose version 1 has no city, version 2 adds the city with a default, and version 3 removes the default. Each step passes the check. But a reader with version 3 cannot read messages of version 1. If your stream keeps data for a long time, use the modes with the ending TRANSITIVE, which compare with all earlier versions.</p>
<h3>What if the registry is down</h3>
<p>You have put a new service in the middle of everything, so ask at once what happens when it fails. Programs that are running keep going, because they have their schemas in memory. A program that starts afresh, or that meets a new number, has to wait. So the registry is asked rarely but must be reachable when you deploy or when a server restarts, which is just what happens during a disturbance. Run it with more than one copy, and back up its contents. If the schemas are lost, the messages are only noise.</p>
{field('running with a registry', [
    ['A release is refused by the registry', 'This is the good case. Add a default or split the change into two'],
    ['Schemas appear that nobody knows', 'Programs are allowed to register by themselves. Register from the build pipeline and forbid it in production'],
    ['A reader fails with an unknown magic byte', 'Somebody writes into the topic without the five bytes in front, or with another format'],
    ['Somebody switched the mode to NONE for one afternoon', 'Find out which versions came in during that time, and test your readers against them']])}
<h3>Do you need one</h3>
<p>Two services that belong to the same team and lie in the same repository do not need a registry. A folder with the schema files and a check in the pipeline that compares them with the previous version does the same job for less. The registry pays off when many teams share streams, when data is kept for a long time, and when the writers do not know their readers.</p>
<p>It is a misunderstanding that a registry protects the quality of the data. It checks the shape. A price of minus 40,000 passes every check. For values you need rules of another kind, and somebody who owns the data. The chapters on moving data take this up under the name data contracts.</p>
<p>In the end a registry does two plain things. It lets a message of a few bytes carry its whole schema as a number, and it says no before the damage is done.</p>
''', kw=['schema registry', 'schema id', 'magic byte', 'BACKWARD', 'FORWARD', 'FULL', 'TRANSITIVE', 'Confluent', 'Kafka', 'data contract'])

K.lesson('skew', 'Living with two versions', f'''
<h3>Rebuilding a bridge while the cars drive</h3>
<p>A town has one bridge, and it has to be replaced. Nobody closes the road for a year. The engineers build a second bridge next to the old one. For a while both are open. When the new one has proved itself, the traffic is moved over lane by lane. Only when the last car has left the old bridge do the machines come to take it down. At each moment there is a way across, and until the last step there is a way back.</p>
<p>The old bridge is the present shape of your data and the new bridge is the shape that you want. The lanes are your servers. Building beside the old one is called expand, and taking it down is contract. The time between the two is the time of version skew. One thing is harder with data than with bridges. Two bridges carry different cars. Two columns must carry the same values, and something has to keep them equal.</p>
<h3>The change that takes one millisecond</h3>
<p>The table person has a column name, and it should be called full_name. One command does it, and the database is ready almost at once. On your own computer you change the program, rename the column, and everything works. In production there are twenty servers. At the moment of the rename all of them still run the old program. Each of their requests asks for name, and each one fails. If you first deploy the new program, it asks for full_name, which does not exist yet. There is no order that works, for the same reason as in the lesson on compatibility. A database table is a message too, sent from an older version of your program to a newer one.</p>
<h3>The five steps</h3>
{steps('Expand and contract', [
    '<b>Expand.</b> Add the new column. It is empty and may be empty. The old program does not notice it.',
    '<b>Write both.</b> Every new value goes into both columns, through the program or through a trigger.',
    '<b>Copy.</b> Fill the new column for the old rows, in small portions, so that no lock stands for long.',
    '<b>Switch.</b> Roll out the program that reads the new column, server by server. Going back is still possible.',
    '<b>Contract.</b> When no old program is left, and after some quiet days, remove the old column.'])}
<p>In the animation you can carry out these steps or leave one out. Take all of them first. Then forget the copy, and pay attention to how quiet the mistake is.</p>
{viz('sdexpand')}
<p>The rename in one step was loud. The old program got errors, and somebody would have been woken by an alarm. The forgotten copy was silent. The new program showed a list in which names were missing, and there was no error anywhere. When the old column was removed, the names were gone for good. So the most important step is one that is not in the list above: before you contract, count the rows in which the two columns differ. The number must be zero.</p>
<h3>On a real server</h3>
<p>The next program plays both versions against a real Postgres. The old program knows only name and the new one only full_name. First the column is renamed in one step, then the pattern is used.</p>
{pg('rollout', ROLLOUT, {9: 'Stores a person and returns the list, as the old version does.', 30: 'One command, one millisecond, and one broken program.', 36: 'A new column without a value does not rewrite the table.', 40: 'coalesce takes the first value that is not null. Whichever column is empty gets the value of the other.', 46: 'The rows from before the trigger.', 50: 'The last step, and the only one that cannot be taken back.'}, why='It needs a database in which it may create tables and a trigger.')}
<p>In the first block, the old program got the message that the column does not exist, while the new one worked. In the second block, both programs took turns, and each of them saw all the names, also those that the other one had written. Only then was the old column removed, and the new program went on without a break.</p>
<p>The trigger in this program is short because it handles only new rows. If names can also be changed, it must handle UPDATE as well and decide which of the two columns was changed. Many teams therefore write both columns in the program itself. That needs one more release, and it is easier to follow. In a table with 100 million rows, the copy must also be cut into portions of a few thousand rows. One huge UPDATE would hold its locks for a long time and write a mountain of log, as you know from the last chapter.</p>
<h3>Documents have no ALTER TABLE</h3>
<p>If you store documents, nobody forces you to change the old ones. You could have documents of seven generations in one collection. Then every reader has to understand all seven. Two habits keep this in order. Write a number with the version of the shape into every document. And translate an old document into the newest shape when it is read, in one single place in the program, so that all the rest knows only the newest shape. A quiet job in the background can then rewrite the old ones, and one day the translation can be removed.</p>
<h3>Flags are part of the agreement</h3>
<p>A flag is a switch in the data or in a setting that says which behaviour is wanted. It is an agreement between versions, exactly like a field. The most expensive story about version skew is the story of a flag that was used a second time.</p>
{story('Knight Capital', '1 August 2012', '<p>Knight Capital bought and sold shares in the American stock market for its customers. On this day a new programme of the stock exchange began, and Knight had prepared new code for it. The new code used a flag that had once switched on an old function called Power Peg. That function had not been used since 2003, but its code was still on the servers. In the days before, the new code was copied to the servers step by step. A technician missed one of eight. There was no second person who checked it. On the morning of 1 August, orders with the flag arrived. Seven servers did the new thing. The eighth still had the old meaning of the flag and started Power Peg. While processing 212 orders of customers, it sent more than 4 million orders into the market in about 45 minutes. The loss was more than 460 million dollars.</p>', 'https://www.sec.gov/news/press-release/2013-222')}
<p>You can find each lesson of this chapter in it. A flag was used again with a new meaning, just like a field number that was used twice. Old and new versions ran at the same time, and nobody knew it. The dead code had never been contracted away. Any one of three small habits would have been enough: a new name for a new meaning, a check that all servers run the same version, and removing what is not used any more.</p>
<h3>How to see skew before it hurts</h3>
<p>Let every program report its version, in its logs and at an address that your monitoring asks. Then a chart shows how many servers run which version, and a server that was forgotten is visible as a thin line that does not go away. Let readers count the messages that they could not decode, by schema number. And keep a list of the steps that have been begun but not contracted. Half finished migrations are like scaffolding that nobody takes down. They cost a little every day, and one day somebody runs into them.</p>
{field('before you press the button', [
    ['A column is to be renamed or its type changed', 'Expand, write both, copy, switch, contract. Never in one step'],
    ['A new column is needed', 'Allow it to be empty or give it a constant default. Postgres then adds it without rewriting the table'],
    ['The new version must be taken back', 'Possible until the contract step. After it you need a backup'],
    ['A flag or a number is free again', 'It is not. Take a new one']])}
<h3>When all this is too much</h3>
<p>A small internal tool with twelve users can be switched off for five minutes on a Sunday. Then a rename in one step is the right way, and five steps would be a waste. The pattern has a price: more releases, a time in which two truths exist, and the discipline to finish. Use it when the system may not stop, when several versions run at once, or when the data belongs to several teams.</p>
<p>One mistaken idea remains, that these are problems of deployment and that a better tool would solve them. A tool can make the time of skew shorter. It cannot make it zero, since no two machines change at the same instant, and stored data does not change at all by itself. Therefore the last sentence of this chapter is also a sentence about design. Every shape of data that leaves your process will be read by a version that you have not written yet, so leave it room.</p>
{ladder(
    '<p>If you send a letter to somebody who learned to read at another time, use words that both of you know, and add new words only when nobody depends on them.</p>',
    '<p>JSON sends names and is easy to read. Protocol Buffers send the numbers of the fields. Avro sends only values and needs the schema of the writer. New fields get defaults, so that old and new programs understand each other.</p>',
    '<p>Check backward and forward compatibility in the pipeline, use a registry when streams are shared, and change databases by expand and contract. Test with real messages of the last version, also for the way back.</p>',
    '<p>Compatibility is a relation between all versions that can meet, across queues, storage and clients. Transitive checks are needed as soon as data outlives one version, and meaning has to be kept stable by people, because tools check only the shape.</p>')}
{grow('Take a JSON answer of an app you like and find a number that should have been text.', 'Add a test to your project that reads messages of the last release with the new code, and the other way round.', 'Write the plan for splitting one heavily used column into two, with a check and a way back for every step.')}
{setup('Tools for this chapter', [
    ('Nothing for the first programs', 'JSON, the small Protocol Buffers and the small Avro use only plain Python.'),
    ('Postgres', '<code>brew install postgresql@16</code> on macOS, <code>sudo apt install postgresql</code> on Debian, Ubuntu or Ubuntu in WSL. Then <code>pip install "psycopg[binary]"</code> in a virtual environment.'),
    ('The real formats, if you like', '<code>pip install grpcio-tools</code> brings the compiler protoc, and <code>pip install fastavro</code> reads and writes Avro.')])}
{lab('Read your own bytes with a stranger', 'Install grpcio-tools and fastavro. Write the message Order of this chapter in a .proto file, make the Python class from it, and check that your hand made encoder and the real library give the same bytes for the same values. Do the same with fastavro and the small Avro program. Then make version 2 of each schema, write messages with both versions, and fill in a table with four columns: which version wrote, which version read, what came out, and what you had expected. Add one line with a reused field number, and one with a wrong schema of the writer.')}
''', kw=['version skew', 'expand and contract', 'migration', 'rolling update', 'dual write', 'backfill', 'feature flag', 'Knight Capital', 'trigger', 'rename column'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>JSON</b>: readable, everywhere, with names in each object. Large ids and money are safer as text or as whole cents.',
    '<b>Protocol Buffers</b>: a tag with the number of the field before each value. Numbers are never used twice, unknown fields can be kept.',
    '<b>Avro</b>: only values. The reader needs the schema of the writer, matches names and uses defaults.',
    '<b>Compatibility</b>: backward means that new programs read old data, forward means that old programs read new data. A default gives you both.',
    '<b>Registry</b>: a number in each message, and a check that refuses bad changes before they do harm.',
    '<b>Version skew</b>: expand, write both, copy, switch, contract. Never give an old name or flag a new meaning.'],
    'Next: Replication, how the same data is kept on several machines and what happens when they do not agree.')}
{files('Two tasks: varints in both directions, and a check that finds the changes that break a reader.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does encoding do?', ['It hides data from strangers', 'It turns data in memory into bytes that can be stored or sent', 'It makes a program faster', 'It checks the values'], 1, 'The boxes for the lorry.', 'Objects with their addresses make sense only inside one process, so they are packed into a row of bytes. Hiding data is encryption, which is something else.')
K.quiz('e', 'Why should an id of 64 bits be sent as text in JSON?', ['Text is shorter', 'Many programs read numbers as floating point values and lose digits above 2<sup>53</sup>', 'JSON does not allow large numbers', 'Text is sorted faster'], 1, 'What does a browser do with a number.', 'JSON itself allows any number of digits, and this is what makes the trap so quiet: the text is right, and the reader rounds it. Nobody calculates with an id, so nothing is lost by sending it as text.')
K.quiz('e', 'What does backward compatible mean?', ['New programs can read old data', 'Old programs can read new data', 'The program can be taken back', 'Nothing may ever change'], 0, 'The new version looks back.', 'The second answer is forward compatibility. Taking a release back, interestingly, needs this second kind, because the old program then meets data that the new one has written.')
K.quiz('m', 'Which change is safe in the binary form of Protocol Buffers?', ['Giving a field a new number', 'Renaming a field', 'Using the number of a removed field for something else', 'Turning a text into a number'], 1, 'What is sent, and what is not.', 'The name never appears in the bytes. A new number means a different field, and a reused number lets old data appear in the wrong place, as in the example with the telephone number.')
K.quiz('m', "An Avro reader gets a wrong schema of the writer. What is the worst that can happen?", ['An error at once', 'It reads values that look like data and are wrong', 'The file is changed', 'It waits for ever'], 1, 'Nothing in the bytes says which field it is.', 'The bytes are cut in the wrong places and still give numbers and letters. An error at once would be the lucky case.')
K.quiz('m', 'You add a field without a default to messages in a queue. Who must be updated first?', ['The readers', 'The writers, and old messages must be used up before the readers follow', 'It does not matter', 'Both at the same second'], 1, 'What does a new reader do with a message that lacks the field.', 'Old readers pass over the new field, so the writers may go ahead. New readers cannot live without it, so no old message may be left. With a default the order would not matter.')
K.quiz('m', 'What do the four bytes after the marker byte contain in the format of the Confluent registry?', ['The length of the message', 'The number of the schema', 'The time', 'A checksum'], 1, 'The stamp in the corner of the form.', 'The reader asks the registry for this number and learns how the writer has written. The schema itself would often be larger than the message.')
K.quiz('m', 'Why is a rename neither backward nor forward compatible when fields are matched by name?', ['Names are too long', 'It is a removal and an addition at the same time', 'The registry forbids it', 'Because of the order of the fields'], 1, 'See it with the eyes of each side.', 'The old reader misses the old name, and the new reader misses the new name in old data. A registry refuses it for this reason, but the refusal is not the cause.')
K.quiz('h', 'A service in the middle reads messages, turns them into JSON, changes one field and writes them in Protocol Buffers again. New fields vanish at the end. Why?', ['JSON is too slow', 'The service does not know the new fields, and they are lost on the way through JSON', 'The field numbers are too large', 'The queue drops them'], 1, 'Unknown fields are kept only in the binary form.', 'The service would have carried the unknown bytes along if it had stayed with the binary message. JSON has names only for fields that the program knows.')
K.quiz('h', 'The registry mode is BACKWARD, without TRANSITIVE. Version 2 added city with a default, version 3 removes the default. What may go wrong?', ['Nothing, every version was accepted', 'A reader with version 3 cannot read messages of version 1', 'Version 2 cannot be read any more', 'Version 3 is refused'], 1, 'Each version is compared only with the one before.', 'Version 3 can read version 2, where city is always there. Version 1 has no city, and now there is no default either. Accepted step by step does not mean that all versions fit together.')
K.quiz('h', 'A column was renamed by expand and contract. When may the old column be removed?', ['Right after the copy', 'When no running program uses it and a count shows no difference between the columns', 'After the first server has been updated', 'Never'], 1, 'It is the only step without a way back.', 'After the copy, old programs still write and read the old column. The count finds the silent mistake of missing values. Never removing it leaves scaffolding behind, and this costs every day.')
K.quiz('x', 'A release adds the status value refunded to a field of type text. All checks of the schema are green, and old servers then ship refunded orders. What was missed?', ['The field needed a default', 'The shape is compatible, but the meaning is not. Old programs do not know the new value', 'Text fields must not change', 'The registry was down'], 1, 'Tools check the form and not the sense.', 'The old code treats everything that is not open as ready for shipping. The readers must first learn the new value, and only then may a writer send it. A default would not help, since the field was never missing.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'How many bytes does a varint need for the value 300?', '2', 'Seven bits fit into one byte.', ['One byte reaches up to 127.', 'Two bytes have 14 bits and reach up to 16,383.', eq('300 needs 2 bytes')], check=2)
K.calc('e', 'A message takes 46 bytes as JSON and 12 bytes in binary form. 5,000 messages per second are sent. How many bytes per second are saved?', '170000', 'The difference for one message first.', ['46 − 12 = 34 bytes for each message.', '34 × 5,000.', eq('170,000 bytes per second')], check=170000)
K.calc('m', 'In Protocol Buffers a tag is field number × 8 + kind. A text has kind 2. What is the tag of a text in field 4, as a decimal number?', '34', 'Multiply, then add.', ['4 × 8 = 32.', '32 + 2.', eq('34, or 22 in hexadecimal')], check=34)
K.calc('m', 'Avro stores a whole number n that is not negative as 2 × n, and a negative one as 2 × |n| − 1. Which number is stored for −3?', '5', 'Use the second rule.', ['|−3| = 3.', '2 × 3 − 1.', eq('5')], check=5)
K.calc('m', 'A table has 60 million rows. The copy step handles portions of 5,000 rows, and each takes 0.1 seconds with its pause. How many minutes does it take?', '20', 'Number of portions first.', ['60,000,000 ÷ 5,000 = 12,000 portions.', '12,000 × 0.1 = 1,200 seconds.', eq('1,200 ÷ 60 = 20 minutes')], check=20)
K.calc('h', '4 writers and 5 readers are updated one by one, all readers first. The change is only forward compatible. How many pairs are broken right after the last reader has been updated?', '20', 'Who is old and who is new at this moment.', ['All 5 readers are new, all 4 writers are old.', 'A new reader cannot read an old writer.', eq('4 × 5 = 20 pairs, all of them')], check=20)
K.calc('h', 'A file has 200 million rows with 30 fields. The numbers of all fields are below 16, and every field is present. How many gigabytes of tags does Protocol Buffers write? Use 1 GB = 1,000,000,000 bytes.', '6', 'One byte for each tag.', ['30 tags of 1 byte = 30 bytes in each row.', '30 × 200,000,000 = 6,000,000,000 bytes.', eq('6 GB')], check=6)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('varints', 'm', 'Varints in both directions',
         '<p>Write <code>encode(numbers)</code>, which turns a list of whole numbers from 0 on into one <code>bytes</code> object, each number as a varint: seven bits in each byte, lowest group first, top bit 1 if more bytes follow. Then write <code>decode(data)</code>, which returns the list again. If the data ends in the middle of a number, raise a <code>ValueError</code>. The function <code>safe</code> is given and is used by the tests.</p>',
         '''
def encode(numbers):
    # your code here
    return b""


def decode(data):
    # your code here
    return []


def safe(data):
    try:
        return decode(data)
    except ValueError:
        return "broken"
''', [('encode([150]).hex()', '9601'), ('encode([0, 127, 128]).hex()', '007f8001'), ('decode(encode([5, 300, 2_000_000, 0]))', [5, 300, 2000000, 0]), ('safe(b"\\x96")', 'broken'), ('decode(b"")', [])],
         '''
def encode(numbers):
    out = bytearray()
    for n in numbers:
        while n > 127:
            out.append(n & 127 | 128)
            n >>= 7
        out.append(n)
    return bytes(out)


def decode(data):
    numbers, n, shift = [], 0, 0
    for byte in data:
        n |= (byte & 127) << shift
        if byte > 127:
            shift += 7
        else:
            numbers.append(n)
            n = shift = 0
    if shift:
        raise ValueError("the data ends inside a number")
    return numbers


def safe(data):
    try:
        return decode(data)
    except ValueError:
        return "broken"
''', 'n & 127 gives the lowest seven bits, n >> 7 removes them.', '<p>The fourth test cuts a number in the middle, as a broken connection does. After the last byte the top bit has promised more, and nothing came. A decoder that gives back 22 here would hide the damage. Real libraries also limit the length to ten bytes, so that hostile data with endless top bits cannot keep a server busy.</p>')
K.assign('evolve', 'm', 'Find the changes that break a reader',
         '<p>A schema is a dictionary from field name to a dictionary with <code>type</code> and, if there is one, <code>default</code>. Write <code>breaks(writer, reader)</code>, which returns the sorted list of field names on which the reader fails: fields of the reader that the writer does not have and that have no default, and fields with a different type. A default of <code>None</code> counts as a default. Then write <code>mode(old, new)</code>, which returns <code>"FULL"</code>, <code>"BACKWARD"</code>, <code>"FORWARD"</code> or <code>"NONE"</code>.</p>',
         '''
def breaks(writer, reader):
    # your code here
    return []


def mode(old, new):
    # your code here
    return "NONE"
''', [('breaks({"id": {"type": "int"}}, {"id": {"type": "int"}, "city": {"type": "string"}, "age": {"type": "int"}})', ['age', 'city']), ('breaks({"id": {"type": "int"}}, {"id": {"type": "string"}, "city": {"type": "string", "default": None}})', ['id']), ('mode({"id": {"type": "int"}}, {"id": {"type": "int"}, "city": {"type": "string", "default": ""}})', 'FULL'), ('mode({"id": {"type": "int"}, "mail": {"type": "string"}}, {"id": {"type": "int"}})', 'BACKWARD'), ('mode({"id": {"type": "int"}}, {"id": {"type": "int"}, "mail": {"type": "string"}})', 'FORWARD'), ('mode({"name": {"type": "string"}}, {"full_name": {"type": "string"}})', 'NONE')],
         '''
def breaks(writer, reader):
    bad = []
    for name, field in reader.items():
        if name not in writer:
            if "default" not in field:
                bad.append(name)
        elif writer[name]["type"] != field["type"]:
            bad.append(name)
    return sorted(bad)


def mode(old, new):
    backward = not breaks(old, new)
    forward = not breaks(new, old)
    if backward and forward:
        return "FULL"
    if backward:
        return "BACKWARD"
    return "FORWARD" if forward else "NONE"
''', 'Backward: the old one writes and the new one reads. Forward: the other way round.', '<p>The second test has a default of None. Whoever writes <code>if not field.get("default")</code> treats it as missing, and the same mistake hits 0 and the empty text. Ask whether the key is there, not whether its value is true. A real registry also knows that some types can be widened, such as int to long.</p>')

K.must('Encoding', 'Objects become bytes, and bytes mean nothing without an agreement. Send large ids as text and money as whole cents.')
K.must('Field numbers', 'Protocol Buffers send the number of a field. Never change it and never use it twice.')
K.must('Two schemas', 'Avro reads with the schema of the writer and answers in the schema of the reader. Defaults fill the gaps.')
K.must('Backward and forward', 'New reads old, old reads new. Rolling updates and rollbacks need both, and defaults give both.')
K.must('Expand and contract', 'Add, write both, copy, switch, remove. Count the differences before the last step.')

T = K.topic(
    slug='sd-encoding', topic='sd-encoding', step=(1, 'How data is kept', 'sd-d1', 'Databases from the first table on: keys, joins, indexes and transactions, the different shapes of data, how engines store it and how it is written as bytes.', 'Beginner'),
    title='Encoding and schema evolution', short='Encoding', badge='3.4', minutes=125,
    lead='How data becomes bytes, and how programs of different ages keep understanding each other. You write Protocol Buffers and Avro by hand, build a small schema registry, and rename a column on a real Postgres while an old and a new program are using it.',
    desc='encoding, serialization, JSON, 2^53, Protocol Buffers, varint, field number, Avro, schema resolution, backward compatibility, forward compatibility, schema registry, rolling update, version skew, expand and contract, migration, feature flag, Knight Capital',
    summary='JSON, Protocol Buffers and Avro down to the single byte, and the rules that let old and new versions run side by side.',
    keywords=['encoding', 'Protocol Buffers', 'Avro', 'JSON', 'schema registry', 'compatibility', 'schema evolution'],
    recap='<p>Give every new field a default, never use a name or a number twice, and change shapes in small steps that fit both sides.</p>',
    added='2026-12-25')
