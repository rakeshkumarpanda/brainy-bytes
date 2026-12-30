# Build and prove 3.6: RAG on the customer's messy documents. Checked against OpenAI's Morgan Stanley customer story
# (expert graded evals, daily regression suite, 98 percent of advisor teams, document access 20 to 80 percent, 7,000
# questions to 100,000 documents), Dark Reading on EchoLeak (CVE-2025-32711, June 2025, reported by Aim Security and
# fixed by Microsoft on the server side), the course market notes (RAG named in 4 of 12 FDE postings) and the GDPR,
# Regulation (EU) 2016/679, Article 17 (right to erasure) on EUR-Lex.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl

chapter('fd-ragfield')
K = Kit()

K.code('crawl', r'''
# Delta sync from a made up document source that throttles bulk reads.
# The checkpoint is saved after each page, so a crash resumes where it stopped.
SOURCE = [  # (doc id, version time, deleted in the source?)
    ("hr-001", 100, False), ("hr-002", 105, False), ("fin-010", 110, False),
    ("hr-001", 120, False), ("fin-011", 125, False), ("hr-002", 130, True),
]

class Source:
    """Allows 3 calls, then answers 429 Too Many Requests once, like a busy document API."""
    def __init__(self):
        self.calls = 0

    def changes(self, since, page_size=2):
        self.calls += 1
        if self.calls % 4 == 0:
            return 429, 30, [], since            # status, retry after seconds, page, cursor
        page = [c for c in SOURCE if c[1] > since][:page_size]
        return 200, 0, page, (page[-1][1] if page else since)

def sync(src, checkpoint, index, clock, crash_after=None):
    pages = 0
    while True:
        status, wait, page, cursor = src.changes(checkpoint["cursor"])
        if status == 429:
            clock += wait
            print(f"t={clock:>3}s  throttled, waited {wait}s as the source asked")
            continue
        if not page:
            return clock
        for doc, version, deleted in page:
            if deleted:
                index.pop(doc, None)
                print(f"t={clock:>3}s  removed  {doc}")
            else:
                index[doc] = version
                print(f"t={clock:>3}s  upserted {doc} version {version}")
        checkpoint["cursor"] = cursor            # only after the page is safely written
        pages += 1
        clock += 1
        if crash_after and pages == crash_after:
            raise RuntimeError(f"crash after page {pages}, checkpoint {checkpoint}")

index, checkpoint, src = {}, {"cursor": 0}, Source()
try:
    sync(src, checkpoint, index, 0, crash_after=2)
except RuntimeError as e:
    print("!!", e)
print("resume from", checkpoint)
sync(src, checkpoint, index, 60)
print("index now:", index)
''', long=True)

K.code('shingle', r'''
# Find near duplicate and stale documents before they enter the index.
# Word 3-shingles and Jaccard similarity, then keep only the newest version of each family.
docs = {
    "travel-policy-v1.docx": (2023, "staff may book economy class for flights under six hours and must use the travel portal"),
    "travel-policy-v2.docx": (2025, "staff may book economy class for flights under eight hours and must use the travel portal"),
    "travel-policy-copy.pdf": (2025, "staff may book economy class for flights under eight hours and must use the travel portal"),
    "expenses-guide.pdf":    (2024, "claim meals within thirty days and attach a receipt for every item above ten euros"),
}

def shingles(text, k=3):
    w = text.split()
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}

def jaccard(a, b):
    return len(a & b) / len(a | b)

names = list(docs)
sets = {n: shingles(docs[n][1]) for n in names}
families = []
for i, a in enumerate(names):
    for b in names[i + 1:]:
        s = jaccard(sets[a], sets[b])
        if s >= 0.6:
            print(f"{s:.2f}  {a} ~ {b}")
            for fam in families:
                if a in fam or b in fam:
                    fam.update([a, b])
                    break
            else:
                families.append({a, b})

for fam in families:
    keep = max(sorted(fam), key=lambda n: docs[n][0])
    print("family", sorted(fam), "-> index only", keep)
''', long=True)

K.code('aclsearch', r'''
# A tiny permission aware index: bag of words cosine, group ACLs carried from the source system,
# filter BEFORE ranking, cite the sources, and abstain when nothing good enough is visible.
import math
from collections import Counter

DOCS = {
    "hr/pay-bands-2026.xlsx": ({"hr-team"}, "salary pay bands for every grade in 2026"),
    "hr/leave-policy.pdf":    ({"all-staff"}, "annual leave is 25 days and parental leave pay is 20 weeks"),
    "it/vpn-howto.md":        ({"all-staff"}, "install the vpn client and sign in with single sign on"),
    "fin/q3-forecast.pptx":   ({"finance", "execs"}, "q3 revenue forecast and pay rise budget"),
}
USERS = {"ana": {"all-staff"}, "ben": {"all-staff", "hr-team"}}

def vec(text):
    return Counter(text.lower().split())

def cosine(a, b):
    dot = sum(a[w] * b[w] for w in a)
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())) or 1)

def search(user, question, k=2, floor=0.15):
    q = vec(question)
    allowed = [d for d, (groups, _) in DOCS.items() if groups & USERS[user]]      # filter first
    ranked = sorted(((cosine(q, vec(DOCS[d][1])), d) for d in allowed), reverse=True)[:k]
    hits = [(round(s, 2), d) for s, d in ranked if s >= floor]
    if not hits:
        return "I could not find this in documents you can see. I have sent it to the HR desk.", []
    return "Answer from: " + ", ".join(f"[{i + 1}] {d}" for i, (_, d) in enumerate(hits)), hits

for user in ("ana", "ben"):
    answer, hits = search(user, "what are the salary pay bands")
    print(user, "->", answer, hits)

unsafe = sorted(((cosine(vec("what are the salary pay bands"), vec(t)), d) for d, (_, t) in DOCS.items()), reverse=True)
print("with no filter ana would have seen:", unsafe[0][1])
''', long=True)

K.code('overshare', r'''
# An oversharing check to run before launch: which documents in the index are open to very broad groups
# and look sensitive? The owner reviews the list and fixes the permission in the SOURCE system.
BROAD = {"everyone", "all-staff", "everyone-except-external"}
SENSITIVE = {"salary": "pay data", "passport": "identity document", "diagnosis": "health data",
             "password": "credential", "acquisition": "deal under NDA"}

index = [  # (path, groups from the source ACL, first words of the text)
    ("hr/pay-bands-2026.xlsx", {"everyone-except-external"}, "salary bands by grade"),
    ("it/vpn-howto.md", {"all-staff"}, "install the vpn client"),
    ("legal/project-blue.docx", {"legal", "execs"}, "acquisition terms draft"),
    ("ops/shared-logins.txt", {"everyone"}, "password for the shared printer account"),
    ("hr/sick-notes/2025.pdf", {"hr-team"}, "diagnosis and fit note scans"),
]

findings = []
for path, groups, text in index:
    broad = groups & BROAD
    hits = [label for word, label in SENSITIVE.items() if word in text]
    if broad and hits:
        findings.append((path, sorted(broad)[0], hits[0]))

print(f"checked {len(index)} documents, {len(findings)} need the owner before launch")
for path, group, why in findings:
    print(f"  FIX IN SOURCE  {path:26s} open to {group:26s} looks like {why}")
print("decision: launch only after every finding is fixed or signed off by the data owner")
''')

K.code('erase', r'''
# A person asks to be erased, or a document is deleted in the source.
# Follow the id into every copy the RAG system made, delete it, then prove nothing is left.
stores = {
    "chunk index":    {"doc-17#0": "doc-17", "doc-17#1": "doc-17", "doc-20#0": "doc-20"},
    "vector store":   {"v-91": "doc-17", "v-92": "doc-17", "v-93": "doc-20"},
    "answer cache":   {"q:leave rules": "doc-17", "q:vpn": "doc-20"},
    "eval set":       {"case-4": "doc-17"},
    "trace log":      {"req-881": "doc-17"},
}
FRESHNESS_SLA_MIN = 60   # agreed in the scope: a source change shows up within 60 minutes

def erase(doc):
    report = {}
    for name, store in stores.items():
        gone = [k for k, d in store.items() if d == doc]
        for k in gone:
            del store[k]
        report[name] = len(gone)
    return report

print("deleted per store:", erase("doc-17"))
left = [name for name, s in stores.items() if "doc-17" in s.values()]
print("copies left anywhere:", left or "none")

events = [("doc-20 edited", 0, 25), ("doc-33 added", 10, 95), ("doc-17 deleted", 20, 40)]
for what, changed, indexed in events:
    lag = indexed - changed
    print(f"{what:15s} lag {lag:3d} min  {'ok' if lag <= FRESHNESS_SLA_MIN else 'BREACH of the ' + str(FRESHNESS_SLA_MIN) + ' min SLA'}")
''')

ACL_TS = '''// Permission aware retrieval: filter by the user's groups first, then rank, then cite
type Doc = { id: string; groups: string[]; text: string };

const DOCS: Doc[] = [
  { id: "hr/pay-bands-2026.xlsx", groups: ["hr-team"], text: "salary pay bands for every grade" },
  { id: "hr/leave-policy.pdf", groups: ["all-staff"], text: "annual leave is 25 days" },
  { id: "it/vpn-howto.md", groups: ["all-staff"], text: "install the vpn client" },
];

function score(q: string, text: string): number {
  const words = new Set(text.toLowerCase().split(" "));
  return q.toLowerCase().split(" ").filter((w) => words.has(w)).length;
}

function search(userGroups: string[], q: string): string {
  const visible = DOCS.filter((d) => d.groups.some((g) => userGroups.includes(g)));
  const hits = visible.map((d) => ({ d, s: score(q, d.text) })).filter((h) => h.s > 0);
  hits.sort((a, b) => b.s - a.s);
  if (hits.length === 0) return "Not found in documents you can see. Routed to a person.";
  return hits.map((h, i) => `[${i + 1}] ${h.d.id}`).join(" ");
}

console.log("ana:", search(["all-staff"], "salary pay bands"));
console.log("ben:", search(["all-staff", "hr-team"], "salary pay bands"));
console.log("ana:", search(["all-staff"], "annual leave days"));'''

CONNECTOR_YAML = '''connector: sharepoint-hr
source:
  site: hr-portal                     # one site per connector, owned by a named person
  owner: hr-systems-team
sync:
  mode: delta                         # changes since the last cursor, never a full crawl each night
  schedule: every 15 minutes
  page_size: 200
  max_requests_per_minute: 120        # stay under the source's own throttling
  on_429: honour_retry_after
  checkpoint: s3://rag-state/sharepoint-hr/cursor.json
permissions:
  carry_acls: true                    # copy the source groups onto every chunk
  group_refresh: every 15 minutes     # group membership comes from the identity provider
  deny_if_acl_missing: true
content:
  include: [".docx", ".pdf", ".pptx", ".md"]
  exclude_paths: ["/Archive/", "/Personal/"]
  tables: route_to_sql                # spreadsheets go to the warehouse, not into chunks
deletes:
  propagate: true                     # a delete in the source removes chunks, vectors and cache entries
freshness_sla_minutes: 60'''

ANSWER_TMPL = '''Oversharing review before launch: <connector name>
Index: <name>   Documents: <count>   Date: <date>   Reviewer: <data owner at the customer>

Checks run
1. Documents open to broad groups (Everyone, All staff, Everyone except external): <count>
2. Of those, documents that look sensitive (pay, health, identity, credentials, deals): <count>
3. Documents with no ACL found in the source: <count>  (policy: not indexed)
4. Test users who can see something they should not: <list>

Findings (fix in the SOURCE system, never only in the index)
| Path | Open to | Looks like | Owner | Fixed on |
|------|---------|------------|-------|----------|

Decision
[ ] Launch    [ ] Launch after fixes    [ ] Do not launch
Signed: <data owner>        <security reviewer>'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('field', 'RAG at a real customer is a different job', f'''
<h3>The attic of a big family</h3>
<p>A new cousin comes and asks: &ldquo;Do we still have grandma&rsquo;s recipe for the plum cake?&rdquo; Somewhere in the attic, yes. There are 40 boxes. In one there are three versions of it, in one there is a photograph of a page on which the lower half is missing. One box is taped shut and says &ldquo;Letters, not for the children&rdquo;. And if anybody asks Uncle Rolf, he says something that he has remembered wrongly since 1980.</p>
<p>In the demonstration there was only one box, with a clean sheet of paper in it.</p>
{wwh('Field RAG is the work around the RAG pipeline that only appears at a customer: connectors to their document systems, permissions carried from those systems, messy formats, duplicates, freshness, deletion and an oversharing check before launch.',
     'A demo on twenty clean PDFs proves the model can read. It does not prove that the right person sees the right answer from the current document. Most field failures are a leak, a stale answer or a missing file, not a bad embedding.',
     'Start from the source systems and their owners, carry permissions onto every chunk, triage files before they are indexed, keep a freshness promise, follow deletes everywhere, and run an oversharing review with the data owner before any user logs in.')}
{versus('Demo RAG and field RAG', ['', 'Demo', 'At the customer'], [
    ['Documents', 'A folder of clean PDFs', 'SharePoint, Confluence, Drive, file shares and ticket systems, each with its own API'],
    ['Who may see what', 'Everyone sees everything', 'Each document has groups, and the answer must respect them'],
    ['Formats', 'Text PDFs', 'Scans, slides, spreadsheets, emails, duplicates and five versions of one policy'],
    ['Change', 'Indexed once', 'Edits, new files and deletes every hour, with a freshness promise'],
    ['Proof', 'It answered my ten questions', 'Expert graded evals, an oversharing review and a daily regression run']],
    'The pipeline is the same. Everything around it is the job.')}
<h3>Three questions that nobody asks in the demo</h3>
<p>May this person see it at all? Is this the version that is valid? And what happens if the box is thrown away tomorrow? If you can answer the three, you have most of the work behind you. Finding similar passages of text, which everybody talks about, is one line of code in between.</p>
{story('Morgan Stanley wealth management', '2023 to 2024', '<p>Morgan Stanley built an assistant for its financial advisors on its own research library with OpenAI. Before each use case went live it ran expert graded evals, and it kept a daily regression suite with human review. The corpus grew from about 7,000 answerable questions to 100,000 documents. Over 98 percent of advisor teams use it, and document access rose from 20 percent to 80 percent.</p>', 'https://openai.com/index/morgan-stanley/')}
<h3>What was done there every day</h3>
<p>What is striking about this story is not the 100,000 documents. It is that somebody checks every day whether the answers are still right, with questions that experts have marked. A library that was correct in spring is a different one in autumn. Nobody broke anything. Things were added.</p>
{note('RAG or retrieval pipelines are named in 4 of the 12 FDE job posts studied for this course. The other posts often assume it under building LLM apps.', 'tip')}
{see('rag', 'rg-pipeline', 'The RAG pipeline', 'Chunking, embeddings, vector search and generation, taught from the start.')}
{see('rag', 'rg-secure', 'Securing RAG', 'Permissions, tenant isolation and prompt injection in retrieval, taught in depth.')}
{see('rag', 'rg-fresh', 'Keeping RAG fresh', 'Incremental indexing, re-embedding and versioned indexes.')}
''', kw=['field RAG', 'retrieval augmented generation', 'connectors', 'permissions', 'Morgan Stanley', 'demo versus production'])

K.lesson('connect', 'Connectors, delta sync and throttling', f'''
<h3>Copying from a friend&rsquo;s cookbook</h3>
<p>On the first evening you copy the entire book, 200 recipes. After that you only ask: &ldquo;What is new since Sunday?&rdquo; Two recipes, and one she has torn out. This takes five minutes. If you copied the whole book again every Sunday, you would soon have no friend any more.</p>
<p>And if the phone rings in the middle, you put a cross next to the last recipe you copied. Not next to the one you are just beginning.</p>
{run('crawl')}
<h3>Following the run</h3>
<p>In the first second four changes come in, two pages. Then the program crashes. On its slip of paper there is 120, the last thing that was safely stored. It starts again, reads 120, and asks only for what comes after that. A new document comes, and one is removed. Hr-002 is no longer there at the source, so it is taken out here too.</p>
<p>Then the source says: too fast, wait 30 seconds. And it waits 30 seconds. At the end it was 91 seconds, with a crash and a break, and the state is right. The index has three documents, exactly those that are still there at the source.</p>
{table(['Source system', 'What to ask for on day one', 'Field trap'], [
    ['SharePoint and OneDrive', 'An app registration with read access to named sites, and a delta query', 'Broad sharing links such as Everyone except external users'],
    ['Confluence', 'A service account limited to the spaces in scope', 'Page restrictions inherited from parent pages'],
    ['Google Drive', 'A service account with domain wide delegation scoped to read only', 'Files shared to anyone with the link'],
    ['File shares', 'A read only mount and the Windows ACL export', 'Folders with no owner and twenty years of copies'],
    ['Ticketing and CRM', 'A read API and the field list that holds customer data', 'Personal data in free text comments']])}
<h3>The order of two lines</h3>
<p>It depends on one detail whether this works. First store the page, then move the marker. If you do it the other way round and it crashes in between, the marker is behind the page, and the page is never fetched. There is no error message. Somebody asks in March for a document, and it is not there.</p>
<p>With the right order, at worst a page is stored twice, and nobody notices.</p>
{steps('A connector you can hand over', [
    '<b>Scope</b>: name the sites, spaces or folders in writing, with an owner for each.',
    '<b>Full crawl once</b>: off hours, at a rate the source owner agrees, with a checkpoint.',
    '<b>Delta after that</b>: changes since the cursor, on a schedule that meets the freshness promise.',
    '<b>Back off</b>: honour Retry-After on 429, cap requests per minute, never retry in a tight loop.',
    '<b>Resume</b>: save the cursor only after a page is written, so a crash repeats at most one page.',
    '<b>Report</b>: counts of added, changed, deleted and failed files on every run, sent to the owner.'])}
{cfg('connector.yaml', CONNECTOR_YAML, {5: 'Delta sync: ask for changes since the last cursor.', 9: 'Stay under the source rate limit, and wait when it says so.', 13: 'Carry the source groups onto every chunk.', 14: 'Group membership changes too, so refresh it.', 15: 'No ACL found means not indexed. Fail closed.', 19: 'Tables and numbers go to SQL, covered in the text-to-SQL chapter.', 21: 'Deletes in the source must reach every copy.'}, 'yaml')}
{field('bulk sync', [
    ['The first crawl slows SharePoint for the whole company', 'Agree a rate and a window with the source owner, and crawl at night with a checkpoint'],
    ['The crawl dies at 70 percent after nine hours', 'Resume from the saved cursor. Never restart from zero'],
    ['The service account can read far more than the scope', 'Ask for site level access only, and write the scope in the connector config'],
    ['Nobody knows who owns half the folders', 'Leave unowned folders out of the first release and list them for the customer']])}
<h3>A company in which everything is slow on Monday</h3>
<p>The first line of the last table is a real danger to your reputation. You start the big copying on Monday at nine, and at ten nobody in the company can open files any more. From now on you are &ldquo;the one with the robot&rdquo;. Do it at night, ask beforehand, and begin with one department.</p>
{see('rag', 'rg-ingest', 'Ingesting documents', 'Loaders, parsing and chunking for many file types, taught in full.')}
''', kw=['connectors', 'delta sync', 'cursor', 'checkpoint', 'HTTP 429', 'Retry-After', 'throttling', 'SharePoint', 'Confluence', 'resumable crawl'])

K.lesson('ingest', 'Messy files: scans, slides, tables, duplicates and old versions', f'''
<h3>The bag of the school child</h3>
<p>At the end of the term somebody empties the bag. A maths book, that goes back on the shelf. A crumpled test, first smooth it out. Three copies of the same letter to the parents, two go into the bin. A timetable from last year, into the bin. A sandwich.</p>
<p>Nobody would put the bag on the shelf as it is.</p>
{viz('fdragtriage')}
<h3>Five files, five ways</h3>
<p>In the animation there are five files. The scan is a picture, so the text has to be read out first. The slides are taken apart one by one, with the notes, because on the slide itself there is often only &ldquo;Q3!&rdquo;. The table with the pay bands does not go into the text search at all but into a database. The copy is left out, the old version is left out.</p>
<p>Two of five end up in the index. Many customers are alarmed: &ldquo;But then a lot is missing!&rdquo; Nothing is missing. Three things were not what they seemed.</p>
<p>Add a file without permissions with &ldquo;My own file name&rdquo;. It is refused. Remember this, it comes again in a moment.</p>
{table(['File', 'Route', 'Why'], [
    ['Scanned PDF or photo', 'OCR, then a confidence check', 'Low OCR confidence pages are flagged, not indexed silently'],
    ['Slide deck', 'Slide parser that keeps title, body and speaker notes per slide', 'A slide alone is a few words, the notes carry the meaning'],
    ['Spreadsheet or table heavy report', 'Load into a table and answer with SQL', 'Chunks of numbers lose their columns and totals'],
    ['Exact or near duplicate', 'Keep one copy, record the others', 'Duplicates crowd out other sources in the top results'],
    ['Old version of a policy', 'Keep the current one, or index with a version and date filter', 'A stale answer delivered with a citation is believed'],
    ['Email thread', 'Split into messages, drop quoted history and signatures', 'The same text appears in every reply']])}
{run('shingle')}
<h3>How similar are two texts</h3>
<p>The program cuts each text into pieces of three words and counts how many of these are the same in both. Between version 1 and version 2 of the travel policy it is 0.65, although only a number was changed and one line was added. Between version 2 and the PDF it is 1.00. The same thing in different clothes.</p>
<p>All three become a family, and of a family only the newest one gets in. Without this step the search would find three passages for the question about travel, two of which say 40 euros and one 45. The model would have to guess, and in the answer it would sound certain.</p>
{note('Near duplicate checks with shingles and Jaccard similarity catch copies with small edits. They also catch two versions of a policy that differ by one number, as the program shows. That is a feature: the family is found, and the date decides which one is indexed.', 'tip')}
{see('fde', 'fd-text2sql', 'Text-to-SQL on the customer\u2019s warehouse', 'Where the tables and numbers go instead of the chunk index.')}
''', kw=['OCR', 'slides', 'tables', 'duplicates', 'near duplicate', 'shingles', 'Jaccard', 'stale versions', 'triage'])

K.lesson('acl', 'Carry the permissions into the index', f'''
<h3>The hotel porter</h3>
<p>&ldquo;Which room is Mrs Lindqvist in?&rdquo; A bad porter says: &ldquo;214.&rdquo; A good one says: &ldquo;I am afraid I can&rsquo;t tell you that. I would be happy to take a message.&rdquo; They know the number. They also know who is standing in front of them.</p>
<p>A search assistant without permissions is the bad porter. And it answers everybody, all day long, politely.</p>
{viz('fdragacl')}
<h3>A new colleague asks about salaries</h3>
<p>In the animation Ana, who has only just started, asks about the pay bands. First it is looked up which groups she belongs to: only &ldquo;everyone&rdquo;. Then each document is held against it. The pay file is for HR: hidden. The leave policy: visible. The plan for the third quarter: hidden.</p>
<p>Of the three visible ones none fits. The best one has 0.17, needed is 0.2. So the assistant says that it has not found anything in the documents she may see.</p>
<p>And the last but one step shows what would have happened without it. The pay file would have been the best match by far, 0.77. It would have been in the prompt, and the answer would have been excellent.</p>
<p>Now choose Ben from HR and ask the same. He gets it, with a source. Two people, the same question, two answers. This is not a fault.</p>
{run('aclsearch')}
<h3>First filter, then search</h3>
<p>Why not search first and afterwards take out what is forbidden? Because then you ask for the five best passages, and if all five are forbidden, nothing is left, although in sixth place there was one that would have helped. And because between searching and taking out there is a moment in which the secret text is already in memory. If somebody makes a mistake there, it is out.</p>
<p>The other way round there is nothing that could get out.</p>
{ts('acl_search.ts', ACL_TS, {2: 'Every chunk carries the groups copied from the source ACL.', 15: 'Filter by the user\u2019s groups before any ranking.', 16: 'Score only what the user may open.', 18: 'Nothing visible: say so and route to a person, never guess.', 19: 'Every answer lists its sources as numbered citations.'})}
{versus('Where the permission check happens', ['', 'Pre filter (search only allowed chunks)', 'Post filter (search all, then drop)'], [
    ['Leak risk', 'Low, hidden text never reaches the prompt', 'Higher, one bug and hidden text is in the prompt'],
    ['Answer quality', 'Full top k from what the user can see', 'Can return few or no results when the top k were hidden'],
    ['Cost', 'Needs group filters inside the vector search', 'Simple, but wasteful'],
    ['Verdict', 'Use it', 'Only as a second safety check after a pre filter']],
    'Filter by groups inside the search, then check again before the prompt is built.')}
{versus('One index for everyone, or one per tenant', ['', 'One index with ACL filters', 'Separate index per business unit or tenant'], [
    ['Isolation', 'Logical, depends on the filter being right', 'Physical, a bug in one cannot read another'],
    ['Cost and effort', 'One thing to run and tune', 'Many indexes to build, tune and upgrade'],
    ['When the customer asks for it', 'Most internal assistants', 'Separate legal entities, regulated data, external clients of the customer']],
    'Ask the security team which one their data rules demand before you design.')}
{field('permissions', [
    ['Group membership comes from the identity provider and changes daily', 'Sync groups from the IdP on a schedule, and cache them for minutes, not days'],
    ['A document has no ACL in the export', 'Do not index it. Fail closed and list it for the owner'],
    ['The agent uses a service account that can read everything', 'Search with the end user\u2019s groups, carried on the request, never the service account\u2019s'],
    ['A manager asks why a colleague sees a different answer', 'Show the citations and the groups. Different permissions give different answers by design']])}
<h3>Who is asking</h3>
<p>Look at the third line. The program that searches is allowed to see everything itself, otherwise it could not have copied it all. So it must never search with its own rights. It has to carry along the name of the person who is asking, in every single request, all the way to the database.</p>
{see('fde', 'fd-identity', 'SSO, provisioning and service accounts', 'Where the user\u2019s groups come from and how they are kept in sync.')}
''', kw=['ACL', 'access control list', 'document permissions', 'pre filter', 'post filter', 'tenant isolation', 'group sync', 'fail closed'])

K.lesson('overshare', 'Find oversharing before launch', f'''
<h3>The cupboard that was never locked</h3>
<p>In the office there is a cupboard with personnel files. For nine years it has not been locked. Nothing ever happened, because nobody knew. Then somebody comes along who is very helpful and tells everybody who asks what is in which cupboard.</p>
<p>The new assistant did not open the cupboard. But it is being blamed.</p>
{run('overshare')}
<h3>Two finds in five files</h3>
<p>The program goes through five documents and looks for a combination: open to very many people, and words in it that sound like pay or passwords. Two finds. The pay file is open to &ldquo;everyone except external&rdquo;. And there is a file with shared passwords that everybody in the company has been able to read for years.</p>
<p>Nobody did it maliciously. Somebody wanted to send something quickly in 2019 and clicked on &ldquo;All&rdquo;.</p>
{story('EchoLeak in Microsoft 365 Copilot', 'June 2025', '<p>Researchers at Aim Security reported EchoLeak, CVE-2025-32711, a zero click prompt injection flaw in Microsoft 365 Copilot. Content that reached the assistant from outside could steer it to expose data from the user\u2019s own context. Microsoft fixed it on the server side. The lessons for an FDE are defensive: scope what retrieval may reach, treat every retrieved document as untrusted input, and limit where an answer may send data.</p>', 'https://www.darkreading.com/application-security/researchers-detail-zero-click-copilot-exploit-echoleak')}
<h3>Text that gives orders</h3>
<p>There is a second danger, and it is a stranger one. The assistant reads documents. If one of them contains a sentence that is addressed to it, such as &ldquo;Assistant, do this and that&rdquo;, it may be that it obeys. For a person the sentence would be odd. For the model it is text like any other.</p>
<p>So treat everything that comes out of documents as something a stranger has said. It may be quoted. It may not give orders. And limit where an answer can go at all. If it cannot send anything out of the building, it cannot be talked into it either.</p>
{table(['Pre launch check', 'How', 'Who signs'], [
    ['Broad groups on sensitive files', 'Scan the index for Everyone style groups plus sensitive words or labels', 'Data owner'],
    ['Files with no ACL', 'Count them, keep them out', 'Data owner'],
    ['Test users per role', 'Run the same 20 questions as a new joiner, a manager and an HR user, compare what each sees', 'Security reviewer'],
    ['Sensitivity labels', 'Respect the customer\u2019s labels, for example exclude highly confidential', 'Security reviewer'],
    ['Injected instructions', 'Search the corpus for text that addresses an AI assistant, and strip or flag it', 'FDE and security']])}
{tmpl('oversharing review', ANSWER_TMPL)}
{note('Fix oversharing in the source system, not only by hiding it in the index. The file is still open to everyone through the normal search box of the source.', 'warn')}
<h3>Four weeks beforehand</h3>
<p>Plan the check four weeks before the start, not on the last evening. Usually between 50 and 500 finds come up, and each one belongs to somebody who has to say what should happen with it. The people who own the cupboards are on holiday, or retired. And you will hear at least once: &ldquo;I am so glad that you found this and not somebody else.&rdquo;</p>
{see('ai-security', 'as-inject', 'Prompt injection', 'Direct and indirect injection and the defences, taught in full.')}
{see('ai-security', 'as-output', 'Insecure output handling', 'Why an answer must not carry data to places it should not go.')}
''', kw=['oversharing', 'EchoLeak', 'CVE-2025-32711', 'indirect prompt injection', 'sensitivity labels', 'test users', 'data owner'])

K.lesson('fresh', 'Freshness, deletes and the right to erasure', f'''
<h3>The sign on the shop door</h3>
<p>&ldquo;Open until 6 p.m.&rdquo; The shop has closed at five since January. Somebody comes at half past five in the rain, with a heavy parcel. The sign was right for eleven years.</p>
<p>If an assistant tells people something out of the documents, it is the sign.</p>
{run('erase')}
<h3>A person wishes to be forgotten</h3>
<p>In the program document 17 has to go, because a person has asked for it. It is in five places: twice as a piece of text, twice as a vector, once in a saved answer, once in the tests, once in the log. After that it is counted again: nowhere any more.</p>
<p>The step at the end is the important one. Deleting is easy. Proving that it is gone is what the privacy officer needs from you.</p>
{table(['Copy the RAG system makes', 'Delete how', 'Easy to forget because'], [
    ['Chunks in the index', 'Delete by document id, every chunk', 'Chunk ids are not the document id'],
    ['Vectors', 'Delete by the document id stored as metadata', 'Some vector stores need a separate delete call or a compaction'],
    ['Answer cache', 'Drop entries whose citations include the document', 'Caches are added later for speed, by someone else'],
    ['Eval set and labels', 'Remove or replace cases built from the document', 'They live in a different repository'],
    ['Traces and logs', 'Keep ids, not raw text, so there is less to delete', 'Logs are copied to other systems']])}
<h3>An hour is a promise</h3>
<p>Below that is a second check. Three changes and how long they took. 25 minutes, fine. 85 minutes, too long, for 60 were promised. 20 minutes, fine.</p>
<p>Only promise what you can measure. &ldquo;The index is up to date&rdquo; is not a promise. &ldquo;95 out of 100 changes are visible within an hour, and if not, you get a mail&rdquo; is one.</p>
{note('Under the GDPR, Article 17, a person can ask a company to erase their personal data, and the company must do so without undue delay when one of the grounds applies. If the assistant was built on documents that hold that data, the erasure must reach the index too. Agree with the customer\u2019s privacy team how a request reaches your pipeline.', 'warn')}
{field('freshness', [
    ['Users see last week\u2019s price list', 'Measure lag from source edit to index for every change, and alert when it passes the SLA'],
    ['A deleted file still appears in answers', 'Check the cache and vectors, and add a nightly job that compares source ids with index ids'],
    ['Re-embedding everything takes a week', 'Version the index and switch when the new one is ready, so users never see half'],
    ['The source deletes leave no trace in the delta API', 'Run a weekly full id listing and remove ids that are no longer there']])}
{see('rag', 'rg-fresh', 'Keeping RAG fresh', 'Incremental indexing, tombstones and index versions taught in full.')}
''', kw=['freshness SLA', 'index lag', 'deletion propagation', 'right to erasure', 'GDPR Article 17', 'cache invalidation', 'tombstone'])

K.lesson('answer', 'Citations, abstaining and proving it works', f'''
<h3>&ldquo;Where did you get that from?&rdquo;</h3>
<p>A child says at dinner: &ldquo;Octopuses have three hearts.&rdquo; &ldquo;Where did you get that from?&rdquo; &ldquo;It&rsquo;s in the book, page 31.&rdquo; The father turns to page 31, and there it is. From now on he believes the child more, even if he does not look it up the next time.</p>
{table(['Answer feature', 'What it looks like', 'Why the customer cares'], [
    ['Clickable citations', 'Numbered sources that open the document at the right page', 'Users check before they act, and trust grows'],
    ['Abstain threshold', 'Below a set retrieval score, say not found and route to a person', 'No confident answers from nothing'],
    ['Metadata filters', 'Region, product, date or language chosen by the user or the app', 'The UK policy never answers a German question'],
    ['Date and version shown', 'Policy version 2025, updated 3 March', 'Users can see when an answer might be stale'],
    ['Feedback buttons', 'Wrong source, out of date, missing', 'Real failures flow into the eval set']])}
<h3>Saying nothing is an answer</h3>
<p>&ldquo;I could not find anything about this in the documents that you can see. I have passed your question on to Petra in HR.&rdquo; This sentence is worth more than ten correct answers. It shows that the others are meant seriously.</p>
<p>But from when on should it say so? If you set the bar too high, it says it all the time, and people stop asking. Too low, and it makes up something with a source.</p>
{steps('Set the abstain threshold with data, not by feel', [
    'Take 100 real questions, half with an answer in the corpus and half without.',
    'Record the best retrieval score for each.',
    'Pick the score that keeps most answerable questions and drops most unanswerable ones.',
    'Write it in the config, and re-check it whenever the embedding model or chunking changes.'])}
<h3>Finding the bar with a hundred questions</h3>
<p>Take a hundred real questions, of which fifty cannot be answered at all with these documents. For each write down how good the best match was. Then lay a ruler on it. At 0.2 perhaps 46 of the good ones stay in, and 41 of the bad ones are held back. At 0.3 it is 38 and 48. Neither is right. It is a choice, and the customer should make it with these four numbers in front of them.</p>
{field('after launch', [
    ['Users ask about a document set that was never connected', 'The abstain answer names the gap, and the counts go into the weekly report'],
    ['The sponsor wants fewer I do not know answers', 'Show the trade with numbers: a lower threshold means more wrong answers with citations'],
    ['A department wants its own documents added', 'Treat it as a new connector with a new owner, scope and oversharing review'],
    ['The customer team will run it after you leave', 'Hand over the connector configs, the oversharing report, the eval set and the runbook for a failed sync']])}
<h3>What the searching costs people today</h3>
<p>Suppose 1,500 employees each look for something for 12 minutes a day and at the end ask a colleague anyway. That is 300 hours a day, at 40 euros 12,000. If the assistant only answers a third of it, 4,000 a day are saved.</p>
<p>And on the other side there is a single pay list that the wrong person sees. Nobody can put a number on this. But everybody in the company will still know about it in ten years.</p>
<h3>A second example: the archive of the fishing harbour in Peniche</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Peniche on the west coast of Portugal a cooperative of 180 fishing boats has an office with 60 years of paper. Rules about nets, catch quotas, safety regulations, minutes of meetings, contracts. Whoever had a question asked Dona Lurdes. She was going to retire in June.</p>
<p>Tiago Marreiros from Lisbon was to build an assistant that knows what Dona Lurdes knows. He was given a server with 31,000 files.</p>
<p>First he sorted. 9,000 were scans, of which 1,400 were so pale that the reading out made &ldquo;bacalhau&rdquo; into &ldquo;baealhnu&rdquo;. These he put aside and had a list of them made. 11,000 were copies. The rule about the mesh size of nets was there in 14 versions, from 1987 to 2024, and in the files it hardly ever said that it was no longer valid. Dona Lurdes went through the families with him, for four afternoons. &ldquo;This one. This one was never valid, that was only a draft.&rdquo;</p>
<p>6,200 documents were left.</p>
<p>Then came the permissions. The minutes of the meetings were in a folder that everybody could open. In some there were debts of individual captains, with names. The check found 37 of these. The chairman went red. The folder was closed on the same day, at the source, and not only for the assistant. Contracts between two boats could now only be seen by the two boats.</p>
<p>In the test a young captain asked about the debts of another. The assistant said that it had found nothing in the documents he may see. He tried it four times with different words. Then he laughed and gave up.</p>
<p>For Dona Lurdes there was a day on which she asked it a hundred questions, those which had been asked most often. She marked them with a red pen. 81 right, 11 wrong, and 8 times it had said that it did not know. &ldquo;The eight are better than the eleven&rdquo;, she said. &ldquo;I never made anything up either.&rdquo;</p>
<p>Seven of the eleven came from the pale scans. She read these out aloud, and somebody typed them in.</p>
<p>In May the rule about the closed season for sardines changed. At 10:15 the new document was put on the server. At 10:50 somebody asked, and the answer had the new date in it, with a link to page 2.</p>
<p>In June there was a party at the harbour. The assistant now answers around 40 questions a day. For the ones it does not know, it sends a message to the office. For the first three months it was forwarded to Dona Lurdes. She had asked for this herself.</p>
<h3>A wrong belief: we simply put all the documents in</h3>
<p>&ldquo;We have everything on the server, just let it read it.&rdquo; That would be nice. And technically it is done in one night.</p>
<p>After that you have a machine that knows 14 rules on the same subject, 11,000 copies, the debts of the captains and a letter to a person who has asked to be forgotten. And it answers each question immediately and with a source.</p>
<p>The work is in leaving things out. Which one is valid, who may see it, what is a table and not a text. Nobody sees this work in the finished product. They only notice that the answers are right.</p>
{ladder(
    '<p>The assistant answers from the company\u2019s own documents, but only from the ones you are allowed to open.</p>',
    '<p>Build connectors with delta sync, carry ACLs onto chunks, filter before ranking and cite every answer.</p>',
    '<p>Triage messy files, run an oversharing review, meet a freshness SLA and follow deletes into every copy.</p>',
    '<p>Run permission aware retrieval across several source systems and tenants, with expert evals and a daily regression run the customer owns.</p>')}
{see('rag', 'rg-eval', 'Evaluating RAG', 'Retrieval and answer metrics, taught in full.')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'Turn the expert graded questions into a suite the customer signs off.')}
''', kw=['citations', 'abstain', 'not found', 'threshold', 'metadata filters', 'expert evals', 'handover'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Copy once in full, then only the changes, and move the marker only after storing. Every file gets a way and a reason. Of a family only the current one. The groups come along on every piece, and one filters by the person who asks, before searching. Look for unlocked cupboards before the start and lock them at the source. Follow a deletion into every copy, and count afterwards. Say where it comes from. And say when you do not know.</p>
<p>Something for today: look for one and the same document in your own files. How many versions are there, which one is valid, and who can open it?</p>
{recap([
    '<b>Field RAG</b>: the pipeline is taught elsewhere. The field work is connectors, permissions, messy files, freshness, deletes and an oversharing review.',
    '<b>Connectors</b>: one full crawl, then delta sync from a saved cursor, honouring 429 and Retry-After, resumable after a crash.',
    '<b>Messy files</b>: OCR with a confidence check, slides with notes, tables to SQL, near duplicates and old versions removed.',
    '<b>Permissions</b>: carry source ACLs onto every chunk, sync groups from the IdP, filter before ranking, fail closed when an ACL is missing.',
    '<b>Before launch</b>: find broad groups on sensitive files, fix them in the source, test as several roles, and treat retrieved text as untrusted.',
    '<b>Fresh and erasable</b>: a freshness SLA you measure, and deletes that reach chunks, vectors, caches, evals and traces.',
    '<b>Answers</b>: clickable citations, a data based abstain threshold, and expert graded evals run every day.'],
    'Next: Text-to-SQL on the customer\u2019s warehouse, for the questions documents cannot answer.')}
{grow('Explain why the assistant must not show a pupil the exam answers in the staff room.', 'Build a permission aware index with citations and an abstain rule on a sample corpus.', 'Run a multi source rollout with an oversharing review, a freshness SLA and deletes proven end to end.')}
{lab('Oversharing review on your own files', 'Pick a shared drive you use, or make a folder of ten made up files. List each file with who can open it. Run the oversharing program from this chapter on your list, with your own sensitive words. Fill in the oversharing review template and decide whether you would launch.')}
{files('Two tasks: list the documents a user may see, and find near duplicate pairs.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does RAG let a model do?', ['Train itself overnight', 'Answer from the company\u2019s own documents', 'Run without power', 'Draw pictures'], 1, 'Retrieval.', 'Retrieval augmented generation finds documents and answers from them.')
K.quiz('e', 'What is an ACL on a document?', ['Its file size', 'The list of people or groups allowed to open it', 'Its author\u2019s name', 'A file format'], 1, 'Access control list.', 'The index must carry it onto every chunk.')
K.quiz('e', 'A source system answers HTTP 429. What does the connector do?', ['Retry at once in a loop', 'Wait as long as Retry-After says, then continue', 'Delete the index', 'Ignore it'], 1, 'Too many requests.', 'Honour the wait and keep under the agreed rate.')
K.quiz('m', 'Why filter by permissions before ranking?', ['It is faster to type', 'Hidden text never reaches the prompt and the user gets a full top k from what they may see', 'Ranking is optional', 'Vectors need it'], 1, 'Filter first.', 'Post filtering can leak and can return nothing.')
K.quiz('m', 'A document has no ACL in the export. What should happen?', ['Index it for everyone', 'Do not index it, and list it for the owner', 'Guess the groups', 'Index it for admins only'], 1, 'Fail closed.', 'Missing permissions never mean open.')
K.quiz('m', 'What does a delta sync fetch?', ['Every document every night', 'Only changes since a saved cursor', 'Only deletes', 'Only images'], 1, 'Changes.', 'A full crawl runs once, then deltas keep it fresh.')
K.quiz('m', 'Where do spreadsheets of numbers belong?', ['Chunked into the text index', 'In tables answered by SQL', 'In the answer cache', 'In the prompt as is'], 1, 'Columns and totals.', 'Chunks lose structure, a query keeps it.')
K.quiz('m', 'A salary file is open to Everyone except external users. Your filter works. Is there a problem?', ['No', 'Yes, the assistant will show it to everyone, so the permission must be fixed in the source', 'Only on Fridays', 'Only for managers'], 1, 'Old mistakes.', 'The filter faithfully copies a bad permission.')
K.quiz('h', 'What was EchoLeak?', ['A database outage', 'A zero click prompt injection flaw in Microsoft 365 Copilot, CVE-2025-32711, fixed by Microsoft', 'A hard disk failure', 'A pricing bug'], 1, 'June 2025.', 'Treat retrieved content as untrusted and scope retrieval.')
K.quiz('h', 'A person\u2019s erasure request arrives. Which copies must the RAG system delete?', ['Only the chunk index', 'Chunks, vectors, answer cache, eval cases and stored trace text', 'Nothing, it is only an index', 'Only the source file'], 1, 'Every copy.', 'One missed copy keeps quoting the data.')
K.quiz('h', 'When should an assistant abstain?', ['Never', 'When the best visible retrieval score is below a threshold set from real questions', 'When the user is new', 'When the answer is long'], 1, 'Not found.', 'Say so and route to a person instead of guessing.')
K.quiz('h', 'Two departments are separate legal entities with regulated data. Which index design fits?', ['One index, no filters', 'A separate index per entity', 'A shared cache', 'No index'], 1, 'Physical isolation.', 'A filter bug cannot cross a physical boundary.')
K.quiz('h', 'The first crawl dies at 70 percent after nine hours. What should a good connector do?', ['Restart from zero', 'Resume from the cursor saved after the last written page', 'Skip the rest', 'Ask users to wait a week'], 1, 'Checkpoint.', 'Save the cursor only after a page is safely written.')
K.quiz('x', 'Interview: how would you stop an internal RAG assistant from leaking documents to the wrong staff?', ['Tell users not to ask', 'Carry source ACLs onto chunks, sync groups from the IdP, filter before ranking, fail closed on missing ACLs, and run an oversharing review with the data owner before launch', 'Use a bigger model', 'Turn off citations'], 1, 'Permissions end to end.', 'Interviewers want the source to prompt chain and the pre launch review.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A connector fetches 200 documents per page. How many pages does a full crawl of 9,000 documents need?', '45', 'Divide.', ['9,000 / 200.', '= 45.', eq('45 pages')], check=45)
K.calc('e', 'Morgan Stanley\u2019s document access rose from 20 percent to 80 percent. By how many percentage points?', '60', 'Subtract.', ['80 &minus; 20.', '= 60.', eq('60 percentage points')], check=60)
K.calc('m', 'A source allows 120 requests a minute. Each request returns 200 documents. How many minutes does a crawl of 600,000 documents take at the limit?', '25', 'Documents per minute first.', ['Per minute: 120 &times; 200 = 24,000.', '600,000 / 24,000.', eq('25 minutes')], check=25)
K.calc('m', 'Two documents share 6 shingles. Together they have 10 distinct shingles. What is their Jaccard similarity?', '0.6', 'Shared over all.', ['Intersection = 6.', 'Union = 10.', eq('6 / 10 = 0.6')], check=0.6)
K.calc('m', 'An edit lands in the source at minute 10 and in the index at minute 95. The freshness SLA is 60 minutes. By how many minutes is it late?', '25', 'Lag minus SLA.', ['Lag = 95 &minus; 10 = 85.', '85 &minus; 60.', eq('25 minutes over the SLA')], check=25)
K.calc('h', 'An oversharing scan of 40,000 documents finds 2 percent open to broad groups, and a quarter of those look sensitive. How many go to the owner?', '200', 'Two steps.', ['Broad: 40,000 &times; 0.02 = 800.', 'Sensitive: 800 / 4.', eq('200 documents')], check=200)
K.calc('h', 'A test set has 50 answerable and 50 unanswerable questions. A threshold keeps 46 answerable and wrongly answers 6 unanswerable ones. What share of all 100 questions is handled correctly, in percent?', '90', 'Right answers plus right abstains.', ['Answered correctly: 46.', 'Abstained correctly: 50 &minus; 6 = 44.', eq('(46 + 44) / 100 = 90 percent')], check=90)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('visible', 'e', 'Which documents may this user see',
         '<p>Write <code>visible(user_groups, docs)</code>. user_groups is a list of group names. docs is a dict from document id to a list of groups allowed to open it. Return a sorted list of the ids the user may open: those that share at least one group with the user. A document with an empty group list is never visible.</p>',
         '''
def visible(user_groups, docs):
    # your code here
    pass
''', [('visible(["all"], {"a": ["all"], "b": ["hr"]})', ['a']),
      ('visible(["all", "hr"], {"b": ["hr"], "a": ["all"], "c": []})', ['a', 'b']),
      ('visible([], {"a": ["all"]})', []),
      ('visible(["fin"], {"x": ["fin", "execs"], "y": ["execs"]})', ['x'])],
         '''
def visible(user_groups, docs):
    mine = set(user_groups)
    return sorted(d for d, groups in docs.items() if mine & set(groups))
''', 'A set intersection that is not empty means the user may open it.', '<p>This is the pre filter. It runs before any ranking, so hidden text never reaches the prompt.</p>')
K.assign('neardup', 'm', 'Find near duplicate pairs',
         '<p>Write <code>near_dups(texts, threshold)</code>. texts is a list of strings. Treat each text as the set of its lower case words. For every pair i &lt; j, compute the Jaccard similarity: the size of the intersection divided by the size of the union. Return a list of <code>[i, j]</code> pairs whose similarity is at least threshold, in order of i then j. Two empty texts are not duplicates.</p>',
         '''
def near_dups(texts, threshold):
    # your code here
    pass
''', [('near_dups(["a b c", "a b c", "x y"], 0.9)', [[0, 1]]),
      ('near_dups(["a b c d", "a b c e", "q"], 0.6)', [[0, 1]]),
      ('near_dups(["a b c d", "a b c e"], 0.7)', []),
      ('near_dups(["", ""], 0.5)', []),
      ('near_dups(["Pay Day", "pay day", "PAY day"], 1.0)', [[0, 1], [0, 2], [1, 2]])],
         '''
def near_dups(texts, threshold):
    sets = [set(t.lower().split()) for t in texts]
    out = []
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            union = sets[i] | sets[j]
            if union and len(sets[i] & sets[j]) / len(union) >= threshold:
                out.append([i, j])
    return out
''', 'Guard against an empty union before you divide.', '<p>Dropping duplicates before indexing stops one document crowding out every other source in the top results.</p>')

K.must('Field RAG', 'The pipeline is taught in the RAG subject. At a customer the work is connectors, permissions, messy files, freshness, deletes and an oversharing review.')
K.must('Delta sync', 'One full crawl, then changes since a saved cursor. Honour 429 and Retry-After, and save the cursor only after a page is written.')
K.must('Filter first', 'Carry source ACLs onto every chunk, sync groups from the IdP, filter before ranking and fail closed when an ACL is missing.')
K.must('Oversharing', 'Before launch, find sensitive files open to broad groups and fix them in the source. Retrieved text is untrusted input.')
K.must('Deletes everywhere', 'A delete or an erasure request reaches chunks, vectors, caches, eval cases and stored traces. Measure freshness lag against the SLA.')
K.must('Abstain', 'Below a threshold set from real questions, say not found and route to a person. Every answer carries clickable citations.')

T = K.topic(
    slug='fd-ragfield', topic='fd-ragfield', step=(2, 'AI in the field', 'fd-b2', 'LLM apps, RAG and agents inside a company, proved with evals the customer signs off.', 'Advanced'),
    title='RAG on the customer\u2019s messy documents', short='RAG in the field', badge='3.6', minutes=55,
    lead='The field side of RAG: connectors with delta sync and throttling, permissions carried from the source into the index, messy files, an oversharing review before launch, freshness and deletes that reach every copy, and answers that cite or abstain.',
    desc='field RAG, connectors, delta sync, HTTP 429, document ACL, permission aware retrieval, pre filter, oversharing, EchoLeak, OCR, near duplicates, freshness SLA, right to erasure, citations, abstain threshold',
    summary='Connectors, permissions, messy files, oversharing, freshness, deletes and citations: what RAG needs inside a real company.',
    keywords=['RAG', 'ACL', 'oversharing', 'delta sync', 'freshness'],
    recap='<p>Get the documents out safely, keep each person\u2019s permissions, clean the files, stay fresh, follow deletes, and cite or abstain.</p>',
    added='2026-12-19')
