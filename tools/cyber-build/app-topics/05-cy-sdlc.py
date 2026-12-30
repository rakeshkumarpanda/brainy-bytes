# Application Security 2.2: secure development. Checked against Microsoft SDL and the STRIDE per element table,
# Kohnfelder and Garg, The Threats to Our Products (1999), Schneier, Attack Trees (Dr. Dobb's Journal, 1999), Shostack,
# Threat Modeling: Designing for Security (2014) and the Threat Modeling Manifesto, NIST SP 800-218 SSDF (2022), OWASP
# SAMM and ASVS, SLSA, the Bandit rule list, AFL and libFuzzer documentation, OSS-Fuzz, and public reports on the
# SolarWinds (2020) and Uber (2016) incidents.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-sdlc')
K = Kit()

K.code('stride', r'''
# STRIDE per element: list the threats that apply to each part of a data flow diagram
STRIDE = {
    "S": "Spoofing (pretending to be someone else)       -> authentication",
    "T": "Tampering (changing data or code)              -> integrity",
    "R": "Repudiation (denying an action)                -> logging, non repudiation",
    "I": "Information disclosure (leaking data)          -> confidentiality",
    "D": "Denial of service (making it unavailable)      -> availability",
    "E": "Elevation of privilege (gaining more rights)   -> authorisation",
}
APPLIES = {                      # Microsoft's STRIDE per element table
    "external entity": "SR",
    "process": "STRIDE",
    "data store": "TRID",        # R applies when the store holds logs
    "data flow": "TID",
}
diagram = [
    ("Customer (browser)", "external entity"),
    ("Web app", "process"),
    ("Orders database", "data store"),
    ("Browser -> web app (HTTPS)", "data flow"),
    ("Web app -> payment provider", "data flow"),
]
total = 0
for name, kind in diagram:
    letters = APPLIES[kind]
    total += len(letters)
    print(f"{name} [{kind}]: {letters}")
    for letter in letters:
        print("    " + STRIDE[letter])
print(f"\n{total} threats to think through for {len(diagram)} elements")
''', long=True)

K.code('attack_tree', r'''
# An attack tree (Schneier, 1999): the goal at the root, ways to reach it below.
# OR node: the attacker picks the cheapest child. AND node: the attacker needs every child.
tree = ("OR", "Read customer database", [
    ("AND", "Use a stolen admin password", [
        ("LEAF", "Phish an admin", 2000, 0.3),
        ("LEAF", "Bypass MFA (push fatigue)", 1000, 0.2),
    ]),
    ("LEAF", "SQL injection in the search page", 500, 0.1),
    ("AND", "Steal a backup", [
        ("LEAF", "Find the backup bucket name", 100, 0.5),
        ("LEAF", "Bucket left public", 0, 0.05),
    ]),
])

def evaluate(node, depth=0, show=True, fixed=()):
    kind, name = node[0], node[1]
    if kind == "LEAF":
        cost, p = (float("inf"), 0.0) if name in fixed else (node[2], node[3])
    else:
        results = [evaluate(child, depth + 1, show, fixed) for child in node[2]]
        if kind == "OR":
            cost = min(c for c, _ in results)               # cheapest way
            q = 1.0
            for _, pc in results:
                q *= 1 - pc
            p = 1 - q                                       # at least one way works (independent)
        else:
            cost = sum(c for c, _ in results)               # must pay for every step
            p = 1.0
            for _, pc in results:
                p *= pc                                     # every step must work
    if show:                                                # children print before their parent
        print(f"{'    ' * depth}{kind:4} {name:36} cost {cost:5}  P(success) {p:.4f}")
    return cost, p

cost, p = evaluate(tree)
print("\nWhat if we fix leaves? (a fixed leaf costs infinity and never succeeds)")
for fix in [("SQL injection in the search page",), ("Bucket left public",),
            ("SQL injection in the search page", "Bucket left public")]:
    c, pr = evaluate(tree, show=False, fixed=fix)
    print(f"   fix {' + '.join(fix):55} cheapest attack {c:5}  P(success) {pr:.4f}")
''', long=True)

K.code('sast_scan', r'''
# A tiny static analyser (in the spirit of Bandit or Semgrep): walk the syntax tree of Python code
# and flag dangerous calls. The code being scanned is only parsed, never run.
import ast

SOURCE = """
import pickle, subprocess, sqlite3
DB_PASSWORD = "hunter2"

def search(db, term):
    return db.execute(f"SELECT * FROM items WHERE name = '{term}'")

def ping(host):
    subprocess.run("ping -c 1 " + host, shell=True)

def load(blob):
    return pickle.loads(blob)

def calc(expr):
    return eval(expr)

def safe_search(db, term):
    return db.execute("SELECT * FROM items WHERE name = ?", (term,))
"""

class Scanner(ast.NodeVisitor):
    def __init__(self):
        self.findings = []

    def add(self, node, rule, msg):
        self.findings.append((node.lineno, rule, msg))

    def visit_Call(self, node):
        name = ast.unparse(node.func)
        if name in ("eval", "exec"):
            self.add(node, "B307", f"{name}() runs any code it is given")
        if name in ("pickle.loads", "pickle.load"):
            self.add(node, "B301", "unpickling untrusted data can run code")
        if any(k.arg == "shell" and getattr(k.value, "value", False) is True for k in node.keywords):
            self.add(node, "B602", "subprocess with shell=True, injection risk")
        if name.endswith(".execute") and node.args and isinstance(node.args[0], (ast.JoinedStr, ast.BinOp)):
            self.add(node, "B608", "SQL built with an f-string or +, use ? placeholders")
        self.generic_visit(node)

    def visit_Assign(self, node):
        for t in node.targets:
            if isinstance(t, ast.Name) and "PASSWORD" in t.id.upper() and isinstance(node.value, ast.Constant):
                self.add(node, "B105", f"hard coded password in {t.id}")
        self.generic_visit(node)

s = Scanner()
s.visit(ast.parse(SOURCE))
for line, rule, msg in sorted(s.findings):
    print(f"line {line:2}  {rule}  {msg}")
print(f"{len(s.findings)} findings. safe_search on line 18 is not flagged, because it uses placeholders.")
''', long=True)

K.code('secret_scan', r'''
# Secret scanning: find keys and passwords committed to code, using known patterns plus entropy
import math, re
from collections import Counter

FILES = {
    "config.py": 'DEBUG = True\nAWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"\nREGION = "ap-south-1"\n',
    "deploy.sh": 'export API_TOKEN="q8Zr3VbN1xTt6YwP0kLm9sDf2GhJ4cXe"\necho "deploying build 4417"\n',
    "README.md": "Set your token in the environment. Example: TOKEN=changeme\n",
    "id_rsa": "-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjEAAAAA...\n",
}
PATTERNS = {
    "AWS access key id": r"\bAKIA[0-9A-Z]{16}\b",
    "private key file": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}

def entropy(s):
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())

for name, text in FILES.items():
    for label, pat in PATTERNS.items():
        for m in re.finditer(pat, text):
            print(f"{name:10} pattern  {label}: {m.group(0)[:24]}")
    for m in re.finditer(r'"([A-Za-z0-9+/=_-]{20,})"', text):     # long quoted strings
        h = entropy(m.group(1))
        if h > 4.0:
            print(f"{name:10} entropy  {h:.2f} bits per character in {m.group(1)[:12]}... looks like a random secret")
print("AKIAIOSFODNN7EXAMPLE is the documented example key from AWS, never a real one.")
print("Found a real secret? Revoke and rotate it first: deleting the commit does not remove it from clones.")
''', long=True)

K.code('fuzz', r'''
# Coverage guided fuzzing in miniature (the idea behind AFL and libFuzzer): mutate inputs, keep the ones
# that reach new code, and find a bug that random inputs almost never hit.
import random

def parse(data):
    """A toy parser for messages like b'MSG' + length + body. It has a hidden bug."""
    path = []
    if len(data) < 4:
        return path, None
    path.append("len>=4")
    if data[0:1] == b"M":
        path.append("M")
        if data[1:2] == b"S":
            path.append("MS")
            if data[2:3] == b"G":
                path.append("MSG")
                n = data[3]
                body = data[4:]
                if n > len(body):                       # the bug: trusts the length byte, like Heartbleed
                    return path, "CRASH: read past the end of the buffer"
    return path, None

def mutate(rng, data):
    d = bytearray(data)
    op = rng.randrange(3)
    if op == 0 and d:
        d[rng.randrange(len(d))] = rng.randrange(256)    # change a byte
    elif op == 1:
        d.insert(rng.randrange(len(d) + 1), rng.randrange(256))   # insert a byte
    elif d:
        del d[rng.randrange(len(d))]                     # delete a byte
    return bytes(d)

def fuzz(guided, budget=200000, seed=1):
    rng = random.Random(seed)
    corpus, seen = [b"AAAAAAAA"], set()
    for i in range(1, budget + 1):
        parent = rng.choice(corpus) if guided else b"AAAAAAAA"
        child = mutate(rng, parent)
        for _ in range(rng.randrange(4)):
            child = mutate(rng, child)
        path, crash = parse(child)
        if crash:
            return i, child, len(corpus)
        key = tuple(path)
        if guided and key not in seen:                   # new coverage: keep this input
            seen.add(key)
            corpus.append(child)
    return None, None, len(corpus)

for guided in (False, True):
    tries, crasher, size = fuzz(guided)
    name = "coverage guided" if guided else "blind random   "
    print(f"{name}: " + (f"crash after {tries:6} inputs, input {crasher!r}, corpus {size}" if tries else f"no crash in 200000 inputs"))
''', long=True)

K.lesson('idea', 'Building security in: the secure development life cycle', f'''
<h3>The chalk line on the floor</h3>
<p>Two families are building a house. The first one draws the walls on the floor with chalk before anything is built, puts a chair where the bed is to go, and notices: the socket would be behind the wardrobe. Somebody rubs out the line and draws it again. It takes one minute.</p>
<p>The second family notices it when the wallpaper is up. Now the wall has to be opened, an electrician comes, then a plasterer, then somebody for the wallpaper. It is the same socket and the same mistake. Only the point in time was different.</p>
<p>For decades software was built like the second house. First everything was finished, and then somebody came and tested whether it was secure. What they found was in the walls.</p>
{wwh('A <b>secure development life cycle</b> builds security activities into every stage of making software: requirements, design, coding, testing, release and maintenance.',
     'Design flaws are expensive or impossible to patch later, and many bugs can be caught automatically before release. Customers and regulators now expect proof of secure development.',
     'Model threats when designing, review and scan code as it is written, fuzz and test before release, protect the build and its dependencies, and feed every incident back into the process.')}
<p>In January 2002 the head of the largest software company in the world wrote a letter to all the employees. In it he said that from now on security would come before new functions. The work on the main product was stopped for weeks, and everybody went on a course. Out of this came a plan according to which there is something to do in every phase.</p>
{table(['Phase', 'Security activity', 'Tools and outputs'], [
    ['Requirements', 'Security and privacy requirements, abuse cases', 'ASVS level chosen, misuse stories'],
    ['Design', 'Threat modelling, attack trees, secure design review', 'Data flow diagrams, STRIDE lists, mitigations'],
    ['Code', 'Secure coding standards, peer review, static analysis, secret scanning', 'Semgrep, CodeQL, Bandit, gitleaks'],
    ['Build', 'Dependency scanning, signed and reproducible builds', 'SBOM, SCA tools, Sigstore, SLSA levels'],
    ['Test', 'Fuzzing, dynamic scanning, penetration tests', 'AFL++, libFuzzer, OWASP ZAP, reports'],
    ['Release and run', 'Hardening, monitoring, incident response, bug bounty', 'Runbooks, alerts, disclosure policy']])}
<h3>Six rows, six times chalk</h3>
<p>Read the table as the story of a house. What do we want? Where do the walls go? How do we lay the bricks? Where do the bricks come from? Does it hold? And who comes when the pipe bursts? In every row there is something you can do before the wallpaper goes up.</p>
{safe('The scanners here read code and text you give them, and the fuzzer attacks a toy parser in the same program. Only scan and fuzz software you own or are allowed to test.')}
{src('Bill Gates, Trustworthy Computing memo (15 January 2002), Microsoft Security Development Lifecycle and STRIDE per element guidance, Kohnfelder and Garg, The Threats to Our Products (Microsoft, 1999), Bruce Schneier, Attack Trees (Dr. Dobb’s Journal, December 1999), Adam Shostack, Threat Modeling: Designing for Security (2014), Threat Modeling Manifesto (2020), NIST SP 800-218 Secure Software Development Framework (2022), OWASP SAMM and ASVS, SLSA specification, Sigstore, Bandit documentation, Michal Zalewski, American Fuzzy Lop (2013), LLVM libFuzzer, Google OSS-Fuzz, CISA and Mandiant reports on SolarWinds (2020 and 2021), US FTC complaint on the Uber 2016 breach.')}
''', kw=['secure development life cycle', 'SDL', 'SSDLC', 'Trustworthy Computing', 'shift left', 'DevSecOps', 'NIST SSDF', 'SP 800-218', 'OWASP SAMM', 'OWASP ASVS', 'SLSA', 'abuse cases'])

K.lesson('threats', 'Threat modelling with STRIDE', f'''
<h3>The school fair on paper</h3>
<p>A school is planning a summer fair. A few days before, five people stand around a table with a plan of the grounds: the gate, the barbecue, the cash desk, the cake stall, the bouncy castle. They go from place to place and ask at each one: &ldquo;What could go wrong here?&rdquo; At the gate somebody could come in who does not belong here. At the cash desk something could be missing in the evening, and nobody knows how much was in it. At the bouncy castle there could be too many at once.</p>
<p>Nobody is pessimistic. In an hour they have found eighteen things, and for most of them a table in a different place or a second pair of eyes is enough.</p>
<p>This is threat modelling, and there is hardly more to it. You need a drawing, and you need questions.</p>
{viz('cystride')}
<h3>Six questions for every place</h3>
<p>So that you do not only think of what you already know, there is a list of six questions. In English their first letters make a word that you can remember: STRIDE. Can somebody pretend to be somebody else? Can somebody change something? Can somebody deny it afterwards? Can somebody read something that is none of their business? Can somebody bring it to a standstill? Can somebody be allowed to do more than they should?</p>
<p>Go through the seven steps in the animation. Not every question fits every place. An arrow, along which data travels, cannot deny anything. A person who comes from outside can only lie about who he is and deny things afterwards. The program in the middle gets all six.</p>
{run('stride')}
<h3>Eighteen for five</h3>
<p>A tiny shop with a customer, a program, a store and two arrows. It makes 18 questions. This sounds like a lot, and it is an hour&rsquo;s work. Look where the dashed line is in the drawing: this is the fence, the place where something comes from outside to inside. Begin there if you only have half an hour.</p>
{table(['Threat', 'Property broken', 'Example', 'Typical mitigation'], [
    ['Spoofing', 'Authentication', 'Logging in with a stolen password', 'MFA, strong session handling'],
    ['Tampering', 'Integrity', 'Changing a price in a request', 'Server side validation, signatures, TLS'],
    ['Repudiation', 'Non repudiation', 'Denying a transfer was made', 'Tamper evident audit logs, signed receipts'],
    ['Information disclosure', 'Confidentiality', 'Reading another user’s files', 'Access control, encryption'],
    ['Denial of service', 'Availability', 'Flooding the login API', 'Rate limits, quotas, autoscaling'],
    ['Elevation of privilege', 'Authorisation', 'A normal user reaching admin functions', 'Least privilege, checks on every request']])}
<h3>What to do with eighteen answers</h3>
<p>Not everything has to be solved. For each point somebody writes down one of four answers. We build something against it. We leave the thing out. Somebody else takes it over. Or: we know about it and live with it, signed with a name. The last answer is a perfectly honest one. The bad one is the fifth: nobody ever asked.</p>
{note('Threat models are living documents. Update the diagram when the design changes, and review it when an incident shows a threat you missed.')}
''', kw=['threat modelling', 'STRIDE', 'data flow diagram', 'trust boundary', 'STRIDE per element', 'Shostack four questions', 'Kohnfelder', 'Garg', 'PASTA', 'LINDDUN', 'DREAD', 'mitigate transfer avoid accept'])

K.lesson('trees', 'Attack trees: quantifying where to defend', f'''
<h3>The biscuit tin on top of the cupboard</h3>
<p>The biscuit tin is on top of the kitchen cupboard. How does a five year old get at it? She can fetch a chair and climb on to it and open the tin. She can wait until her big brother is there and promise him something. Or she asks Grandma.</p>
<p>Draw this as a tree. At the top there is the aim: biscuits. Below it three branches, and one of them is enough. The first branch has three parts, and all three are needed. The parents bought a tin with a child proof lid last week. The girl does not mind. She goes to Grandma.</p>
<p>This is an attack tree. At some forks it says &ldquo;or&rdquo;, at others &ldquo;and&rdquo;. And if you write at the bottom what each thing costs, you can calculate up to the top.</p>
{viz('cytree')}
<h3>The cheapest way wins</h3>
<p>At an &ldquo;and&rdquo; you add up, as everything is needed. At an &ldquo;or&rdquo; you take the smallest, because nobody chooses the more expensive way. In the animation the way through the password costs 3000, the one through the search page 500, and the forgotten backup 100. So at the top it says 100.</p>
<p>Now fund a defence. Choose &ldquo;fix the SQL injection&rdquo;. You have worked for a week, and at the top it still says 100. The new lid on the biscuit tin. Then choose the backup store: 500. Then both: 3000.</p>
{run('attack_tree')}
{fxs(fx('OR node', 'cost = min(children), P = 1 &minus; &Pi;(1 &minus; p<sub>i</sub>)', 'Any one child works. Probabilities combine as at least one success, if independent.', key=True),
     fx('AND node', 'cost = &Sigma; children, P = &Pi; p<sub>i</sub>', 'Every child is needed. Phish (0.3) and beat MFA (0.2): 0.06.', key=True),
     fx('Value of a defence', '&Delta; = root cost after &minus; root cost before', 'Locking the bucket: 500 &minus; 100 = 400. Fixing only the injection: 100 &minus; 100 = 0.'))}
<h3>The probability at the root</h3>
<p>Work out one node by hand. Falling for a false email 0.3, getting past the second step 0.2, both together 0.3 × 0.2 = 0.06. For the root you turn it round: that none of the three works is 0.94 × 0.9 × 0.975 = 0.8249. So at least one works with 17.5 percent.</p>
<p>The numbers at the bottom are estimates, and you may argue about them. That is not a mistake, it is the purpose. Two people who argue about whether something costs 500 or 5000 are talking about the right thing for the first time.</p>
''', kw=['attack tree', 'Schneier', 'OR node', 'AND node', 'cheapest attack path', 'security economics', 'weakest link', 'MITRE ATT&CK'])

K.lesson('sast', 'Static analysis and secret scanning', f'''
<h3>The spelling checker and the reader</h3>
<p>A spelling checker finds &ldquo;teh&rdquo; within a second, in a book with 600 pages. It does not find it if on page 40 the uncle dies and on page 90 he drinks coffee. For this you need a person who reads. Nobody would do without the spelling checker for that reason.</p>
<p>Programs that read code are spelling checkers. They do not run it. They take it apart as you did with sentences at school, into subject, verb and object, and look for patterns that are almost always a mistake.</p>
{run('sast_scan')}
<h3>Five findings and a silence</h3>
<p>Line 3: a password in the middle of the code. Line 6: a question to the database put together out of pieces, you know that one. Line 9: a text for the shell. Line 12: an unknown parcel is opened. Line 15: a text is carried out as a program.</p>
<p>The most important sentence comes after it: line 18 is not reported, since there the content is passed separately. A tool that complained there too would be wrong. After three wrong complaints people stop reading.</p>
{fxs(fx('Character entropy', 'H = &minus;&Sigma; p<sub>c</sub> log<sub>2</sub> p<sub>c</sub> bits per character', 'English words score around 2.5 to 3.5, random base64 keys around 5 to 6. Scanners flag long strings above a threshold such as 4.', key=True),
     fx('Alert quality', 'precision = true findings / all findings', 'A tool with 10 real issues in 40 alerts has precision 0.25, and developers start ignoring it. Tune rules to keep precision high.', key=True))}
{deep('Sources, sinks and taint', '<p>Taint analysis marks values from untrusted sources, such as request parameters, files and environment variables, as tainted. Taint flows through assignments and function calls. Passing a value through a sanitiser, such as an escaping function or a strict parser, removes the taint. A finding is reported when tainted data reaches a sink, such as a SQL execute call, a shell command, eval or an HTML template marked safe. This is how CodeQL and commercial tools find injection paths that cross many files.</p>')}
<h3>The key in the photo</h3>
<p>Somebody has moved into their first own flat and posts a photo: a beaming face, a hand, the new key. Out of a good photo you can make a copy of a key.</p>
<p>Something like this happens in code every day. Somebody quickly writes in the password to try something out, and saves it. Then it is in the history, for ever, even if they delete it in the next version. There are programs that do nothing all day but look for keys in public code. It takes them minutes.</p>
{run('secret_scan')}
<h3>Two ways of noticing a key</h3>
<p>The first way knows what keys of certain providers look like, just as you recognise the key to a bicycle lock. The second measures how random a long piece of text is. Words have about 3 bits per character, a diced key 5. In the middle line it was only the randomness that attracted attention.</p>
<p>Then comes the most important sentence of the lesson. If you find one: not delete it, change the lock. The photo has been seen.</p>
''', kw=['SAST', 'static analysis', 'syntax tree', 'Bandit', 'Semgrep', 'CodeQL', 'taint analysis', 'sources and sinks', 'Rice theorem', 'false positives', 'secret scanning', 'gitleaks', 'entropy', 'Uber breach 2016', 'key rotation'])

K.lesson('fuzzing', 'Fuzzing: millions of strange inputs', f'''
<h3>The toddler test</h3>
<p>A company tests a new remote control. Engineers press the buttons in the right order, everything works. Then they give it to an eighteen month old child. It presses four buttons at once, holds one of them down for two minutes, turns it round and hits it on the table. After a quarter of an hour the thing hangs.</p>
<p>The child had no plan. That is precisely why it found something that nobody had thought of. In 1988 a professor noticed during a thunderstorm that the noise on his telephone line made programs crash. He let his students feed programs with random characters. About a quarter of them fell over.</p>
{viz('cyfuzz')}
<h3>The lock with the click</h3>
<p>Pure chance soon reaches its limits. The program in the animation first checks whether an M is at the front, then an S, then a G. By chance you hit this once in 16.7 million attempts. Choose &ldquo;blind random&rdquo;, and after 200,000 there is nothing.</p>
<p>Now think of an old number lock on which you can feel a small click when a digit is right. You do not have to try out all the combinations any more. You find the first digit, leave it, look for the second. This is what &ldquo;coverage guided&rdquo; does. It looks whether an input got further into the program than any before it. If so, it is kept, and work continues from there.</p>
{run('fuzz')}
<p>After 362 inputs there was an M, after 13,113 the S, after 21,873 the G and with it the crash. And the crash is an old acquaintance: a number that claims more than there is. The copy shop with the 50 pages.</p>
{fxs(fx('Chance of passing k byte checks at random', 'p = 256<sup>&minus;k</sup>', 'Three exact bytes: 1 in 16777216. Coverage guidance turns this into three steps of about 1 in 256 each.', key=True),
     fx('Expected tries, blind', 'E = 1 / p', 'For k = 3: about 16.8 million inputs, before even counting the length check.'))}
{note('Fuzzing finds bugs, it does not prove their absence. Keep the crashing inputs as regression tests, so the bug never comes back.')}
<h3>Where it is worth it</h3>
<p>Everywhere where something from outside is taken apart: pictures, documents, messages, tables. If you have written such a thing, give it to the toddler for one night. In the morning there is either nothing, which is nice, or an input at which it crashes, and that one is a present. Put it with your tests, so that it never comes back.</p>
''', kw=['fuzzing', 'Barton Miller', 'coverage guided fuzzing', 'AFL', 'AFL++', 'libFuzzer', 'OSS-Fuzz', 'corpus', 'mutation', 'instrumentation', 'grammar based fuzzing', 'regression tests'])

K.lesson('supply', 'The build pipeline and software supply chain', f'''
<h3>The jar from the shelf</h3>
<p>You cook a meal for forty guests. The vegetables you wash yourself, the sauce comes out of a jar. You did not cook the sauce, you do not know who did, and you put it into every plate. If something is wrong with the jar, washing the vegetables helps nobody.</p>
<p>A modern program consists for the most part of jars. A few hundred parts from other people, which in turn contain other parts. On the evening of a release hardly anybody could say what all of them are.</p>
<h3>The day the seal was genuine</h3>
<p>In 2020 somebody got into the place where a well known manufacturer puts its program together. They added a piece there before the seal was put on. So the seal was genuine, the sender was genuine, and about 18,000 customers installed it, because they were careful and always installed updates straight away.</p>
<p>This was a shock for everybody who had learned &ldquo;check the seal&rdquo;. The seal says: this jar comes from us. It does not say that nobody was in our kitchen.</p>
{table(['Supply chain attack', 'Example', 'Defence'], [
    ['Build system compromise', 'SolarWinds Orion (2020)', 'Isolated, reproducible builds, SLSA provenance'],
    ['Malicious maintainer', 'xz utils (2024)', 'Review of releases, funding and support for maintainers'],
    ['Typosquatting package', 'Fake packages on PyPI and npm', 'Pin and verify dependencies, allow lists, registry scanning'],
    ['Compromised CI secret', 'Codecov bash uploader (2021)', 'Short lived tokens, secrets in vaults, script integrity checks'],
    ['Vulnerable dependency', 'Log4Shell (2021)', 'SBOM, SCA alerts, fast patching']])}
<h3>The kitchen gets a window</h3>
<p>Since then it has been about the kitchen itself. The parts that go in are written down, with their exact version and a fingerprint. The jar is filled in a room that is cleaned out before every use. A record goes along with it: put together at this time, from these sources, on this machine. And if two different kitchens produce exactly the same jar from the same recipe, then nobody has added anything.</p>
{steps('A DevSecOps pipeline for every commit', [
    'Pre commit: secret scanning and formatting hooks on the developer’s machine.',
    'Pull request: peer review, SAST (Semgrep, CodeQL), dependency scan, licence check.',
    'Build: pinned dependencies with hashes, isolated runner, SBOM generated, artefact signed.',
    'Test: unit and integration tests, fuzzing for parsers, dynamic scan of a test deployment.',
    'Deploy: verify signatures and provenance, infrastructure as code checks, least privilege credentials.',
    'Run: monitoring, alerts, and a path for vulnerability reports back into the backlog.'])}
<h3>Look at the first step</h3>
<p>It takes place on the machine of the person who is writing, before anybody else has seen it. This is where the key in the photo is caught. All the later steps cost more. Here is the chalk line again.</p>
''', kw=['software supply chain', 'SolarWinds', 'build system', 'typosquatting', 'dependency confusion', 'SBOM', 'SCA', 'pinning', 'hash verification', 'Sigstore', 'SLSA', 'provenance', 'DevSecOps pipeline', 'Codecov'])

K.lesson('versus', 'Security testing methods compared', f'''
<h3>A check-up at the doctor&rsquo;s</h3>
<p>With a check-up nobody asks whether the blood test is better than the conversation. The blood test finds things that nobody feels. The conversation finds things that are in no blood. If you run on the treadmill, something comes to light that is not to be seen when you are sitting down.</p>
{versus('Ways to find security bugs', ['', 'SAST', 'DAST', 'Fuzzing', 'SCA', 'Manual review and pentest'], [
    ['Looks at', 'Source code', 'Running app from outside', 'Running code with generated inputs', 'Dependencies and versions', 'Design, code and behaviour'],
    ['Finds well', 'Injection patterns, secrets, unsafe calls', 'Misconfiguration, missing headers, XSS', 'Memory bugs, parser crashes', 'Known CVEs in libraries', 'Logic and access control flaws'],
    ['Weakness', 'False positives, no runtime context', 'Shallow coverage', 'Needs harnesses, slow for complex states', 'Only known issues', 'Expensive, not continuous'],
    ['When', 'Every commit', 'Every deployment to test', 'Continuously', 'Every build', 'Before major releases']],
    'Automate SAST, SCA and secret scanning on every change, fuzz the parsers continuously, scan test deployments, and spend human time on design review and logic testing.')}
<p>In the row &ldquo;Weakness&rdquo; there is the reason why you need more than one. Let machines do what machines can do, for every change, without tiring. And keep the expensive hours of the people for what no machine sees: whether this person ought to be allowed to do this at all.</p>
''', kw=['comparison', 'SAST', 'DAST', 'IAST', 'SCA', 'fuzzing', 'penetration test', 'code review'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The master builder</h3>
<p>The apprentice makes the wall straight. The journeyman knows why it has to be exactly here. The master stands on the empty site, looks at the slope and says: &ldquo;When it rains hard, the water will come in there.&rdquo; Nothing has been built yet.</p>
{ladder(
    '<p>Know that good software teams plan for attacks, review each other’s code, and keep their tools and libraries up to date.</p>',
    '<p>The SDL phases, data flow diagrams and STRIDE, attack tree maths, SAST with syntax trees, secret scanning with entropy, coverage guided fuzzing, SBOMs and signed builds.</p>',
    '<p>Run threat modelling workshops, write Semgrep and CodeQL rules, build fuzzing harnesses, set up SLSA provenance and Sigstore signing, and measure the programme with OWASP SAMM.</p>',
    '<p>Sound and precise static analysis, symbolic and concolic execution (KLEE, angr), hybrid and ML guided fuzzing, reproducible builds, and formal verification of critical components.</p>')}
{grow('Explain why security belongs in every step of building software.',
      'Model threats and build simple scanners and fuzzers.',
      'Run a secure development programme with tuned automation.')}
<p>You can practise the third one tomorrow, with a sheet of paper. Take something that you know well, the sports club, the shop on the corner, and draw five boxes and the arrows between them. Then the six questions.</p>
''', kw=['beginner', 'expert', 'symbolic execution', 'KLEE', 'angr', 'reproducible builds'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the olive press near Kalamata</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the south of Greece a village has an oil press. In November everybody brings their olives, and for three weeks people quarrel about the order. Eleni, a baker&rsquo;s daughter who can program, is to build an app: reserve a time, enter the weight, see your oil in the tank.</p>
<p>She wants to start straight away. Stavros, who has looked after the press for thirty years, pours two coffees and says: &ldquo;First tell me how somebody could cheat.&rdquo; It is not meant technically at all. He just knows his people.</p>
<p>She draws five boxes. The grower, the app, the list, the scales, the tank. At each one Stavros has a story. Somebody comes in his cousin&rsquo;s name, as the cousin has the better slot. Somebody enters 400 kilos instead of 340. Somebody says afterwards that he never agreed to the price. Somebody wants to know how much his neighbour has harvested. Somebody reserves all the Saturdays. She counts along quietly: five of the six letters, and he has never heard the word STRIDE.</p>
<p>For the weight they draw a tree. Changing the number in the app: easy. Manipulating the scales: hard, everyone is standing around. Persuading the boy who types in the numbers: a bottle of wine. &ldquo;This one,&rdquo; says Stavros, and taps on the last branch. So the scales send the number themselves, and nobody types anything any more. Without the tree Eleni would have built a complicated encryption for the app.</p>
<p>Before the season she lets a program throw nonsense at the page for a night. In the morning it has found something: a weight of minus 50 kilos. It had been subtracted from the tank.</p>
<p>In the first week there is one argument. A grower says he had reserved Tuesday. Eleni looks it up: Wednesday, entered by him at 21:14. He grumbles. Stavros grins and says that this is worth the whole app.</p>
<h3>A wrong belief: &ldquo;First we get it finished, and then we make it secure&rdquo;</h3>
<p>It sounds like good order. But &ldquo;finished&rdquo; means that the walls are up. What you would have to change now is no longer a line in chalk. That the weight is typed in by hand was a decision on the first day. If Eleni had asked about it in December, she would have had to rebuild the scales, the app and the list.</p>
<p>And there is something else. After &ldquo;finished&rdquo; comes the next wish, and the next one. The day on which there is time for security is not in any calendar. One hour with a sheet of paper on the first day is.</p>
<h3>What you should take with you</h3>
<ul><li>The same mistake costs one minute in chalk and a week in the wall.</li><li>A drawing, five boxes, six questions. Begin at the fence.</li><li>At &ldquo;or&rdquo; the cheapest counts, at &ldquo;and&rdquo; the sum. Whoever does not strengthen the cheapest way has changed nothing.</li><li>The spelling checker finds the typing mistakes, not the dead uncle. Use both.</li><li>A key that was in a photo gets a new lock, not a deleted photo.</li><li>Nonsense that gets a bit further each time finds what no plan finds.</li><li>The seal says who filled the jar, not who was in the kitchen.</li></ul>
<p>Something for today: take a sheet of paper and draw how you get into your most important account if you have forgotten the password. Every way, with &ldquo;or&rdquo; and &ldquo;and&rdquo;. Then write at each one what it would cost a stranger. The cheapest way is the one you should deal with this evening.</p>
{recap([
    '<b>SDL</b>: Trustworthy Computing memo 2002, Microsoft SDL 2004. Security in every phase. NIST SSDF (SP 800-218), OWASP SAMM and ASVS, SLSA. DevSecOps automates it.',
    '<b>Threat modelling</b>: data flow diagrams, trust boundaries, STRIDE (Kohnfelder and Garg 1999) per element. Mitigate, transfer, avoid or accept. Shostack’s four questions.',
    '<b>Attack trees</b>: OR = min cost and 1 &minus; &Pi;(1 &minus; p), AND = sum of costs and &Pi; p. Defend the weakest path first.',
    '<b>Static analysis</b>: syntax tree rules (Bandit, Semgrep), taint from sources to sinks (CodeQL). Rice’s theorem: never perfect. Secret scanning with patterns and entropy, rotate leaked keys.',
    '<b>Fuzzing</b>: Miller 1988, AFL 2013, coverage guidance climbs check by check. OSS-Fuzz. Pair with sanitisers.',
    '<b>Supply chain</b>: SolarWinds 2020, xz 2024. SBOM, pinned and hashed dependencies, isolated builds, signed artefacts, SLSA provenance.'],
    'Next, Application Security 2.3: ethical hacking, from scoping and reconnaissance to reporting.')}
{files('Three tasks: STRIDE letters per element, attack tree evaluation, and string entropy for secret scanning.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does shifting security left mean?', ['Moving servers', 'Doing security work earlier in development, at design and coding time', 'Using left handed keyboards', 'Testing only in production'], 1, 'Earlier.', 'Flaws found early are cheaper to fix.')
K.quiz('e', 'What does the S in STRIDE stand for?', ['Scanning', 'Spoofing', 'SQL', 'Sandbox'], 1, 'Spoofing.', 'Pretending to be someone else, the opposite of authentication.')
K.quiz('e', 'A developer committed an AWS key to a public repository. What must be done first?', ['Delete the commit', 'Revoke and rotate the key', 'Make the repository private', 'Nothing'], 1, 'Rotate.', 'Copies of the commit already exist elsewhere.')
K.quiz('e', 'What does a fuzzer do?', ['Encrypts files', 'Feeds huge numbers of malformed inputs to a program to find crashes', 'Speeds up builds', 'Formats code'], 1, 'Strange inputs.', 'Barton Miller coined the term in 1988.')
K.quiz('m', 'In a data flow diagram, where do most attacks happen?', ['Inside one process', 'At trust boundaries, where data crosses from less to more trusted zones', 'In comments', 'In the legend'], 1, 'Boundaries.', 'For example from the internet into your network.')
K.quiz('m', 'Which STRIDE threats apply to a data flow in Microsoft’s per element table?', ['S, R', 'T, I, D', 'All six', 'E only'], 1, 'TID.', 'Flows can be changed, read or blocked.')
K.quiz('m', 'In an attack tree, the cost of an OR node is', ['The sum of its children', 'The cheapest child', 'The most expensive child', 'Always zero'], 1, 'Any one works.', 'AND nodes add costs instead.')
K.quiz('m', 'Why can no static analyser be both complete and free of false alarms?', ['Computers are slow', 'Rice’s theorem: non trivial properties of all programs are undecidable', 'Languages change', 'Licences forbid it'], 1, 'Undecidable.', 'Tools trade misses against false alarms.')
K.quiz('m', 'What made AFL so much better than random fuzzing?', ['Faster CPUs', 'It keeps inputs that reach new code branches and mutates them further', 'It reads the source code', 'It uses the GPU'], 1, 'Coverage guidance.', 'It climbs through checks one at a time.')
K.quiz('h', 'In SolarWinds (2020), why did customers trust the malicious update?', ['It was unsigned', 'Attackers changed the vendor’s build system, so the vendor signed and shipped it', 'Customers turned off checks', 'It came by email'], 1, 'Build compromise.', 'Signatures prove origin, not that the build was clean.')
K.quiz('h', 'Fixing a bug on a path that is not the cheapest one in an attack tree mainly', ['Stops all attacks', 'Leaves the cheapest attack cost unchanged', 'Doubles the cost', 'Removes the root'], 1, 'Weakest link.', 'A rational attacker takes the cheapest path.')
K.quiz('h', 'A secret scanner flags a 32 character string with entropy 5.0 bits per character. Why?', ['It is long', 'Random keys use many different characters evenly, giving high entropy, unlike words', 'It contains digits', 'It is in quotes'], 1, 'Looks random.', 'English text is around 2.5 to 3.5.')
K.quiz('h', 'Taint analysis reports a finding when', ['Code is long', 'Data from an untrusted source reaches a dangerous sink without passing a sanitiser', 'A variable is unused', 'Tests fail'], 1, 'Source to sink.', 'This is how CodeQL finds injection paths.')
K.quiz('x', 'In the style of an MIT 6.858 question: a parser checks 4 exact magic bytes before a bug. Roughly how many inputs does blind random fuzzing need to pass them?', ['1024', '256<sup>4</sup> &asymp; 4.3 &times; 10<sup>9</sup>', '256', '4'], 1, '256<sup>&minus;4</sup>.', 'Coverage guidance needs about 4 &times; 256.')
K.quiz('x', 'In the style of an IISc secure software exam: which practice gives verifiable evidence of how an artefact was built?', ['Code comments', 'SLSA provenance signed by the build system', 'A README', 'Manual testing'], 1, 'Provenance.', 'Users can check source, builder and steps before deploying.')

K.calc('e', 'STRIDE per element: how many threats for 1 process and 2 data flows?', '12', '6 + 3 + 3.', ['A process gets all 6 letters.', 'Each data flow gets T, I, D.', eq('6 + 3 + 3 = 12')], check=12)
K.calc('e', 'AND node with child probabilities 0.3 and 0.2. Success probability?', '0.06', 'Multiply.', ['Both steps must work.', '0.3 &times; 0.2.', eq('0.06')], check=0.06)
K.calc('e', 'OR node with child costs 3000, 500 and 100. Its cost?', '100', 'Cheapest.', ['The attacker needs only one child.', 'min(3000, 500, 100).', eq('100')], check=100)
K.calc('m', 'OR node with independent child probabilities 0.06, 0.1 and 0.025. Success probability? Round to 4 decimals.', '0.1752', 'One minus all fail.', ['Fail chances: 0.94, 0.9, 0.975.', 'Product = 0.8248.', eq('1 &minus; 0.8248 = 0.1752')], check=round(1 - 0.94 * 0.9 * 0.975, 4))
K.calc('m', 'Character entropy of "abcdefgh" (8 different characters, once each)?', '3', 'log<sub>2</sub> 8.', ['Each p = 1/8.', 'H = log<sub>2</sub> 8.', eq('3 bits per character')], check=3)
K.calc('m', 'How many random inputs, on average, until the first three bytes are exactly M, S, G?', '16777216', '256<sup>3</sup>.', ['Each byte matches with p = 1/256.', 'Three independent bytes.', eq('256<sup>3</sup> = 16777216')], check=256 ** 3)
K.calc('m', 'A scanner raised 40 alerts, 10 of them real. Precision?', '0.25', 'Real / all.', ['10 true findings.', '40 alerts in all.', eq('10 / 40 = 0.25')], check=0.25)
K.calc('m', 'A diagram has 2 external entities, 3 processes, 2 data stores and 6 data flows. STRIDE per element count?', '48', '2 + 6 + 4 + 3 letters.', ['Entities 2 &times; 2 = 4, processes 3 &times; 6 = 18.', 'Stores 2 &times; 4 = 8, flows 6 &times; 3 = 18.', eq('4 + 18 + 8 + 18 = 48')], check=48)
K.calc('h', 'Entropy of a 32 character string in which all 32 characters are different?', '5', 'log<sub>2</sub> 32.', ['Each character has p = 1/32.', 'H = log<sub>2</sub> 32.', eq('5 bits per character')], check=5)
K.calc('h', 'Blind: 256<sup>3</sup> tries. Guided: about 3 &times; 256 = 768. How many times faster is guided? Round to 2 decimals.', '21845.33', 'Divide.', ['16777216 / 768.', 'Ignores the cost of choosing parents.', eq('21845.33')], check=round(256 ** 3 / 768, 2))
K.calc('h', 'In the attack tree, after locking the backup bucket only, what is the cheapest attack cost?', '500', 'min(3000, 500, &infin;).', ['The backup path becomes impossible.', 'Remaining: 3000 (admin) and 500 (SQL injection).', eq('500')], check=500)
K.calc('h', '400 alerts at precision 0.25. Triage takes 3 minutes per false alarm. Hours wasted?', '15', 'False alarms times time.', ['False alarms = 400 &times; 0.75 = 300.', '300 &times; 3 = 900 minutes.', eq('900 / 60 = 15 hours')], check=15)
K.calc('x', 'Expected random inputs to pass a check of 4 exact bytes?', '4294967296', '256<sup>4</sup>.', ['p = 256<sup>&minus;4</sup>.', 'E = 1/p.', eq('4294967296')], check=256 ** 4)
K.calc('x', 'Three independent attack paths each succeed with probability 0.1. Chance at least one works? Round to 3 decimals.', '0.271', '1 &minus; 0.9<sup>3</sup>.', ['All fail: 0.9<sup>3</sup> = 0.729.', 'Complement.', eq('0.271')], check=round(1 - 0.9 ** 3, 3))

K.assign('stride_letters', 'e', 'STRIDE per element',
         '<p>Write <code>stride_letters(kind)</code> that returns the STRIDE letters for a data flow diagram element: "external entity" gives "SR", "process" gives "STRIDE", "data store" gives "TRID" and "data flow" gives "TID". Return "" for anything else.</p>',
         '''
def stride_letters(kind):
    # your code here
    pass
''', [('stride_letters("process")', 'STRIDE'), ('stride_letters("data flow")', 'TID'), ('stride_letters("external entity")', 'SR'), ('stride_letters("data store")', 'TRID'), ('stride_letters("cloud")', '')],
         '''
def stride_letters(kind):
    table = {"external entity": "SR", "process": "STRIDE", "data store": "TRID", "data flow": "TID"}
    return table.get(kind, "")
''', 'A dictionary with .get and a default does it in one line.', '<p>Counting len(stride_letters(k)) over all elements gives the number of threats to review, as in the calculations above.</p>')
K.assign('tree_cost', 'm', 'Cheapest attack in an attack tree',
         '<p>A tree is a list: <code>["LEAF", cost]</code>, <code>["OR", [children]]</code> or <code>["AND", [children]]</code>. Write <code>tree_cost(node)</code> that returns the attacker’s cheapest cost: a leaf’s cost, the minimum over an OR node’s children, or the sum over an AND node’s children.</p>',
         '''
def tree_cost(node):
    # your code here
    pass
''', [('tree_cost(["LEAF", 7])', 7), ('tree_cost(["OR", [["LEAF", 3000], ["LEAF", 500], ["LEAF", 100]]])', 100), ('tree_cost(["AND", [["LEAF", 2000], ["LEAF", 1000]]])', 3000), ('tree_cost(["OR", [["AND", [["LEAF", 2000], ["LEAF", 1000]]], ["LEAF", 500], ["AND", [["LEAF", 100], ["LEAF", 0]]]]])', 100)],
         '''
def tree_cost(node):
    kind = node[0]
    if kind == "LEAF":
        return node[1]
    costs = [tree_cost(child) for child in node[1]]
    return min(costs) if kind == "OR" else sum(costs)
''', 'Recursion: evaluate the children first, then combine with min or sum.', '<p>The last test is the chapter’s tree: the backup path at cost 100 is the cheapest, so that is where to defend first.</p>')
K.assign('str_entropy', 'h', 'Entropy for secret scanning',
         '<p>Write <code>str_entropy(s)</code> that returns the Shannon entropy of the characters of s in bits per character, H = &minus;&Sigma; p log<sub>2</sub> p, rounded to 2 decimal places. Return 0.0 for an empty string.</p>',
         '''
import math
from collections import Counter

def str_entropy(s):
    # your code here
    pass
''', [('str_entropy("aaaa")', 0.0), ('str_entropy("abcdefgh")', 3.0), ('str_entropy("q8Zr3VbN1xTt6YwP0kLm9sDf2GhJ4cXe")', 5.0), ('str_entropy("")', 0.0), ('str_entropy("aab")', 0.92)],
         '''
import math
from collections import Counter

def str_entropy(s):
    if not s:
        return 0.0
    n = len(s)
    h = -sum(c / n * math.log2(c / n) for c in Counter(s).values())
    return round(abs(h), 2)
''', 'Counter counts characters, then sum p * log2(p) and negate.', '<p>Scanners combine this with length, character classes and known prefixes, because short or structured strings can score high by chance.</p>')

K.must('SDL', 'Trustworthy Computing memo 15 Jan 2002, Microsoft SDL 2004. Shift left. NIST SSDF SP 800-218 (2022), OWASP SAMM, ASVS, SLSA. DevSecOps.')
K.must('Threat modelling', 'DFD with trust boundaries. STRIDE (1999): S auth, T integrity, R non repudiation, I confidentiality, D availability, E authorisation. Per element: entity SR, process all, store TRID, flow TID.')
K.must('Attack trees', 'Schneier 1999. OR: min cost, 1 &minus; &Pi;(1 &minus; p). AND: sum cost, &Pi; p. Fix the weakest path. Fixed leaf = &infin;.')
K.must('Static analysis', 'AST rules (Bandit, Semgrep), taint source to sink (CodeQL). Rice’s theorem. Precision matters. Secret scanning: patterns + entropy, rotate keys (Uber 2016).')
K.must('Fuzzing', 'Miller 1988. AFL 2013 coverage guidance. libFuzzer, AFL++, OSS-Fuzz 2016. 256<sup>&minus;k</sup> blind versus about k &times; 256 guided. Use with ASan.')
K.must('Supply chain', 'SolarWinds 2020 (build compromise, about 18000 customers), xz 2024, typosquatting, Codecov 2021. SBOM, pin and hash, isolated builds, Sigstore, SLSA.')

T = K.topic(
    slug='cy-sdlc', topic='cy-sdlc', step=(2, 'Secure software and ethical hacking', 'cy-a2', 'Memory safety bugs and their defences, building security into development, the ethical hacking method and the human side of attacks.', 'Advanced'),
    title='Secure development: threat models, scanners, fuzzing and the supply chain', short='Secure development', badge='2.2', minutes=80,
    lead='How teams build security into software instead of testing it in at the end: the secure development life cycle, threat modelling with data flow diagrams and STRIDE, attack trees with the maths of cheapest paths, static analysis with syntax trees and taint, secret scanning with entropy, coverage guided fuzzing, and protecting builds and dependencies after SolarWinds.',
    desc='secure development life cycle, SDL, Trustworthy Computing, shift left, DevSecOps, NIST SSDF, OWASP SAMM, ASVS, threat modelling, STRIDE, data flow diagram, trust boundary, attack tree, Schneier, SAST, static analysis, Bandit, Semgrep, CodeQL, taint analysis, Rice theorem, secret scanning, entropy, Uber, fuzzing, AFL, libFuzzer, OSS-Fuzz, coverage guided, software supply chain, SolarWinds, typosquatting, SBOM, Sigstore, SLSA, provenance, DAST, SCA',
    summary='SDL and DevSecOps, STRIDE threat modelling, attack trees, static analysis and secret scanning, fuzzing, supply chain security.',
    keywords=['SDL', 'threat modelling', 'STRIDE', 'attack tree', 'SAST', 'secret scanning', 'fuzzing', 'AFL', 'supply chain', 'SLSA'],
    recap='<p>Think about attacks at design time, defend the weakest path, let tools check every commit, fuzz the code that reads untrusted input, and protect the pipeline that builds it all.</p>',
    added='2026-11-15')
