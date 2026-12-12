# Production 1.1: keeping the index fresh. Checked against the pgvector README (HNSW indexes accept inserts without a
# rebuild, deletes leave dead tuples, "Vacuuming can take a while for HNSW indexes. Speed it up by reindexing first" with
# REINDEX INDEX CONCURRENTLY then VACUUM), the PostgreSQL docs for logical decoding and LISTEN and NOTIFY, the Debezium
# project page (change data capture from database logs), and the Pinecone docs on upsert, delete and namespaces.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-fresh')
K = Kit()

K.code('stale', r'''
# How many questions get an old answer after an edit, for three ways of updating the index
def next_sync(edit_hour, mode):
    if mode == "nightly at 02:00":
        return 2 if edit_hour < 2 else 26
    if mode == "hourly":
        return int(edit_hour) + 1
    return edit_hour + 1 / 60          # events: about a minute

questions_per_hour = 40
edit = 9.5                              # the refund page changes at 09:30
for mode in ["nightly at 02:00", "hourly", "on every change"]:
    stale_hours = next_sync(edit, mode) - edit
    print(f"{mode:17} stale for {stale_hours:5.2f} h  ->  about {round(stale_hours * questions_per_hour)} old answers")
''')

K.code('migrate', r'''
# Changing the embedding model without downtime: write both, backfill, switch, then clean up
chunks = [{"id": i, "old": f"vec_old_{i}", "new": None} for i in range(1, 6)]
plan = []

def embed_new(i):
    return f"vec_new_{i}"

# 1. new writes get both embeddings
chunks.append({"id": 6, "old": "vec_old_6", "new": embed_new(6)})
plan.append("dual write on for new and edited chunks")
# 2. backfill old rows in small batches
for c in chunks:
    if c["new"] is None:
        c["new"] = embed_new(c["id"])
plan.append(f"backfilled {sum(1 for c in chunks if c['new'])} of {len(chunks)} chunks")
# 3. compare recall on the golden set before switching reads
plan.append("golden set: new model recall@5 checked against old")
# 4. switch reads, keep the old column for a rollback window, then drop it
plan.append("reads switched to the new column, old column dropped after a week")
for n, step in enumerate(plan, start=1):
    print(n, step)
''')

WATCH_TS = '''// Decide what to do with each change event from the source system
type Change = { op: "create" | "update" | "delete"; id: string; hash?: string };

function action(ev: Change, stored: Map<string, string>): string {
  if (ev.op === "delete") return stored.has(ev.id) ? `delete chunks of ${ev.id}` : "ignore";
  if (stored.get(ev.id) === ev.hash) return "skip, text unchanged";
  return `re-chunk and embed ${ev.id}`;
}

const stored = new Map([["refunds.md", "a1"], ["battery.md", "b2"]]);
const events: Change[] = [
  { op: "update", id: "refunds.md", hash: "a9" },
  { op: "update", id: "battery.md", hash: "b2" },
  { op: "delete", id: "old-offer.md" },
  { op: "create", id: "delivery.md", hash: "c3" },
];
for (const e of events) console.log(e.op.padEnd(6), e.id.padEnd(13), "->", action(e, stored));'''

VACUUM_SQL = '''-- After many deletes or updates on a big table (from the pgvector README):
REINDEX INDEX CONCURRENTLY chunks_embedding_idx;   -- rebuild the HNSW index without blocking reads and writes
VACUUM chunks;                                      -- then clean up dead rows, which is much faster after the reindex'''

MODEL_SETUP = '''
CREATE TABLE chunks (id int PRIMARY KEY, body text, model text, embedding vector(3), embedding_v2 vector(3));
INSERT INTO chunks (id, body, model, embedding) VALUES
  (1, 'Refunds take 7 days.', 'old-model', '[0.9,0.1,0]'),
  (2, 'Battery lasts two days.', 'old-model', '[0,0.2,0.9]'),
  (3, 'Delivery takes 2 to 5 days.', 'old-model', '[0.3,0.9,0.1]');
'''
MODEL_LAB = MODEL_SETUP + "UPDATE chunks SET embedding_v2 = '[0.8,0.2,0.1]', model = 'new-model' WHERE id = 1;\n"

MODEL_SQL = '''UPDATE chunks SET embedding_v2 = '[0.8,0.2,0.1]', model = 'new-model' WHERE id = 1;
SELECT model, count(*) AS chunks FROM chunks GROUP BY model ORDER BY model;
SELECT id, body FROM chunks WHERE embedding_v2 IS NOT NULL ORDER BY embedding_v2 <=> '[0.85,0.15,0.05]' LIMIT 1;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'An answer is only as fresh as the index', f'''
{talk('A RAG bot never reads your documents at question time. It reads a copy, the index, built earlier. When the refund policy changes from 7 days to 5, the bot keeps saying 7 until the index catches up. When an offer ends and its page is deleted, the bot keeps quoting it unless the delete reaches the index too. Freshness is about how fast changes, including deletes, travel from the source to the index. The animation shows how long the bot gives the old answer for three ways of updating.')}
{wwh('Index freshness is the delay between a change in a source document and the moment search returns the new version.',
     'Old answers erode trust fast, and a deleted page that is still searchable can be a legal or safety problem.',
     'Pick an update method that matches how fast documents change, sync deletes, record versions, and watch the lag on a dashboard.')}
{viz('rgfresh')}
{run('stale')}
''', kw=['freshness', 'staleness', 'index lag', 'sync', 'deletes'])

K.lesson('ways', 'Batch, incremental and event driven updates', f'''
{talk('There are three common ways to keep up. A batch job rebuilds or rescans everything on a schedule, often at night. It is simple but leaves long stale windows. An incremental job runs often and touches only new, changed or deleted files, using the content hashes from the ingestion chapter. An event driven pipeline reacts to each change as it happens. The source sends a message, or a change data capture tool such as Debezium reads the database log, and a worker re chunks and embeds just that document. Most teams start with incremental runs and move to events only for sources that change by the minute.')}
{versus('Ways to update the index', ['Method', 'Stale for', 'Effort', 'Good for'], [
    ['Nightly batch', 'Up to a day', 'Lowest', 'Manuals and policies that rarely change'],
    ['Incremental with hashes', 'Up to the run interval', 'Low', 'Most document folders and wikis'],
    ['Events or change data capture', 'Seconds to minutes', 'Higher', 'Tickets, product data, prices'],
    ['Query time lookup', 'None', 'Varies', 'Numbers such as stock or order status, fetched live with SQL or an API']],
    'Some facts should never be in the index at all. Fetch live data such as order status or stock at question time.')}
{ts('change_events.ts', WATCH_TS, {4: 'A delete removes every chunk of the document.', 5: 'Same hash means the text did not change.', 6: 'Anything else is re chunked and embedded.'})}
''', kw=['batch', 'incremental', 'change data capture', 'CDC', 'Debezium', 'events', 'live data'])

K.lesson('maintain', 'Index upkeep in pgvector', f'''
{talk('An HNSW index in pgvector takes new rows as they arrive, so inserts need no rebuild. Updates and deletes are different. PostgreSQL keeps the old row versions until VACUUM cleans them, and the index keeps entries for them too. After many updates or deletes, the pgvector README suggests rebuilding the index with REINDEX INDEX CONCURRENTLY first, because vacuuming a big HNSW index can take a while, then running VACUUM. CONCURRENTLY lets reads and writes continue during the rebuild.')}
{show('maintenance.sql', VACUUM_SQL, {2: 'CONCURRENTLY keeps the table usable while the index is rebuilt.', 3: 'VACUUM removes dead rows. It is much quicker after the reindex.'}, 'sql')}
{note('Run upkeep at a quiet hour and watch disk space. A concurrent rebuild needs room for the old and new index at the same time.', 'warn')}
{see('rag', 'rg-pgindex', 'pgvector and vector databases 1.2: pgvector indexes', 'How HNSW and IVFFlat indexes are built and tuned.')}
''', kw=['HNSW maintenance', 'VACUUM', 'REINDEX CONCURRENTLY', 'dead tuples', 'pgvector'])

K.lesson('model', 'Changing the embedding model', f'''
{talk('Sooner or later a better embedding model comes out. Vectors from two models cannot be compared, so every chunk has to be embedded again. To do it without downtime, add a new column, write both vectors for new and edited chunks, backfill the old chunks in small batches, test the new model on your golden set, switch searches to the new column, and keep the old one for a while in case you need to roll back. Store the model name with every row so you always know which vectors are which.')}
{run('migrate')}
{pg('Track which rows use which model', MODEL_SQL, {1: 'An edited chunk gets the new vector and the new model name.', 2: 'How far the backfill has got.', 3: 'Search only rows that already have the new vector.'}, setup_sql=MODEL_SETUP)}
{pglab('Rows still to backfill', 'One row has already moved to <code>new-model</code>. Return the <b>id</b> of every chunk whose <code>model</code> is not <code>new-model</code>, ordered by id.',
       "SELECT id\nFROM chunks\nORDER BY id;",
       "SELECT id\nFROM chunks\nWHERE model <> 'new-model'\nORDER BY id;",
       setup_sql=MODEL_LAB, hint='Filter on the model column.')}
''', kw=['embedding migration', 'backfill', 'dual write', 'model version', 'zero downtime', 'rollback'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners rebuild the index by hand when they remember. Intermediate learners schedule incremental runs with hashes and deletes. Professionals use events where it matters, track lag, maintain indexes and record model versions. Experts migrate embedding models with dual writes and golden set checks, and keep live facts out of the index entirely.')}
{ladder(
    '<p>Rebuild the index after changes.</p>',
    '<p>Incremental, hashed runs that also delete.</p>',
    '<p>Events where needed, lag on a dashboard, VACUUM and REINDEX upkeep.</p>',
    '<p>Zero downtime model migrations and live lookups for fast changing facts.</p>')}
{grow('Explain why answers go stale.', 'Schedule incremental runs with deletes.', 'Plan an embedding model migration.')}
{lab('Measure your lag', 'Add an updated_at column to your lab documents and an indexed_at column to chunks. Edit three files, run your ingester every 10 minutes, and write a query that shows the largest gap between updated_at and indexed_at.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'The bot answers from the <b>index</b>, so freshness is the delay from source change to index change.',
    '<b>Batch</b>, <b>incremental</b> and <b>event driven</b> updates trade effort for lag. Always sync <b>deletes</b>.',
    'Fetch fast changing facts such as order status <b>live</b>, not from the index.',
    'pgvector upkeep: <b>REINDEX INDEX CONCURRENTLY</b>, then <b>VACUUM</b>, after heavy updates.',
    'New embedding model: <b>dual write, backfill, test, switch, roll back if needed</b>.'],
    'Production and careers 1.2: speed and cost.')}
{files('Two tasks: stale hours for a schedule, and a backfill batch planner.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why does a RAG bot give an old answer after a page changes?', ['The model forgot', 'It reads the index, which has not been updated yet', 'Caching in the browser', 'It never does'], 1, 'A copy.', 'Freshness lag.')
K.quiz('e', 'A deleted page that is still in the index', ['Is harmless', 'Can keep being quoted', 'Is removed automatically', 'Speeds search'], 1, 'Sync deletes.', 'Old offers live on.')
K.quiz('e', 'Which update method usually has the longest stale window?', ['Events', 'Nightly batch', 'Hourly incremental', 'Live lookup'], 1, 'Once a day.', 'Up to 24 hours.')
K.quiz('e', 'Order status should come from', ['The vector index', 'A live query at question time', 'Last week’s export', 'The prompt'], 1, 'Live data.', 'Changes every minute.')
K.quiz('m', 'Change data capture reads changes from', ['Screenshots', 'The database log', 'Emails', 'The vector index'], 1, 'Logs.', 'For example Debezium.')
K.quiz('m', 'Do pgvector HNSW indexes need a rebuild after inserts?', ['Yes, always', 'No, inserts are added as they arrive', 'Only on Sundays', 'Only for IVFFlat'], 1, 'Incremental.', 'Deletes are the harder part.')
K.quiz('m', 'The pgvector README suggests before VACUUM on a big HNSW index', ['DROP TABLE', 'REINDEX INDEX CONCURRENTLY', 'ANALYZE only', 'Nothing'], 1, 'Faster vacuum.', 'Then VACUUM.')
K.quiz('m', 'Why store the model name on every chunk?', ['Style', 'Vectors from different models cannot be compared, so you must know which is which', 'Licensing', 'Speed'], 1, 'Mixing models.', 'Track versions.')
K.quiz('h', 'During an embedding migration, searches should', ['Mix old and new vectors', 'Use one model’s vectors at a time, switching after the backfill and tests', 'Stop', 'Use random vectors'], 1, 'Never mix.', 'Switch once ready.')
K.quiz('h', 'Why keep the old column after switching?', ['Disk is free', 'For a quick rollback if the new model disappoints', 'Required by SQL', 'For speed'], 1, 'Rollback.', 'Drop it later.')
K.quiz('x', 'Interview: users complain the bot quotes prices that changed this morning. Fix?', ['Bigger model', 'Do not index prices. Fetch them live at question time, and move fast changing documents to event driven updates with deletes', 'Re-train embeddings', 'Add more chunks'], 1, 'Live data and events.', 'Freshness by design.')

K.calc('e', 'Edit at 09:00, nightly sync at 02:00. Hours stale?', '17', 'Until 02:00 next day.', ['09:00 to 24:00 = 15.', 'Plus 2.', eq('17 hours')], check=17)
K.calc('e', 'Same edit with hourly syncs. Hours stale?', '1', 'Next full hour.', ['09:00 edit.', 'Sync at 10:00.', eq('1 hour')], check=1)
K.calc('m', '40 questions an hour, stale for 17 hours. Old answers?', '680', 'Multiply.', ['40 &times; 17.', 'All during the gap.', eq('680')], check=680)
K.calc('m', '2 million chunks, backfill 5,000 per minute. Hours?', '6.67', 'Minutes then hours.', ['2,000,000 / 5,000 = 400 minutes.', '400 / 60.', eq('6.67 hours')], check=round(400 / 60, 2), tol=0.01)
K.calc('h', 'Re-embedding 2 million chunks of 300 tokens at 0.02 dollars per million tokens. Dollars?', '12', 'Tokens first.', ['600 million tokens.', '600 &times; 0.02.', eq('12 dollars')], check=12)
K.calc('h', 'HNSW index 8 GB. A concurrent rebuild needs both indexes for a while. Free disk needed at least, GB?', '8', 'Room for the new one.', ['Old stays during the build.', 'New needs about the same.', eq('8 GB')], check=8)

K.assign('stale', 'e', 'Stale hours for a schedule',
         '<p>Write <code>stale_hours(edit, every)</code>. Syncs run at hour 0 and then every <code>every</code> hours. Return the hours from <code>edit</code> to the first sync strictly after it.</p>',
         '''
def stale_hours(edit, every):
    # your code here
    pass
''', [('stale_hours(9, 24)', 15), ('stale_hours(9, 1)', 1), ('stale_hours(5, 4)', 3)],
         '''
def stale_hours(edit, every):
    nxt = (edit // every + 1) * every
    return nxt - edit
''', 'Find the next multiple of every above edit.', '<p>Swap in your own schedule to estimate old answers.</p>')
K.assign('batches', 'm', 'Plan a backfill',
         '<p>Write <code>batches(ids, size)</code> that splits the ids still to backfill into lists of at most <code>size</code>, in order. Return the list of lists.</p>',
         '''
def batches(ids, size):
    # your code here
    pass
''', [('batches([1, 2, 3, 4, 5], 2)', [[1, 2], [3, 4], [5]]), ('batches([], 3)', []), ('batches([7], 10)', [[7]])],
         '''
def batches(ids, size):
    return [ids[i:i + size] for i in range(0, len(ids), size)]
''', 'Slice in steps of size.', '<p>Small batches keep the database responsive during the backfill.</p>')

K.must('Lag', 'Answers come from the index. Freshness is the delay from source change to index change.')
K.must('Methods', 'Nightly batch, incremental with hashes, or events and CDC. Always sync deletes.')
K.must('Live data', 'Fetch fast changing facts such as order status at question time instead of indexing them.')
K.must('Upkeep', 'pgvector: inserts need no rebuild. After heavy churn, REINDEX INDEX CONCURRENTLY then VACUUM.')
K.must('Migrations', 'New embedding model: dual write, backfill, golden set check, switch, keep a rollback.')

T = K.topic(
    slug='rg-fresh', topic='rg-fresh', step=(1, 'Running it for real', 'rg-r1', 'Keep the index fresh, fast, cheap and safe.', 'Production and careers'),
    title='Keeping the index fresh', short='Freshness', badge='1.1', minutes=40,
    lead='How changes and deletes travel from your documents to the index: batch, incremental and event driven updates, live lookups for fast changing facts, pgvector index upkeep, and changing embedding models without downtime.',
    desc='index freshness, staleness, incremental indexing, change data capture, Debezium, deletes, live data, VACUUM, REINDEX CONCURRENTLY, embedding model migration, backfill, dual write',
    summary='Batch, incremental and event updates, upkeep and model migrations.',
    keywords=['freshness', 'CDC', 'VACUUM', 'embedding migration', 'backfill'],
    recap='<p>Match the update method to how fast your documents change, and never forget the deletes.</p>',
    added='2026-12-07')
