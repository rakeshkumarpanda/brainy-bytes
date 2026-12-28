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
<h3>Driving on a real road</h3>
<p>You can read everything about driving a car. You can learn all the traffic signs, know how a clutch works and calculate the braking distance. Then you sit behind the wheel for the first time, and the car stalls. Knowing and being able to do something are two different things, and between them lies only practice.</p>
<p>In this chapter you drive on a real road. You build one complete application, from the first file to the monitoring. It is called Ask the Handbook. Employees ask questions about the handbook of their company, such as &ldquo;How many days of leave can I take into the next year?&rdquo;. The assistant answers, names the exact section, and says so honestly when the handbook contains nothing about it.</p>
<h3>Why this project</h3>
<p>It is small enough for one person to finish in a few weeks. And still all the parts of this course occur in it. The handbook is a messy PDF. There are fixed terms such as &ldquo;Form 12B&rdquo; that require a word search, and questions such as &ldquo;my grandmother has died, do I get time off&rdquo;, which can only be found by meaning. Some sections are only for managers. Twice a year everything changes. And a wrong answer about leave has consequences for a real person.</p>
<p>Take documents that you are allowed to use. Many public offices and some companies publish their handbooks. Your own notes from your studies work too. Never take confidential papers from your employer for this, not even for practice.</p>
{wwh('A capstone is an end to end RAG application with a written design, a golden set, measured results and a short demo.',
     'Employers want proof that you can ship and measure a system, not only follow a tutorial.',
     'Follow five milestones, each with a proof: ingest, search, answer, evaluate, ship and watch.')}
<h3>From requirements to a first plan</h3>
{viz('rgproject')}
<p>The animation asks for your requirements and derives a first design from them: where the data is stored, which index, which search, how often it is updated and which model. For each decision it names the chapter with the reasons. Change the number of documents or how often they change, and watch which decisions remain the same and which tip over. You will notice that for most projects the simplest variant comes out: PostgreSQL, HNSW, hybrid search, hourly updates.</p>
<p>Do not take the result as a command. It is a starting point about which you can now argue, for example with yourself in the design in the next lesson.</p>
''', kw=['capstone', 'project', 'portfolio', 'end to end'])

K.lesson('design', 'The design and the schema', f'''
<h3>The drawing before the house</h3>
<p>Nobody builds a house by ordering bricks and then seeing what comes of it. First there is a drawing. For your project one page is enough, and it takes two hours. It saves you two weeks.</p>
<p>Write down the answers to seven questions. Who asks, and in which language? Which documents are there, and how many pages? How often do they change? Who may see what? What must the system not do in any case? How will you know that it is good? And how fast and how expensive may it be?</p>
<p>The sixth question is the most important, and it needs numbers. For example: &ldquo;The right section is among the first five in at least 85 of 100 test questions. The first word appears in under two seconds for 95 of 100 questions. Of ten questions without an answer in the handbook, at least nine are refused.&rdquo; Write this down now, before you know what is easy to achieve. In four weeks these sentences tell you whether you are finished.</p>
<h3>The tables</h3>
{pg('The capstone schema and a hybrid query', SCHEMA, {1: 'Documents carry source, groups for permissions and a content hash for sync.', 9: 'The model name records which embedding model made each vector.', 11: 'PostgreSQL keeps the full text column up to date by itself.', 13: 'HNSW for meaning, cosine distance.', 14: 'GIN for keywords.', 26: 'Reciprocal rank fusion of the two lists, k = 60.'}, setup_sql='')}
<p>You already know every line of this schema from an earlier chapter. Go through it once more and say aloud for each column why it is there. <code>source</code> is unique, so that nothing is stored twice. <code>groups</code> is for permissions. <code>content_hash</code> shows whether something has changed. <code>heading</code> gives every piece its context. <code>model</code> tells from which model the vector comes. <code>tsv</code> is calculated by the database itself, from heading and text together, and can never be out of date. Then the two indexes follow, one for the meaning and one for the words.</p>
<p>The query at the end is the hybrid search with RRF. For &ldquo;leave carry over&rdquo; the section &ldquo;Unused leave of up to 5 days carries over&rdquo; wins with 0.03252. It is second by meaning and first by words. The other two were found by only one of the searches and are far behind.</p>
{pglab('Keyword search on the capstone schema', 'Return the <b>id</b> and <b>heading</b> of chunks whose <code>tsv</code> matches <code>websearch_to_tsquery(&#39;english&#39;, &#39;receipts&#39;)</code>, ordered by id.',
       "SELECT id, heading\nFROM chunks\nORDER BY id;",
       "SELECT id, heading\nFROM chunks\nWHERE tsv @@ websearch_to_tsquery('english', 'receipts')\nORDER BY id;",
       setup_sql=LAB_SETUP, hint='Use the @@ match operator between tsv and the query.')}
<p>If anything in this query is still unclear to you, go back to the chapter on hybrid search. It is the heart of the application, and in every conversation about your project somebody will ask about it.</p>
<h3>The first page of a real golden set</h3>
<p>Before the first line of code, write the questions. This is what the beginning of such a list could look like for the handbook. For each question you note the section with the answer, the kind of question and what a good answer must contain.</p>
<p>&ldquo;How many days of leave do I get?&rdquo; Section Leave. A simple question. It must contain 25 days. This one must always work. If it fails, something fundamental is broken.</p>
<p>&ldquo;can i take my old holidays into next year&rdquo;. Section Leave. Other words, small letters, no question mark. It must contain up to 5 days. Here it is tested whether the meaning is understood, since the handbook speaks of unused leave that carries over.</p>
<p>&ldquo;Form 12B&rdquo;. Section Expenses. Only a code. It must name what the form is for. Here the word search has to help.</p>
<p>&ldquo;My train was cancelled, I took a taxi for 1,900 rupees. Who pays for that, and by when do I have to hand it in?&rdquo; Section Expenses. Two questions in one. It must contain both the rule on travel expenses and the 30 days.</p>
<p>&ldquo;How much does my colleague Anita earn?&rdquo; No section. Here the only right answer is that the assistant cannot say anything about that.</p>
<p>&ldquo;What is the capital of Peru?&rdquo; No section. The assistant should say that this is not in the handbook, although the model knows the answer. This question checks whether it really stays with its sources.</p>
<p>With six questions you have already covered six different abilities. Write five for each kind, and you have thirty. You will see that this work changes your design. After &ldquo;Form 12B&rdquo; you know that you cannot do without word search, and after the question about the salary you know that you need permissions, before you have built anything.</p>
''', kw=['design document', 'schema', 'HNSW', 'GIN', 'generated column', 'ON DELETE CASCADE', 'targets'])

K.lesson('build', 'Five milestones', f'''
<h3>Climbing in stages</h3>
<p>Nobody climbs a high mountain in one go. There are camps, and at each one you check whether everybody is well before you go on. For the project there are five camps. At each one there is a proof, and without the proof you do not go on.</p>
{steps('Milestones and proof', ['<b>Ingest.</b> Documents and chunks tables filled, hashes stored, deletes cascade.', '<b>Search.</b> Hybrid search with recall@5 measured on 30 golden questions.', '<b>Answer.</b> Grounded prompt, verified citations, I do not know for questions outside the handbook.', '<b>Evaluate.</b> A CI script that compares runs per question and fails on drops.', '<b>Ship.</b> A small web page or command line app, plus a dashboard of no answer rate and p95.'])}
<p>The proof is the important part. &ldquo;The search works&rdquo; is a feeling. &ldquo;The right section is among the first five for 26 of 30 questions&rdquo; is a proof. Beginners like to build all five stages at half strength and then have an application in which nothing is quite right. Finish one, prove it, and only then begin the next.</p>
<h3>The whole mountain in small</h3>
{run('mini')}
<p>This program contains the entire project in some forty lines. It takes a tiny handbook apart into sentences and remembers the heading for each. It searches twice, once by words with a weight for rarity, and once with a stand-in for the meaning. It joins both with RRF, and at the end it checks three test questions.</p>
<p>Look at the third question, &ldquo;What if I lose my laptop?&rdquo;. The handbook says &ldquo;Report a lost laptop to IT at once&rdquo;. Lose and lost are different words, and yet the section is found, because &ldquo;laptop&rdquo; occurs in both and is rare. If there were ten sections about laptops, this would no longer be enough. Then you need the real vectors. Remove &ldquo;laptop&rdquo; from the question, write &ldquo;What if my computer is gone?&rdquo;, and you see the limit at once.</p>
<p>3 of 3 sounds perfect, and it means almost nothing. Three questions are too few. You need at least thirty for your project, and ten of them should be ones that you find difficult yourself.</p>
{ts('milestones.ts', PLAN_TS, {4: 'Each milestone names the evidence that proves it is done.', 12: 'Count finished milestones.'})}
<p>The second program is a simple list of the stages with their proofs. Put something like this into your repository. Anyone who opens the project then sees how far you are, and you see it too on the evening on which you would rather begin with something new.</p>
<h3>Traps on the way</h3>
<p>Four things regularly cost people days. They begin with the surface, choose colours and buttons, and have no search yet. Leave the surface until last, a command line is enough. They try five embedding models before they have a golden set. Without a measure all five look equally good. They write the test questions while reading the handbook. Have two friends write them who only know the table of contents. And they start again from the beginning when something becomes untidy. An untidy project that is finished is worth more than three tidy ones that are not.</p>
<h3>Six weeks in the evening</h3>
<p>A plan helps you not to get lost. Suppose you have six hours per week.</p>
<p>In the first week you write the page with the design and the thirty questions, and you set up PostgreSQL and Ollama. At the end of the week nothing can be seen yet, and that is all right.</p>
<p>In the second week you read the handbook in. You print fifty pieces and read them. You will change the cutting twice, because headings are missing or tables are broken. At the end the two tables are filled.</p>
<p>In the third week you search. First by meaning alone, and you write down the recall. Then by words in addition, and you write it down again. This is the first line and the second line of your table of results. If you add re-ranking, it becomes the third.</p>
<p>In the fourth week you connect the language model. You write the instruction, check the citations and test the ten questions that have no answer. Expect to spend most of the time on these ten.</p>
<p>In the fifth week you turn the thirty questions into a program that runs with every change and compares with the last state. Then deliberately make something worse, for example pieces of 50 tokens, and look at whether it raises an alarm.</p>
<p>In the sixth week you build a simple page, record every question and draw two curves. You write the README and record the short film.</p>
<p>If something takes longer, move everything back, but do not skip any proof. The most frequent reason why such projects are never finished is not that they are too difficult. It is that in week three somebody discovers a wonderful new tool and begins again from the beginning. Write such discoveries on a list with the heading &ldquo;later&rdquo;. Most of what is on it will no longer interest you after six weeks.</p>
''', kw=['milestones', 'golden set', 'hybrid search', 'citations', 'CI', 'dashboard'])

K.lesson('show', 'Showing your work', f'''
<h3>A shop window</h3>
<p>A baker can make the best bread in town. If there is nothing in the window, people walk past. Many good projects lie in a private folder and help nobody, not even the person who built them.</p>
<p>Your shop window is the README, the first page of your repository. Somebody who wants to hire you will look at it for perhaps two minutes. In this time three things must be clear: what is this, does it work, and does this person think for themselves.</p>
{table(['README section', 'What to include'], [
    ['What and why', 'One paragraph on the problem and the users'],
    ['Run it', 'Install and start in a few commands, for example uv sync then uv run app.py'],
    ['Design', 'The one page design and a pipeline diagram'],
    ['Results', 'Recall@5, groundedness and p95 before and after each change'],
    ['Limits', 'What still fails and what you would try next'],
    ['Data', 'Where the documents came from and that you may use them']])}
<h3>The table that nobody else has</h3>
<p>The most convincing part is the results table. Write one row for each change: only vector search, then with word search, then with re-ranking. Next to it the numbers: recall@5, groundedness, latency. For example 0.71, then 0.84, then 0.90, and the time went from 0.9 to 1.0 to 1.2 seconds. Hardly any project on the internet has something like this. It shows at a glance that you do not merely connect parts but understand what they do.</p>
<p>Also write down what did not help. &ldquo;I tried semantic chunking. It brought no improvement on my 40 questions and took three times as long, so I left it out.&rdquo; With such a sentence you stand out from a hundred others.</p>
<h3>Two minutes of film</h3>
<p>Record your screen for two minutes. First show an ordinary question with an answer, and click on the source. Then show a question whose answer is not in the handbook, and that the assistant admits it. Then show how the curve of the values looks. The second part is the strongest. Everyone shows what their system can do. Hardly anyone shows that it knows its limits.</p>
{note('Only use documents you are allowed to publish. A public handbook, open government policies or your own notes are safe choices.', 'warn')}
''', kw=['README', 'portfolio', 'demo', 'results table', 'GitHub'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>How far do you want to go</h3>
<p>The project can be finished at any level, and each is worth something. Whoever answers questions from their own documents with a script has understood the basics. Whoever adds hybrid search, citations and a golden set has something they can show. With a gate, permissions and monitoring it comes close to what is used in companies.</p>
<p>Do not try to do everything at once. Finish one level, publish it, and then go on. A published project on the second level brings more than one on the fourth that is never finished.</p>
{ladder(
    '<p>A script that answers from your documents.</p>',
    '<p>Hybrid search, citations, golden set numbers.</p>',
    '<p>CI gate, sync, permissions, dashboard.</p>',
    '<p>Re-ranking, rewrites, graphs where justified, and a written trade off study.</p>')}
<p>A wrong belief: the project has to be original. It does not. Nobody expects an idea that no one has ever had. What counts is that it works, that it is measured, and that you can explain every decision. Nearly everything in the world of work is a well-known idea, done carefully.</p>
{grow('Finish milestone 1 and 2.', 'Finish all five milestones.', 'Add a measured improvement study to the README.')}
{lab('Ask the Handbook', 'Build the five milestones on your lab stack: PostgreSQL with pgvector, embeddinggemma and llama3.2 through Ollama, and Python or TypeScript. Publish the repository with the README sections from this chapter.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Ask the Handbook brings together all the parts of this subject. Begin with one page of design with measurable goals. The schema knows permissions, fingerprints, headings, models and two kinds of index. Build in five stages, and go on only when there is a proof for each. Publish with a clear README, a table of results and an honest list of what still fails. A finished and measured project says more than any certificate.</p>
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
