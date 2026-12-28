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
<h3>The timetable at the bus stop</h3>
<p>A timetable hangs at a bus stop. Somebody printed it and put it behind glass. The buses have been running at other times for three weeks. The timetable does not know that. It is not lying on purpose. It says what was true on the day it was printed. For the person waiting in the rain that makes no difference.</p>
<p>A RAG assistant does not answer from your documents. It answers from a copy that was made at some point: the index. If somebody changes the refund period from 7 to 5 days at 9 in the morning, then the document is correct and the assistant is wrong. It will confidently say 7 days, with a source, until the copy has been renewed.</p>
<p>The time between the change in the original and the change in the copy is called lag. In this chapter you decide how large it may be, and you make sure that it stays that way.</p>
{wwh('Index freshness is the delay between a change in a source document and the moment search returns the new version.',
     'Old answers erode trust fast, and a deleted page that is still searchable can be a legal or safety problem.',
     'Pick an update method that matches how fast documents change, sync deletes, record versions, and watch the lag on a dashboard.')}
<h3>How many people get the old answer</h3>
{viz('rgfresh')}
<p>In the animation the index is renewed every night at 2. The page is changed at 9 in the morning. Until the next night 17 questions arrive, and all 17 get the old answer. Set the control to hourly, and it is only a single one. With updating on every change practically nobody notices anything.</p>
<p>The program calculates the same with 40 questions per hour.</p>
{run('stale')}
<p>If the page changes at half past nine, the nightly run is stale for 16.5 hours, and about 660 people receive a wrong answer. With the hourly run it is 20. With events it is one. The effort for the last step, from 20 down to 1, is much larger than that for the first. Whether it is worth it depends on what a wrong answer costs. An old opening time is annoying. An old price in an offer can be binding.</p>
<h3>Deleting is the dangerous case</h3>
<p>If a page is changed and the assistant still says the old thing, this is an error. If a page is deleted and the assistant still quotes it, this can be a breach of the law. Think of the data of a customer who has demanded that everything be deleted. Think of a document that was published by mistake and removed after an hour. A deleted document must disappear from the index just as quickly, and also from every intermediate store.</p>
''', kw=['freshness', 'staleness', 'index lag', 'sync', 'deletes'])

K.lesson('ways', 'Batch, incremental and event driven updates', f'''
<h3>Three ways of getting the news</h3>
<p>You can read the news once a day in the newspaper. You can look at a website every hour. Or you can have your phone vibrate when something happens. All three are sensible, depending on what it is about.</p>
<p>The newspaper corresponds to the nightly run. A program goes through all sources and renews what is necessary. It is easy to build and easy to understand. If it fails, you see it in the morning. For manuals and rules that change once a month this is fully sufficient.</p>
<p>The hourly look corresponds to the incremental run. It is the same program, but it runs more often and only touches what has changed. The fingerprints from the chapter on ingestion make this possible. If nothing has changed, it is finished in a minute. For most companies this is the right choice.</p>
<p>The vibrating phone corresponds to events. As soon as somebody saves a document, a message is sent, and a small program handles exactly this one document. The lag is a few seconds. For this you need a queue of messages, a program that is always running, and an answer to the question what happens when a message is lost. If your documents are in a database, there is a clever way: tools such as Debezium read along in the journal of the database and turn each change into a message. The rest of the application does not have to know anything about it. This is called change data capture.</p>
{versus('Ways to update the index', ['Method', 'Stale for', 'Effort', 'Good for'], [
    ['Nightly batch', 'Up to a day', 'Lowest', 'Manuals and policies that rarely change'],
    ['Incremental with hashes', 'Up to the run interval', 'Low', 'Most document folders and wikis'],
    ['Events or change data capture', 'Seconds to minutes', 'Higher', 'Tickets, product data, prices'],
    ['Query time lookup', 'None', 'Varies', 'Numbers such as stock or order status, fetched live with SQL or an API']],
    'Some facts should never be in the index at all. Fetch live data such as order status or stock at question time.')}
<h3>What the small program decides</h3>
{ts('change_events.ts', WATCH_TS, {4: 'A delete removes every chunk of the document.', 5: 'Same hash means the text did not change.', 6: 'Anything else is re chunked and embedded.'})}
<p>Four messages arrive, and each is treated differently. refunds.md has a new fingerprint and is cut and calculated again. battery.md was saved, but nothing in the text has changed, perhaps somebody only opened it and pressed save. So nothing has to be done. old-offer.md is deleted, but was not in the index at all, so ignore it. delivery.md is new.</p>
<p>Two rules for such programs. First: it must do no harm if the same message arrives twice, since that will happen. Delete the old pieces and write the new ones, and the result is the same no matter how often you do it. Second: even with events let a complete comparison run once a week. Over months a few messages always get lost, and nobody notices.</p>
<h3>Some things do not belong in the index</h3>
<p>&ldquo;Where is my parcel?&rdquo; &ldquo;Is this item in stock?&rdquo; &ldquo;How high is my balance?&rdquo; These answers change every minute and are different for everyone. No index in the world is fresh enough for that. They are already in a database. So let the assistant ask there, at the moment of the question, with SQL or over an interface.</p>
<p>The dividing line is simple. Texts that explain something belong in the index. Values that describe a state do not. If you put the stock level into a chunk because it was convenient, you will have to remove it again later.</p>
<h3>When the messages overtake each other</h3>
<p>With events there is a trap that one falls into only once. A colleague changes the refund page at 10:00:01 from 7 to 5 days. At 10:00:03 they notice a typing error and save again. Two messages are now on their way. Usually the first arrives first. But if the first gets stuck for a moment, because the embedding model was busy, then the second overtakes it. The new state is written, and one second later the old one is written over it. From now on the index contains the old version, and it will stay that way, for no further message is coming.</p>
<p>You know this from the post. You send two letters one after the other, and the second arrives first. If the letters have a date, that is no problem. The recipient sees that the letter that arrived later is the older one.</p>
<p>So every message needs such a date, or better still a version number that goes up by one with each change. The program that writes to the index compares: is the version in the message higher than the one in the index? If yes, write. If no, throw it away. In SQL this is one additional condition in the upsert, <code>WHERE documents.version &lt; EXCLUDED.version</code>.</p>
<p>An even simpler solution avoids the problem completely. The message does not contain the text at all, only the name: &ldquo;refunds.md has changed&rdquo;. The program then fetches the current text from the source itself. If two messages arrive in the wrong order, then both times the newest state is fetched, and the result is correct. The second time the fingerprint is the same, and nothing has to be done.</p>
<p>The same applies to deleting. If the message &ldquo;deleted&rdquo; overtakes the message &ldquo;changed&rdquo;, then the deleted document comes back to life. With the second solution this cannot happen, for the program asks the source and finds that the document no longer exists.</p>
''', kw=['batch', 'incremental', 'change data capture', 'CDC', 'Debezium', 'events', 'live data'])

K.lesson('maintain', 'Index upkeep in pgvector', f'''
<h3>A garden wants to be looked after</h3>
<p>An index in PostgreSQL is not a statue that you put up once. It is more like a garden. Something grows, something dies, and if nobody comes by, it becomes overgrown.</p>
<p>New rows are no problem. With HNSW each finds its place immediately, and no rebuild is needed. With changes and deletions, dead entries remain. PostgreSQL does not overwrite a row but writes a new version and marks the old one as dead. The entry in the index remains too. The search runs over it, notices that it is dead, and goes on. A few of them do no harm. If half of all entries are dead, the search becomes slower, and it finds less, because the list of candidates is filled with dead ones.</p>
<h3>The order matters</h3>
{show('maintenance.sql', VACUUM_SQL, {2: 'CONCURRENTLY keeps the table usable while the index is rebuilt.', 3: 'VACUUM removes dead rows. It is much quicker after the reindex.'}, 'sql')}
<p>The clean-up is called VACUUM and normally runs by itself. With a large HNSW index it is slow, because for each dead entry the connections around it have to be repaired. If a great deal has changed, it is quicker to build the index anew first. The new one contains only living rows. VACUUM then finds nothing to repair and only cleans up the table.</p>
<p><code>CONCURRENTLY</code> lets everyone go on working. In return PostgreSQL needs space for the old and the new index at the same time. With an index of 60 gigabytes you need another 60 on the disk. Look beforehand. A full disk stops the entire database and not only the search.</p>
{note('Run upkeep at a quiet hour and watch disk space. A concurrent rebuild needs room for the old and new index at the same time.', 'warn')}
<h3>How do you know that it is time</h3>
<p>Do not do it by feeling. PostgreSQL counts the dead rows of each table in the view <code>pg_stat_user_tables</code>, in the column <code>n_dead_tup</code>. If they are more than about 20 percent of the living ones, it is time to have a look. The second signal is recall. Ask your fixed test questions once a week, through the index and exactly, and draw the curve. If it sinks slowly although nobody has changed anything, dead entries or a grown table are usually the cause.</p>
{see('rag', 'rg-pgindex', 'pgvector and vector databases 1.2: pgvector indexes', 'How HNSW and IVFFlat indexes are built and tuned.')}
<h3>An evening of maintenance, with numbers</h3>
<p>A company has 2 million chunks. In the course of the last weeks 700,000 of them were replaced, because all manuals were given a new layout. Since then the search has been slower, and some users say that it finds less.</p>
<p>First the team looks at the numbers. In <code>pg_stat_user_tables</code> it says 2,000,000 living and 610,000 dead rows, so 30 percent. The recall on the 100 test questions has fallen from 0.95 to 0.88. The latency at p95 has gone from 28 to 61 milliseconds. All three signs point in the same direction.</p>
<p>Then they check the space. The index has 16 gigabytes. For the new one just as much is needed in addition, and on the disk 70 are free. That is enough. For the build itself they set <code>maintenance_work_mem</code> to 12 gigabytes for this one connection only, and choose a time in the evening when few people are searching.</p>
<p><code>REINDEX INDEX CONCURRENTLY</code> runs for 50 minutes. The users notice nothing. After that comes <code>VACUUM</code>, which is now quickly finished with the index, because there are no dead entries left in it. At the end they measure again: recall 0.95, p95 at 27 milliseconds.</p>
<p>(The numbers in this story are invented, but the sequence is the one that you should write down for your own system.) What makes it a good evening is not the command in the middle. It is the measuring before and after, the look at the free space, and the choice of the time. If you have this on one page of paper, then any colleague can do it when you are on holiday.</p>
''', kw=['HNSW maintenance', 'VACUUM', 'REINDEX CONCURRENTLY', 'dead tuples', 'pgvector'])

K.lesson('model', 'Changing the embedding model', f'''
<h3>Changing the engine while driving</h3>
<p>At some point there will be a better embedding model. You would like to have it, but there is a catch. The vectors of the old and the new model live in different spaces. You cannot compare a question in the new language with documents in the old one. So all documents have to be calculated again, and with ten million chunks this takes days.</p>
<p>The naive way would be to delete everything and calculate again. For three days there would be no search. The good way is like replacing a bridge: you build the new one beside the old one, and only when it stands do you redirect the traffic.</p>
{run('migrate')}
<p>The four steps in detail. First, add a second column for the new vectors. From now on every new or changed chunk gets both. Otherwise you would be running after a moving target. Second, fill in the old chunks in the background, in small groups and with pauses, so that the database keeps enough strength for the users. Third, compare on your golden set. The new model may be better in general and still be worse for your texts. Fourth, switch the reading over. This is a single line in the program, and it can be changed back in seconds. Keep the old column for another week.</p>
<p>Do not forget that the question must be calculated with the new model too, at the same moment in which you switch over.</p>
{pg('Track which rows use which model', MODEL_SQL, {1: 'An edited chunk gets the new vector and the new model name.', 2: 'How far the backfill has got.', 3: 'Search only rows that already have the new vector.'}, setup_sql=MODEL_SETUP)}
<p>The column <code>model</code> tells at any time how far it has got. In the output one chunk has moved and two are waiting. The last query already searches in the new column, and only among those that have a value there. As long as not all have moved, this search is incomplete. That is why the users keep searching in the old column until the very end.</p>
{pglab('Rows still to backfill', 'One row has already moved to <code>new-model</code>. Return the <b>id</b> of every chunk whose <code>model</code> is not <code>new-model</code>, ordered by id.',
       "SELECT id\nFROM chunks\nORDER BY id;",
       "SELECT id\nFROM chunks\nWHERE model <> 'new-model'\nORDER BY id;",
       setup_sql=MODEL_LAB, hint='Filter on the model column.')}
<p>The exercise asks for those who are still waiting. This is the query with which your background program fetches its next group.</p>
<h3>What else changes the vectors</h3>
<p>The same procedure is necessary if you cut the documents differently or put the path of headings in front of them. The model has remained the same then, but the texts are different. A mixture of both is not as bad as with two models, since the vectors live in the same space. But your measurements then mean nothing, because you do not know which part they describe. So give your processing a version number, and store it with each chunk, beside the name of the model.</p>
''', kw=['embedding migration', 'backfill', 'dual write', 'model version', 'zero downtime', 'rollback'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Fresh enough</h3>
<p>The beginner renews the index when they remember. Then they are on holiday. The next stage is a program that runs by itself and also deletes. With this most companies are well served.</p>
<p>The stage above that is not more speed but more visibility. The lag is on a screen, and if it goes above two hours, somebody gets a message. For the worst state is not an index that is a day old. The worst is an index whose nightly run has been failing for three weeks, and nobody knows it.</p>
<p>The simplest check for this is a trick: put a document into the source whose content is changed automatically every hour, such as &ldquo;It is 14:00 now&rdquo;. Then have the assistant asked for it. If it answers with the wrong time, you know exactly how far behind it is.</p>
{ladder(
    '<p>Rebuild the index after changes.</p>',
    '<p>Incremental, hashed runs that also delete.</p>',
    '<p>Events where needed, lag on a dashboard, VACUUM and REINDEX upkeep.</p>',
    '<p>Zero downtime model migrations and live lookups for fast changing facts.</p>')}
<p>A wrong belief: everything has to be updated in real time. Real time costs a lot of work every day, and for most documents no one would notice. Ask for every source how often it really changes and what an old answer costs. In most cases the result is three groups: hourly for nearly everything, events for a few, and live queries for numbers.</p>
<p>You can also be honest with the user. If the answer says &ldquo;Source: refund policy, as of 3 March&rdquo;, then everyone can judge for themselves whether this is still up to date.</p>
{grow('Explain why answers go stale.', 'Schedule incremental runs with deletes.', 'Plan an embedding model migration.')}
<h3>Measure the delay</h3>
<p>In the lab you add two time stamps, one for the last change of the document and one for the moment in which it entered the index. The difference is your lag. Show the largest one and not the average. A single forgotten document is what you are looking for.</p>
{lab('Measure your lag', 'Add an updated_at column to your lab documents and an indexed_at column to chunks. Edit three files, run your ingester every 10 minutes, and write a query that shows the largest gap between updated_at and indexed_at.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>The assistant answers from a copy, and the copy is as old as the last update. A nightly run, frequent runs with fingerprints, and events differ in delay and effort. Deletions must arrive as reliably as changes. Values that change constantly are fetched live. After many changes build the index anew first and then clean up. A new embedding model is introduced beside the old one, checked, switched over, and can be taken back. Watch the delay, because a run that silently fails is the worst case.</p>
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
