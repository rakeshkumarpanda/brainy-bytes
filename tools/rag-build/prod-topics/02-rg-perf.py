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
<h3>Where the morning goes</h3>
<p>Somebody arrives late at work every day and decides to change that. They buy faster shoes. They now save forty seconds on the way to the bus. Only when they write down for one morning what takes how long do they see it: 25 minutes in the bathroom, 20 minutes at breakfast, 4 minutes to the bus. The shoes were an improvement in the wrong place.</p>
<p>With slow software nearly everybody buys shoes first. Someone reads about a faster index and spends a week on it. The search was already taking only 35 of 1,115 milliseconds. Even if it took no time at all, nobody would notice.</p>
<p>So the first step is always the same: write down what takes how long.</p>
{run('budget')}
<p>The program does this with typical values. The two searches run at the same time, so only the longer one counts. Up to the first word it takes 1,115 milliseconds. Over half of that is the language model, before it writes its first word. In second place is the rewriting of the question. Vector search, word search and embedding together are less than a tenth.</p>
<h3>Time and money have the same causes</h3>
<p>A system becomes slow and expensive for the same three reasons: too many steps, models that are too large, and work that was already done once. So most improvements help with both at the same time.</p>
{wwh('Performance work sets a latency and cost budget per question and reduces the biggest stages first.',
     'Users leave slow apps, and costs grow with every question. Small savings per question add up to large sums at scale.',
     'Measure each stage, run independent steps in parallel, cache repeated answers, choose the smallest model that passes your tests, and size memory for your vectors.')}
{viz('rgperf')}
<p>The animation adds up time and money. A complete question with a large model takes 1,120 milliseconds up to the first word. A thousand questions cost 8.71 dollars, and 8 of these are for the answer. All other steps together cost 71 cents.</p>
<p>Try three changes and note the numbers. Choose the small model for the answer. Switch off the rewriting. Set the hits in the cache to 30 percent. You will see that the choice of model changes the costs the most. The values are examples and not prices of a particular provider. Put in your own.</p>
<h3>How fast is fast enough</h3>
<p>A person notices no delay up to about a tenth of a second. Up to about one second their train of thought is not interrupted. After ten seconds they have opened another tab. For an assistant that writes, the time to the first word is what counts most. If it is below one second, the application feels lively. So set a target before you begin, such as &ldquo;first word in less than 1.2 seconds for 95 of 100 questions&rdquo;. Without a target there is no end to optimising.</p>
<h3>Look at the slow ones and not at the average</h3>
<p>You measure a hundred questions. The average time up to the first word is 0.9 seconds, and you are satisfied. Then you sort the list. Ninety questions took about 0.7 seconds. Ten took about 2.7. (0.9 × 0.7 + 0.1 × 2.7 = 0.9, so the average is right.) One in ten people waits four times as long as the others, and the average has hidden it.</p>
<p>These ten are the interesting ones. Take the traces of exactly these and ask what they have in common. Perhaps they are all follow-up questions, and the rewriting took a long time. Perhaps they were all asked in the morning, when the model still had to be loaded. Perhaps they are all from one customer whose filter does not fit the index. In nearly all cases there is one common reason, and once you have found it, you repair ten percent of all questions at one stroke.</p>
<p>That is why targets are given with percentiles. &ldquo;p95 below 1.2 seconds&rdquo; means that 95 of 100 questions must be faster. It forces you to look at the slow ones. A target for the average would allow you to make the fast ones even faster and to forget about the rest.</p>
<p>Also set an upper limit for each step. If the re-ranking usually takes 80 milliseconds, then there is no reason to wait for it for 5 seconds. After 300 milliseconds go on without it and use the order from the first search. The answer will be slightly worse in rare cases, and in return nobody has to wait for ever.</p>
''', kw=['latency', 'cost', 'latency budget', 'performance', 'time to first token'])

K.lesson('cut', 'Cutting time', f'''
<h3>Cooking two things at the same time</h3>
<p>If you cook rice and vegetables, you do not wait until the rice is ready before you begin with the vegetables. Both stand on the stove at the same time, and dinner takes as long as the slower of the two.</p>
<p>The word search and the vector search do not need each other&rsquo;s results. So start both together.</p>
{ts('parallel.ts', PAR_TS, {6: 'Awaiting one, then the other, adds the two times.', 10: 'Promise.all starts both at once, so the wait is the longer of the two.'})}
<p>One takes 60 milliseconds, the other 80. One after the other that is 140, at the same time 80. In the program the difference is a single word, <code>Promise.all</code>. In Python there is <code>asyncio.gather</code> for it. Look through your chain for further pairs of this kind. While the question is being rewritten, for example, you can already search with the original question. If the rewriting then turns out to be the same, the result is ready.</p>
<h3>Doing less</h3>
<p>The fastest step is the one that you leave out. Go through each one and ask whether it is always necessary. The rewriting is needed only if there is a conversation before the question. With the first question of a conversation you save 300 milliseconds. The re-ranking of 100 candidates takes twice as long as that of 50. Measure whether the recall really becomes worse with 50 or 30.</p>
<p>The language model also becomes faster if you give it less. It has to read the entire prompt before the first word appears. Ten pieces take longer than four. So a good order from the re-ranking lets you give less, and then it saves more time than it costs.</p>
<p>And use a small model for small tasks. Rewriting a question does not need the largest model that exists. For the answer, let your golden set decide. If the medium model achieves the same marks as the large one, take the medium one.</p>
<h3>The search itself</h3>
{show('tune_per_query.sql', TUNE_SQL, {2: 'SET LOCAL changes the setting only inside this transaction. The default is 40.', 3: 'The search uses the higher value, then the setting resets at COMMIT.'}, 'sql')}
<p>When the index is in the memory, the vector search is rarely the problem. If it is still slow, look first at whether it is really used, and then at whether it fits into the memory. ef_search can be set for each query. With <code>SET LOCAL</code> it only applies to this one, as you have seen in the chapter on indexes. An important question can so be given more care without slowing down the others.</p>
{note('Measure p95, the time that 95 out of 100 questions beat, not only the average. Slow outliers are what users remember.', 'tip')}
<p>Do not forget the first question after a pause. If the index is no longer in the memory, or if your model has first to be loaded, the first user in the morning waits several seconds. After a restart, have your program ask a few typical questions before you let users in.</p>
<h3>The instructions that are read a thousand times</h3>
<p>Every prompt begins in the same way. First come your rules, perhaps 800 tokens with examples. Then follow the sources and the question, and these are different each time. The model reads the 800 tokens anew with every question, although they never change. That is as if a teacher read the entire set of school rules aloud before every single lesson.</p>
<p>Many providers and also programs for running models yourself can avoid this. They keep the intermediate result for the beginning of a prompt for a while. If the next prompt begins with exactly the same characters, they continue from there. This is called prompt caching. You pay less for the repeated part, and the first word appears sooner. How much you save and how long the memory lasts is different with each provider, so look it up in their documentation.</p>
<p>For you this has one practical consequence, and that is the order. It only works from the beginning onwards, up to the first character that is different. So everything that always stays the same must be at the front, and everything that changes at the back. A single line such as &ldquo;Today is Tuesday, 10:42&rdquo; right at the beginning ruins the whole effect, since from there on every prompt is different. Put it at the end.</p>
<p>In a conversation the same applies. The messages so far do not change, only new ones are added at the end. If you leave the earlier part as it is, it can be reused. If you insert new sources in the middle or shorten old messages with each question, everything after that point has to be read again.</p>
<p>This is a kind of saving in which the answer does not become worse. The model receives exactly the same text as before. So it is one of the first things to do.</p>
''', kw=['parallel search', 'Promise.all', 'streaming', 'ef_search', 'SET LOCAL', 'p95', 'model size'])

K.lesson('cache', 'Caching answers', f'''
<h3>The note at the reception</h3>
<p>At the reception of a hotel, forty people a day ask when breakfast is. On the first day the receptionist rings the kitchen each time. On the second day they write it on a note. This note is a cache.</p>
<p>An exact cache stores the answer under the question. If the same question comes again, the stored answer is returned at once. No search, no model, no cost.</p>
{run('cache')}
<p>Look at the four questions. The first is new and goes to the model. The second is written differently, without a question mark, in small letters and with a double space. The function <code>key</code> tidies it up, and then it is the same. It comes from the cache. The third is the same again, but more than an hour has passed. The entry has expired, and the model is asked anew. The fourth is something new.</p>
<p>The time limit is called TTL, time to live. It is your protection against old answers. If it is short, the cache rarely helps. If it is long, old answers stay alive for longer.</p>
<h3>Similar but not the same</h3>
<p>&ldquo;How long do refunds take?&rdquo; and &ldquo;When will I get my money back?&rdquo; are the same question for a person. The exact cache does not notice it. A semantic cache compares the vectors of the questions. If a new question is very close to a stored one, the stored answer is taken.</p>
{pg('A semantic cache lookup', CACHE_SQL, {1: 'Distance between the new question and each cached question.', 3: 'Only a very close match counts as a hit. The threshold is tuned on real question pairs.', 6: 'A different question finds no cached answer.'}, setup_sql=CACHE_SETUP)}
<p>The new question has a distance of 0.0004 to the stored one, much less than the limit of 0.02, and gets the finished answer. For a different question, about delivery, there is no hit.</p>
{pglab('Cache hit or miss', 'Return the <b>answer</b> of the cached question within cosine distance 0.02 of <code>[0.06,0.21,0.94]</code>, closest first, at most one row.',
       "SELECT answer\nFROM answer_cache\nLIMIT 1;",
       "SELECT answer\nFROM answer_cache\nWHERE q_embedding <=> '[0.06,0.21,0.94]' < 0.02\nORDER BY q_embedding <=> '[0.06,0.21,0.94]'\nLIMIT 1;",
       setup_sql=CACHE_SETUP, hint='Filter by the distance under 0.02 and order by it.')}
<p>Now for the danger. &ldquo;How long does a refund take for a phone?&rdquo; and &ldquo;How long does a refund take for a gift card?&rdquo; lie very close to each other as vectors. The answers are different. With a limit that is too generous, the customer with the gift card gets the answer for the phone. And this error is invisible, for the answer looks perfect and even has a source. So begin with a very strict limit. Take a hundred pairs of similar questions, mark which ones really have the same answer, and only relax the limit as far as no wrong pair gets through.</p>
<h3>Two rules that must never be broken</h3>
<p>The first rule is about permissions. If a manager asks something and the answer contains confidential matters, this answer must not be given from the cache to a trainee who asks the same thing. So the key must include which group of permissions the question came from. Only people who may see the same documents may share a cache.</p>
{note('A cached answer can outlive the policy it quotes. Clear cache entries whose source documents changed, using the same hashes as the ingester.', 'warn')}
<p>The second rule is about changes. If the refund policy is changed, all answers that are based on it must be thrown out. For this, store with each answer from which documents it was made. The program that updates the index can then also delete the answers. The time limit is only the safety net for what has been forgotten.</p>
''', kw=['cache', 'semantic cache', 'exact cache', 'TTL', 'cache invalidation', 'threshold'])

K.lesson('cost', 'Cost per question and memory', f'''
<h3>A calculation for one question</h3>
<p>Money is easier to discuss if you know what one question costs. The calculation has few items: the embedding of the question, the rewriting, the re-ranking and the answer. The answer is paid for by what the model reads and what it writes.</p>
<p>Let us calculate with made-up prices of 3 dollars for a million tokens read and 15 dollars for a million written. The prompt contains 200 tokens of instructions, 5 pieces of 400 tokens each, and 100 tokens of question and conversation, so 2,300 in total. That is 2,300 × 3 ÷ 1,000,000 = 0.0069 dollars. The answer has 200 tokens, 200 × 15 ÷ 1,000,000 = 0.003 dollars. Together about one cent.</p>
<p>One cent sounds like nothing. With 50,000 questions a day it is 500 dollars a day. Now you see where you can save: of the 2,300 tokens, 2,000 are the pieces. If a better re-ranking lets you manage with 3 in place of 5, you save 800 tokens per question, about a quarter of the total. This is why quality and thrift go together here.</p>
{table(['Lever', 'Saves', 'Watch out'], [
    ['Smaller context budget', 'Answer model input tokens', 'Missing the passage that answers'],
    ['Smaller answer model', 'Most of the cost per question', 'Groundedness on your golden set'],
    ['Cache', 'Every step for repeated questions', 'Stale answers'],
    ['halfvec or bit plus re-score', 'Memory and disk', 'Recall, measured as in the benchmark chapter'],
    ['Fewer re-rank candidates', 'Re-rank time and cost', 'Recall after re-ranking']])}
<h3>The memory costs something at night too</h3>
<p>The calls to the model are paid for only when somebody asks. The database runs all the time. Its price depends mainly on the memory that it needs.</p>
{run('memory')}
<p>With 100,000 chunks everything fits on the smallest server. With ten million you need about 31 gigabytes for the vectors alone, as halfvec 15, and as bits 1. Between the first and the second there is often one size of server, and that means half of the monthly price. The chapter on quantisation showed how to do this without losing much.</p>
{see('rag', 'rg-quant', 'Inside vector search 2.1: quantisation', 'Halving or shrinking vectors while keeping recall.')}
<p>Do not forget the least expensive possibility of all: fewer chunks. In many collections there are old versions, duplicates and documents that nobody has asked about for years. If you throw out a third, everything becomes smaller, faster and usually also better.</p>
''', kw=['cost per question', 'tokens', 'memory sizing', 'halfvec', 'bit vectors', 'quantisation'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From a stopwatch to a budget</h3>
<p>First comes the stopwatch. Write down the time for each step, and you already know more than most. Then come the simple measures: streaming, both searches at the same time, a smaller model for small tasks. They cost one day and often halve the waiting time.</p>
<p>After that comes a budget. The team agrees on it: first word in 1.2 seconds at p95, at most one cent per question. The gate from the chapter on evaluation checks both, just like the quality. If somebody adds a step that takes 400 milliseconds, they have to say where they will save them.</p>
<p>Experts let the system itself decide how much effort a question deserves. &ldquo;When do you open?&rdquo; goes to the small model with two pieces. A question with a comparison of three contracts goes to the large one with ten. Since most questions are simple, the average becomes cheap without the difficult ones suffering.</p>
{ladder(
    '<p>Notice slow or expensive answers.</p>',
    '<p>Measure stages, stream, use smaller models where they pass.</p>',
    '<p>Parallel search, caches with invalidation, memory sizing, p95 and cost dashboards.</p>',
    '<p>Model routing by difficulty, budgets enforced in CI.</p>')}
<p>A wrong belief: the fastest system is the best. An answer that arrives in 400 milliseconds and is wrong is worse than a right one after two seconds. So never optimise the time without watching the quality at the same time. Every measure in this chapter can also do harm.</p>
{grow('Explain where time goes in RAG.', 'Cut p95 latency of your pipeline in half.', 'Set and enforce cost and latency budgets for a product.')}
<h3>Measure first</h3>
<p>The lab begins with stopwatches and ends with them. Keep the first table. There is hardly anything more satisfying than putting it beside the second one.</p>
{lab('Profile your pipeline', 'Add timers around each stage of your full pipeline. Run 50 questions and print the average and p95 per stage. Then run keyword and vector search in parallel and add an exact cache, and measure again.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>First measure how long each step takes, because usually the language model is the largest part and not the search. Let independent steps run at the same time, leave out unnecessary ones, and use small models for small tasks. A cache saves everything for repeated questions, but it must respect permissions and be emptied when documents change. The costs of a question depend mainly on the amount of text in the prompt. The memory for the vectors is paid for around the clock.</p>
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
