# pgvector and vector databases 3.3: a RAG app on pgvector in Python and TypeScript. Checked against pgvector-python
# 0.5.1 (pgvector.psycopg register_vector and register_vector_async, binary COPY with set_types as in its loading
# example, numpy arrays), psycopg 3.3 and psycopg_pool (ConnectionPool with a configure callback), FastAPI, the pgvector
# npm package 0.3.1 (pgvector/pg registerTypes, toSql, pg.Pool onConnect), node-postgres 8.23 (parameterised $1
# queries), the Ollama API (/api/embed, /api/chat, ollama Python and JavaScript libraries, embeddinggemma 768 dims,
# llama3.2), and OWASP guidance on parameterised queries.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup

chapter('rg-pgapp')
K = Kit()

K.code('mini', r'''
# The whole RAG app in one small program: chunk, embed, store, search, build the prompt.
# A toy embedding (counting letters) stands in for a real model so it runs anywhere.
import math

DOCS = {
    "refunds.md": "Refunds go back to your card. They take 5 to 7 working days. Gift cards cannot be refunded.",
    "delivery.md": "Orders ship within 2 days. Delivery to villages can take a week. Track orders in the app.",
}

def chunks(text, size=2):
    sents = [s.strip() + "." for s in text.split(".") if s.strip()]
    return [" ".join(sents[i:i + size]) for i in range(0, len(sents), size)]

def embed(text):
    v = [0.0] * 26
    for ch in text.lower():
        if "a" <= ch <= "z":
            v[ord(ch) - 97] += 1
    n = math.sqrt(sum(x * x for x in v)) or 1
    return [x / n for x in v]

table = []                                            # stands in for: INSERT INTO chunks ...
for doc, text in DOCS.items():
    for i, body in enumerate(chunks(text)):
        table.append({"doc": doc, "part": i, "body": body, "embedding": embed(body)})

def search(question, k=2):                            # stands in for: ORDER BY embedding <=> $1 LIMIT k
    q = embed(question)
    scored = [(1 - sum(a * b for a, b in zip(q, r["embedding"])), r) for r in table]
    return sorted(scored, key=lambda s: s[0])[:k]

question = "How long do refunds take?"
hits = search(question)
context = "\n".join(f"[{n}] ({r['doc']}) {r['body']}" for n, (_, r) in enumerate(hits, start=1))
print(f"Stored {len(table)} chunks")
print("Answer only from the sources. Cite them like [1].")
print(context)
print("Question:", question)
''', long=True)

K.code('batch', r'''
# Embed in batches: fewer calls, and retries only resend one batch
def batches(items, size):
    for i in range(0, len(items), size):
        yield items[i:i + size]

texts = [f"chunk {i}" for i in range(1, 251)]
calls = 0
for batch in batches(texts, 64):
    calls += 1
    print(f"call {calls}: {len(batch)} texts, first is {batch[0]!r}")
print("calls:", calls, "instead of", len(texts))
''')

PROMPT_TS = '''// Build the prompt with numbered sources, and turn [n] citations back into links
type Hit = { doc: string; body: string; distance: number };

function buildPrompt(question: string, hits: Hit[]): string {
  const sources = hits.map((h, i) => `[${i + 1}] (${h.doc}) ${h.body}`).join("\\n");
  return `Answer only from the sources. Cite them like [1]. If they do not say, reply "I don't know".\\n${sources}\\nQuestion: ${question}`;
}

function citations(answer: string, hits: Hit[]): string[] {
  const used = new Set([...answer.matchAll(/\\[(\\d+)\\]/g)].map((m) => Number(m[1])));
  return [...used].filter((n) => n >= 1 && n <= hits.length).map((n) => hits[n - 1].doc);
}

const hits: Hit[] = [
  { doc: "refunds.md", body: "Refunds take 5 to 7 working days.", distance: 0.12 },
  { doc: "delivery.md", body: "Orders ship within 2 days.", distance: 0.41 },
];
console.log(buildPrompt("How long do refunds take?", hits));
console.log(citations("Refunds take 5 to 7 working days [1].", hits));'''

SCHEMA = '''CREATE TABLE documents (
  id         bigserial PRIMARY KEY,
  source     text NOT NULL UNIQUE,           -- file path or URL
  title      text,
  owner_team text NOT NULL,                  -- used for permission filters
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE chunks (
  id          bigserial PRIMARY KEY,
  document_id bigint NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  part        int    NOT NULL,
  body        text   NOT NULL,
  embedding   vector(3) NOT NULL,           -- vector(768) for embeddinggemma
  UNIQUE (document_id, part)
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON documents (owner_team);

INSERT INTO documents (source, title, owner_team) VALUES
  ('refunds.md', 'Refunds', 'support'), ('salary.md', 'Salary bands', 'hr');
INSERT INTO chunks (document_id, part, body, embedding) VALUES
  (1, 0, 'Refunds take 5 to 7 working days.', '[0.9,0.1,0.1]'),
  (1, 1, 'Gift cards cannot be refunded.',    '[0.7,0.2,0.3]'),
  (2, 0, 'Salary bands are reviewed in April.', '[0.2,0.1,0.9]');

-- The app's search query: join to documents, filter by permission, return what the prompt needs
SELECT d.source, c.part, c.body, round((c.embedding <=> '[0.85,0.1,0.2]')::numeric, 3) AS distance
FROM chunks c JOIN documents d ON d.id = c.document_id
WHERE d.owner_team = ANY (ARRAY['support'])
ORDER BY c.embedding <=> '[0.85,0.1,0.2]'
LIMIT 3;

-- Re-ingesting a changed file: delete its old chunks in the same transaction as the new insert
BEGIN;
DELETE FROM chunks WHERE document_id = 1;
INSERT INTO chunks (document_id, part, body, embedding) VALUES (1, 0, 'Refunds take 3 to 5 working days.', '[0.9,0.1,0.1]');
UPDATE documents SET updated_at = now() WHERE id = 1;
COMMIT;
SELECT part, body FROM chunks WHERE document_id = 1;'''

INGEST_PY = '''# ingest.py  (uv add "psycopg[binary]" pgvector ollama numpy)
import pathlib
import numpy as np
import ollama
import psycopg
from pgvector.psycopg import register_vector

DSN = "postgresql://postgres:lab@localhost:5432/postgres"

def chunk(text, size=800, overlap=100):
    return [text[i:i + size] for i in range(0, len(text), size - overlap)]

with psycopg.connect(DSN) as conn:
    register_vector(conn)
    for path in pathlib.Path("docs").glob("*.md"):
        parts = chunk(path.read_text(encoding="utf-8"))
        vecs = ollama.embed(model="embeddinggemma", input=parts)["embeddings"]   # one call per file
        with conn.transaction():
            doc_id = conn.execute(
                "INSERT INTO documents (source, title, owner_team) VALUES (%s, %s, %s) "
                "ON CONFLICT (source) DO UPDATE SET updated_at = now() RETURNING id",
                (str(path), path.stem, "support")).fetchone()[0]
            conn.execute("DELETE FROM chunks WHERE document_id = %s", (doc_id,))
            with conn.cursor().copy("COPY chunks (document_id, part, body, embedding) FROM STDIN WITH (FORMAT BINARY)") as copy:
                copy.set_types(["int8", "int4", "text", "vector"])
                for n, (body, vec) in enumerate(zip(parts, vecs)):
                    copy.write_row([doc_id, n, body, np.array(vec, dtype=np.float32)])
        print(f"{path.name}: {len(parts)} chunks")'''

API_PY = '''# api.py  (uv add fastapi uvicorn psycopg_pool)  run: uv run uvicorn api:app --reload
import numpy as np
import ollama
from fastapi import FastAPI
from psycopg_pool import ConnectionPool
from pgvector.psycopg import register_vector

pool = ConnectionPool("postgresql://postgres:lab@localhost:5432/postgres", configure=register_vector)
app = FastAPI()

SQL = """SELECT d.source, c.body, c.embedding <=> %(q)s AS distance
         FROM chunks c JOIN documents d ON d.id = c.document_id
         WHERE d.owner_team = ANY(%(teams)s)
         ORDER BY c.embedding <=> %(q)s LIMIT %(k)s"""

@app.get("/ask")
def ask(question: str, k: int = 5):
    q = np.array(ollama.embed(model="embeddinggemma", input=question)["embeddings"][0], dtype=np.float32)
    with pool.connection() as conn:
        hits = conn.execute(SQL, {"q": q, "teams": ["support"], "k": k}).fetchall()
    sources = "\\n".join(f"[{i}] ({s}) {b}" for i, (s, b, _) in enumerate(hits, start=1))
    prompt = f"Answer only from the sources. Cite them like [1].\\n{sources}\\nQuestion: {question}"
    answer = ollama.chat(model="llama3.2", messages=[{"role": "user", "content": prompt}])["message"]["content"]
    return {"answer": answer, "sources": [s for s, _, _ in hits]}'''

API_TS = '''// search.ts  (npm i pg pgvector ollama)  run: node search.ts "How long do refunds take?"
import pg from "pg";
import pgvector from "pgvector/pg";
import ollama from "ollama";

const pool = new pg.Pool({
  connectionString: "postgresql://postgres:lab@localhost:5432/postgres",
  onConnect: async (client) => await pgvector.registerTypes(client),
});

const question = process.argv[2] ?? "How long do refunds take?";
const { embeddings } = await ollama.embed({ model: "embeddinggemma", input: question });
const { rows } = await pool.query(
  `SELECT d.source, c.body, c.embedding <=> $1 AS distance
     FROM chunks c JOIN documents d ON d.id = c.document_id
    WHERE d.owner_team = ANY($2)
    ORDER BY c.embedding <=> $1 LIMIT 5`,
  [pgvector.toSql(embeddings[0]), ["support"]],
);
const sources = rows.map((r, i) => `[${i + 1}] (${r.source}) ${r.body}`).join("\\n");
const reply = await ollama.chat({
  model: "llama3.2",
  messages: [{ role: "user", content: `Answer only from the sources. Cite them like [1].\\n${sources}\\nQuestion: ${question}` }],
  stream: true,
});
for await (const part of reply) process.stdout.write(part.message.content);
await pool.end();'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'The shape of a RAG app', f'''
{talk('A RAG app on pgvector has two halves. Ingest runs whenever documents change: read the files, cut them into chunks, embed the chunks and store them. Ask runs for every question: embed the question, find the nearest chunks with one SQL query, put them in a prompt and let a language model answer with citations. The animation follows one question and shows where the time goes. Usually the model writing the answer is the slow part, which is why streaming the answer word by word makes such a difference to how fast the app feels.')}
{wwh('A pgvector RAG app is two programs around one database: ingest (chunk, embed, store) and ask (embed, search, prompt, answer).',
     'Keeping it this simple makes every step testable and every answer traceable to stored chunks.',
     'Use a pooled database connection, parameterised queries, batched embedding calls, transactions for re-ingest, permission filters in SQL and a streamed answer.')}
{viz('rgflow')}
{run('mini')}
''', kw=['RAG app', 'ingest', 'ask', 'architecture', 'streaming', 'latency'])

K.lesson('schema', 'A schema for documents and chunks', f'''
{talk('Store documents and chunks in two tables. The documents table holds one row per file or page: where it came from, its title, who may read it and when it changed. The chunks table holds the pieces, each with its embedding and a link back to its document. A delete on a document removes its chunks automatically. When a file changes, delete its old chunks and insert the new ones in one transaction, so a question never sees half old and half new text. Press Step to try the real schema and the app’s search query, including the permission filter.')}
{pg('Documents, chunks and the search query', SCHEMA, {2: 'One row per source document.', 5: 'Permission filters use this column.', 13: 'ON DELETE CASCADE removes chunks with their document.', 32: 'Only teams the user belongs to.', 39: 'Delete and insert in one transaction: no half updated document.'})}
{note('Put the permission filter in the SQL itself. Never fetch every match and hide some later in application code, because a bug there would leak private text into a prompt.', 'warn')}
''', kw=['schema', 'documents table', 'chunks table', 'foreign key', 'ON DELETE CASCADE', 'permission filter', 'transaction'])

K.lesson('python', 'The Python app', f'''
{talk('In Python, psycopg 3 is the standard PostgreSQL driver and the pgvector package adds the vector type to it with register_vector. The ingest script reads Markdown files, cuts them into chunks, embeds each file’s chunks in one call to Ollama and loads them with binary COPY, which is much faster than many inserts. The API uses FastAPI and a connection pool whose configure callback registers the vector type on every new connection. Run these on your lab from Foundations 1.5.')}
{setup('Python packages', [
    ['Create', '<code>uv init ragapp</code> then <code>cd ragapp</code>'],
    ['Add', '<code>uv add "psycopg[binary]" psycopg_pool pgvector ollama numpy fastapi uvicorn</code>'],
    ['Models', '<code>ollama pull embeddinggemma</code> and <code>ollama pull llama3.2</code>'],
    ['Schema', 'Run the CREATE TABLE statements from lesson 2 with vector(768).'],
    ['Run', '<code>uv run ingest.py</code>, then <code>uv run uvicorn api:app --reload</code> and open /ask?question=...']])}
{show('ingest.py', INGEST_PY, {5: 'register_vector lets psycopg send numpy arrays as vectors.', 10: 'Character chunks with overlap. The chunking chapter does better.', 16: 'One embedding call per file, not per chunk.', 18: 'Upsert the document and get its id.', 22: 'Remove old chunks inside the same transaction.', 23: 'Binary COPY is the fastest way to load rows.'}, 'python')}
{show('api.py', API_PY, {7: 'configure runs register_vector on every pooled connection.', 10: 'Named parameters: values are never pasted into SQL text.', 19: 'Embed the question with the same model as the chunks.', 21: 'Borrow a connection from the pool and give it back.', 24: 'llama3.2 answers from the numbered sources.'}, 'python')}
{run('batch')}
''', kw=['psycopg', 'pgvector-python', 'register_vector', 'COPY', 'FastAPI', 'ConnectionPool', 'Ollama'])

K.lesson('ts', 'The TypeScript app', f'''
{talk('In Node.js, node-postgres is the common driver, and the pgvector package adds registerTypes and toSql. A pool with an onConnect hook registers the vector type for every connection. Values go in as $1 and $2 parameters, so a user’s question can never change the SQL. The Ollama JavaScript library streams the answer, so the user sees words while the model is still writing. The second program runs here and shows the prompt builder and citation check on their own.')}
{show('search.ts', API_TS, {6: 'onConnect registers the vector type for every new pooled connection.', 12: 'The same embedding model as ingest.', 14: '$1 and $2 are parameters, never string concatenation.', 20: 'toSql turns the number array into vector text.', 25: 'stream: true returns parts as they are written.'}, 'typescript')}
{ts('prompt.ts', PROMPT_TS, {4: 'Number every source so the model can cite it.', 9: 'Find [n] markers in the answer.', 10: 'Keep only numbers that point at a real source.'})}
{note('Node.js 22.18 and later run .ts files directly by stripping types. Older versions need a flag or a tool like tsx.', 'tip')}
''', kw=['node-postgres', 'pgvector npm', 'registerTypes', 'toSql', 'TypeScript', 'streaming', 'parameters'])

K.lesson('good', 'Habits of a solid app', f'''
{talk('A handful of habits separate a demo from an app people can trust. Use the same embedding model for chunks and questions, and store which model made each vector. Pool connections. Batch embedding calls and retry them politely. Use parameters for every value. Filter by permission in SQL. Re-ingest inside transactions. Stream answers. Log the question, the chunk ids returned and the answer, so you can debug a bad answer later. The Building RAG and Production parts go deeper into each of these.')}
{versus('Demo against app', ['Topic', 'Demo', 'App'], [
    ['Connections', 'New connection per question', 'A pool, vector type registered on connect'],
    ['SQL', 'Strings glued together', 'Parameters for every value'],
    ['Embeddings', 'One call per chunk', 'Batches, retries, model name stored'],
    ['Updates', 'Insert again, duplicates pile up', 'Upsert document, replace chunks in a transaction'],
    ['Access', 'Everyone sees everything', 'Permission filter inside the query'],
    ['Answers', 'Wait for the full text', 'Streamed, with checked citations and logs']],
    'Every row on the right is a few lines of code.')}
{see('genai', 'ga-rag', 'Generative AI: the RAG pattern', 'How RAG fits with prompting, tools and agents in a wider LLM application.')}
''', kw=['best practices', 'pooling', 'parameterised queries', 'logging', 'model version', 'retries'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners run one script that searches and prints. Intermediate learners split ingest from ask and add a schema. Professionals add pools, parameters, permissions, transactions and streaming. Experts run the app as a service with observability, evaluation and safe model upgrades.')}
{ladder(
    '<p>One script: embed, search, print.</p>',
    '<p>Ingest and ask programs, documents and chunks tables.</p>',
    '<p>Pools, COPY loads, permission filters, transactions, streaming, citations.</p>',
    '<p>A service with logs, metrics, evaluation, background re-ingest and model migrations.</p>')}
{grow('Run a search script.', 'Build an ingest and ask app.', 'Run RAG as a reliable service.')}
{pglab('Search only what the user may read', 'The <code>documents</code> and <code>chunks</code> tables from lesson 2 exist. Return <b>source</b> and <b>body</b> of the <b>2</b> chunks nearest by cosine distance to <code>[0.2,0.1,0.9]</code>, but only from documents whose <code>owner_team</code> is <b>hr</b> or <b>support</b>, nearest first.',
       "SELECT d.source, c.body FROM chunks c JOIN documents d ON d.id = c.document_id ORDER BY c.id LIMIT 2;",
       """SELECT d.source, c.body
FROM chunks c JOIN documents d ON d.id = c.document_id
WHERE d.owner_team = ANY (ARRAY['hr', 'support'])
ORDER BY c.embedding <=> '[0.2,0.1,0.9]'
LIMIT 2;""", setup_sql=SCHEMA.split('-- The app')[0], hint='Join, filter with = ANY (ARRAY[...]), order by &lt;=&gt;, LIMIT 2.')}
{lab('Your own docs assistant', 'Put ten Markdown files of your own notes in a docs folder. Run ingest.py, start api.py and ask five questions. For each answer, check that every [n] citation points at a chunk that really says it.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Two halves</b>: ingest (chunk, embed, store) and ask (embed, search, prompt, answer).',
    '<b>Schema</b>: documents and chunks, ON DELETE CASCADE, permission columns.',
    '<b>Python</b>: psycopg 3, register_vector, binary COPY, FastAPI with a pool.',
    '<b>TypeScript</b>: pg Pool with registerTypes on connect, toSql, $1 parameters, streaming.',
    '<b>Habits</b>: same model both sides, batches, transactions, filters in SQL, logs.'],
    'pgvector and vector databases 4.1: Pinecone.')}
{files('Two tasks: batch a list for embedding calls, and extract citation numbers from an answer.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What are the two halves of a RAG app?', ['Login and logout', 'Ingest and ask', 'Read and write', 'Train and test'], 1, 'Two programs.', 'Ingest stores, ask answers.')
K.quiz('e', 'Which Python call teaches psycopg about vectors?', ['psycopg.vector()', 'register_vector(conn)', 'conn.vector = True', 'import vector'], 1, 'From pgvector.psycopg.', 'Once per connection.')
K.quiz('e', 'Why stream the answer?', ['Cheaper', 'The user sees words sooner while the model writes', 'Better accuracy', 'Required by SQL'], 1, 'Perceived speed.', 'Time to first word.')
K.quiz('m', 'Why must chunks and questions use the same embedding model?', ['Speed', 'Vectors from different models live in different spaces and cannot be compared', 'Licensing', 'Size'], 1, 'Same space.', 'Store the model name too.')
K.quiz('m', 'Fastest way to load many rows from Python?', ['Many INSERTs', 'Binary COPY', 'One giant string', 'UPDATE'], 1, 'COPY.', 'pgvector-python has an example.')
K.quiz('m', 'In node-postgres, how do you pass the question vector?', ['Concatenate into SQL', 'As a $1 parameter with pgvector.toSql', 'In a comment', 'In the URL'], 1, 'Parameters.', 'Never glue strings.')
K.quiz('m', 'Why delete old chunks and insert new ones in one transaction?', ['Speed', 'So no question sees a half updated document', 'SQL requires it', 'To save disk'], 1, 'Atomic.', 'All or nothing.')
K.quiz('h', 'Where should the permission filter live?', ['In the prompt', 'In the SQL WHERE clause', 'In the browser', 'Nowhere'], 1, 'Before text leaves the database.', 'Never hide results later.')
K.quiz('h', 'What does the pool configure callback do in api.py?', ['Sets passwords', 'Runs register_vector on each new connection', 'Builds indexes', 'Streams answers'], 1, 'Per connection setup.', 'onConnect in Node.')
K.quiz('h', 'An answer cites [4] but only 3 sources were given. Best handling?', ['Show it', 'Drop or flag the invalid citation, and log it', 'Crash', 'Ignore citations'], 1, 'Validate.', 'Check every [n] against the list.')
K.quiz('x', 'Interview: the RAG endpoint takes 3 seconds. Where do you look first and why?', ['The index', 'Measure each stage. The model usually dominates, so stream, pick a faster model, or cap output, then check embedding and SQL time', 'The network card', 'Restart'], 1, 'Measure stages.', 'Optimise the biggest one.')

K.calc('e', '250 chunks in batches of 64. Calls?', '4', 'Round up.', ['250 / 64 = 3.9.', 'Round up.', eq('4 calls')], check=4)
K.calc('e', 'Embed 60 ms, search 15 ms, prompt 2 ms, model 2,400 ms. Total ms?', '2477', 'Add.', ['60 + 15 + 2 = 77.', 'Add 2,400.', eq('2,477 ms')], check=2477)
K.calc('m', 'Same, but streamed with first word after 400 ms of the model. When does the user see words (ms)?', '477', 'Before model plus first word time.', ['77 ms before the model.', '400 ms to first word.', eq('477 ms')], check=477)
K.calc('m', 'Retrieval share of 2,477 ms (embed + search)? Percent, 1 decimal.', '3.0', '75 / 2477.', ['60 + 15 = 75 ms.', '75 / 2,477 = 0.0303.', eq('3.0%')], check=round(75 / 2477 * 100, 1), tol=0.05)
K.calc('h', '20 requests per second, each holds a connection 20 ms. Busy connections on average?', '0.4', 'Rate &times; time.', ['20 per second.', '0.02 s each.', eq('0.4 connections')], check=0.4, tol=0.001)
K.calc('h', 'Same app, connection held for the whole 2.5 s request. Busy connections?', '50', 'Rate &times; time.', ['20 per second.', '2.5 s each.', eq('50 connections: release before calling the model')], check=50)

K.assign('batches', 'e', 'Batch for embedding calls',
         '<p>Write <code>make_batches(items, size)</code> that returns a list of lists, each at most size long, keeping order.</p>',
         '''
def make_batches(items, size):
    # your code here
    pass
''', [('make_batches([1, 2, 3, 4, 5], 2)', [[1, 2], [3, 4], [5]]), ('make_batches([], 3)', []), ('make_batches(["a"], 64)', [['a']])],
         '''
def make_batches(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]
''', 'Slice with a step of size.', '<p>Every embedding API has a batch limit. Batching cuts calls and cost.</p>')
K.assign('cites', 'm', 'Check citations',
         '<p>Write <code>valid_citations(answer, n_sources)</code>. Find every [number] in the answer and return the sorted list of distinct numbers between 1 and n_sources. Use the re module.</p>',
         '''
import re

def valid_citations(answer, n_sources):
    # your code here
    pass
''', [('valid_citations("Refunds take 5 days [1]. Gift cards [2][1].", 3)', [1, 2]), ('valid_citations("See [4] and [0].", 3)', []), ('valid_citations("No sources.", 2)', [])],
         '''
import re

def valid_citations(answer, n_sources):
    nums = {int(m) for m in re.findall(r"\\[(\\d+)\\]", answer)}
    return sorted(n for n in nums if 1 <= n <= n_sources)
''', 'Use re.findall with a group around the digits.', '<p>Flag answers whose citations point at nothing.</p>')

K.must('Shape', 'Ingest (read, chunk, embed in batches, COPY into chunks) and ask (embed, one SQL query, prompt, streamed answer).')
K.must('Schema', 'documents (source, owner, updated_at) and chunks (document_id, part, body, embedding), ON DELETE CASCADE.')
K.must('Python', 'psycopg 3 plus pgvector.psycopg.register_vector, ConnectionPool(configure=register_vector), binary COPY.')
K.must('TypeScript', 'pg.Pool with onConnect registerTypes, pgvector.toSql, $1 parameters, Ollama stream: true.')
K.must('Safety', 'Same model both sides, permission filter in SQL, re-ingest in a transaction, validate citations, log ids.')

T = K.topic(
    slug='rg-pgapp', topic='rg-pgapp', step=(1, 'pgvector in depth', 'rg-p1', 'Store, index and query vectors in PostgreSQL, and build an app on top.', 'pgvector and vector databases'),
    title='A RAG app on pgvector in Python and TypeScript', short='pgvector app', badge='3.3', minutes=60,
    lead='Build a complete RAG app on pgvector: a documents and chunks schema with permission filters, an ingest script with batched embeddings and binary COPY, a FastAPI service with a connection pool, and a TypeScript version that streams the answer.',
    desc='RAG app, pgvector Python, psycopg, register_vector, COPY, FastAPI, ConnectionPool, node-postgres, pgvector npm, registerTypes, toSql, Ollama, streaming, citations, permission filter, schema design',
    summary='Ingest and ask programs, a document schema with permissions, Python and TypeScript code, and habits of a solid app.',
    keywords=['RAG app', 'psycopg', 'node-postgres', 'FastAPI', 'streaming'],
    recap='<p>Two small programs and two tables make a real RAG app. Good habits make it trustworthy.</p>',
    added='2026-12-07')
