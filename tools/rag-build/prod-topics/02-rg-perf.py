# Production 1.2: speed and cost. Checked against the pgvector README (each vector takes 4 * dimensions + 8 bytes, half
# vectors 2 * dimensions + 8, bit vectors dimensions / 8 + 8, hnsw.ef_search default 40, SET LOCAL inside a transaction),
# the Ollama API docs (embed accepts a list of inputs in one call) and the earlier chapters of this subject. Timings and
# prices in the examples are labelled as examples. They show the shape, not a measurement of any product.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-perf')
K = Kit()

K.code('budget', r'''
# A latency budget: add up the stages and find the biggest one (example timings in ms)
stages = {"embed question": 30, "rewrite": 300, "keyword search": 25, "vector search": 35,
          "re-rank 50": 150, "first token": 600}
parallel = {"keyword search", "vector search"}          # these two run at the same time

serial = sum(ms for s, ms in stages.items() if s not in parallel)
both = max(stages[s] for s in parallel)
total = serial + both
print(f"time to first word: {total} ms")
for s, ms in sorted(stages.items(), key=lambda x: -x[1]):
    print(f"  {s:15} {ms:4} ms  {'#' * (ms // 25)}")
''')

K.code('cache', r'''
# An exact answer cache keyed by a normalised question, with a time limit on each entry
import time

cache, TTL = {}, 3600

def key(q):
    return " ".join(q.lower().replace("?", "").split())

def ask(q, now):
    k = key(q)
    hit = cache.get(k)
    if hit and now - hit[1] < TTL:
        return hit[0], "cache"
    answer = f"(model answer for: {k})"     # the slow, paid path
    cache[k] = (answer, now)
    return answer, "model"

t0 = 1_000_000
for q, t in [("How long do refunds take?", t0), ("how long do  refunds take", t0 + 60),
             ("How long do refunds take?", t0 + 4000), ("Battery life?", t0 + 4001)]:
    print(f"{q!r:30} -> {ask(q, t)[1]}")
''')

K.code('memory', r'''
# How much memory do the vectors need? pgvector: 4 bytes per dimension plus 8 per vector
def size_gb(rows, dims, kind="vector"):
    per = {"vector": 4 * dims + 8, "halfvec": 2 * dims + 8, "bit": dims // 8 + 8}[kind]
    return rows * per / 1e9

for rows in [100_000, 1_000_000, 10_000_000]:
    line = ", ".join(f"{k} {size_gb(rows, 768, k):6.2f} GB" for k in ["vector", "halfvec", "bit"])
    print(f"{rows:>10,} chunks x 768 dims: {line}")
''')

PAR_TS = '''// Run keyword and vector search at the same time instead of one after the other
const wait = (ms: number, label: string) => new Promise<string>(r => setTimeout(() => r(label), ms));

async function main() {
  let t = Date.now();
  await wait(60, "keyword"); await wait(80, "vector");
  const serial = Date.now() - t;

  t = Date.now();
  await Promise.all([wait(60, "keyword"), wait(80, "vector")]);
  const parallel = Date.now() - t;

  console.log("one after the other about", Math.round(serial / 10) * 10, "ms");
  console.log("at the same time about   ", Math.round(parallel / 10) * 10, "ms");
}
main();'''

CACHE_SETUP = '''
CREATE TABLE answer_cache (question text, q_embedding vector(3), answer text);
INSERT INTO answer_cache VALUES
  ('How long do refunds take?', '[0.9,0.1,0.05]', 'Refunds are paid within 7 days [1].'),
  ('How long does the battery last?', '[0.05,0.2,0.95]', 'About two days [1].');
'''

CACHE_SQL = '''SELECT question, answer, round((q_embedding <=> '[0.88,0.12,0.06]')::numeric, 4) AS dist
FROM answer_cache
WHERE q_embedding <=> '[0.88,0.12,0.06]' < 0.02
ORDER BY q_embedding <=> '[0.88,0.12,0.06]'
LIMIT 1;
SELECT count(*) AS hits FROM answer_cache WHERE q_embedding <=> '[0.3,0.9,0.1]' < 0.02;'''

TUNE_SQL = '''BEGIN;
SET LOCAL hnsw.ef_search = 100;      -- more candidates for this query only: better recall, a bit slower
SELECT id FROM chunks ORDER BY embedding <=> $1 LIMIT 10;
COMMIT;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Fast enough and cheap enough', f'''
{talk('A RAG answer that takes ten seconds or costs a coin per question will not survive in a real product. Speed and cost come from the same place: how many steps run, how big the models are, and how often you can skip work altogether. Start by measuring where the time goes, stage by stage. Usually the language model dominates, then rewriting and re-ranking, while the vector search itself is quick. The animation lets you switch stages and models on and off and add a cache.')}
{wwh('Performance work sets a latency and cost budget per question and reduces the biggest stages first.',
     'Users leave slow apps, and costs grow with every question. Small savings per question add up to large sums at scale.',
     'Measure each stage, run independent steps in parallel, cache repeated answers, choose the smallest model that passes your tests, and size memory for your vectors.')}
{viz('rgperf')}
{run('budget')}
''', kw=['latency', 'cost', 'latency budget', 'performance', 'time to first token'])

K.lesson('cut', 'Cutting time', f'''
{talk('Run steps that do not depend on each other at the same time. Keyword and vector search are a perfect pair. Stream the answer so the first words appear while the rest is still being written. Use a small, fast model for rewriting and a mid size one for answers unless your evaluation says otherwise. Re-rank fewer candidates, such as 30 instead of 100. On the database side, keep the HNSW index in memory and tune ef_search per query with SET LOCAL, raising it only where recall needs it.')}
{ts('parallel.ts', PAR_TS, {6: 'Awaiting one, then the other, adds the two times.', 10: 'Promise.all starts both at once, so the wait is the longer of the two.'})}
{show('tune_per_query.sql', TUNE_SQL, {2: 'SET LOCAL changes the setting only inside this transaction. The default is 40.', 3: 'The search uses the higher value, then the setting resets at COMMIT.'}, 'sql')}
{note('Measure p95, the time that 95 out of 100 questions beat, not only the average. Slow outliers are what users remember.', 'tip')}
''', kw=['parallel search', 'Promise.all', 'streaming', 'ef_search', 'SET LOCAL', 'p95', 'model size'])

K.lesson('cache', 'Caching answers', f'''
{talk('Many questions repeat. An exact cache stores the answer under a cleaned up form of the question and returns it next time, which is almost free. A semantic cache goes further. It embeds the question and returns a stored answer when an earlier question is very close in meaning. Set its threshold carefully, because two questions can look similar and need different answers, such as refund for a phone and refund for a gift card. Give every cache entry a time limit and clear entries when their source documents change.')}
{run('cache')}
{pg('A semantic cache lookup', CACHE_SQL, {1: 'Distance between the new question and each cached question.', 3: 'Only a very close match counts as a hit. The threshold is tuned on real question pairs.', 6: 'A different question finds no cached answer.'}, setup_sql=CACHE_SETUP)}
{pglab('Cache hit or miss', 'Return the <b>answer</b> of the cached question within cosine distance 0.02 of <code>[0.06,0.21,0.94]</code>, closest first, at most one row.',
       "SELECT answer\nFROM answer_cache\nLIMIT 1;",
       "SELECT answer\nFROM answer_cache\nWHERE q_embedding <=> '[0.06,0.21,0.94]' < 0.02\nORDER BY q_embedding <=> '[0.06,0.21,0.94]'\nLIMIT 1;",
       setup_sql=CACHE_SETUP, hint='Filter by the distance under 0.02 and order by it.')}
{note('A cached answer can outlive the policy it quotes. Clear cache entries whose source documents changed, using the same hashes as the ingester.', 'warn')}
''', kw=['cache', 'semantic cache', 'exact cache', 'TTL', 'cache invalidation', 'threshold'])

K.lesson('cost', 'Cost per question and memory', f'''
{talk('Work out the cost of one question by adding each paid step: embedding the question, any rewrite, re-ranking, and the answer model’s input and output tokens. The answer model is usually most of it, and most of its input is the retrieved context, so a tighter token budget saves money directly. On the database side, memory is the cost to watch. In pgvector a vector takes 4 bytes per dimension plus 8, half vectors 2 bytes per dimension plus 8, and bit vectors one eighth of a byte per dimension plus 8. The quantisation chapter showed how to keep recall while shrinking vectors.')}
{run('memory')}
{table(['Lever', 'Saves', 'Watch out'], [
    ['Smaller context budget', 'Answer model input tokens', 'Missing the passage that answers'],
    ['Smaller answer model', 'Most of the cost per question', 'Groundedness on your golden set'],
    ['Cache', 'Every step for repeated questions', 'Stale answers'],
    ['halfvec or bit plus re-score', 'Memory and disk', 'Recall, measured as in the benchmark chapter'],
    ['Fewer re-rank candidates', 'Re-rank time and cost', 'Recall after re-ranking']])}
{see('rag', 'rg-quant', 'Inside vector search 2.1: quantisation', 'Halving or shrinking vectors while keeping recall.')}
''', kw=['cost per question', 'tokens', 'memory sizing', 'halfvec', 'bit vectors', 'quantisation'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners notice that answers are slow. Intermediate learners measure each stage and stream answers. Professionals run searches in parallel, cache with invalidation, size memory and track p95 and cost per question. Experts route easy questions to small models, hard ones to large ones, and set budgets that the evaluation gate enforces.')}
{ladder(
    '<p>Notice slow or expensive answers.</p>',
    '<p>Measure stages, stream, use smaller models where they pass.</p>',
    '<p>Parallel search, caches with invalidation, memory sizing, p95 and cost dashboards.</p>',
    '<p>Model routing by difficulty, budgets enforced in CI.</p>')}
{grow('Explain where time goes in RAG.', 'Cut p95 latency of your pipeline in half.', 'Set and enforce cost and latency budgets for a product.')}
{lab('Profile your pipeline', 'Add timers around each stage of your full pipeline. Run 50 questions and print the average and p95 per stage. Then run keyword and vector search in parallel and add an exact cache, and measure again.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'Measure <b>each stage</b>. The answer model usually dominates.',
    'Run keyword and vector search <b>in parallel</b>, stream answers, tune <b>ef_search</b> per query.',
    '<b>Exact</b> and <b>semantic</b> caches skip work. Give them time limits and clear them when sources change.',
    'Cost per question = embed + rewrite + re-rank + answer tokens. A tighter context budget saves directly.',
    'pgvector memory: <b>4d + 8</b> bytes per vector, <b>2d + 8</b> for halfvec, <b>d/8 + 8</b> for bit.'],
    'Production and careers 1.3: security and access control.')}
{files('Two tasks: time to first word with parallel steps, and vector memory in GB.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which stage usually takes the most time?', ['Vector search', 'The answer model', 'Embedding the question', 'Logging'], 1, 'Generation.', 'Measure to be sure.')
K.quiz('e', 'Why run keyword and vector search in parallel?', ['They need it', 'They do not depend on each other, so the wait becomes the longer of the two', 'It improves recall', 'It is cheaper'], 1, 'Independent.', 'Promise.all.')
K.quiz('e', 'An exact cache returns a stored answer when', ['Any question arrives', 'The cleaned up question matches an earlier one', 'The model is slow', 'Never'], 1, 'Same question.', 'Normalise first.')
K.quiz('e', 'p95 latency is', ['The average', 'The time 95 of 100 requests beat', 'The fastest', 'The slowest'], 1, 'Tail.', 'Users remember outliers.')
K.quiz('m', 'A risk of a semantic cache is', ['Too slow', 'Two similar questions may need different answers', 'It uses SQL', 'None'], 1, 'Threshold.', 'Tune on real pairs.')
K.quiz('m', 'SET LOCAL hnsw.ef_search = 100 affects', ['The whole server forever', 'Only the current transaction', 'Only inserts', 'Nothing'], 1, 'LOCAL.', 'Resets at COMMIT.')
K.quiz('m', 'A 768 dimension vector in pgvector takes how many bytes?', ['768', '3,080', '1,544', '104'], 1, '4d + 8.', '3,072 + 8.')
K.quiz('m', 'Why clear cache entries when source documents change?', ['Disk', 'Cached answers would quote the old policy', 'Speed', 'Licensing'], 1, 'Staleness.', 'Use the ingester hashes.')
K.quiz('h', 'Most of the answer model’s input is usually', ['The question', 'The retrieved context', 'The system prompt', 'The answer'], 1, 'Context.', 'Tighter budgets save money.')
K.quiz('h', 'Halving re-rank candidates from 100 to 50 mainly risks', ['Faster answers', 'Lower recall after re-ranking', 'Higher cost', 'Nothing'], 1, 'Fewer chances.', 'Measure it.')
K.quiz('x', 'Interview: cost per question doubled after launch. Where do you look?', ['Disk', 'The cost per stage: answer tokens from larger contexts, more rewrites or re-ranks, cache hit rate, and model choice, then fix the largest', 'The CSS', 'The embeddings only'], 1, 'Per stage.', 'Largest first.')

K.calc('e', 'Stages 30, 300, 150 and 600 ms run one after another. Total ms?', '1080', 'Add.', ['30 + 300 + 150 + 600.', 'Serial.', eq('1,080 ms')], check=1080)
K.calc('e', 'Keyword 25 ms and vector 35 ms in parallel. ms for both?', '35', 'The longer one.', ['Both start together.', 'Wait for the slower.', eq('35 ms')], check=35)
K.calc('m', 'Bytes for one 1,024 dimension vector?', '4104', '4d + 8.', ['4 &times; 1,024 = 4,096.', 'Plus 8.', eq('4,104 bytes')], check=4104)
K.calc('m', 'Same vector as halfvec. Bytes?', '2056', '2d + 8.', ['2 &times; 1,024 = 2,048.', 'Plus 8.', eq('2,056 bytes')], check=2056)
K.calc('h', '1 million vectors of 768 dims as vector. GB, 2 decimals?', '3.08', '3,080 bytes each.', ['3,080 &times; 1,000,000.', 'Divide by 10<sup>9</sup>.', eq('3.08 GB')], check=3.08, tol=0.01)
K.calc('h', '1,000 ms per question, 30% cache hits served in 20 ms. Average ms?', '706', 'Weighted average.', ['0.7 &times; 1,000 = 700.', '0.3 &times; 20 = 6.', eq('706 ms')], check=706)

K.assign('ttfw', 'e', 'Time to first word',
         '<p>Write <code>first_word_ms(serial, parallel)</code>. <code>serial</code> is a list of stage times that run one after another. <code>parallel</code> is a list of stage times that all run at the same time, as one more stage. Return the total.</p>',
         '''
def first_word_ms(serial, parallel):
    # your code here
    pass
''', [('first_word_ms([30, 300, 600], [25, 35])', 965), ('first_word_ms([100], [])', 100), ('first_word_ms([], [5, 9, 7])', 9)],
         '''
def first_word_ms(serial, parallel):
    return sum(serial) + (max(parallel) if parallel else 0)
''', 'Sum the serial list and add the largest parallel time.', '<p>This is the budget program as a function.</p>')
K.assign('gb', 'm', 'Vector memory',
         '<p>Write <code>vector_gb(rows, dims, kind)</code> using pgvector sizes: <code>vector</code> 4 &times; dims + 8 bytes, <code>halfvec</code> 2 &times; dims + 8, <code>bit</code> dims // 8 + 8. Return GB (bytes / 1e9) rounded to 3 decimals.</p>',
         '''
def vector_gb(rows, dims, kind):
    # your code here
    pass
''', [('vector_gb(1000000, 768, "vector")', 3.08), ('vector_gb(1000000, 768, "halfvec")', 1.544), ('vector_gb(1000000, 768, "bit")', 0.104)],
         '''
def vector_gb(rows, dims, kind):
    per = {"vector": 4 * dims + 8, "halfvec": 2 * dims + 8, "bit": dims // 8 + 8}[kind]
    return round(rows * per / 1e9, 3)
''', 'A dict of the three formulas, then multiply.', '<p>Indexes need memory on top of this.</p>')

K.must('Measure', 'Time and cost per stage. The answer model usually dominates. Track p95, not only averages.')
K.must('Faster', 'Parallel keyword and vector search, streaming, fewer re-rank candidates, ef_search tuned with SET LOCAL.')
K.must('Cache', 'Exact and semantic caches with time limits, cleared when source documents change.')
K.must('Cost', 'Cost per question = embed + rewrite + re-rank + answer tokens. Tighter context saves directly.')
K.must('Memory', 'pgvector: 4d + 8 bytes per vector, 2d + 8 halfvec, d/8 + 8 bit.')

T = K.topic(
    slug='rg-perf', topic='rg-perf', step=(1, 'Running it for real', 'rg-r1', 'Keep the index fresh, fast, cheap and safe.', 'Production and careers'),
    title='Speed and cost', short='Speed and cost', badge='1.2', minutes=40,
    lead='How to make RAG fast and affordable: latency budgets per stage, parallel searches, streaming, per query index tuning, exact and semantic caches with invalidation, cost per question, and memory sizing for vectors.',
    desc='latency, p95, cost per question, parallel search, streaming, ef_search, SET LOCAL, semantic cache, cache invalidation, memory sizing, halfvec, bit vectors, model routing',
    summary='Budgets, parallel steps, caches, cost per question and memory.',
    keywords=['latency', 'cost', 'semantic cache', 'p95', 'memory'],
    recap='<p>Measure each stage, fix the biggest first, and cache what repeats.</p>',
    added='2026-12-07')
