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
<h3>The kitchen and the dining room</h3>
<p>A restaurant has two kinds of work. In the morning, when no guest is there, the kitchen buys vegetables, washes them, cuts them and puts them into labelled boxes in the refrigerator. In the evening, when the guests are there, everything has to be quick. The cook takes the right boxes, prepares the dish and sends it out. Nobody would begin to buy and wash the vegetables only when the guest has ordered.</p>
<p>A RAG application is divided in exactly this way. The morning work is called ingest. It reads the documents, cuts them into chunks, turns each one into a vector and stores it all. It may take a while, because nobody is waiting for it. The evening work is called ask. A question arrives, the matching chunks are fetched, and a language model writes the answer. Here every second counts.</p>
<p>The two halves are separate programs. They never talk to each other. They only meet in the database: one writes, the other reads. This is a great advantage, because you can test, restart and improve each one on its own.</p>
{wwh('A pgvector RAG app is two programs around one database: ingest (chunk, embed, store) and ask (embed, search, prompt, answer).',
     'Keeping it this simple makes every step testable and every answer traceable to stored chunks.',
     'Use a pooled database connection, parameterised queries, batched embedding calls, transactions for re-ingest, permission filters in SQL and a streamed answer.')}
<h3>A whole application on one page</h3>
<p>Before we take real tools, look at the complete process in a small program that runs here. It has no database and no real model. A list takes the place of the table, and the &ldquo;embedding&rdquo; only counts the letters. That is a poor embedding, but it shows how the parts fit together.</p>
{run('mini')}
<p>Read the output from the top. Two documents became 4 chunks. Then you see the text that would go to the language model: an instruction, two numbered sources and the question. The first source contains the answer, 5 to 7 working days. The model does not have to know anything. It only has to read and to formulate.</p>
<p>The comments in the program say which line will later be replaced by which SQL statement. The rest of the chapter does nothing but this: replace each toy part with a real one.</p>
<h3>Where the seconds go</h3>
<p>If you want to make an application faster, you first have to know where the time goes. The animation follows a single question and stops the time at each station.</p>
{viz('rgflow')}
<p>Turning the question into a vector took 60 milliseconds and the search in the database 15. Then the language model wrote for 2,400 milliseconds. Of 2.5 seconds in total, the retrieval accounted for 3 percent.</p>
<p>Two things follow from this. If somebody wants to spend a week making the search twice as fast, it will bring 7 milliseconds, and no one will notice. And the most effective trick costs nothing at all: show the answer while it is being written. In the animation the first words appear after 477 milliseconds. The whole answer still takes 2.5 seconds, but the user is already reading. This is called streaming.</p>
''', kw=['RAG app', 'ingest', 'ask', 'architecture', 'streaming', 'latency'])

K.lesson('schema', 'A schema for documents and chunks', f'''
<h3>Books and pages</h3>
<p>In a library there is a card for each book: title, author, shelf. The individual pages do not have cards with the title and author on them again. They belong to a book, and that is enough.</p>
<p>We do the same. The table <code>documents</code> has one row for each file or web page. The table <code>chunks</code> has one row for each piece of text, with its vector and the number of the document to which it belongs. If you put the title and the owner into every chunk, you would have to change 80 rows whenever a document gets a new owner. With two tables you change one.</p>
<h3>Each line has a reason</h3>
{pg('Documents, chunks and the search query', SCHEMA, {2: 'One row per source document.', 5: 'Permission filters use this column.', 13: 'ON DELETE CASCADE removes chunks with their document.', 32: 'Only teams the user belongs to.', 39: 'Delete and insert in one transaction: no half updated document.'})}
<p>Let us go through the most important parts. The column <code>source</code> is UNIQUE. So the same file cannot be entered twice, not even if the ingest runs twice. <code>owner_team</code> tells who may read the document, and it has its own index because every question filters by it. <code>UNIQUE (document_id, part)</code> makes sure that the third piece of a document exists only once.</p>
<p><code>ON DELETE CASCADE</code> means: if a document is deleted, then all its chunks disappear with it. Without these words you would have to remember it yourself, and one day someone forgets. Then the search finds pieces of a document that officially no longer exists. With laws on data protection this can be a real problem.</p>
<h3>The query that everything is about</h3>
<p>The SELECT in the middle is the heart of the application. It joins the chunks with their documents, keeps only those of the permitted teams, sorts by distance and returns what the prompt needs: the source, the text and the distance.</p>
<p>In the output there are two rows about refunds. The document with the salary bands belongs to the team hr and is missing, although it is in the same table. The person asking does not even learn that it exists.</p>
{note('Put the permission filter in the SQL itself. Never fetch every match and hide some later in application code, because a bug there would leak private text into a prompt.', 'warn')}
<h3>Changing without a gap</h3>
<p>What happens when a document is changed? The old pieces must go and the new ones must come in. If you do this in two separate steps, there is a short moment in which the document has no pieces at all. A question that arrives in this moment gets the answer &ldquo;I do not know that&rdquo;. If the program crashes between the two steps, the gap remains for ever.</p>
<p>So both steps are put into one transaction, between BEGIN and COMMIT. For everyone else the old pieces are visible until the very last moment, and then all the new ones at once. In the example the text changes from &ldquo;5 to 7&rdquo; to &ldquo;3 to 5 working days&rdquo;, and nobody ever sees an in-between state.</p>
<p>One more detail: turn the texts into vectors before you begin the transaction. The model needs seconds for it, and a transaction should be open for as short a time as possible.</p>
''', kw=['schema', 'documents table', 'chunks table', 'foreign key', 'ON DELETE CASCADE', 'permission filter', 'transaction'])

K.lesson('python', 'The Python app', f'''
<h3>What the tools are called</h3>
<p>For Python you need a driver that talks to PostgreSQL. It is called psycopg, and version 3 is the current one. The package pgvector teaches it the new type. Ollama runs the models on your own computer, so that nothing leaves the house and nothing costs money. FastAPI makes a web address out of a function.</p>
{setup('Python packages', [
    ['Create', '<code>uv init ragapp</code> then <code>cd ragapp</code>'],
    ['Add', '<code>uv add "psycopg[binary]" psycopg_pool pgvector ollama numpy fastapi uvicorn</code>'],
    ['Models', '<code>ollama pull embeddinggemma</code> and <code>ollama pull llama3.2</code>'],
    ['Schema', 'Run the CREATE TABLE statements from lesson 2 with vector(768).'],
    ['Run', '<code>uv run ingest.py</code>, then <code>uv run uvicorn api:app --reload</code> and open /ask?question=...']])}
<h3>The morning work</h3>
{show('ingest.py', INGEST_PY, {5: 'register_vector lets psycopg send numpy arrays as vectors.', 10: 'Character chunks with overlap. The chunking chapter does better.', 16: 'One embedding call per file, not per chunk.', 18: 'Upsert the document and get its id.', 22: 'Remove old chunks inside the same transaction.', 23: 'Binary COPY is the fastest way to load rows.'}, 'python')}
<p>Although the program is short, it contains four decisions that matter.</p>
<p>It sends all the pieces of a file to the model in one call. A model on a graphics card can process many texts almost as quickly as one. The other solution, one call per piece, would be many times slower. The next program shows how to divide large amounts into groups.</p>
<p>It uses the upsert that you know: if the document already exists, then only the date is updated and the id is returned. The word RETURNING saves a second query.</p>
<p>It deletes the old pieces and writes the new ones in the same transaction.</p>
<p>And it uses COPY in binary form to write. Here the numbers travel as 4 bytes each and not as text such as &ldquo;0.0312745&rdquo;. That is smaller, and nobody has to convert it back and forth. The line <code>set_types</code> tells the database which kinds of values are coming.</p>
{run('batch')}
<p>250 texts become 4 calls instead of 250. The last group has only 58. There is a second reason for groups besides speed. If a call fails, because the service is overloaded for a moment, you only have to repeat this group and not everything. How large a group may be is written in the documentation of the model. Between 32 and 256 is usual.</p>
<h3>The evening work</h3>
{show('api.py', API_PY, {7: 'configure runs register_vector on every pooled connection.', 10: 'Named parameters: values are never pasted into SQL text.', 19: 'Embed the question with the same model as the chunks.', 21: 'Borrow a connection from the pool and give it back.', 24: 'llama3.2 answers from the numbered sources.'}, 'python')}
<p>The most important word in this file is pool. Opening a connection to PostgreSQL takes several milliseconds and a few megabytes of memory on the server. If every question opened its own and closed it again, then with 500 users the database would be busy with nothing but greeting. A pool holds, for example, 10 connections open and lends them out. You borrow one, ask your question and give it back. In Python the <code>with</code> takes care of giving it back, even when an error occurs.</p>
<p><code>configure=register_vector</code> is called once for each new connection. If you forget it, the driver does not know what to do with a vector and returns it as text.</p>
<p>Look at how the values get into the query: <code>%(q)s</code> and <code>%(teams)s</code> are placeholders. The driver transmits the query and the values separately. If somebody asks a question that contains SQL, then it remains a question and does not become a command.</p>
<p>In this example the team is fixed as &ldquo;support&rdquo;. In a real application it comes from the login of the user, and never from the address or a field of the form. Otherwise anybody could simply write &ldquo;hr&rdquo; there.</p>
<p>Note also the order: first the question is embedded, and only then is a connection borrowed. If you did it the other way round, the connection would be blocked while the model is calculating, and with 10 connections the application would come to a standstill with the eleventh user.</p>
<h3>What happens when a part fails</h3>
<p>In the program everything goes well. In real life the model does not answer one day, because it is being restarted or because fifty people are asking at the same time. What does your user see then?</p>
<p>Without preparation they see a spinning circle for a minute and then an error page. So set a time limit for each call to another service. If the embedding has not arrived after two seconds, it will usually not arrive after thirty either. A time limit is not impatience. It protects your own program, because every waiting request keeps memory and perhaps even a connection occupied. If a hundred of them wait, then your application stands still too, although it is not broken itself.</p>
<p>After that decide what to do in place of the failed step. If the language model does not answer, you still have the texts that were found. Show them with the sentence: &ldquo;I cannot write a summary at the moment. These sections fit your question.&rdquo; For many users this is nearly as good. If the embedding fails, you can still search by words, since PostgreSQL does not need a model for that. Only if the database itself fails is there nothing left to show, and then a clear message is better than a blank page.</p>
<p>Try this out deliberately. Stop Ollama while your application is running, and ask a question. What you see then is what your users will see one day.</p>
''', kw=['psycopg', 'pgvector-python', 'register_vector', 'COPY', 'FastAPI', 'ConnectionPool', 'Ollama'])

K.lesson('ts', 'The TypeScript app', f'''
<h3>The same thing in another language</h3>
<p>The structure stays the same in TypeScript. Only the names are different. The driver is called <code>pg</code>, and the pool is built in. <code>onConnect</code> corresponds to <code>configure</code>, and the placeholders are called $1 and $2.</p>
{show('search.ts', API_TS, {6: 'onConnect registers the vector type for every new pooled connection.', 12: 'The same embedding model as ingest.', 14: '$1 and $2 are parameters, never string concatenation.', 20: 'toSql turns the number array into vector text.', 25: 'stream: true returns parts as they are written.'}, 'typescript')}
<p>Two places are worth a closer look. <code>pgvector.toSql</code> makes the text form with square brackets from the list of numbers. And <code>stream: true</code> together with <code>for await</code> is the streaming from the first lesson. As soon as the model has a few words ready, they are printed. In a web application you would send them to the browser at this point.</p>
{note('Node.js 22.18 and later run .ts files directly by stripping types. Older versions need a flag or a tool like tsx.', 'tip')}
<h3>Checking the footnotes</h3>
<p>The language model was asked to state its sources like [1]. Most of the time it does so correctly. Sometimes it invents a [7], although there were only two sources. A reader who clicks on it lands nowhere and loses trust.</p>
<p>The following program contains the two functions that every RAG application needs: build the prompt, and check the citations in the answer.</p>
{ts('prompt.ts', PROMPT_TS, {4: 'Number every source so the model can cite it.', 9: 'Find [n] markers in the answer.', 10: 'Keep only numbers that point at a real source.'})}
<p>The function <code>citations</code> looks for all numbers in square brackets, throws out those that do not exist, and translates the rest back into file names. From &ldquo;[1]&rdquo; it makes &ldquo;refunds.md&rdquo;, and from this the interface can make a link.</p>
<p>This check finds invented numbers. It does not find a wrong assignment, when the model cites source 1 although the statement is in source 2. For this you have to compare the sentence with the source, and the chapter on evaluation shows how.</p>
<p>The sentence in the prompt &ldquo;If they do not say, reply I don&rsquo;t know&rdquo; is just as important. Without it the model tries to be helpful and fills the gap from its memory. With it you get an honest answer in many cases, though not in all.</p>
''', kw=['node-postgres', 'pgvector npm', 'registerTypes', 'toSql', 'TypeScript', 'streaming', 'parameters'])

K.lesson('good', 'Habits of a solid app', f'''
<h3>Between a demo and something people rely on</h3>
<p>A demo is quickly built. On Friday afternoon you show it, everyone is delighted, and on Monday it is supposed to go live. Between these two days lies the work that nobody sees. It is not difficult. It consists of a handful of habits, and each has a small story behind it.</p>
{versus('Demo against app', ['Topic', 'Demo', 'App'], [
    ['Connections', 'New connection per question', 'A pool, vector type registered on connect'],
    ['SQL', 'Strings glued together', 'Parameters for every value'],
    ['Embeddings', 'One call per chunk', 'Batches, retries, model name stored'],
    ['Updates', 'Insert again, duplicates pile up', 'Upsert document, replace chunks in a transaction'],
    ['Access', 'Everyone sees everything', 'Permission filter inside the query'],
    ['Answers', 'Wait for the full text', 'Streamed, with checked citations and logs']],
    'Every row on the right is a few lines of code.')}
<h3>The story behind each habit</h3>
<p>The model name is stored because someone will change the model. If the ingest already uses the new one and the question is still turned into a vector by the old one, then the search returns random results. There is no error message, only bad answers. With a column for the model, a check finds that in a second.</p>
<p>Repeating politely means: if a service says that it is overloaded, wait one second, then two, then four, and give up after a few attempts. A program that repeats immediately a hundred times makes the overload worse.</p>
<p>The log is your memory. When a customer writes on Thursday that the answer on Tuesday was wrong, you want to be able to look it up: which question was asked, which chunks were found with which distance, and what did the model answer. In nearly all cases you see at a glance where the fault was. Either the right chunk is missing, and then the search or the ingest is to blame. Or it was there and the model ignored it, and then it is the prompt or the model. Without a log you only guess.</p>
<p>Remember that questions may contain personal things. Decide how long you keep them and who may read them.</p>
<h3>Do not search when nothing is there</h3>
<p>One more habit is missing in most examples. The search always returns the k nearest chunks, even when none of them has anything to do with the question. If somebody asks your support assistant about the weather, five texts about refunds are delivered, simply because they are the least far away.</p>
<p>So look at the distance. If even the best one is above a certain limit, do not call the language model at all and say that you found nothing. You find the limit by asking twenty suitable and twenty unsuitable questions and looking at the distances. It is different for each model.</p>
{see('genai', 'ga-rag', 'Generative AI: the RAG pattern', 'How RAG fits with prompting, tools and agents in a wider LLM application.')}
<p>A wrong belief that costs many teams months: that a framework is needed for a RAG application. You have now seen the complete application in two languages, and each has fewer than fifty lines. Frameworks can be useful later on. But if you start with one, you learn the framework and not what happens. When something then goes wrong, you do not know where to look.</p>
<h3>Testing without a model</h3>
<p>A program that calls a language model is hard to test. The answer is different each time, each run takes seconds, and on the server that runs the tests there may be no model at all. For this reason many people do not write any tests, and then they are afraid of every change.</p>
<p>The way out is to separate the parts. Most of your application has nothing to do with the model. Does the cutting really never lose a sentence? Do the numbers in the prompt match the list of sources? Is a chunk of the team hr really never returned to somebody from support? All of this can be tested with fixed inputs and exact expectations, in milliseconds.</p>
<p>For the rest you put a dummy in place of the model. The dummy for the embedding returns fixed vectors for five known sentences. The dummy for the language model always answers &ldquo;Refunds take 5 to 7 days [1]&rdquo;. With these two you can run the whole chain from the question to the displayed link. You are not testing whether the answer is clever. You are testing whether the pipes are connected properly.</p>
<p>Whether the answers are good is a different question. It is not answered by a test with yes or no but by an evaluation with many questions, and there is a whole chapter about that in the part on building. Keep the two apart. The tests run with every change and must always be green. The evaluation runs less often and gives a number that you compare with the previous one.</p>
<p>The most important single test is the one for permissions. Store a document for team A, ask as team B with exactly the text of this document, and make sure that nothing comes back. If this test ever turns red, nothing may go live, no matter how urgent it is.</p>
''', kw=['best practices', 'pooling', 'parameterised queries', 'logging', 'model version', 'retries'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The same application, seen three times</h3>
<p>At the beginning you are pleased that an answer comes at all. Then you ask whether it is right. In the end you ask how you would notice if it became wrong.</p>
<p>These three questions describe the path well. For the first one the program from this chapter is sufficient. For the second you need test questions and a log. For the third you need measurements that run every day, and somebody who looks at them.</p>
{ladder(
    '<p>One script: embed, search, print.</p>',
    '<p>Ingest and ask programs, documents and chunks tables.</p>',
    '<p>Pools, COPY loads, permission filters, transactions, streaming, citations.</p>',
    '<p>A service with logs, metrics, evaluation, background re-ingest and model migrations.</p>')}
{grow('Run a search script.', 'Build an ingest and ask app.', 'Run RAG as a reliable service.')}
<h3>Search with permission</h3>
<p>The query in the exercise returns the first two chunks, no matter what they are about and who may read them. Three things are missing: the condition for the teams, the sorting by distance and the direction of the question. Take the big query from the schema lesson as a pattern.</p>
{pglab('Search only what the user may read', 'The <code>documents</code> and <code>chunks</code> tables from lesson 2 exist. Return <b>source</b> and <b>body</b> of the <b>2</b> chunks nearest by cosine distance to <code>[0.2,0.1,0.9]</code>, but only from documents whose <code>owner_team</code> is <b>hr</b> or <b>support</b>, nearest first.',
       "SELECT d.source, c.body FROM chunks c JOIN documents d ON d.id = c.document_id ORDER BY c.id LIMIT 2;",
       """SELECT d.source, c.body
FROM chunks c JOIN documents d ON d.id = c.document_id
WHERE d.owner_team = ANY (ARRAY['hr', 'support'])
ORDER BY c.embedding <=> '[0.2,0.1,0.9]'
LIMIT 2;""", setup_sql=SCHEMA.split('-- The app')[0], hint='Join, filter with = ANY (ARRAY[...]), order by &lt;=&gt;, LIMIT 2.')}
<h3>Your own notes as a test</h3>
<p>Your own notes are the best test material, because you know at once whether an answer is right. Pay attention to the citations. Click on each one and check whether the source really says it.</p>
{lab('Your own docs assistant', 'Put ten Markdown files of your own notes in a docs folder. Run ingest.py, start api.py and ask five questions. For each answer, check that every [n] citation points at a chunk that really says it.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>A RAG application consists of two programs that meet in the database. Ingest reads, cuts, embeds and stores, and may take its time. Ask embeds the question, searches, builds a prompt and lets a model answer, and should show the first words quickly. Two tables, a transaction for each change, permissions in the query, a pool of connections and a log turn the demo into something that people can rely on.</p>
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
    title='A RAG app on pgvector in Python and TypeScript', short='pgvector app', badge='1.3', minutes=60,
    lead='Build a complete RAG app on pgvector: a documents and chunks schema with permission filters, an ingest script with batched embeddings and binary COPY, a FastAPI service with a connection pool, and a TypeScript version that streams the answer.',
    desc='RAG app, pgvector Python, psycopg, register_vector, COPY, FastAPI, ConnectionPool, node-postgres, pgvector npm, registerTypes, toSql, Ollama, streaming, citations, permission filter, schema design',
    summary='Ingest and ask programs, a document schema with permissions, Python and TypeScript code, and habits of a solid app.',
    keywords=['RAG app', 'psycopg', 'node-postgres', 'FastAPI', 'streaming'],
    recap='<p>Two small programs and two tables make a real RAG app. Good habits make it trustworthy.</p>',
    added='2026-12-07')
