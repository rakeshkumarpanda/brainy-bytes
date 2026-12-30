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
<h3>A new shelf in the old kitchen</h3>
<p>A family has a kitchen that they have used for years. They know where the pots are, the gas is connected, and the fire extinguisher hangs beside the door. Now they want to begin baking bread. They could rent a second kitchen for that, on the other side of the city. It would be perfectly equipped for bread. But the salt would then be in one kitchen and the flour in the other, and somebody would have to drive back and forth all the time. Most families would rather put a new shelf and an oven into the kitchen that they already have.</p>
<p>pgvector is this shelf. PostgreSQL is a database that has existed for about thirty years, and a large part of the world stores its customers, orders and invoices in it. It could store numbers, text and dates, but not vectors. pgvector is a free extension that adds this ability. Andrew Kane started it in 2021.</p>
<h3>What it means to keep everything in one place</h3>
<p>Suppose the vectors are in a separate system. A customer deletes a document. Your program has to delete it in PostgreSQL and then in the vector database too. If the second step fails, because the network was interrupted for a moment, the document is gone from the list, but the search still finds it. The language model then quotes from a document that no longer exists. To avoid such cases you need repair programs, and these need somebody who looks after them.</p>
<p>If everything lies in one database, you do both in one transaction. Either both happen or neither does. There is no state in between.</p>
<p>The second advantage is the question itself. &ldquo;Find the five most similar tickets of customers who have a contract, and show me the name of the person responsible&rdquo; is one single SQL query, with a WHERE and a JOIN. With two systems you would have to fetch a list from one and check it against the other.</p>
<p>The third is that you have nothing new to learn for the operation. Backups, access rights, monitoring and copies on a second server work for vectors exactly as for everything else.</p>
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
<h3>Follow one row onto the disk</h3>
<p>Before we write the first table, it is useful to know what a vector weighs. The animation takes a single vector with 1,536 numbers and shows what PostgreSQL does with it.</p>
{viz('rgrow')}
<p>The vector has 4 bytes for each number and 8 bytes for the head, together 6,152 bytes. That is large for a database. PostgreSQL stores its data in pages of 8 kilobytes and likes several rows to fit on one page. If a row has more than about 2 kilobytes, it moves the large value to a side table and keeps only a pointer in the row. This side table is called TOAST. The word stands for The Oversized-Attribute Storage Technique, and yes, the developers had fun with it.</p>
<p>The vector is cut into 4 pieces of about 2 kilobytes there. For ordinary columns, for example a long description, that is excellent, because you rarely need them. But a vector is needed for each distance calculation. For every row the pieces have to be fetched and put together. You will see in the lesson on storage what you can do about it.</p>
<p>In the last step the calculation is extended to 10 million rows: about 57.7 gibibytes, for the table alone and without an index. Now use the control for the number of dimensions and set it to 384. The vector then fits into the row, and the TOAST step disappears.</p>
''', kw=['pgvector', 'extension', 'install', 'Docker', 'apt', 'Homebrew', 'CREATE EXTENSION', 'ALTER EXTENSION'])

K.lesson('crud', 'Store, update and delete', f'''
<h3>A column like any other</h3>
<p>If you know a little SQL, you know nearly everything already. There is one new type, <code>vector(3)</code>. The number in the brackets is the count of dimensions, and it must match your embedding model. For a model with 768 numbers write <code>vector(768)</code>. The value itself is written as a text with square brackets: <code>'[0.9,0.1,0.0]'</code>.</p>
<p>What belongs in the same table as the vector? Above all the text from which it was made. It sounds like waste, but you will need it. When the search finds a vector, you want to show the text and not the numbers. And when one day you change the model, all vectors must be calculated again from the texts.</p>
<p>Add everything you want to filter by later: the document, the language, the date, the owner. And write down which model made the vector. This one column will save you a lot of trouble in a year.</p>
{pg('Everyday SQL with vectors', CRUD, {2: 'Size the column for your model: vector(768) for embeddinggemma, vector(1536) for text-embedding-3-small.', 14: 'ON CONFLICT turns the insert into an update when the id exists.', 20: 'vector_dims and vector_norm check what is stored.'})}
<p>Follow the statements one at a time. After the insert there are three rows. Then something interesting comes, the upsert. The word is made up of update and insert. The statement says: insert this row with id 2, and if there already is one with this id, then replace its text and its vector. The word EXCLUDED means the row that was refused because it already exists.</p>
<p>You need an upsert whenever documents change. The program that reads in your documents does not have to know whether a piece is new or old. It simply sends it, and the result is right in both cases. It can even be run twice by mistake without any harm.</p>
<p>The last query shows two helpful functions. <code>vector_dims</code> says how many numbers are in it. <code>vector_norm</code> says how long the arrow is. With a model that normalises its vectors, 1 must appear everywhere. If you find other values, something has gone wrong on the way, or your model does not normalise.</p>
<h3>The database guards the door</h3>
<p>It is good if errors are noticed when storing and not three weeks later when searching.</p>
{pg('Rules the database enforces', RULES, {2: 'Wrong number of dimensions: refused.', 5: 'NaN and Infinity: refused.', 8: 'Different sizes cannot be compared.'}, setup_sql=CRUD.split('-- Upsert')[0], errors=3)}
<p>The first attempt sends two numbers to a column for three. PostgreSQL refuses: &ldquo;expected 3 dimensions, not 2&rdquo;. You will see this message in real life if somebody has changed the model and forgotten the table. The second attempt contains NaN, which stands for &ldquo;not a number&rdquo; and comes about through a failed calculation, such as a division by zero. A single such value would spoil every comparison. The third attempt compares vectors of different length, which has no meaning. At the end you see that the table still has its three rows. None of the wrong attempts left anything behind.</p>
<p>What the database cannot notice is a change of model with the same number of dimensions. Two models with 768 numbers each fit into the same column, and their vectors have nothing to do with each other. The search then returns nonsense without any error message. This is precisely why the column with the name of the model is so valuable.</p>
{note('For bulk loads use COPY in binary format from your driver. It is far faster than many INSERT statements. Build indexes after the first big load.', 'tip')}
<p>A few words about large amounts. A single INSERT has a cost of its own: the statement is sent, checked, executed and confirmed. With one million rows this takes hours. COPY sends all rows in one stream and needs minutes. Also create the index only after the first big load, because an index has to be updated with every inserted row.</p>
''', kw=['INSERT', 'UPSERT', 'ON CONFLICT', 'UPDATE', 'DELETE', 'COPY', 'vector_dims', 'vector_norm', 'table design'])

K.lesson('types', 'Four types: vector, halfvec, sparsevec, bit', f'''
<h3>Four kinds of boxes</h3>
<p>In a warehouse there are boxes for different things. You could put everything into the largest one, but then you would transport a lot of air. pgvector also has four kinds of boxes for numbers.</p>
<p><code>vector</code> is the normal one. Each number takes 4 bytes. If you do not know what to take, take this one.</p>
<p><code>halfvec</code> uses 2 bytes per number. The values are a bit coarser, and as you saw in the chapter on quantisation, the results hardly change. For new projects with many rows it is a very good choice.</p>
<p><code>bit</code> stores one bit per number, only zero or one. It is used for the first quick pass with binary codes.</p>
<p><code>sparsevec</code> is something different. It is made for vectors in which nearly everything is zero.</p>
<h3>Writing down only what is there</h3>
<p>Think of a shopping list in a supermarket with 30,000 articles. You could give a list with 30,000 lines to the shop: apples 0, bananas 6, pears 0, and so on. Nobody does that. You write only the three things you need, and everything that is not on the list means zero.</p>
<p>A sparse vector works the same way. It only notes the positions at which something stands. <code>{{1:1.5,4:2}}/5</code> means: position 1 has the value 1.5, position 4 has the value 2, and in total there are 5 positions. All others are zero. Attention, counting begins with 1 here, whereas most programming languages start with 0. This is a popular mistake.</p>
<p>Such vectors come from methods that work with words. Each position stands for a word of the vocabulary, and a text contains only a few hundred of the 30,000 words. You will meet them again in the chapters on hybrid search.</p>
{run('sparse')}
<p>The program translates in both directions. From the list 1, 0, 2, 0, 3 it makes the short form and back again. In the last line only two values are given, and the other eight positions are filled with zeros.</p>
<h3>How large are they</h3>
{table(['Type', 'Bytes per value', 'Max stored', 'Max for HNSW and IVFFlat'], [
    ['vector', '4 &times; dims + 8', '16,000 dims', '2,000 dims'],
    ['halfvec', '2 &times; dims + 8', '16,000 dims', '4,000 dims'],
    ['bit', 'dims / 8 + 8', 'PostgreSQL bit limit', '64,000 dims'],
    ['sparsevec', '8 &times; non zero + 16', '16,000 non zero', '1,000 non zero (HNSW)']])}
{run('sizes')}
<p>Compare the lines. With 384 dimensions a normal vector fits comfortably into the row. From 768 on it is over the limit of 2 kilobytes and moves to the side table. As halfvec, 768 numbers take only 1,544 bytes and stay in the row. This is the second advantage of halfvec: it is not only half as large, but often also spares you the detour. The sparse vector has 30,000 positions and still needs just 976 bytes, because only 120 of them are occupied.</p>
<p>The last column of the table shows the limits for the index. It is different from what may be stored. You may store a vector with 3,072 numbers in the type vector, but you cannot build an HNSW index on it, because its limit is 2,000. If your model delivers 3,072 dimensions, then use halfvec with a limit of 4,000, or shorten the vectors.</p>
<h3>Several models at the same time</h3>
{pg('Types, sizes and several models in one table', TYPES, {2: 'halfvec, sparsevec and bit literals.', 4: 'A sparsevec can be cast to a dense vector.', 8: 'array_fill makes a 1,536 number test value.', 12: 'An untyped vector column accepts any size.', 14: 'Index only the rows of one model, cast to its size.'})}
<p>The most useful part of this example is at the end. There you see a table with a column of the type <code>vector</code> without a number in brackets. It accepts vectors of any length. So the vectors of an old and a new model can lie next to each other. For each model you create a partial index with a cast to the right size.</p>
<p>That is how a change of model without interruption works. You calculate the new vectors in the background while the users still search in the old ones. Once all are finished and a test shows better results, you change the name of the model in the query. If something goes wrong, you change it back.</p>
''', kw=['vector', 'halfvec', 'sparsevec', 'bit', 'dimensions limit', 'TOAST', 'storage', 'multiple models'])

K.lesson('agg', 'Aggregates and centroids', f'''
<h3>The middle of a group</h3>
<p>A school has four clubs, and a new pupil does not know where to go. You ask about their hobbies and compare. But with whom should you compare them? Each club has fifty members. You could compare them with every single one. It is simpler to imagine the typical member of each club and to compare with these four.</p>
<p>The typical member of a group of vectors is their average, the centroid. PostgreSQL has always been able to calculate averages with AVG, and pgvector has taught it to do this with vectors too. Each position is averaged separately. From (0.9, 0.1, 0.0) and (0.8, 0.3, 0.1) we get (0.85, 0.2, 0.05).</p>
{pg('Topic centroids and routing', AGG, {7: 'One average vector per topic.', 10: 'Normalise, then compare by cosine distance. The smallest distance wins.'})}
<p>There are four tickets with two topics here, refunds and delivery. The first query calculates one centroid for each topic. The second takes a new ticket with the vector (0.7, 0.2, 0.1) and asks which centroid is closer. The distance to refunds is 0.0042, and to delivery it is 0.6458. The new ticket therefore goes to the refunds team, without a language model and in less than a millisecond.</p>
<p>Such a sorting is called routing. You can use it to send questions to the right part of your documents, to pre-sort e-mails or to find outliers. A ticket that is far from all centroids is probably about something new, and a person should look at it.</p>
<h3>Averages are shorter</h3>
<p>If two arrows point in different directions and you take their average, then the result is shorter than each of them. The more they differ, the shorter it becomes. For the cosine distance the length does not matter, since the formula divides by it. But if you use the inner product, short centroids would be put at a disadvantage. So it is a good habit to bring centroids back to the length 1 with <code>l2_normalize</code>.</p>
{run('centroid')}
<p>The program does by hand what the database does. The average of refunds has a length of 0.875, and after normalising the numbers are a little larger, while the direction stays the same.</p>
<p>An average has a weakness that you should know. If a group consists of two completely different heaps, then its centroid lies in the middle between them, where there is nothing. A topic called &ldquo;other&rdquo; has no useful centre. In such a case it is better to form several smaller groups.</p>
<h3>From the program into the database</h3>
<p>When you work from a program, the vectors have to get into the database as text or in binary form. For most languages there is a small supplementary package that does this for you. It is still good to know what happens there.</p>
{ts('literals.ts', LIT_TS, {2: 'The text form drivers send: numbers in square brackets.', 6: 'Sparse form: position:value pairs, positions from 1, then /dims.', 12: 'Bad values fail early, in your own code.'})}
<p>The function makes a text with square brackets from a list of numbers. Before that it checks that all numbers are finite. In this way a NaN is discovered in your own program, where you can see which document it came from, and not only in the database.</p>
<p>Always pass this text as a parameter of the query, never by putting it together with the SQL text yourself. For numbers it would perhaps be harmless, but the text of the document stands right beside it, and there it would open the door for an SQL injection.</p>
''', kw=['AVG', 'SUM', 'centroid', 'l2_normalize', 'routing', 'aggregates'])

K.lesson('ops', 'Storage, limits and operations', f'''
<h3>Planning the room</h3>
<p>Before you buy furniture, you measure the room. For a table with vectors a short calculation is sufficient.</p>
{fx('Rough table size', 'size &asymp; rows &times; (bytes per value + about 40 bytes of row overhead and id)', 'Add the text columns and the indexes on top.')}
<p>Let us do it for 5 million chunks with 1,024 dimensions as vector. One value takes 4 × 1,024 + 8 = 4,104 bytes. Together with the head of the row it is about 4,150 bytes. Times 5 million that is about 20.7 gigabytes. The texts are added. With 1,000 characters each they take another 5 gigabytes. An HNSW index contains the vectors once more plus the connections, so about 21 to 22 gigabytes. In total you are at around 48 gigabytes on the disk, and the index should fit into the memory.</p>
<p>With halfvec the table with the vectors shrinks to about 10.5 gigabytes and the index as well. You see how much a single word in the table definition changes.</p>
<h3>The detour through the side table</h3>
<p>You know from the animation that vectors above 2 kilobytes are moved out. As long as you search through an HNSW index, this hurts little, because the index has its own copy of the vectors. It becomes noticeable with exact search and with re-ranking, where many full vectors are read from the table.</p>
<p>There are two remedies. With <code>ALTER TABLE chunks ALTER COLUMN embedding SET STORAGE PLAIN</code> you forbid the moving out. The vector then stays in the row, provided that everything together fits into one page of 8 kilobytes. This applies only to rows that are written afterwards. The other remedy is halfvec, which halves the value in the first place.</p>
<h3>What you get for free</h3>
<p>pgvector uses the same journal as all other tables. PostgreSQL first writes every change there before it changes the table itself. Three things follow from this. After a power failure nothing is lost. You can restore the state of yesterday at 14:32. And a second server can read along and always has a current copy, on which you can run part of the searches. For a separate vector database each of these points is a question that you would have to clarify first.</p>
<h3>When another database is better</h3>
{versus('pgvector or a separate vector database', ['', 'pgvector', 'Dedicated vector database'], [
    ['Data', 'Same database as everything else', 'A second system to keep in sync'],
    ['Queries', 'Full SQL: joins, filters, transactions', 'Vector first API, filters on metadata'],
    ['Operations', 'Your existing PostgreSQL backups and replicas', 'Managed or self run, often serverless'],
    ['Scale', 'Millions to hundreds of millions per node, more with sharding', 'Built for billions and high write rates'],
    ['Best for', 'Most apps and teams already on PostgreSQL', 'Huge collections, many tenants, no SQL team']],
    'Start with pgvector unless you already know the scale or features you need are beyond it.')}
<p>A widespread wrong belief is that pgvector is a toy for the beginning, and serious projects need a real vector database. Many systems with tens of millions of vectors run on pgvector without problems. The other extreme is wrong too. If you have a billion vectors, thousands of new ones per second and nobody in the team who knows PostgreSQL, then a specialised service is the more relaxed solution.</p>
<p>A good reason against pgvector is also when the vector search would slow down the main database. Both share processor and memory. If your shop has its busiest hour and at the same time an index is being rebuilt, customers feel it. Then put the vectors on a second PostgreSQL server or a copy, before you think of an entirely different system.</p>
{see('sql', 'sql-intro', 'SQL: what a database is', 'A refresher on tables, rows and SQL itself before you add vectors.')}
''', kw=['TOAST', 'STORAGE PLAIN', '32 TB', 'replication', 'WAL', 'backup', 'pgvector versus vector database'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>What changes with experience</h3>
<p>In the first week you are happy that a vector can be stored and found again. In the first month you choose types deliberately, use upserts and know how large your table will be.</p>
<p>Later it is about time. How do you change the model without the search being down for a day. How do you load ten million rows overnight. How do you notice that the index no longer fits into the memory. All of this is ordinary database work, and that is precisely the point of pgvector: the knowledge of thirty years applies.</p>
{ladder(
    '<p>A vector column, INSERT and ORDER BY distance.</p>',
    '<p>vector, halfvec, sparsevec, bit, upserts, centroids.</p>',
    '<p>Table sizing, STORAGE PLAIN, COPY loads, several models side by side.</p>',
    '<p>Partitioning, replicas, sharding with Citus or PgDog, zero downtime model migrations.</p>')}
{grow('Create a vector table.', 'Model a RAG table with the right types.', 'Run pgvector for hundreds of millions of rows.')}
<h3>Write the centroids</h3>
<p>In the exercise the table with the tickets already exists. The number per topic is there. Add the average vector.</p>
{pglab('Centroid per topic', 'The <code>tickets</code> table from lesson 4 exists. Return each <b>topic</b> and the <b>count</b> of its tickets, plus its average embedding as <b>centroid</b>, ordered by topic.',
       "SELECT topic, count(*) AS count FROM tickets GROUP BY topic ORDER BY topic;",
       "SELECT topic, count(*) AS count, avg(embedding) AS centroid FROM tickets GROUP BY topic ORDER BY topic;",
       setup_sql=AGG.split('-- The average')[0], hint='Add avg(embedding) AS centroid to the select list.')}
<h3>A table that lasts</h3>
<p>In the lab you create a table as you would for a real project, with halfvec and a column for the language. After loading, compare the size with the calculation from the lesson on storage. If both numbers are close to each other, you have understood what is happening.</p>
{lab('Model a real table', 'In your Docker lab create <code>chunks(id bigserial primary key, doc_id bigint, lang text, body text, embedding halfvec(768))</code>. Load 1,000 chunks from your own notes with the embedding script from Foundations 1.5, then check sizes with <code>pg_total_relation_size</code>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>pgvector adds a type for vectors to PostgreSQL, and everything else stays as you know it. Vectors, texts and conditions are in one place, and changes happen completely or not at all. vector is the normal type, halfvec saves half, bit is for a quick first pass, and sparsevec is for vectors that are nearly empty. Note the model for each vector, and calculate the size before you begin.</p>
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
    title='pgvector: vectors inside PostgreSQL', short='pgvector in depth', badge='1.1', minutes=55,
    lead='Install pgvector, design tables for embeddings, insert, upsert and delete them, choose between vector, halfvec, sparsevec and bit, size your tables and avoid TOAST surprises, with every statement running live in real PostgreSQL 19.',
    desc='pgvector, PostgreSQL, CREATE EXTENSION vector, vector type, halfvec, sparsevec, bit, upsert, ON CONFLICT, COPY, AVG, centroid, TOAST, STORAGE PLAIN, dimension limits, Docker pgvector image',
    summary='Installing pgvector, the four types and their sizes and limits, everyday SQL, centroids and storage facts.',
    keywords=['pgvector', 'PostgreSQL', 'halfvec', 'sparsevec', 'TOAST'],
    recap='<p>Keep vectors next to your data, size them on purpose, and let PostgreSQL do what it already does well.</p>',
    added='2026-12-07')
