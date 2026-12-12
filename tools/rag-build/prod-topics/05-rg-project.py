# Production 2.2: capstone project. Brings together the earlier chapters of this subject. The schema was run in PGlite
# with pgvector 0.8.7 at build time (HNSW with vector_cosine_ops, a generated tsvector column with a GIN index, hybrid
# search fused with reciprocal rank fusion at k = 60, as in the hybrid search chapter). Effort estimates are a guide.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-project')
K = Kit()

K.code('mini', r'''
# The capstone in miniature: ingest, chunk, hybrid search, answer with citations, evaluate
import math, re
from collections import Counter

HANDBOOK = """# Leave
Staff get 25 days of paid leave a year. Unused leave of up to 5 days carries over.
# Expenses
Claim travel expenses within 30 days. Keep every receipt.
# Laptops
IT replaces laptops every 4 years. Report a lost laptop to IT at once."""

def chunks(md):                                   # one chunk per sentence, with its heading
    out, head = [], ""
    for line in md.splitlines():
        if line.startswith("# "):
            head = line[2:]
        else:
            out += [(head, s.strip()) for s in re.findall(r"[^.]+\.", line)]
    return out

def words(t):
    return [w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in {"a", "of", "to", "the", "at", "up", "every", "how", "do", "i", "my", "many"}]

C = chunks(HANDBOOK)
df = Counter(w for h, b in C for w in set(words(h + " " + b)))

def keyword(q):                                   # idf weighted word match
    s = [(sum(math.log(len(C) / df[w]) for w in set(words(q)) & set(words(h + " " + b))), i) for i, (h, b) in enumerate(C)]
    return [i for sc, i in sorted(s, reverse=True) if sc > 0]

def meaning(q):                                   # stand in for vector search: heading match first
    return sorted(range(len(C)), key=lambda i: -len(set(words(q)) & set(words(C[i][0] + " " + C[i][1]))))

def hybrid(q, k=2):
    score = Counter()
    for ranked in (keyword(q), meaning(q)):
        for r, i in enumerate(ranked, start=1):
            score[i] += 1 / (60 + r)
    return [i for i, s in score.most_common(k)]

golden = {"How many leave days carry over?": 1, "When must I claim expenses?": 2, "What if I lose my laptop?": 5}
hits = 0
for q, want in golden.items():
    top = hybrid(q)
    hits += want in top
    print(f"{q:34} -> [1] {C[top[0]][1]}")
print(f"hit rate@2: {hits}/{len(golden)}")
''', long=True)

PLAN_TS = '''// Track the capstone milestones and what each one must prove
type Milestone = { name: string; proof: string; done: boolean };

const plan: Milestone[] = [
  { name: "Ingest and chunk", proof: "documents and chunks tables filled, hashes stored", done: true },
  { name: "Hybrid search", proof: "recall@5 on 30 golden questions", done: true },
  { name: "Answer with citations", proof: "every [n] checked, I do not know works", done: false },
  { name: "Evaluate in CI", proof: "gate fails on a 2 point drop", done: false },
  { name: "Ship and watch", proof: "dashboard with no answer rate and p95", done: false },
];

const done = plan.filter(m => m.done).length;
console.log(`${done} of ${plan.length} milestones done`);
for (const m of plan) console.log(m.done ? "[x]" : "[ ]", m.name.padEnd(22), "proof:", m.proof);'''

SCHEMA = '''CREATE TABLE documents (
  id serial PRIMARY KEY, source text UNIQUE, title text,
  groups text[] DEFAULT '{all}', content_hash text, updated_at timestamptz DEFAULT now()
);
CREATE TABLE chunks (
  id serial PRIMARY KEY,
  doc_id int REFERENCES documents ON DELETE CASCADE,
  heading text,
  body text,
  model text DEFAULT 'embeddinggemma',
  embedding vector(3),
  tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', coalesce(heading, '') || ' ' || body)) STORED
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON chunks USING gin (tsv);
INSERT INTO documents (source, title) VALUES ('handbook.md', 'Staff handbook');
INSERT INTO chunks (doc_id, heading, body, embedding) VALUES
  (1, 'Leave', 'Staff get 25 days of paid leave a year.', '[0.9,0.1,0.1]'),
  (1, 'Leave', 'Unused leave of up to 5 days carries over.', '[0.8,0.2,0.1]'),
  (1, 'Expenses', 'Claim travel expenses within 30 days with receipts.', '[0.1,0.9,0.2]');
WITH v AS (SELECT id, row_number() OVER (ORDER BY embedding <=> '[0.85,0.15,0.1]') AS r
           FROM chunks ORDER BY embedding <=> '[0.85,0.15,0.1]' LIMIT 20),
     k AS (SELECT id, row_number() OVER (ORDER BY ts_rank_cd(tsv, q) DESC) AS r
           FROM chunks, websearch_to_tsquery('english', 'leave carry over') q WHERE tsv @@ q LIMIT 20)
SELECT c.id, c.heading, c.body,
       round((coalesce(1.0 / (60 + v.r), 0) + coalesce(1.0 / (60 + k.r), 0))::numeric, 5) AS rrf
FROM v FULL OUTER JOIN k USING (id) JOIN chunks c USING (id)
ORDER BY rrf DESC
LIMIT 3;'''

LAB_SETUP = '''
CREATE TABLE documents (id serial PRIMARY KEY, source text UNIQUE, title text);
CREATE TABLE chunks (id serial PRIMARY KEY, doc_id int REFERENCES documents ON DELETE CASCADE, heading text, body text,
  embedding vector(3), tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', coalesce(heading, '') || ' ' || body)) STORED);
INSERT INTO documents (source, title) VALUES ('handbook.md', 'Staff handbook');
INSERT INTO chunks (doc_id, heading, body, embedding) VALUES
  (1, 'Leave', 'Staff get 25 days of paid leave a year.', '[0.9,0.1,0.1]'),
  (1, 'Leave', 'Unused leave of up to 5 days carries over.', '[0.8,0.2,0.1]'),
  (1, 'Expenses', 'Claim travel expenses within 30 days with receipts.', '[0.1,0.9,0.2]');
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Build Ask the Handbook', f'''
{talk('Time to build something real from start to finish. The capstone is Ask the Handbook, an assistant that answers staff questions from a company handbook, cites the exact section, and says so when the handbook has no answer. It touches every part of this subject: ingestion and chunking, pgvector and keyword search, fusion and re-ranking, citations, evaluation, freshness, security and monitoring. Use your own documents if you have permission, or a public handbook or policy set. The animation turns your project’s requirements into a first design.')}
{wwh('A capstone is an end to end RAG application with a written design, a golden set, measured results and a short demo.',
     'Employers want proof that you can ship and measure a system, not only follow a tutorial.',
     'Follow five milestones, each with a proof: ingest, search, answer, evaluate, ship and watch.')}
{viz('rgproject')}
''', kw=['capstone', 'project', 'portfolio', 'end to end'])

K.lesson('design', 'The design and the schema', f'''
{talk('Write one page of design before any code: who the users are, what documents, how often they change, who may read what, and the targets, such as recall at 5 above 0.85 on your golden set and p95 under two seconds. Then the schema. One table for documents with source, title, groups and a content hash. One for chunks with the heading, the text, the model name, a vector column with an HNSW index, and a generated full text column with a GIN index. Deleting a document deletes its chunks automatically through ON DELETE CASCADE.')}
{pg('The capstone schema and a hybrid query', SCHEMA, {1: 'Documents carry source, groups for permissions and a content hash for sync.', 9: 'The model name records which embedding model made each vector.', 11: 'PostgreSQL keeps the full text column up to date by itself.', 13: 'HNSW for meaning, cosine distance.', 14: 'GIN for keywords.', 26: 'Reciprocal rank fusion of the two lists, k = 60.'}, setup_sql='')}
{pglab('Keyword search on the capstone schema', 'Return the <b>id</b> and <b>heading</b> of chunks whose <code>tsv</code> matches <code>websearch_to_tsquery(&#39;english&#39;, &#39;receipts&#39;)</code>, ordered by id.',
       "SELECT id, heading\nFROM chunks\nORDER BY id;",
       "SELECT id, heading\nFROM chunks\nWHERE tsv @@ websearch_to_tsquery('english', 'receipts')\nORDER BY id;",
       setup_sql=LAB_SETUP, hint='Use the @@ match operator between tsv and the query.')}
''', kw=['design document', 'schema', 'HNSW', 'GIN', 'generated column', 'ON DELETE CASCADE', 'targets'])

K.lesson('build', 'Five milestones', f'''
{talk('Build in five milestones and prove each one before moving on. First ingest and chunk, with hashes. Second hybrid search, proved by recall at 5 on 30 golden questions. Third answers with citations and a working I do not know. Fourth an evaluation script in CI that fails on a drop. Fifth ship it, even just on your own machine, with a small dashboard. The program below runs the whole idea in miniature, with an idf weighted keyword search and a stand in for vector search, so you can see every piece fit together.')}
{run('mini')}
{ts('milestones.ts', PLAN_TS, {4: 'Each milestone names the evidence that proves it is done.', 12: 'Count finished milestones.'})}
{steps('Milestones and proof', ['<b>Ingest.</b> Documents and chunks tables filled, hashes stored, deletes cascade.', '<b>Search.</b> Hybrid search with recall@5 measured on 30 golden questions.', '<b>Answer.</b> Grounded prompt, verified citations, I do not know for questions outside the handbook.', '<b>Evaluate.</b> A CI script that compares runs per question and fails on drops.', '<b>Ship.</b> A small web page or command line app, plus a dashboard of no answer rate and p95.'])}
''', kw=['milestones', 'golden set', 'hybrid search', 'citations', 'CI', 'dashboard'])

K.lesson('show', 'Showing your work', f'''
{talk('A project nobody can see does not help your career. Put the code in a public repository with a clear README: what it does, how to run it in a few commands, the design page, a diagram of the pipeline, and a results table with your golden set numbers before and after each improvement. Record a two minute demo that shows a normal answer with citations, a question it correctly refuses, and the dashboard. Be honest about limits. Interviewers trust a project that says what still fails.')}
{table(['README section', 'What to include'], [
    ['What and why', 'One paragraph on the problem and the users'],
    ['Run it', 'Install and start in a few commands, for example uv sync then uv run app.py'],
    ['Design', 'The one page design and a pipeline diagram'],
    ['Results', 'Recall@5, groundedness and p95 before and after each change'],
    ['Limits', 'What still fails and what you would try next'],
    ['Data', 'Where the documents came from and that you may use them']])}
{note('Only use documents you are allowed to publish. A public handbook, open government policies or your own notes are safe choices.', 'warn')}
''', kw=['README', 'portfolio', 'demo', 'results table', 'GitHub'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners finish a working question and answer script. Intermediate learners add hybrid search, citations and a golden set. Professionals add CI evaluation, freshness, permissions and monitoring. Experts add re-ranking, query rewriting, graph retrieval where needed, and write up the trade offs with numbers.')}
{ladder(
    '<p>A script that answers from your documents.</p>',
    '<p>Hybrid search, citations, golden set numbers.</p>',
    '<p>CI gate, sync, permissions, dashboard.</p>',
    '<p>Re-ranking, rewrites, graphs where justified, and a written trade off study.</p>')}
{grow('Finish milestone 1 and 2.', 'Finish all five milestones.', 'Add a measured improvement study to the README.')}
{lab('Ask the Handbook', 'Build the five milestones on your lab stack: PostgreSQL with pgvector, embeddinggemma and llama3.2 through Ollama, and Python or TypeScript. Publish the repository with the README sections from this chapter.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'The capstone, <b>Ask the Handbook</b>, uses every part of this subject.',
    'Write a <b>one page design</b> with targets before coding.',
    'Schema: documents with groups and hashes, chunks with model, <b>HNSW</b> and a generated <b>tsvector</b> with GIN.',
    'Five milestones, each with <b>proof</b>: ingest, search, answer, evaluate, ship.',
    'Publish with a README, results table, honest limits and a short demo.'],
    'Production and careers 2.3: careers and revision.')}
{files('Two tasks: reciprocal rank fusion of two lists, and a milestone progress check.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does Ask the Handbook do when the handbook has no answer?', ['Guesses', 'Says it does not know', 'Searches the web', 'Crashes'], 1, 'Grounding.', 'Refusal is a feature.')
K.quiz('e', 'Why write a design page first?', ['Rules', 'It fixes users, data, permissions and targets before code', 'For marks', 'It is not needed'], 1, 'Clarity.', 'Targets guide choices.')
K.quiz('e', 'ON DELETE CASCADE on chunks.doc_id means', ['Nothing', 'Deleting a document deletes its chunks', 'Chunks cannot be deleted', 'Documents are copied'], 1, 'Cascade.', 'Sync deletes for free.')
K.quiz('e', 'A generated tsvector column', ['Must be updated by hand', 'Is kept up to date by PostgreSQL', 'Holds vectors', 'Is slow'], 1, 'GENERATED ALWAYS AS.', 'STORED.')
K.quiz('m', 'Which index type serves the tsvector column?', ['HNSW', 'GIN', 'B-tree', 'IVFFlat'], 1, 'Full text.', 'GIN.')
K.quiz('m', 'The proof for the search milestone is', ['It runs', 'Recall@5 on golden questions', 'Fast typing', 'A screenshot'], 1, 'Measured.', '30 questions.')
K.quiz('m', 'Why store the model name on each chunk?', ['Style', 'To know which embedding model made each vector during migrations', 'Licensing', 'Speed'], 1, 'Versions.', 'Freshness chapter.')
K.quiz('m', 'In the RRF query, a chunk found only by keyword search gets', ['Nothing', 'Only its keyword term, 1 / (60 + rank)', 'Double score', 'An error'], 1, 'coalesce to 0.', 'FULL OUTER JOIN.')
K.quiz('h', 'Why include limits in the README?', ['Modesty', 'It shows judgement and makes the results believable', 'Required by GitHub', 'Length'], 1, 'Honesty.', 'Interviewers notice.')
K.quiz('h', 'Which documents are safe for a public capstone?', ['Any company files', 'Public handbooks, open policies or your own notes', 'Customer emails', 'Payroll'], 1, 'Permission.', 'Publish only what you may.')
K.quiz('x', 'Interview: tell us about a RAG project you built.', ['It used AI', 'Problem and users, design with targets, hybrid search and citations, golden set numbers before and after changes, CI gate, monitoring, and what still fails', 'It was big', 'It used the newest model'], 1, 'Story with numbers.', 'Proof at each step.')

K.calc('e', 'Recall@5 target 0.85, golden set of 40. Questions that must hit?', '34', 'Multiply.', ['0.85 &times; 40.', 'At least.', eq('34')], check=34)
K.calc('e', '5 milestones, 2 done. Percent done?', '40', 'Share.', ['2 / 5.', 'Times 100.', eq('40%')], check=40)
K.calc('m', 'RRF of a chunk ranked 1 by keyword and 2 by vector, k = 60. 5 decimals?', '0.03252', 'Sum both.', ['1/61 = 0.016393.', '1/62 = 0.016129.', eq('0.03252')], check=round(1 / 61 + 1 / 62, 5), tol=0.00001)
K.calc('m', 'A chunk only in the vector list at rank 1. RRF, 5 decimals?', '0.01639', 'One term.', ['1/61.', 'Keyword term is 0.', eq('0.01639')], check=round(1 / 61, 5), tol=0.00001)
K.calc('h', 'Handbook of 120 pages, about 6 chunks a page, 768 dims as vector. MB for vectors, 2 decimals?', '2.22', '3,080 bytes each.', ['720 chunks.', '720 &times; 3,080 = 2,217,600 bytes.', eq('2.22 MB')], check=2.22, tol=0.01)
K.calc('h', 'Recall@5 rose from 0.72 to 0.86. Points gained?', '14', 'Difference times 100.', ['0.86 - 0.72 = 0.14.', 'Times 100.', eq('14 points')], check=14)

K.assign('rrf2', 'e', 'Fuse two lists',
         '<p>Write <code>rrf(a, b, k=60)</code> that fuses two ranked lists of ids with reciprocal rank fusion (rank from 1) and returns ids sorted by score, highest first, ties by id.</p>',
         '''
def rrf(a, b, k=60):
    # your code here
    pass
''', [('rrf(["c2", "c1"], ["c1", "c3"])', ['c1', 'c2', 'c3']), ('rrf(["x"], [])', ['x']), ('rrf([], [])', [])],
         '''
def rrf(a, b, k=60):
    s = {}
    for ranked in (a, b):
        for r, d in enumerate(ranked, start=1):
            s[d] = s.get(d, 0) + 1 / (k + r)
    return sorted(s, key=lambda d: (-s[d], d))
''', 'Loop over both lists and add 1 / (k + rank).', '<p>The same fusion as the SQL query.</p>')
K.assign('progress', 'm', 'Milestone progress',
         '<p>Write <code>next_milestone(plan)</code>. <code>plan</code> is a list of <code>(name, done)</code> pairs in order. Return the name of the first milestone not done, or <code>"shipped"</code> if all are done.</p>',
         '''
def next_milestone(plan):
    # your code here
    pass
''', [('next_milestone([("ingest", True), ("search", False), ("answer", False)])', 'search'), ('next_milestone([("a", True)])', 'shipped'), ('next_milestone([("a", False), ("b", True)])', 'a')],
         '''
def next_milestone(plan):
    for name, done in plan:
        if not done:
            return name
    return "shipped"
''', 'Return the first name whose flag is False.', '<p>Work in order and prove each step.</p>')

K.must('Capstone', 'Ask the Handbook: grounded answers with citations and an honest I do not know.')
K.must('Design', 'One page: users, documents, change rate, permissions, and targets such as recall@5 and p95.')
K.must('Schema', 'documents (groups, hash) and chunks (model, HNSW vector, generated tsvector with GIN, ON DELETE CASCADE).')
K.must('Milestones', 'Ingest, search, answer, evaluate, ship, each with a measured proof.')
K.must('Show it', 'README with run steps, design, results table, limits and a short demo, using documents you may publish.')

T = K.topic(
    slug='rg-project', topic='rg-project', step=(2, 'Watch, build and grow', 'rg-r2', 'Monitor a live system, build a capstone project and plan your career.', 'Production and careers'),
    title='Capstone: Ask the Handbook', short='Capstone project', badge='2.2', minutes=60,
    lead='An end to end project that uses the whole subject: a design page with targets, a PostgreSQL schema with HNSW and full text indexes, hybrid search with fusion, cited answers, a golden set in CI, and a README that shows your results.',
    desc='capstone project, RAG application, design document, schema, HNSW, GIN, generated tsvector, hybrid search, RRF, citations, golden set, CI, portfolio, README',
    summary='Design, schema, five milestones with proof, and a public write up.',
    keywords=['capstone', 'RAG project', 'portfolio', 'schema', 'milestones'],
    recap='<p>Build it end to end, prove each milestone with numbers, and show your work honestly.</p>',
    added='2026-12-07')
