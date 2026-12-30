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
<h3>Reading about swimming</h3>
<p>You can read ten books about swimming, and you will understand a lot. You will know why a body floats and how the arms should move. But the first time in the water is still different. The water is cold, it gets into your nose, and you notice which parts of the book you had not really understood.</p>
<p>With RAG it is the same. In this subject the examples run in your browser, and that is enough to understand every idea. The moment you use your own documents, new questions appear. The PDF contains strange signs. The search finds the table of contents every time. These are the lessons that stay with you, and for them you need a place of your own to experiment. This chapter builds it.</p>
{scene('a science lab at school', '<p>The textbook explains the experiment, but you learn it properly in the lab with real test tubes. The browser examples are the textbook. Your laptop lab is where you mix your own documents and see what happens.</p>')}
<h3>What the browser already gives you</h3>
<p>Before we install anything, it is worth knowing what is happening on these pages. The Python programs run in Pyodide, which is the normal Python translated into a form that a browser can execute. The SQL examples run in PGlite. That is the real PostgreSQL, also translated for the browser, together with the real extension pgvector. When you press Run, no server is asked. Your own computer does the work inside this page.</p>
<p>So the results are real. A query that works here works in a large database too. What the browser cannot give you is lasting storage, large amounts of data and the connection to your own files and to real models.</p>
<h3>The five parts of the lab</h3>
<p>A RAG system on your computer needs five things, and each has one clear task.</p>
<p>First you need a programming language, Python or TypeScript, that holds everything together. It reads the files, calls the model and talks to the database. Second you need a tool that installs packages and keeps projects apart from each other, so that one project does not break the other. Third you need Docker, a program that starts other programs in closed boxes. Fourth you need the database, PostgreSQL with pgvector, which runs in such a box. And fifth you need an embedding model. Ollama brings it to your machine and makes it available at a local address.</p>
{wwh('A RAG lab is a small set of free tools on your computer: Python, Node.js, Docker, PostgreSQL with pgvector, and a local embedding model.',
     'You can then build real projects with your own documents, privately and offline, using exactly the tools companies use.',
     'Install uv for Python, Node.js, and Docker. Start the pgvector Docker image, pull an embedding model with Ollama, and run the starter programs below.')}
<h3>See how the parts stand on each other</h3>
<p>The animation builds the stack from the bottom to the top. You can choose your operating system, and the commands change with it. Look at which part needs which other part. If something does not work later, this order tells you where to begin: always at the bottom.</p>
{viz('rgstack')}
<p>At the top stands your own program. It is the only part that you write yourself, and everything below it can be downloaded for free. Also notice what does not appear: a key, an account or a credit card. The whole system works without the internet once everything has been downloaded, so you can use private documents in it without a bad feeling.</p>
<h3>How much computer you need</h3>
<p>Any laptop with 8 gigabytes of memory is enough for this subject. A graphics card makes the embedding of many texts faster, but it is not necessary. On an ordinary processor a small embedding model needs a fraction of a second for a short text. If you want to embed 50,000 chunks, start it in the evening and look at it in the morning.</p>
''', kw=['lab setup', 'local environment', 'PGlite', 'Pyodide', 'offline', 'free tools'])

K.lesson('install', 'Install the tools', f'''
<h3>One drawer for each project</h3>
<p>Imagine that all tools of a family lie in one big drawer. The father needs an old screwdriver for the radio, and the daughter needs a new one for her bicycle. Someone throws the old one away because there is a newer one, and the radio can never be opened again.</p>
<p>With programs exactly this happened for many years. Project A needed version 1 of a package and project B needed version 2, and both were in the same drawer. The solution is a separate drawer for each project. In Python it is called a virtual environment. In Node.js it is the folder <code>node_modules</code> inside the project.</p>
<h3>The tools and why these</h3>
<p>For Python we use <code>uv</code>, made by the company Astral. It installs Python itself, creates the environment for a project and brings the packages, and it does all three very fast. If you already use pip and venv and are happy with them, you can stay with them. The packages are the same.</p>
<p>Node.js runs the TypeScript examples. Since version 22.18 it can start a TypeScript file directly. It removes the types while reading and runs the rest, so you need no additional tool.</p>
<p>Docker is the third one. It starts a program together with everything it needs, in a container, which is separated from the rest of your computer. For a database this is very pleasant. You do not have to install it, you can run two different versions side by side, and when you are finished, one command removes it without a trace.</p>
{setup('Python, Node.js and Docker', [
    ['uv on macOS or Linux', '<code>curl -LsSf https://astral.sh/uv/install.sh | sh</code>'],
    ['uv on Windows', 'In PowerShell: <code>powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"</code>'],
    ['Python', '<code>uv python install 3.13</code>, then check with <code>uv run python --version</code>.'],
    ['Node.js', 'Install version 22 or newer from nodejs.org, then check with <code>node --version</code>.'],
    ['Docker', 'Install Docker Desktop (Windows and macOS) or Docker Engine (Linux), then check with <code>docker --version</code>.']])}
<p>If you use Windows, there is one step before Docker. Docker Desktop needs WSL 2, a small Linux inside Windows. Open PowerShell as administrator, type <code>wsl --install</code>, and restart the computer. After that the installation of Docker Desktop runs through.</p>
<h3>Check before you continue</h3>
<p>It is tempting to install everything and then try the big program at the end. If it fails then, there are five possible reasons. So check each tool alone, right after installing it.</p>
{term(['$ uv --version', 'uv 0.9.x', '$ node --version', 'v22.x.x', '$ docker --version', 'Docker version 28.x.x'], 'Checking the tools')}
<p>Each of the three commands must answer with a version number. The numbers themselves may differ from those shown here. If the terminal says that it does not know the command, the most likely reason is harmless: the terminal was already open before the installation and does not know the new place yet. Close it and open a new one.</p>
{note('Version numbers above are examples. Any recent version works. If a command is not found, close and reopen the terminal so it picks up the new PATH.', 'tip')}
<p>For Docker there is one more test worth doing. The command <code>docker run hello-world</code> downloads a tiny container and starts it. If it greets you, then the program is not only installed, it also works. A version number alone would appear even if the engine behind it is not running.</p>
''', kw=['uv', 'Python install', 'Node.js', 'Docker', 'WSL 2', 'versions'])

K.lesson('postgres', 'PostgreSQL with pgvector in Docker', f'''
<h3>A database in a box</h3>
<p>The team behind pgvector publishes finished images. An image is a frozen copy of a complete installation. This one contains PostgreSQL with pgvector already built in. When you start it, it becomes a running container.</p>
<p>The command to do so is long, and each part has a meaning. <code>docker run -d</code> starts it in the background. <code>--name pgv</code> gives it a name, so that you can find it again. <code>-e POSTGRES_PASSWORD=lab</code> sets the password of the database, and without a password PostgreSQL refuses to start. <code>-p 5432:5432</code> connects door 5432 of your computer with door 5432 of the container, because otherwise nobody could get in from outside. At the end stands the image with its version, and pg18 means PostgreSQL 18.</p>
{setup('Start PostgreSQL with pgvector', [
    ['Start', '<code>docker run -d --name pgv -e POSTGRES_PASSWORD=lab -p 5432:5432 pgvector/pgvector:pg18</code>'],
    ['Connect', '<code>docker exec -it pgv psql -U postgres</code>'],
    ['Enable', 'In psql: <code>CREATE EXTENSION vector;</code> then <code>\\dx</code> lists it with its version.'],
    ['Stop and start', '<code>docker stop pgv</code> and <code>docker start pgv</code>. Your data stays inside the container.'],
    ['Keep data safely', 'Add <code>-v pgdata:/var/lib/postgresql</code> to the run command to store data in a named volume. Images before version 18 used the path <code>/var/lib/postgresql/data</code>.']])}
<p>The last line of the list deserves your attention. As long as you only stop and start the container, your data stays. If you delete the container, everything in it is gone. A named volume is a storage place outside the container that survives. For a lab with example data you can do without it. As soon as you have spent an evening loading documents, you will be glad to have it.</p>
<h3>The first table with vectors</h3>
<p>You can do the next steps right here, before anything is installed. The fruits from the chapter on embeddings return, each with three marks for sweet, sour and crunchy.</p>
{pg('Your first vector table', FIRST, {2: 'Turns on pgvector for this database.', 4: 'Shows the pgvector version.', 6: 'vector(3) means exactly three numbers per row.', 14: 'Nearest first by cosine distance: apple, then pear.', 19: 'Only two numbers, so PostgreSQL refuses the row.'}, errors=1)}
<p>Go through it slowly, because the same six steps appear in every project with pgvector.</p>
<p><code>CREATE EXTENSION vector</code> switches the extension on. This is necessary once in each database, and it is the most frequently forgotten step. It was installed with the image, but it is not switched on. The second statement asks for the version, here 0.8.7. Remember this query. When a tutorial describes a function that you do not have, the version is usually the explanation.</p>
<p>Then a table is created with a column <code>vector(3)</code>. The number in brackets is the dimension, and it is binding. Three fruits are added. A vector is written as text in square brackets, with quotation marks around it.</p>
<p>The search is an ordinary SELECT with an ORDER BY. The fruit we are looking for is quite sweet, hardly sour and rather crunchy. The apple is in first place with a distance of 0.0026, and the pear follows with 0.0085. The lemon is far behind with 0.5634.</p>
<p>The last statement fails, and it is meant to. A mango with only two numbers does not fit into a column with three, and PostgreSQL answers &ldquo;expected 3 dimensions, not 2&rdquo;. Be grateful for this strictness. If the database accepted the row, you would search for the reason for bad results weeks later.</p>
<h3>The address of the database</h3>
<p>Your programs need to know where the database is and how to log in. This information stands in one line, the connection string. It looks like the address of a web page, and it is built the same way. The next program takes one apart.</p>
{run('url')}
<p>The first part says which kind of server it is. Then come the user and the password, separated by a colon. After the sign @ stands the computer. The name localhost means this same machine. Then follow the port and, after the slash, the name of the database.</p>
<p>Notice that the program prints stars in place of the password. A connection string is a secret. If it appears in an error message, in a log file or in a public repository, anybody can log in. So it does not belong in the code. Put it into an environment variable, which is a value that you give to the program when you start it. In the lab with the password lab this makes no difference, but a habit is best learned where nothing can go wrong.</p>
''', kw=['Docker', 'pgvector image', 'pgvector/pgvector:pg18', 'psql', 'CREATE EXTENSION', 'PostgreSQL 19', 'volume'])

K.lesson('ollama', 'A free local embedding model', f'''
<h3>A model that lives in your computer</h3>
<p>You could now open an account with a provider and have every text turned into vectors for a small fee. For learning, there is a nicer way. Ollama downloads open models and runs them on your machine. For your programs it looks like a small web service: they send a text to an address and receive numbers. Only this address begins with localhost, so the text never leaves the computer.</p>
<p>We use the model EmbeddingGemma from Google. It has 768 dimensions, understands more than 100 languages, and it was made to run on small devices.</p>
{setup('Ollama and an embedding model', [
    ['Install', 'Download Ollama from ollama.com (Windows and macOS) or run <code>curl -fsSL https://ollama.com/install.sh | sh</code> on Linux.'],
    ['Pull a model', '<code>ollama pull embeddinggemma</code>'],
    ['Test it', '<code>curl http://localhost:11434/api/embed -d \'{"model": "embeddinggemma", "input": "hello"}\'</code>'],
    ['Look', 'The reply has an embeddings list. Count the numbers in the first vector: that is your column size.']])}
<p>Try the third line in the terminal, because it shows what really happens. You send a short message with the name of the model and the word hello. The answer is a long row of numbers between −1 and 1. This is everything an embedding model does. There is no secret behind it and no special connection. Every library that you will use later sends the same kind of message for you.</p>
<h3>The first error that everybody makes</h3>
<p>The column in the table has a fixed dimension, and each model has its own. If you later try another model, the two no longer match. The next program compares three models with a column for 768 numbers.</p>
{run('dims')}
<p>Only the first one fits. For the other two, PostgreSQL would give the message shown on the right. You have two ways out. You can use a model that fits, or you can create a new column with another size. Changing the number in the column alone does not help, since the old vectors are still there and come from the old model. They would all have to be calculated again.</p>
<p>There is a more dangerous case, and this check cannot find it. Two different models may have the same dimension. Then everything fits, there is no error, and the results are nonsense. So write the name of the model into the table as well.</p>
{note('Other good local choices include nomic-embed-text, mxbai-embed-large and BGE-M3. Each has its own size, so change vector(768) to match.', 'tip')}
<h3>Local or hosted</h3>
<p>A small local model is slower than a service with large graphics cards, and in quality it is a little below the best paid ones. In return, it costs nothing, it works on a train without a connection, and nobody can switch it off or change it. That last point is easily underestimated. Hosted models are retired from time to time, and then all documents have to be embedded again. For learning, for private documents and for collections of moderate size, the local model is a good choice and not only a cheap one.</p>
''', kw=['Ollama', 'embeddinggemma', 'local embeddings', 'api/embed', 'dimensions mismatch'])

K.lesson('apps', 'Starter programs in Python and TypeScript', f'''
<h3>Connecting the pieces</h3>
<p>You now have a database at port 5432 and a model at port 11434. Both wait, and neither knows of the other. The program that you write is the messenger between them. It takes a text to the model, receives a vector, and carries text and vector to the database. For a question it does nearly the same: it takes the question to the model, receives a vector, and asks the database for the nearest rows.</p>
<p>If you have understood these four sentences, you have understood the program. The rest is spelling.</p>
{setup('Create the projects', [
    ['Python', '<code>uv init rag-lab</code>, <code>cd rag-lab</code>, <code>uv add "psycopg[binary]" pgvector ollama</code>, save the code as main.py, then <code>uv run main.py</code>.'],
    ['TypeScript', '<code>npm init -y</code>, <code>npm install pg pgvector ollama</code>, save as search.ts, then <code>node search.ts</code> (Node 22.18 or newer runs TypeScript directly).']])}
<h3>The Python version</h3>
<p>This program is not run on this page, because it needs the two services on your computer. Read it from top to bottom once before you start it.</p>
{api('main.py', PY_APP, {3: 'register_vector teaches psycopg the vector type.', 10: 'Ollama returns one vector per text.', 16: 'The column size must match the model: 768 for embeddinggemma.', 18: 'The ::vector cast turns the Python list into a vector.', 20: 'Nearest rows by cosine distance.'})}
<p>The function <code>embed</code> is the way to the model. It takes a list of texts and returns a list of vectors. Then the connection to the database is opened. The line with <code>register_vector</code> teaches the driver psycopg the new type. A driver is the library that talks to the database, and without this line it would not know how to send a vector.</p>
<p>After that the table is created and filled. The signs <code>%s</code> are placeholders. Never build the text of a query by joining strings, because then a sentence with an apostrophe breaks it, and a malicious sentence can do worse. With placeholders the driver sends the values separately.</p>
<p>At the end comes the search. The question is &ldquo;How many books can I take home?&rdquo;, and the matching sentence is &ldquo;Each student can borrow 3 books for 14 days.&rdquo; They share the words can and books, and the decisive part, borrow and take home, has to be bridged by the model. This sentence should be in the first row with the smallest distance. The exact number depends on the version of the model, so do not be surprised if yours differs from somebody else&rsquo;s.</p>
<h3>The TypeScript version</h3>
<p>It uses the table that the Python program has filled, so start that one first. It asks the same question with other libraries. The driver is called <code>pg</code>, and <code>pgvector.toSql</code> turns the list of numbers into the text form with square brackets.</p>
{api('search.ts', TS_APP, {2: 'pgvector/pg adds vector support to node-postgres.', 8: 'registerTypes lets query results come back as arrays.', 13: 'toSql turns a number array into the vector text format.'}, lang='typescript')}
<p>In PostgreSQL the placeholder is written <code>$1</code> and not <code>%s</code>. Such small differences are the reason why copying between languages often fails. The idea is the same.</p>
<h3>What travels over the wire</h3>
<p>You may ask how a list of 768 numbers gets into the database. The answer is surprisingly simple: as text. The next small program writes and reads this form.</p>
{ts('vector_text.ts', LIT_TS, {2: 'A vector travels as text: square brackets and commas.', 9: 'This is what the database receives.'})}
<p>The first line of the output is what the database receives. The second line shows that the text can be turned back into numbers without losing anything. Now you can also explain why the inserts in the first SQL example were written with quotation marks. For large amounts there is a faster, binary form, and the chapter about the pgvector application uses it.</p>
<h3>If it does not run</h3>
<p>Read the last line of the error message first. If it says &ldquo;connection refused&rdquo; with the number 5432, the database is not running. With 11434, Ollama is not running. If it says &ldquo;type vector does not exist&rdquo;, the extension is not switched on. If it says &ldquo;expected 768 dimensions&rdquo;, model and column do not match. With these four sentences you can solve nearly every problem of the first day.</p>
''', kw=['psycopg', 'pgvector python', 'register_vector', 'node-postgres', 'pgvector npm', 'starter app'])

K.lesson('cloud', 'Cloud options and troubleshooting', f'''
<h3>When your laptop is not enough</h3>
<p>At some point other people want to use what you have built. Then it cannot live on your laptop, which you close in the evening. You have the choice between looking after a server yourself and renting a managed database. Managed means that the provider takes care of backups, updates and failures, and you only use it.</p>
<p>The good news is that nothing changes for your program. All large providers offer PostgreSQL with pgvector, among them Amazon RDS and Aurora, Google Cloud SQL and AlloyDB, Azure, Supabase and Neon. You switch the extension on with the same command, and you replace the connection string. Your queries stay the same. That is a strong argument for a widely used database.</p>
<p>A special vector database such as Pinecone is a different path. You leave the operation completely to the provider and get a service that does only this one thing. It has a free plan for beginners, and you will use it in a chapter of its own.</p>
{stack([
    ['PGlite', 'PostgreSQL in WebAssembly, with pgvector, inside a browser or Node.js', 'This subject’s live SQL examples, quick tests'],
    ['Docker pgvector image', 'Full PostgreSQL with pgvector on your laptop', 'Your own lab'],
    ['Managed PostgreSQL with pgvector', 'RDS, Aurora, Cloud SQL, AlloyDB, Azure, Supabase, Neon', 'Production without running servers'],
    ['Pinecone free starter plan', 'Serverless vector database in the cloud', 'The Pinecone chapter'],
    ['Ollama', 'Local open models, including embedders', 'Free private embeddings']])}
<p>Two things should be checked before you decide on a provider. Which version of pgvector is offered, because older ones lack important functions. And in which country the data is stored, because for personal data this may be regulated by law.</p>
<h3>The usual problems of the first week</h3>
<p>The following table collects the errors that appear in nearly every forum on the subject. Read it once now. You will recognise the message when you see it.</p>
{table(['Problem', 'Likely cause', 'Fix'], [
    ['type "vector" does not exist', 'Extension not enabled in this database', 'CREATE EXTENSION vector'],
    ['expected 768 dimensions, not 384', 'Model and column sizes differ', 'Change the column or the model'],
    ['connection refused on port 5432', 'Container not running or port in use', 'docker ps, then docker start pgv'],
    ['Ollama: model not found', 'Model not pulled', 'ollama pull embeddinggemma'],
    ['Results look random', 'Different models for documents and questions', 'Re-embed with one model']])}
<p>The last row has no error message, and that is why it costs the most time. If the results look as if they had been drawn at random, do not touch the index and do not touch the prompt. Check first that documents and question were embedded by the same model. Then take one of your documents, use its exact text as the question, and look at the first result. It must be the same document with a distance of nearly 0. If it is not, the fault lies in the embedding or in the storage, and you can forget everything else for now.</p>
<h3>How much space it needs</h3>
<p>Beginners often worry about storage. The next program calculates it for 10,000 chunks, which corresponds to several thousand pages.</p>
{run('disk')}
<p>The vectors take 10,000 × 768 × 4 bytes, about 31 megabytes. The texts take about 15 megabytes. The index is larger than the vectors, because it holds a copy of them and additionally the connections between them. Together it is about 86 megabytes, less than a short video.</p>
<p>Change the first number to 10,000,000 and run it again. The result is about 86 gigabytes. That fits on a disk, but it no longer fits into the main memory of a normal computer, and vector indexes become slow when they do not fit there. So between ten thousand and ten million chunks lies the point where storage turns from a side issue into a real question. The section on the inside of vector search is about this question.</p>
''', kw=['managed PostgreSQL', 'Supabase', 'Neon', 'RDS', 'Pinecone free plan', 'troubleshooting'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From a lab to a workshop</h3>
<p>A lab in which you type every command by hand is fine for one person. The next step is to write it down so that a computer can repeat it. A file called <code>compose.yaml</code> describes the database and all its settings, and <code>docker compose up</code> starts it. When a new colleague comes, they have the same lab after five minutes.</p>
<p>After that come the tables. In a serious project nobody changes them by typing. Each change is a small numbered file, a migration, and every database can be brought to the same state by running these files in order.</p>
<p>At the highest level the lab looks like the real system in the things that matter: the same version of PostgreSQL, the same version of pgvector, a realistic amount of data. An index that is fast with 1,000 rows tells you nothing about 5 million.</p>
{ladder(
    '<p>Use the live examples in the browser.</p>',
    '<p>Docker pgvector image, Ollama, Python and TypeScript starters.</p>',
    '<p>Docker Compose, environment variables for secrets, schema migrations, seed data.</p>',
    '<p>A lab that mirrors production versions, with load tests and repeatable evaluation sets.</p>')}
{grow('Run SQL in the browser.', 'Run the full local lab.', 'Script a lab that mirrors production.')}
<h3>A first exercise in the browser</h3>
<p>Five fruits are waiting for a search. Somebody is looking for a taste of 0.6 sweet, 0.7 sour and 0.3 crunchy. Which fruit is that exactly, and which one comes second?</p>
{pglab('Nearest fruit', 'The items table holds five fruits with taste vectors (sweet, sour, crunchy). Return the <b>names of the two fruits</b> closest to <code>[0.6,0.7,0.3]</code> by cosine distance, nearest first.',
       "SELECT name FROM items\nORDER BY name\nLIMIT 2;", "SELECT name FROM items\nORDER BY embedding <=> '[0.6,0.7,0.3]'\nLIMIT 2;", setup_sql=FRUIT, hint='Order by the cosine distance operator and keep two rows.')}
<p>The first one has these very numbers, so its distance is 0. For the second place, look at which other fruit is rather sour. You can see it in the table before you ask the database.</p>
<h3>And now your own machine</h3>
<p>The last task needs about half an hour. Do not skip it, because the coming chapters are more fun if you can try each idea with your own sentences.</p>
{lab('Your lab, end to end', 'Install the tools, start the pgvector container and pull embeddinggemma. Run main.py and change the question three times. Then add ten sentences of your own and check that the nearest rows make sense. Keep this lab, the later chapters build on it.')}
''', kw=['beginner', 'expert', 'Docker Compose', 'migrations', 'reproducible'])

K.lesson('recap', 'Chapter summary', f'''
<p>You have a place to experiment now. The browser runs all examples of this subject, and your own computer can do the same with your own documents: PostgreSQL with pgvector in a container, an embedding model in Ollama, and a small program between them. If something fails, check the parts from the bottom to the top, and compare the dimension of the model with the one of the column.</p>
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
