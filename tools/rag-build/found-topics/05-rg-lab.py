# Foundations 3.1: set up your RAG lab. Checked against the uv installation page (install.sh, install.ps1), the pgvector
# README and Docker Hub page (image pgvector/pgvector with tags such as pg18, CREATE EXTENSION vector), the PostgreSQL 19
# release announcement (19 November 2026), the Ollama embeddings documentation (POST /api/embed, model embeddinggemma,
# ollama.embed in Python and JavaScript, L2 normalised output), pgvector-python (pgvector.psycopg.register_vector),
# pgvector-node (pgvector/pg registerTypes and toSql), psycopg 3 documentation, and the PGlite documentation (PostgreSQL
# compiled to WebAssembly, pgvector extension package).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show, term
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack, api

chapter('rg-lab')
K = Kit()

K.code('url', r'''
# Read the parts of a PostgreSQL connection string, the way client libraries do
from urllib.parse import urlparse

url = "postgresql://postgres:lab@localhost:5432/rag"
u = urlparse(url)
print("user    :", u.username)
print("password:", "*" * len(u.password))      # never print real passwords
print("host    :", u.hostname)
print("port    :", u.port)
print("database:", u.path.lstrip("/"))
''')

K.code('dims', r'''
# The most common first bug: the model's vector size does not match the column size
column_dims = 768                    # CREATE TABLE ... embedding vector(768)
models = {"embeddinggemma": 768, "all-MiniLM-L6-v2": 384, "text-embedding-3-small": 1536}

for name, dims in models.items():
    ok = dims == column_dims
    print(f"{name:24s} {dims:5d} dims -> {'fits' if ok else 'ERROR: expected 768 dimensions, not ' + str(dims)}")
''')

K.code('disk', r'''
# How much disk will the lab need for 10,000 chunks of 768 numbers, with an HNSW index?
chunks, dims = 10_000, 768
vectors_mb = chunks * dims * 4 / 1e6            # float32
text_mb = chunks * 1_500 / 1e6                  # about 1,500 characters of text per chunk
index_mb = vectors_mb * 1.3                     # HNSW stores copies of the vectors plus graph links (rough rule)
print(f"vectors {vectors_mb:.1f} MB, text {text_mb:.1f} MB, HNSW index about {index_mb:.1f} MB")
print(f"total about {vectors_mb + text_mb + index_mb:.0f} MB, tiny for any laptop")
''')

PY_APP = '''import ollama
import psycopg
from pgvector.psycopg import register_vector

docs = ["The library opens at 8 am on weekdays.",
        "Each student can borrow 3 books for 14 days.",
        "A late book costs 2 rupees per day."]

def embed(texts):
    return ollama.embed(model="embeddinggemma", input=texts)["embeddings"]

with psycopg.connect("postgresql://postgres:lab@localhost:5432/postgres", autocommit=True) as conn:
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)                         # lets psycopg send and receive vectors
    conn.execute("DROP TABLE IF EXISTS chunks")
    conn.execute("CREATE TABLE chunks (id bigserial PRIMARY KEY, body text, embedding vector(768))")
    for body, vec in zip(docs, embed(docs)):
        conn.execute("INSERT INTO chunks (body, embedding) VALUES (%s, %s::vector)", (body, vec))
    q = embed(["How many books can I take home?"])[0]
    rows = conn.execute("SELECT body, embedding <=> %s::vector AS d FROM chunks ORDER BY d LIMIT 2", (q,)).fetchall()
    for body, d in rows:
        print(f"{d:.3f}  {body}")'''

TS_APP = '''import pg from "pg";
import pgvector from "pgvector/pg";
import ollama from "ollama";

const client = new pg.Client("postgresql://postgres:lab@localhost:5432/postgres");
await client.connect();
await client.query("CREATE EXTENSION IF NOT EXISTS vector");
await pgvector.registerTypes(client);

const { embeddings } = await ollama.embed({ model: "embeddinggemma", input: ["How many books can I take home?"] });
const res = await client.query(
  "SELECT body, embedding <=> $1 AS d FROM chunks ORDER BY d LIMIT 2",
  [pgvector.toSql(embeddings[0])],
);
console.table(res.rows);
await client.end();'''

LIT_TS = '''// pgvector reads and writes vectors as text like [0.1,0.2,0.3]. Client libraries do this for you.
function toSql(v: number[]): string {
  return "[" + v.join(",") + "]";
}
function fromSql(s: string): number[] {
  return s.slice(1, -1).split(",").map(Number);
}

const text = toSql([0.12, -0.5, 0.33]);
console.log(text);
console.log(fromSql(text));
console.log(fromSql("[1,2,3]").length, "dimensions");'''

FIRST = '''-- Your first pgvector table, running in PostgreSQL inside this page
CREATE EXTENSION IF NOT EXISTS vector;

SELECT extversion FROM pg_extension WHERE extname = 'vector';

CREATE TABLE items (id bigserial PRIMARY KEY, name text, embedding vector(3));

INSERT INTO items (name, embedding) VALUES
  ('apple', '[0.7,0.3,0.9]'),
  ('pear',  '[0.8,0.2,0.7]'),
  ('lemon', '[0.1,0.9,0.2]');

-- Which fruit tastes most like a crunchy sweet one?
SELECT name, round((embedding <=> '[0.75,0.25,0.85]')::numeric, 4) AS cosine_distance
FROM items
ORDER BY embedding <=> '[0.75,0.25,0.85]';

-- A wrong size is caught by the database
INSERT INTO items (name, embedding) VALUES ('mango', '[0.9,0.1]');'''

FRUIT = '''
CREATE TABLE items (id bigserial PRIMARY KEY, name text, embedding vector(3));
INSERT INTO items (name, embedding) VALUES
  ('apple', '[0.7,0.3,0.9]'), ('pear', '[0.8,0.2,0.7]'), ('lemon', '[0.1,0.9,0.2]'),
  ('orange', '[0.6,0.7,0.3]'), ('grape', '[0.9,0.3,0.4]');
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What your RAG lab needs', f'''
{talk('Every chapter in this subject runs in your browser. The Python programs run in Pyodide, and the SQL runs in PGlite, which is real PostgreSQL compiled to WebAssembly, with the real pgvector extension. So you can learn everything without installing anything. But to build your own projects you will want a lab on your own computer: Python and Node.js for code, PostgreSQL with pgvector for storage, and an embedding model. This chapter sets up that lab, step by step, on Windows, macOS or Linux. It takes about thirty minutes and everything in it is free.')}
{wwh('A RAG lab is a small set of free tools on your computer: Python, Node.js, Docker, PostgreSQL with pgvector, and a local embedding model.',
     'You can then build real projects with your own documents, privately and offline, using exactly the tools companies use.',
     'Install uv for Python, Node.js, and Docker. Start the pgvector Docker image, pull an embedding model with Ollama, and run the starter programs below.')}
{viz('rgstack')}
{scene('a science lab at school', '<p>The textbook explains the experiment, but you learn it properly in the lab with real test tubes. The browser examples are the textbook. Your laptop lab is where you mix your own documents and see what happens.</p>')}
''', kw=['lab setup', 'local environment', 'PGlite', 'Pyodide', 'offline', 'free tools'])

K.lesson('install', 'Install the tools', f'''
{talk('Start with three tools. uv is a fast installer for Python and its packages, made by Astral. One command installs it, and then uv can install Python itself and create a separate environment for each project. Node.js runs the TypeScript examples. Docker runs databases in containers, so you do not have to install PostgreSQL directly and can delete it cleanly later. On Windows, turn on WSL 2 first, because Docker Desktop uses it. Check each tool with its version command before moving on.')}
{setup('Python, Node.js and Docker', [
    ['uv on macOS or Linux', '<code>curl -LsSf https://astral.sh/uv/install.sh | sh</code>'],
    ['uv on Windows', 'In PowerShell: <code>powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"</code>'],
    ['Python', '<code>uv python install 3.13</code>, then check with <code>uv run python --version</code>.'],
    ['Node.js', 'Install version 22 or newer from nodejs.org, then check with <code>node --version</code>.'],
    ['Docker', 'Install Docker Desktop (Windows and macOS) or Docker Engine (Linux), then check with <code>docker --version</code>.']])}
{term(['$ uv --version', 'uv 0.9.x', '$ node --version', 'v22.x.x', '$ docker --version', 'Docker version 28.x.x'], 'Checking the tools')}
{note('Version numbers above are examples. Any recent version works. If a command is not found, close and reopen the terminal so it picks up the new PATH.', 'tip')}
''', kw=['uv', 'Python install', 'Node.js', 'Docker', 'WSL 2', 'versions'])

K.lesson('postgres', 'PostgreSQL with pgvector in Docker', f'''
{talk('The pgvector project publishes ready made Docker images that contain PostgreSQL with pgvector already compiled in. The tag pg18 means PostgreSQL 18, and images exist for several major versions, including PostgreSQL 19, which was released on 19 November 2026. One docker run command starts it. Then you connect with psql or any client and run CREATE EXTENSION vector once per database. The extension adds the vector type, the distance operators and the HNSW and IVFFlat index types. Try the same first steps right here in the browser before you install anything.')}
{setup('Start PostgreSQL with pgvector', [
    ['Start', '<code>docker run -d --name pgv -e POSTGRES_PASSWORD=lab -p 5432:5432 pgvector/pgvector:pg18</code>'],
    ['Connect', '<code>docker exec -it pgv psql -U postgres</code>'],
    ['Enable', 'In psql: <code>CREATE EXTENSION vector;</code> then <code>\\dx</code> lists it with its version.'],
    ['Stop and start', '<code>docker stop pgv</code> and <code>docker start pgv</code>. Your data stays inside the container.'],
    ['Keep data safely', 'Add <code>-v pgdata:/var/lib/postgresql/data</code> to the run command to store data in a named volume.']])}
{pg('Your first vector table', FIRST, {2: 'Turns on pgvector for this database.', 4: 'Shows the pgvector version.', 6: 'vector(3) means exactly three numbers per row.', 14: 'Nearest first by cosine distance: apple, then pear.', 19: 'Only two numbers, so PostgreSQL refuses the row.'}, errors=1)}
{run('url')}
''', kw=['Docker', 'pgvector image', 'pgvector/pgvector:pg18', 'psql', 'CREATE EXTENSION', 'PostgreSQL 19', 'volume'])

K.lesson('ollama', 'A free local embedding model', f'''
{talk('Next you need an embedding model. Ollama runs open models on your own computer and gives them a simple local web API. After installing Ollama, one pull command downloads an embedding model such as EmbeddingGemma from Google, which returns 768 numbers per text. You then send text to localhost on port 11434 at the path api embed and get back a list of vectors, already normalised to length 1. Nothing leaves your computer and there is no bill. Check that the model’s vector size matches the column size in your table, because a mismatch is the most common first error.')}
{setup('Ollama and an embedding model', [
    ['Install', 'Download Ollama from ollama.com (Windows and macOS) or run <code>curl -fsSL https://ollama.com/install.sh | sh</code> on Linux.'],
    ['Pull a model', '<code>ollama pull embeddinggemma</code>'],
    ['Test it', '<code>curl http://localhost:11434/api/embed -d \'{{"model": "embeddinggemma", "input": "hello"}}\'</code>'],
    ['Look', 'The reply has an embeddings list. Count the numbers in the first vector: that is your column size.']])}
{run('dims')}
{note('Other good local choices include nomic-embed-text, mxbai-embed-large and BGE-M3. Each has its own size, so change vector(768) to match.', 'tip')}
''', kw=['Ollama', 'embeddinggemma', 'local embeddings', 'api/embed', 'dimensions mismatch'])

K.lesson('apps', 'Starter programs in Python and TypeScript', f'''
{talk('Now connect the pieces. The Python starter uses psycopg, the main PostgreSQL driver for Python, plus the small pgvector package, whose register_vector function lets psycopg send Python lists as vectors. It creates a table, embeds three sentences with Ollama, stores them, embeds a question and asks PostgreSQL for the nearest rows. The TypeScript starter does the same search with the pg driver and the pgvector package for Node. Both need the Docker database and Ollama running, so they are shown here to run on your own computer.')}
{setup('Create the projects', [
    ['Python', '<code>uv init rag-lab</code>, <code>cd rag-lab</code>, <code>uv add "psycopg[binary]" pgvector ollama</code>, save the code as main.py, then <code>uv run main.py</code>.'],
    ['TypeScript', '<code>npm init -y</code>, <code>npm install pg pgvector ollama</code>, save as search.ts, then <code>node search.ts</code> (Node 22.18 or newer runs TypeScript directly).']])}
{api('main.py', PY_APP, {3: 'register_vector teaches psycopg the vector type.', 10: 'Ollama returns one vector per text.', 16: 'The column size must match the model: 768 for embeddinggemma.', 18: 'The ::vector cast turns the Python list into a vector.', 20: 'Nearest rows by cosine distance.'})}
{api('search.ts', TS_APP, {2: 'pgvector/pg adds vector support to node-postgres.', 8: 'registerTypes lets query results come back as arrays.', 13: 'toSql turns a number array into the vector text format.'}, lang='typescript')}
{ts('vector_text.ts', LIT_TS, {2: 'A vector travels as text: square brackets and commas.', 9: 'This is what the database receives.'})}
''', kw=['psycopg', 'pgvector python', 'register_vector', 'node-postgres', 'pgvector npm', 'starter app'])

K.lesson('cloud', 'Cloud options and troubleshooting', f'''
{talk('You do not have to run everything locally. Managed PostgreSQL services such as Amazon RDS and Aurora, Google Cloud SQL and AlloyDB, Azure Database for PostgreSQL, Supabase and Neon all offer pgvector, and you enable it with the same CREATE EXTENSION command. Pinecone has a free starter plan for its serverless vector database, which you will use in the Pinecone chapter. Whatever you pick, most first day problems are the same handful, listed in the table.')}
{stack([
    ['PGlite', 'PostgreSQL in WebAssembly, with pgvector, inside a browser or Node.js', 'This subject’s live SQL examples, quick tests'],
    ['Docker pgvector image', 'Full PostgreSQL with pgvector on your laptop', 'Your own lab'],
    ['Managed PostgreSQL with pgvector', 'RDS, Aurora, Cloud SQL, AlloyDB, Azure, Supabase, Neon', 'Production without running servers'],
    ['Pinecone free starter plan', 'Serverless vector database in the cloud', 'The Pinecone chapter'],
    ['Ollama', 'Local open models, including embedders', 'Free private embeddings']])}
{table(['Problem', 'Likely cause', 'Fix'], [
    ['type "vector" does not exist', 'Extension not enabled in this database', 'CREATE EXTENSION vector'],
    ['expected 768 dimensions, not 384', 'Model and column sizes differ', 'Change the column or the model'],
    ['connection refused on port 5432', 'Container not running or port in use', 'docker ps, then docker start pgv'],
    ['Ollama: model not found', 'Model not pulled', 'ollama pull embeddinggemma'],
    ['Results look random', 'Different models for documents and questions', 'Re-embed with one model']])}
{run('disk')}
''', kw=['managed PostgreSQL', 'Supabase', 'Neon', 'RDS', 'Pinecone free plan', 'troubleshooting'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs the browser examples. An intermediate learner runs the Docker database and the starter programs. A professional scripts the whole lab with Docker Compose, keeps secrets in environment variables and uses migrations for tables. An expert builds a reproducible stack that matches production, with the same PostgreSQL and pgvector versions, test data and load tests.')}
{ladder(
    '<p>Use the live examples in the browser.</p>',
    '<p>Docker pgvector image, Ollama, Python and TypeScript starters.</p>',
    '<p>Docker Compose, environment variables for secrets, schema migrations, seed data.</p>',
    '<p>A lab that mirrors production versions, with load tests and repeatable evaluation sets.</p>')}
{grow('Run SQL in the browser.', 'Run the full local lab.', 'Script a lab that mirrors production.')}
{pglab('Nearest fruit', 'The items table holds five fruits with taste vectors (sweet, sour, crunchy). Return the <b>names of the two fruits</b> closest to <code>[0.6,0.7,0.3]</code> by cosine distance, nearest first.',
       "SELECT name FROM items\nORDER BY name\nLIMIT 2;", "SELECT name FROM items\nORDER BY embedding <=> '[0.6,0.7,0.3]'\nLIMIT 2;", setup_sql=FRUIT, hint='Order by the cosine distance operator and keep two rows.')}
{lab('Your lab, end to end', 'Install the tools, start the pgvector container and pull embeddinggemma. Run main.py and change the question three times. Then add ten sentences of your own and check that the nearest rows make sense. Keep this lab, the later chapters build on it.')}
''', kw=['beginner', 'expert', 'Docker Compose', 'migrations', 'reproducible'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>In the browser</b>: Pyodide runs Python, PGlite runs PostgreSQL with pgvector. Nothing to install.',
    '<b>Tools</b>: uv for Python, Node.js 22 or newer, Docker.',
    '<b>Database</b>: docker run pgvector/pgvector:pg18, then CREATE EXTENSION vector.',
    '<b>Embeddings</b>: Ollama with embeddinggemma (768 dimensions) at localhost:11434/api/embed.',
    '<b>Apps</b>: psycopg plus pgvector.psycopg.register_vector, or pg plus pgvector/pg. Match vector sizes.'],
    'Inside vector search 1.1: exact nearest neighbour search and why it gets slow.')}
{files('Two tasks: build a pgvector text literal, and check that every vector fits a column size.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What runs the SQL examples inside this subject’s pages?', ['A cloud server', 'PGlite, PostgreSQL compiled to WebAssembly, with pgvector', 'Excel', 'Nothing, they are pictures'], 1, 'In the browser.', 'Real PostgreSQL in your browser tab.')
K.quiz('e', 'Which command turns on pgvector in a database?', ['INSTALL vector', 'CREATE EXTENSION vector', 'ENABLE pgvector', 'pip install vector'], 1, 'Extension.', 'Once per database.')
K.quiz('e', 'Ollama is used here to', ['Host websites', 'Run open embedding models on your own computer', 'Back up databases', 'Edit images'], 1, 'Local models.', 'Free and private embeddings.')
K.quiz('m', 'Error “expected 768 dimensions, not 384”. Cause?', ['Wrong password', 'The model gives 384 numbers but the column is vector(768)', 'Docker stopped', 'A bug in SQL'], 1, 'Sizes.', 'Match the column to the model.')
K.quiz('m', 'What does register_vector from pgvector.psycopg do?', ['Creates tables', 'Lets psycopg send and receive vector values', 'Downloads a model', 'Builds an index'], 1, 'Type adapter.', 'It registers the vector type with the driver.')
K.quiz('m', 'In the Docker tag pgvector/pgvector:pg18, pg18 means', ['pgvector 18', 'PostgreSQL 18', '18 GB', '18 dimensions'], 1, 'Major version.', 'Images exist for several PostgreSQL versions.')
K.quiz('m', 'Why add -v pgdata:/var/lib/postgresql/data to docker run?', ['Speed', 'Keep the data in a named volume that survives removing the container', 'Security', 'It is required'], 1, 'Persistence.', 'Containers are disposable, volumes are not.')
K.quiz('h', 'type "vector" does not exist. Most likely fix?', ['Reinstall Docker', 'Run CREATE EXTENSION vector in that database', 'Restart the laptop', 'Change the model'], 1, 'Per database.', 'Each database needs the extension enabled.')
K.quiz('h', 'Which managed service does NOT need a separate vector database to do vector search in PostgreSQL?', ['Any that supports the pgvector extension', 'None', 'Only Pinecone', 'Only Excel'], 0, 'Extension support.', 'RDS, Cloud SQL, Azure, Supabase, Neon and others offer pgvector.')
K.quiz('h', 'Search results look random after you changed the embedding model. Why?', ['Index broken', 'Stored vectors came from the old model and questions from the new one', 'Too many rows', 'Ollama crashed'], 1, 'Mixed models.', 'Re-embed everything with one model.')
K.quiz('x', 'Interview: a new teammate must reproduce your RAG lab exactly in one command. What do you give them?', ['A long chat message', 'A Docker Compose file pinning PostgreSQL and pgvector versions plus Ollama, a .env example for secrets, migrations for the schema and a seed script', 'Your laptop', 'A screenshot'], 1, 'Reproducible.', 'Pin versions, script setup, keep secrets out of code.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A vector(768) column stores float32 numbers (4 bytes). Bytes for one vector, ignoring overhead?', '3072', 'Multiply.', ['768 numbers.', '4 bytes each.', eq('768 &times; 4 = 3,072 bytes')], check=3072)
K.calc('e', 'embeddinggemma gives 768 numbers and your column is vector(384). How many numbers too many?', '384', 'Subtract.', ['768 from the model.', '384 in the column.', eq('768 &minus; 384 = 384')], check=384)
K.calc('m', '10,000 chunks of 768 float32 numbers. Megabytes (10<sup>6</sup> bytes) for the vectors? Give 2 decimals.', '30.72', 'n &times; d &times; 4.', ['10,000 &times; 768 = 7,680,000 numbers.', '&times; 4 = 30,720,000 bytes.', eq('30.72 MB')], check=30.72)
K.calc('m', 'Embedding 10,000 chunks locally takes 25 ms each. Minutes in total?', '4.17', '10,000 &times; 25 ms. Give 2 decimals.', ['10,000 &times; 25 = 250,000 ms.', '= 250 seconds.', eq('250 / 60 = 4.17 minutes')], check=round(250 / 60, 2), tol=0.01)
K.calc('h', 'Batching 32 chunks per call makes each batch take 200 ms. How many seconds for 10,000 chunks? (Round the batch count up.)', '62.6', 'Batches times time.', ['10,000 / 32 = 312.5, so 313 batches.', '313 &times; 0.2 s.', eq('62.6 seconds')], check=62.6, tol=0.01)
K.calc('h', 'A cloud API charges 0.02 dollars per million tokens. 10,000 chunks of 300 tokens cost how many dollars?', '0.06', 'Tokens then price.', ['10,000 &times; 300 = 3,000,000 tokens.', '3 million &times; 0.02 per million.', eq('0.06 dollars')], check=0.06, tol=1e-9)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('lit', 'e', 'Write a pgvector literal',
         '<p>Write <code>to_pgvector(v)</code> that turns a list of numbers into the pgvector text format: square brackets around the numbers joined by commas with no spaces. Use <code>repr</code> of float for floats and <code>str</code> for ints.</p>',
         '''
def to_pgvector(v):
    # your code here
    pass
''', [('to_pgvector([1, 2, 3])', '[1,2,3]'), ('to_pgvector([0.5, -0.25])', '[0.5,-0.25]'), ('to_pgvector([])', '[]')],
         '''
def to_pgvector(v):
    return "[" + ",".join(repr(x) if isinstance(x, float) else str(x) for x in v) + "]"
''', 'Join the numbers with commas and add the brackets.', '<p>Client libraries do exactly this when they send a vector.</p>')
K.assign('fit', 'm', 'Check vectors against a column size',
         '<p>Write <code>bad_rows(vectors, dims)</code>. vectors is a list of lists. Return the indexes (starting at 0) of vectors whose length is not dims, or that contain a value that is not a finite number (use math.isfinite).</p>',
         '''
import math

def bad_rows(vectors, dims):
    # your code here
    pass
''', [('bad_rows([[1, 2], [1], [3, 4]], 2)', [1]), ('bad_rows([[1, float("nan")], [0, 0]], 2)', [0]), ('bad_rows([], 3)', [])],
         '''
import math

def bad_rows(vectors, dims):
    return [i for i, v in enumerate(vectors) if len(v) != dims or not all(math.isfinite(x) for x in v)]
''', 'Check the length first, then every number.', '<p>pgvector rejects NaN and infinity, so catching them early gives clearer errors.</p>')

K.must('Browser', 'This subject runs Python in Pyodide and PostgreSQL with pgvector in PGlite. Nothing to install to learn.')
K.must('Local tools', 'uv for Python, Node.js 22 or newer, Docker. On Windows enable WSL 2.')
K.must('Database', 'docker run -d --name pgv -e POSTGRES_PASSWORD=lab -p 5432:5432 pgvector/pgvector:pg18, then CREATE EXTENSION vector per database.')
K.must('Embeddings', 'ollama pull embeddinggemma, POST localhost:11434/api/embed, 768 dims, normalised. Column size must match.')
K.must('Clients', 'Python: psycopg plus pgvector.psycopg.register_vector. Node: pg plus pgvector/pg registerTypes and toSql.')

T = K.topic(
    slug='rg-lab', topic='rg-lab', step=(3, 'Your lab', 'rg-f3', 'Set up PostgreSQL with pgvector, a local embedding model and starter programs.', 'Foundations'),
    title='Set up your RAG lab: pgvector, a local embedding model and starter code', short='Set up your lab', badge='3.1', minutes=45,
    lead='Install Python with uv, Node.js and Docker, start PostgreSQL with pgvector, pull a free local embedding model with Ollama, run starter programs in Python and TypeScript, and fix the common first day errors.',
    desc='RAG lab setup, uv, Node.js, Docker, pgvector Docker image, CREATE EXTENSION vector, PGlite, Ollama, embeddinggemma, psycopg, register_vector, node-postgres, pgvector npm, troubleshooting',
    summary='Install the tools, start PostgreSQL with pgvector in Docker, pull a local embedding model and run starter programs.',
    keywords=['lab setup', 'Docker', 'pgvector', 'Ollama', 'psycopg'],
    recap='<p>Learn in the browser, then build in a local lab with the same PostgreSQL, pgvector and embedding tools companies use.</p>',
    added='2026-12-07')
