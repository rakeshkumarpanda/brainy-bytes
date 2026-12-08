# pgvector and vector databases 3.1: pgvector in depth. Checked against the pgvector 0.8.7 README (installation from
# source, Docker image pgvector/pgvector with tags per PostgreSQL version, apt postgresql-NN-pgvector, Homebrew,
# ALTER EXTENSION vector UPDATE, storing, upserting, COPY in binary format, aggregates AVG and SUM, the vector, halfvec,
# bit and sparsevec types with sizes 4 x dims + 8, 2 x dims + 8, dims / 8 + 8 and 8 x non zero + 16 bytes, up to 16,000
# dimensions or non zero elements, index limits 2,000, 4,000, 64,000 and 1,000 non zero, finite values only, the
# sparsevec text format {index:value}/dims with indexes from 1, untyped vector columns with expression and partial
# indexes, STORAGE PLAIN, the 32 TB table limit, WAL replication), the PostgreSQL 19 docs on TOAST (2 kB threshold,
# about 2,000 byte chunks), and the SQL below run in PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup

chapter('rg-pgvector')
K = Kit()

K.code('sizes', r'''
# Bytes per value for each pgvector type, using the formulas from the pgvector reference
def size(kind, dims, nonzero=0):
    return {"vector": 4 * dims + 8, "halfvec": 2 * dims + 8, "bit": dims // 8 + 8, "sparsevec": 8 * nonzero + 16}[kind]

for dims in [384, 768, 1536, 3072]:
    v, h, b = size("vector", dims), size("halfvec", dims), size("bit", dims)
    over = "over 2 kB, TOASTed" if v > 2032 else "fits in the row"
    print(f"{dims:5d} dims: vector {v:6d} B ({over}), halfvec {h:5d} B, bit {b:4d} B")
print("sparsevec with 120 non zero values:", size("sparsevec", 30000, 120), "B")
''')

K.code('sparse', r'''
# Read and write the sparsevec text format: {index:value,...}/dims, indexes start at 1
def to_sparse_text(values):
    parts = [f"{i}:{v:g}" for i, v in enumerate(values, start=1) if v != 0]
    return "{" + ",".join(parts) + "}/" + str(len(values))

def from_sparse_text(text):
    body, dims = text.split("/")
    out = [0.0] * int(dims)
    for pair in body.strip("{}").split(","):
        if pair:
            i, v = pair.split(":")
            out[int(i) - 1] = float(v)
    return out

dense = [1, 0, 2, 0, 3]
text = to_sparse_text(dense)
print(text)
print(from_sparse_text(text))
print(from_sparse_text("{2:0.5,9:1.25}/10"))
''')

K.code('centroid', r'''
# What SELECT AVG(embedding) computes: the mean of each position. Normalise it before cosine search.
import math

rows = {"refunds": [[0.9, 0.1, 0.0], [0.8, 0.3, 0.1]], "delivery": [[0.1, 0.9, 0.2], [0.0, 0.8, 0.4]]}
for cat, vecs in rows.items():
    mean = [sum(col) / len(vecs) for col in zip(*vecs)]
    n = math.sqrt(sum(x * x for x in mean))
    print(cat, "avg", [round(x, 3) for x in mean], "normalised", [round(x / n, 3) for x in mean])
''')

LIT_TS = '''// Turn arrays into pgvector text literals, the form drivers send to PostgreSQL
const vectorLiteral = (v: number[]): string => {
  if (v.some((x) => !Number.isFinite(x))) throw new Error("pgvector accepts finite numbers only");
  return "[" + v.join(",") + "]";
};
const sparseLiteral = (v: number[]): string =>
  "{" + v.flatMap((x, i) => (x !== 0 ? [`${i + 1}:${x}`] : [])).join(",") + "}/" + v.length;

console.log(vectorLiteral([0.12, -0.5, 0.33]));
console.log(sparseLiteral([0, 1.5, 0, 0, 2]));
try {
  vectorLiteral([1, NaN]);
} catch (e) {
  console.log((e as Error).message);
}'''

CRUD = '''-- A table for document chunks with a 3 number embedding (real models use 384 to 3,072)
CREATE TABLE chunks (
  id        bigserial PRIMARY KEY,
  doc       text NOT NULL,
  body      text NOT NULL,
  embedding vector(3)
);

INSERT INTO chunks (doc, body, embedding) VALUES
  ('faq', 'Refunds take 5 to 7 days.',        '[0.9,0.1,0.0]'),
  ('faq', 'Orders ship within 2 days.',       '[0.1,0.9,0.2]'),
  ('faq', 'Change your address in Settings.', '[0.2,0.3,0.9]');

-- Upsert: insert, or replace the embedding when the id already exists
INSERT INTO chunks (id, doc, body, embedding) VALUES (2, 'faq', 'Orders ship within 1 day.', '[0.1,0.95,0.2]')
ON CONFLICT (id) DO UPDATE SET body = EXCLUDED.body, embedding = EXCLUDED.embedding;

UPDATE chunks SET embedding = '[0.85,0.15,0.0]' WHERE id = 1;
DELETE FROM chunks WHERE id = 3;

SELECT id, body, embedding, vector_dims(embedding) AS dims, round(vector_norm(embedding)::numeric, 3) AS norm
FROM chunks ORDER BY id;'''

RULES = '''-- The column has 3 dimensions, so 2 numbers are refused
INSERT INTO chunks (doc, body, embedding) VALUES ('x', 'wrong size', '[1,2]');

-- Only finite numbers are allowed
INSERT INTO chunks (doc, body, embedding) VALUES ('x', 'not a number', '[1,NaN,2]');

-- Mixing sizes in one comparison fails too
SELECT '[1,2,3]'::vector <-> '[1,2]'::vector;

-- These work
SELECT count(*) FROM chunks;'''

TYPES = '''-- Four types for four jobs
SELECT '[0.5,-1,2]'::halfvec            AS half,
       '{1:1.5,4:2}/5'::sparsevec        AS sparse,
       '{1:1.5,4:2}/5'::sparsevec::vector AS sparse_as_dense,
       '1011'::bit(4)                    AS bits;

-- Sizes in bytes for 1,536 numbers
SELECT pg_column_size(array_fill(0.1, ARRAY[1536])::vector)  AS vector_1536,
       pg_column_size(array_fill(0.1, ARRAY[1536])::halfvec) AS halfvec_1536;

-- Several models in one table: an untyped column, one partial expression index per model
CREATE TABLE embeddings (model text, item bigint, embedding vector, PRIMARY KEY (model, item));
INSERT INTO embeddings VALUES ('small', 1, '[1,0,0]'), ('small', 2, '[0,1,0]'), ('big', 1, '[1,0,0,0,1]');
CREATE INDEX ON embeddings USING hnsw ((embedding::vector(3)) vector_l2_ops) WHERE (model = 'small');
SELECT item FROM embeddings WHERE model = 'small' ORDER BY embedding::vector(3) <-> '[0.9,0.1,0]' LIMIT 1;'''

AGG = '''CREATE TABLE tickets (id int, topic text, embedding vector(3));
INSERT INTO tickets VALUES
  (1, 'refunds',  '[0.9,0.1,0.0]'), (2, 'refunds',  '[0.8,0.3,0.1]'),
  (3, 'delivery', '[0.1,0.9,0.2]'), (4, 'delivery', '[0.0,0.8,0.4]');

-- The average embedding of each topic: a centroid
SELECT topic, avg(embedding) AS centroid FROM tickets GROUP BY topic ORDER BY topic;

-- Which topic is a new ticket closest to? Compare with the normalised centroids.
SELECT topic, round((l2_normalize(avg(embedding)) <=> '[0.7,0.2,0.1]')::numeric, 4) AS cosine_distance
FROM tickets GROUP BY topic ORDER BY cosine_distance;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'PostgreSQL that understands vectors', f'''
{talk('pgvector is a free extension, started by Andrew Kane in 2021, that teaches PostgreSQL a new kind of column: a list of numbers. Once it is installed, your embeddings live in the same database as your users, orders and documents. You can join them, filter them, back them up and replicate them with tools you already trust. That is why many teams start their RAG system on pgvector before they consider a separate vector database. Version 0.8.7 came out on 1 October 2026 and works with PostgreSQL 13 and newer, including PostgreSQL 19.')}
{wwh('pgvector adds the vector, halfvec, bit and sparsevec types, distance operators, and HNSW and IVFFlat indexes to PostgreSQL.',
     'Vectors sit next to the rest of your data with transactions, joins, backups, replication and access control for free.',
     'Install the extension, run CREATE EXTENSION vector, add a vector(n) column sized for your model, and query with ORDER BY distance LIMIT k.')}
{setup('pgvector on your machine', [
    ['Docker', '<code>docker run -d --name pgv -e POSTGRES_PASSWORD=lab -p 5432:5432 pgvector/pgvector:pg18</code> (tags exist for each PostgreSQL version, for example pg19).'],
    ['Ubuntu or Debian', 'With the PostgreSQL APT repository: <code>sudo apt install postgresql-18-pgvector</code>. Use your server version number.'],
    ['macOS', '<code>brew install pgvector</code>, or use Postgres.app, which includes it.'],
    ['Windows', 'Use the Docker image, or build with <code>nmake /F Makefile.win</code> from a Visual Studio x64 command prompt.'],
    ['Every database', '<code>CREATE EXTENSION vector;</code> once. After upgrading the package: <code>ALTER EXTENSION vector UPDATE;</code>'],
    ['Cloud', 'Most hosted PostgreSQL services include pgvector. Check which version they offer.']])}
{viz('rgrow')}
''', kw=['pgvector', 'extension', 'install', 'Docker', 'apt', 'Homebrew', 'CREATE EXTENSION', 'ALTER EXTENSION'])

K.lesson('crud', 'Store, update and delete', f'''
{talk('A vector column behaves like any other column. You insert a value written as numbers in square brackets, update it, upsert it with ON CONFLICT and delete rows as usual. Good table design keeps the text and the embedding together, plus anything you will filter on later, such as the document, language or owner. Press Step to watch each statement run in real PostgreSQL in this page.')}
{pg('Everyday SQL with vectors', CRUD, {2: 'Size the column for your model: vector(768) for embeddinggemma, vector(1536) for text-embedding-3-small.', 14: 'ON CONFLICT turns the insert into an update when the id exists.', 20: 'vector_dims and vector_norm check what is stored.'})}
{pg('Rules the database enforces', RULES, {2: 'Wrong number of dimensions: refused.', 5: 'NaN and Infinity: refused.', 8: 'Different sizes cannot be compared.'}, setup_sql=CRUD.split('-- Upsert')[0], errors=3)}
{note('For bulk loads use COPY in binary format from your driver. It is far faster than many INSERT statements. Build indexes after the first big load.', 'tip')}
''', kw=['INSERT', 'UPSERT', 'ON CONFLICT', 'UPDATE', 'DELETE', 'COPY', 'vector_dims', 'vector_norm', 'table design'])

K.lesson('types', 'Four types: vector, halfvec, sparsevec, bit', f'''
{talk('vector stores four byte floats and is the default. halfvec stores two byte floats and halves the size. sparsevec stores only the numbers that are not zero, written as position colon value, with positions counted from one, which suits keyword style embeddings with thousands of positions but few non zero ones. bit stores ones and zeros, for binary codes. Each type can hold up to 16,000 dimensions, but indexes have their own limits, which matter for big models.')}
{table(['Type', 'Bytes per value', 'Max stored', 'Max for HNSW and IVFFlat'], [
    ['vector', '4 &times; dims + 8', '16,000 dims', '2,000 dims'],
    ['halfvec', '2 &times; dims + 8', '16,000 dims', '4,000 dims'],
    ['bit', 'dims / 8 + 8', 'PostgreSQL bit limit', '64,000 dims'],
    ['sparsevec', '8 &times; non zero + 16', '16,000 non zero', '1,000 non zero (HNSW)']])}
{pg('Types, sizes and several models in one table', TYPES, {2: 'halfvec, sparsevec and bit literals.', 4: 'A sparsevec can be cast to a dense vector.', 8: 'array_fill makes a 1,536 number test value.', 12: 'An untyped vector column accepts any size.', 14: 'Index only the rows of one model, cast to its size.'})}
{run('sizes')}
{run('sparse')}
''', kw=['vector', 'halfvec', 'sparsevec', 'bit', 'dimensions limit', 'TOAST', 'storage', 'multiple models'])

K.lesson('agg', 'Aggregates and centroids', f'''
{talk('pgvector can average vectors with AVG and add them with SUM. The average of all embeddings in a group is the centroid of that group. It is handy for routing: compare a new support ticket with the centroid of each topic and send it to the closest team. For cosine distance, normalise the centroid first with l2_normalize, because averaging makes vectors shorter.')}
{pg('Topic centroids and routing', AGG, {7: 'One average vector per topic.', 10: 'Normalise, then compare by cosine distance. The smallest distance wins.'})}
{run('centroid')}
{ts('literals.ts', LIT_TS, {2: 'The text form drivers send: numbers in square brackets.', 6: 'Sparse form: position:value pairs, positions from 1, then /dims.', 12: 'Bad values fail early, in your own code.'})}
''', kw=['AVG', 'SUM', 'centroid', 'l2_normalize', 'routing', 'aggregates'])

K.lesson('ops', 'Storage, limits and operations', f'''
{talk('A few facts keep pgvector healthy. A vector of 1,536 numbers takes about six kilobytes, which is over the two kilobyte line where PostgreSQL compresses or moves values to a side table called TOAST. Embeddings compress poorly, so reading them back means extra work. The pgvector guide suggests halfvec for a smaller working set, and STORAGE PLAIN to keep values in the row. A normal table can hold 32 terabytes, and partitions can hold far more. pgvector writes to the write ahead log, so replication, point in time recovery and backups work as for any table.')}
{fx('Rough table size', 'size &asymp; rows &times; (bytes per value + about 40 bytes of row overhead and id)', 'Add the text columns and the indexes on top.')}
{versus('pgvector or a separate vector database', ['', 'pgvector', 'Dedicated vector database'], [
    ['Data', 'Same database as everything else', 'A second system to keep in sync'],
    ['Queries', 'Full SQL: joins, filters, transactions', 'Vector first API, filters on metadata'],
    ['Operations', 'Your existing PostgreSQL backups and replicas', 'Managed or self run, often serverless'],
    ['Scale', 'Millions to hundreds of millions per node, more with sharding', 'Built for billions and high write rates'],
    ['Best for', 'Most apps and teams already on PostgreSQL', 'Huge collections, many tenants, no SQL team']],
    'Start with pgvector unless you already know the scale or features you need are beyond it.')}
{see('sql', 'sql-intro', 'SQL: what a database is', 'A refresher on tables, rows and SQL itself before you add vectors.')}
''', kw=['TOAST', 'STORAGE PLAIN', '32 TB', 'replication', 'WAL', 'backup', 'pgvector versus vector database'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners create a vector column and insert rows. Intermediate learners choose types, upsert and use aggregates. Professionals size tables, avoid TOAST surprises and plan model upgrades with untyped columns or new tables. Experts run pgvector at scale with partitions, replicas and sharding.')}
{ladder(
    '<p>A vector column, INSERT and ORDER BY distance.</p>',
    '<p>vector, halfvec, sparsevec, bit, upserts, centroids.</p>',
    '<p>Table sizing, STORAGE PLAIN, COPY loads, several models side by side.</p>',
    '<p>Partitioning, replicas, sharding with Citus or PgDog, zero downtime model migrations.</p>')}
{grow('Create a vector table.', 'Model a RAG table with the right types.', 'Run pgvector for hundreds of millions of rows.')}
{pglab('Centroid per topic', 'The <code>tickets</code> table from lesson 4 exists. Return each <b>topic</b> and the <b>count</b> of its tickets, plus its average embedding as <b>centroid</b>, ordered by topic.',
       "SELECT topic, count(*) AS count FROM tickets GROUP BY topic ORDER BY topic;",
       "SELECT topic, count(*) AS count, avg(embedding) AS centroid FROM tickets GROUP BY topic ORDER BY topic;",
       setup_sql=AGG.split('-- The average')[0], hint='Add avg(embedding) AS centroid to the select list.')}
{lab('Model a real table', 'In your Docker lab create <code>chunks(id bigserial primary key, doc_id bigint, lang text, body text, embedding halfvec(768))</code>. Load 1,000 chunks from your own notes with the embedding script from Foundations 1.5, then check sizes with <code>pg_total_relation_size</code>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>pgvector</b>: CREATE EXTENSION vector, then vector(n) columns. 0.8.7, PostgreSQL 13 and newer.',
    '<b>Types</b>: vector (4 B), halfvec (2 B), sparsevec (non zero only), bit (1 bit).',
    '<b>Index limits</b>: 2,000, 4,000, 64,000 dims, 1,000 non zero for sparsevec.',
    '<b>SQL as usual</b>: upserts, COPY, AVG and SUM, joins and filters.',
    '<b>Size</b>: 1,536 floats is over the 2 kB TOAST line. Consider halfvec and STORAGE PLAIN.'],
    'pgvector 3.2: building and running indexes.')}
{files('Two tasks: pgvector value sizes, and the sparsevec text format.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which command enables pgvector in a database?', ['INSTALL vector', 'CREATE EXTENSION vector', 'LOAD vector', 'ENABLE pgvector'], 1, 'Once per database.', 'After the package is installed.')
K.quiz('e', 'How is a 3 number vector written in SQL?', ['(1,2,3)', "'[1,2,3]'", '{1,2,3}', '1-2-3'], 1, 'Square brackets in quotes.', 'Arrays use braces, vectors use brackets.')
K.quiz('e', 'Bytes for vector(768)?', ['768', '1,544', '3,080', '6,152'], 2, '4 &times; 768 + 8.', '3,080 bytes.')
K.quiz('m', 'What does ON CONFLICT (id) DO UPDATE do?', ['Deletes rows', 'Updates the row when the id already exists, inserts otherwise', 'Raises an error', 'Creates an index'], 1, 'Upsert.', 'Handy for re-embedding.')
K.quiz('m', 'The sparsevec literal {2:0.5}/4 as a dense vector is', ['[0.5,0,0,0]', '[0,0.5,0,0]', '[0,0,0.5,0]', '[2,0.5,0,0]'], 1, 'Positions start at 1.', 'Position 2 holds 0.5.')
K.quiz('m', 'Max dimensions for an HNSW index on vector?', ['1,000', '2,000', '4,000', '16,000'], 1, 'halfvec doubles it.', '4,000 for halfvec, 64,000 for bit.')
K.quiz('m', 'Inserting [1,NaN,2] into a vector column', ['Works', 'Fails: only finite numbers are allowed', 'Stores zero', 'Stores null'], 1, 'Finite only.', 'Also no Infinity.')
K.quiz('h', 'Why normalise AVG(embedding) before cosine comparison?', ['Rounding', 'Averaging shortens vectors, normalising restores length 1', 'SQL needs it', 'It is faster'], 1, 'Length.', 'l2_normalize.')
K.quiz('h', 'Why can a vector(1536) column be slow to read back?', ['Bad index', 'About 6 kB per value passes the 2 kB TOAST line, so values are moved out of line', 'Encoding', 'Locks'], 1, 'TOAST.', 'Consider halfvec or STORAGE PLAIN.')
K.quiz('h', 'How do you index one model’s rows in an untyped vector column?', ['You cannot', 'Expression index with a cast to its size plus a partial WHERE on the model', 'GIN index', 'B-tree'], 1, 'Expression plus partial.', 'Query with the same cast.')
K.quiz('x', 'Interview: you must switch embedding models from 768 to 1,024 dimensions with no downtime. Plan?', ['ALTER the column in place', 'Add a new column or table, backfill new embeddings in batches, build the index, switch reads, then drop the old one', 'Delete everything first', 'Mix sizes in one indexed column'], 1, 'Expand and contract.', 'Dual write while backfilling.')

K.calc('e', 'Bytes for halfvec(1024)?', '2056', '2 &times; dims + 8.', ['2 &times; 1,024 = 2,048.', 'Add 8.', eq('2,056 bytes')], check=2056)
K.calc('e', 'Bytes for bit(1024)?', '136', 'dims / 8 + 8.', ['1,024 / 8 = 128.', 'Add 8.', eq('136 bytes')], check=136)
K.calc('m', 'Bytes for a sparsevec with 50 non zero values?', '416', '8 &times; nnz + 16.', ['8 &times; 50 = 400.', 'Add 16.', eq('416 bytes')], check=416)
K.calc('m', 'Bytes for vector(1536)?', '6152', '4 &times; dims + 8.', ['4 &times; 1,536 = 6,144.', 'Add 8.', eq('6,152 bytes')], check=6152)
K.calc('h', '20 million rows of vector(1536) plus about 40 bytes each: GiB? 1 decimal.', '115.3', 'rows &times; bytes.', ['6,152 + 40 = 6,192 bytes.', '20,000,000 &times; 6,192 = 123,840,000,000.', eq('/ 2<sup>30</sup> = 115.3 GiB')], check=round(20_000_000 * 6192 / 2**30, 1), tol=0.05)
K.calc('h', 'Same rows as halfvec(1536): GiB? 1 decimal.', '58.1', '2 &times; dims + 8 + 40.', ['3,080 + 40 = 3,120 bytes.', '20,000,000 &times; 3,120 = 62,400,000,000.', eq('/ 2<sup>30</sup> = 58.1 GiB')], check=round(20_000_000 * 3120 / 2**30, 1), tol=0.05)

K.assign('psize', 'e', 'pgvector value sizes',
         '<p>Write <code>pg_size(kind, dims, nonzero=0)</code> returning the bytes for one value: vector 4&times;dims+8, halfvec 2&times;dims+8, bit dims//8+8, sparsevec 8&times;nonzero+16.</p>',
         '''
def pg_size(kind, dims, nonzero=0):
    # your code here
    pass
''', [('pg_size("vector", 768)', 3080), ('pg_size("halfvec", 1024)', 2056), ('pg_size("bit", 1024)', 136), ('pg_size("sparsevec", 30000, 50)', 416)],
         '''
def pg_size(kind, dims, nonzero=0):
    if kind == "vector":
        return 4 * dims + 8
    if kind == "halfvec":
        return 2 * dims + 8
    if kind == "bit":
        return dims // 8 + 8
    return 8 * nonzero + 16
''', 'One if per type.', '<p>Use it to size a table before you load it.</p>')
K.assign('sparsefmt', 'm', 'Write the sparsevec format',
         '<p>Write <code>to_sparse(values)</code> that returns the pgvector sparsevec text: non zero entries as index:value with indexes from 1, joined by commas, inside braces, then a slash and the length. Format values with <code>f"{v:g}"</code>.</p>',
         '''
def to_sparse(values):
    # your code here
    pass
''', [('to_sparse([1, 0, 2, 0, 3])', '{1:1,3:2,5:3}/5'), ('to_sparse([0, 0])', '{}/2'), ('to_sparse([0, 0.5])', '{2:0.5}/2')],
         '''
def to_sparse(values):
    parts = [f"{i}:{v:g}" for i, v in enumerate(values, start=1) if v != 0]
    return "{" + ",".join(parts) + "}/" + str(len(values))
''', 'enumerate(values, start=1) gives SQL style positions.', '<p>The same format the pgvector README documents.</p>')

K.must('Setup', 'Install the package (Docker pgvector/pgvector:pgNN, apt postgresql-NN-pgvector, brew), CREATE EXTENSION vector, ALTER EXTENSION vector UPDATE after upgrades.')
K.must('Types', 'vector 4&times;d+8, halfvec 2&times;d+8, bit d/8+8, sparsevec 8&times;nnz+16 bytes. Finite values only.')
K.must('Limits', 'Store up to 16,000 dims. Index up to 2,000 (vector), 4,000 (halfvec), 64,000 (bit), 1,000 non zero (sparsevec).')
K.must('SQL', 'Upsert with ON CONFLICT, bulk load with binary COPY, AVG and SUM for centroids, index after loading.')
K.must('Storage', 'Over about 2 kB values are TOASTed. halfvec and STORAGE PLAIN keep the working set small.')

T = K.topic(
    slug='rg-pgvector', topic='rg-pgvector', step=(1, 'pgvector in depth', 'rg-p1', 'Store, index and query vectors in PostgreSQL, and build an app on top.', 'pgvector and vector databases'),
    title='pgvector: vectors inside PostgreSQL', short='pgvector in depth', badge='3.1', minutes=55,
    lead='Install pgvector, design tables for embeddings, insert, upsert and delete them, choose between vector, halfvec, sparsevec and bit, size your tables and avoid TOAST surprises, with every statement running live in real PostgreSQL 19.',
    desc='pgvector, PostgreSQL, CREATE EXTENSION vector, vector type, halfvec, sparsevec, bit, upsert, ON CONFLICT, COPY, AVG, centroid, TOAST, STORAGE PLAIN, dimension limits, Docker pgvector image',
    summary='Installing pgvector, the four types and their sizes and limits, everyday SQL, centroids and storage facts.',
    keywords=['pgvector', 'PostgreSQL', 'halfvec', 'sparsevec', 'TOAST'],
    recap='<p>Keep vectors next to your data, size them on purpose, and let PostgreSQL do what it already does well.</p>',
    added='2026-12-07')
