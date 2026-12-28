# Hybrid search and ranking 2.1: re-ranking. Checked against Nogueira and Cho 2019 (Passage Re-ranking with BERT, MS
# MARCO), Reimers and Gurevych 2019 (Sentence-BERT, bi-encoders), Khattab and Zaharia 2020 (ColBERT late interaction,
# SIGIR), Sun et al. 2023 (RankGPT, LLMs as re-rankers), the sentence-transformers 6.3 source (CrossEncoder.predict and
# CrossEncoder.rank returning corpus_id and score, the example model cross-encoder/ms-marco-MiniLM-L6-v2), the BAAI
# bge-reranker-v2-m3 model card, and the Cohere and Pinecone docs on hosted rerank models.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-rerank')
K = Kit()

K.code('twostage', r'''
# Two stage retrieval: cheap scores for everything, an expensive scorer for the top N only
import time

pages = {i: f"page {i}" for i in range(10_000)}
fast_score = {i: ((i * 7919) % 1000) / 1000 for i in pages}        # stands in for stored vector similarity
careful = lambda i: ((i * 104729) % 997) / 997                       # stands in for a cross-encoder

COST_FAST, COST_CAREFUL = 0.000002, 0.004                            # seconds per page, rough illustration
for n in [10, 50, 200]:
    shortlist = sorted(pages, key=fast_score.get, reverse=True)[:n]
    top = sorted(shortlist, key=careful, reverse=True)[:3]
    cost = len(pages) * COST_FAST + n * COST_CAREFUL
    print(f"N={n:3d}: re-ranked top 3 {top}, estimated time {cost * 1000:6.1f} ms")
print(f"re-ranking all 10,000 would take about {len(pages) * COST_CAREFUL:.0f} s")
''', long=True)

K.code('mrr', r'''
# Measure what re-ranking buys: mean reciprocal rank of the right page before and after
before = [3, 1, 5, 2, 8, 1, 4]        # position of the right page after the first pass, per question
after = [1, 1, 2, 1, 3, 1, 1]         # after re-ranking the top 10

mrr = lambda ranks: sum(1 / r for r in ranks) / len(ranks)
print("MRR first pass:", round(mrr(before), 3))
print("MRR re-ranked: ", round(mrr(after), 3))
print("right page at 1:", sum(r == 1 for r in before), "->", sum(r == 1 for r in after), "of", len(before))
''')

RR_TS = '''// Plug any scorer in as a re-ranker: take the shortlist, score each (question, page) pair, sort
type Doc = { id: string; text: string };
type Scorer = (q: string, d: string) => number;

function rerank(q: string, shortlist: Doc[], score: Scorer, k: number): { id: string; score: number }[] {
  return shortlist.map((d) => ({ id: d.id, score: score(q, d.text) })).sort((a, b) => b.score - a.score).slice(0, k);
}

// A toy scorer that, like a cross-encoder, sees both texts together and notices "not" and "cannot"
const toy: Scorer = (q, d) => {
  const qw = new Set(q.toLowerCase().split(/\\W+/));
  const shared = d.toLowerCase().split(/\\W+/).filter((w) => qw.has(w)).length;
  return shared + (/\\b(not|cannot)\\b/i.test(d) && /\\bopened\\b/i.test(q) ? 2 : 0);
};

const docs: Doc[] = [
  { id: "a", text: "Unopened items can be returned within 30 days." },
  { id: "b", text: "Opened headphones cannot be returned for hygiene reasons." },
  { id: "c", text: "Headphones: features and colours." },
];
console.log(rerank("Can I return opened headphones?", docs, toy, 2));'''

CE_PY = '''# uv add sentence-transformers      (downloads the model the first time, runs on CPU or GPU)
from sentence_transformers import CrossEncoder

model = CrossEncoder("BAAI/bge-reranker-v2-m3")          # or "cross-encoder/ms-marco-MiniLM-L6-v2", smaller and English only

question = "Can I return opened headphones?"
shortlist = [row["body"] for row in first_pass(question, n=50)]   # from your hybrid search

for hit in model.rank(question, shortlist, top_k=5, return_documents=True):
    print(round(hit["score"], 3), hit["text"])            # hits come back sorted, with corpus_id, score and text'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'A second, more careful look', f'''
<h3>Two hundred applications for one job</h3>
<p>A company is looking for a new employee, and two hundred applications arrive. Nobody can hold two hundred interviews. So somebody first goes through the pile quickly: is the training right, is the experience there. Half a minute for each. Ten people remain. These ten are invited, and an hour is taken for each of them. Only in the conversation does it become clear who really fits.</p>
<p>Both steps are needed. With the quick look alone the wrong person would be hired. With conversations alone they would still be busy next year.</p>
<p>Searching works the same way. The first pass, by vectors or words, looks through millions of pieces and brings a shortlist. It is fast and rough. Then a second model takes a careful look at these few and puts them in a better order. This second step is called re-ranking.</p>
<h3>What the first pass overlooks</h3>
<p>A customer asks: &ldquo;Can I return opened headphones?&rdquo; In the collection there is a page that says &ldquo;Unopened items can be returned within 30 days&rdquo;, and another one that says &ldquo;Opened headphones cannot be returned for hygiene reasons&rdquo;.</p>
<p>For an embedding both are nearly equal. They are about returning, about goods, about opened or unopened. The small syllable &ldquo;un&rdquo; and the little word &ldquo;not&rdquo; hardly move the vector, yet they turn the meaning into its opposite. If the wrong page is in first place, the language model answers: &ldquo;Yes, within 30 days.&rdquo; This is worse than no answer.</p>
<p>Why does this happen? The vector of the page was calculated months ago. At that time nobody knew which question would come. It is a summary for all possible questions, and in a summary details are lost.</p>
{wwh('Re-ranking re-scores the top N results of a fast first pass with a slower, more accurate model, usually a cross-encoder, and keeps the best k.',
     'It is one of the most reliable ways to improve RAG answers, because the model sees the best few pages in the best order.',
     'Retrieve 20 to 100 candidates with hybrid search, score each (question, page) pair with the re-ranker, sort, keep 3 to 10 for the prompt.')}
<h3>See the order change</h3>
{viz('rgrerank')}
<p>In the first step all six pages have stored vectors, and the order is found in no time. In the second the best four go on, and everything below is dropped. In the third the careful model reads the question together with each page. The page about opened headphones gets 0.97, the general instructions 0.55, and the page about unopened items only 0.22. In the end the page that really answers the question is at the top.</p>
<p>Pay attention to the second step. What is not among the first four never gets a second chance. Set N to a small value and look at what happens if the right page is cut off. The best interview does not help somebody whose application was sorted out in the first minute.</p>
''', kw=['re-ranking', 'reranker', 'second stage', 'shortlist', 'relevance'])

K.lesson('bicross', 'Bi-encoders and cross-encoders', f'''
<h3>Reading separately or together</h3>
<p>Two people are supposed to find out whether a key fits a lock. In the first method one describes the key in writing and the other describes the lock, each in a room of their own. Then the descriptions are compared. In the second method one person takes both into their hands and tries.</p>
<p>An embedding model works by the first method. It reads the question and makes a vector. It reads the page and makes a vector. The two are never read together. This is called a bi-encoder, from &ldquo;bi&rdquo; for two. The great advantage: the vectors of the pages can be calculated in advance. Nils Reimers and Iryna Gurevych showed with Sentence-BERT in 2019 how to do this well with language models.</p>
<p>The second method is called a cross-encoder. Question and page are put one after the other into one text, and the model reads both at once. Every word of the question can pay attention to every word of the page. The model sees that &ldquo;opened&rdquo; in the question belongs to &ldquo;opened&rdquo; on this page and not to &ldquo;unopened&rdquo; on the other, and that a &ldquo;cannot&rdquo; follows. At the end it gives out a single number: how well does this page answer this question.</p>
<p>Rodrigo Nogueira and Kyunghyun Cho tried this out with BERT in 2019 and improved the results of a well-known test with questions from a search engine considerably. Since then the second step has been part of almost every serious search.</p>
<h3>Why not always the good one</h3>
<p>Nothing can be calculated in advance with a cross-encoder. The number exists only for a pair, and the question is known only when it is asked. So for each question the model has to read every candidate again.</p>
{run('twostage')}
<p>The program calculates with rough values: 0.002 milliseconds for a fast comparison and 4 milliseconds for a careful one. With 10 candidates it takes 60 milliseconds, with 50 it is 220 and with 200 it is 820. If the careful model had to read all 10,000 pages, it would take 40 seconds. And 10,000 pages is a small collection.</p>
<p>Compare the three results as well. With N = 10 the best pages are 6321, 5321 and 4321. With N = 50 two others are in front, and with N = 200 they are different again. The more candidates are allowed in, the better are the pages that the careful model can find. This is the exchange that this chapter is about: quality for time.</p>
<h3>A way in between</h3>
<p>In 2020 Omar Khattab and Matei Zaharia presented ColBERT. Here a page gets not one vector but one for each word. The question too. When searching, each word of the question looks for its best partner among the words of the page, and these best values are added up. This is called late interaction.</p>
<p>The word vectors of the pages can be stored in advance, and the comparison is much quicker than reading. The result lies between the two others. The price is space: a page with 200 words has 200 vectors.</p>
{versus('Three ways to score', ['', 'Bi-encoder', 'Late interaction (ColBERT)', 'Cross-encoder'], [
    ['Sees question and page', 'Separately', 'Separately, matched word by word later', 'Together'],
    ['Pre computed', 'One vector per page', 'One vector per word piece', 'Nothing'],
    ['Speed', 'Fastest, works with indexes', 'Medium, more storage', 'Slowest, per pair'],
    ['Accuracy', 'Good', 'Better', 'Best'],
    ['Use for', 'First pass over millions', 'First pass or re-rank', 'Re-rank the top N']],
    'Fast and broad first, slow and precise last.')}
<h3>What happens inside the careful model</h3>
<p>Let us look over the shoulder of a cross-encoder at its work. The question and the page are written one after the other, with a separator between them: question, separator, page. The model takes this text apart into word pieces, just like every language model.</p>
<p>Then the layers begin. In each of them every word piece looks at all the others and collects what is important for it. This is the mechanism called attention. In the first layers simple connections arise: &ldquo;headphones&rdquo; in the question finds &ldquo;headphones&rdquo; on the page. In later ones they become more complicated: &ldquo;opened&rdquo; is linked with &ldquo;headphones&rdquo;, &ldquo;cannot&rdquo; with &ldquo;returned&rdquo;, and the question &ldquo;can I&rdquo; with the answer &ldquo;cannot&rdquo;. After 12 or 24 layers a single place at the beginning of the text has collected everything, and from it one number is calculated.</p>
<p>What does this number mean? During training the model saw many hundreds of thousands of pairs. For each one it was known whether the page answers the question. For suitable pairs the number was supposed to rise, and for unsuitable ones to fall. The unsuitable ones were mostly not chosen at random. A page about cooking is easy to reject for a question about headphones, and nothing is learned from it. The best teachers are the hard negatives: pages that sound very similar and still do not contain the answer. The page about unopened goods is exactly such a case.</p>
<p>With this you can also understand why the model takes so much time. Suppose question and page together have 300 word pieces. Then in each layer 300 times 300, so 90,000, relations are considered. With pages twice as long it is four times as many. So shorter pieces make re-ranking faster, and by more than you would think at first.</p>
<p>And you can see where it can go wrong. If the model was trained with questions to a search engine in English, then it has a good idea of what an answer looks like there. If you show it lines from a log file, tables with prices or contracts in Hindi, it has seen little or nothing of the kind. It will still give you a number. It has no way of saying &ldquo;I do not know my way around here&rdquo;.</p>
''', kw=['bi-encoder', 'cross-encoder', 'ColBERT', 'late interaction', 'Sentence-BERT', 'MS MARCO'])

K.lesson('use', 'Using a re-ranker', f'''
<h3>On your own computer</h3>
<p>The library sentence-transformers contains cross-encoders, and with it you need only a few lines.</p>
{show('rerank.py', CE_PY, {2: 'CrossEncoder lives in the main sentence_transformers package.', 4: 'A multilingual re-ranker from BAAI.', 7: 'The shortlist comes from your hybrid search, about 50 pages.', 9: 'rank sorts for you and returns corpus_id, score and text.'}, 'python')}
<p>The model <code>bge-reranker-v2-m3</code> understands many languages and is a good beginning. For English alone there are the smaller MiniLM models, which are many times faster and fast enough even without a graphics card. <code>rank</code> takes the question and the list and returns it in sorted order.</p>
<p>Three things you should know. The model has a maximum length, often 512 word pieces, for question and page together. What goes beyond this is cut off without a message. If your pieces are longer, the model never sees the end. Then use shorter pieces or a model with a greater length.</p>
<p>The values have no fixed meaning. For some models they lie between 0 and 1, for others between −10 and 10. A 0.7 for one question may be excellent and for another mediocre.</p>
<p>And give the model the text that a person would need too. If the piece only says &ldquo;This is not possible after 14 days&rdquo;, then neither you nor the model know what it is about. Put the title of the document in front of it: &ldquo;Returns, headphones: This is not possible after 14 days.&rdquo;</p>
{note('Re-ranker scores are only comparable within one question. Do not use a fixed score threshold across questions without checking it on labelled data.', 'warn')}
<h3>As a small building block</h3>
<p>A re-ranker is easy to insert, because it changes nothing in the rest of the system. It gets a list and returns a list.</p>
{ts('rerank.ts', RR_TS, {5: 'Score every pair, sort, keep k.', 9: 'A toy scorer that reads both texts. Real ones are neural models.', 19: 'The page that says cannot rises to the top.'})}
<p>The model in this example is a toy: it counts common words and gives 2 additional points if there is a &ldquo;cannot&rdquo; on the page and the question is about something opened. A real model learned such connections from millions of examples. But the frame around it, <code>rerank</code>, is precisely what you would use in practice. It evaluates each pair, sorts, and keeps the best.</p>
<p>In the result the page with &ldquo;cannot be returned&rdquo; is at the top with 5 points, ahead of the page about unopened goods with 2.</p>
<h3>By service or by language model</h3>
<p>If you do not want to run a model, several providers offer re-ranking over the internet, among them Cohere, Voyage and Pinecone. You send the question and the texts and receive the order. It costs a small amount per question, and your texts leave your building.</p>
<p>You can also ask a large language model: &ldquo;Here are ten texts. Sort them by how well they answer this question.&rdquo; Weiwei Sun and others showed in 2023 with RankGPT that this works surprisingly well. It is slower and more expensive than a cross-encoder, but you can explain to it in words what is important to you, for example &ldquo;prefer texts from this year&rdquo;. For questions where a mistake is costly this can be worthwhile.</p>
''', kw=['sentence-transformers', 'CrossEncoder', 'bge-reranker-v2-m3', 'ms-marco-MiniLM', 'Cohere rerank', 'RankGPT'])

K.lesson('tune', 'How big should N be', f'''
<h3>How many get an interview</h3>
<p>If you invite too few applicants, the right person may not be among them. If you invite too many, it takes for ever. With re-ranking there are two such numbers.</p>
<p>N is the number of candidates that the first pass hands over. k is the number that remains at the end and goes into the prompt. Usual values are 50 for N and 5 for k.</p>
{fx('Two stage cost', 'time &asymp; first pass + N &times; time per pair', 'Re-ranker time grows with N and with page length.', key=True)}
<p>The time for the second step grows in proportion to N. On a graphics card the model reads several pairs at the same time, and 50 candidates may take 50 to 100 milliseconds. Without one it can be several seconds. Measure it on the machine on which it will really run.</p>
<h3>Finding N</h3>
<p>Use the recall of the first pass, this time not against exact search but against the truth: for how many questions is the right page somewhere among the first N. This is called recall at N.</p>
<p>Imagine you measure 71 percent at N = 10, 88 at 25, 95 at 50, 96 at 100 and 96 at 200. From 50 on almost nothing is added. So 50 is a good choice. And 96 percent is the ceiling. In the other 4 percent the right page is not found by the first pass at all, and no re-ranker in the world can bring it back. For these questions you have to improve the first pass, for example through hybrid search or better pieces.</p>
<h3>Measuring what it brings</h3>
{run('mrr')}
<p>The first list shows for seven questions in which place the right page was after the first pass. The second shows it after the re-ranking. The MRR rises from 0.487 to 0.833, and the right page is in first place in 5 cases rather than 2.</p>
<p>Calculate the first value yourself: 1/3 + 1/1 + 1/5 + 1/2 + 1/8 + 1/1 + 1/4 = 3.41, and divided by 7 that is 0.487. This metric rewards first places strongly. From place 2 to place 1 it gains 0.5, from place 8 to place 7 hardly anything. For RAG this is sensible, because the first pages influence the answer the most.</p>
{steps('Tune a re-ranker', [
    'Label 50 to 200 questions with their right pages.',
    'Measure recall at N for the first pass with N from 10 to 200.',
    'Pick the smallest N with recall near its ceiling.',
    'Measure MRR and nDCG after re-ranking, and the added latency.',
    'Choose k for the prompt by answer quality, not only retrieval scores.'])}
<h3>Why few good pages are better than many</h3>
<p>One could think: why sort at all, if modern language models can read hundreds of pages. Just give them all fifty.</p>
<p>There are three reasons against it. It costs more, because every word in the prompt is paid for. It takes longer until the first word of the answer appears. And above all, the answer becomes worse. Experiments have shown that language models use what is at the beginning and at the end of a long text better than what is in the middle. Irrelevant pages also distract them, just as they distract people. Five good pages in the right order nearly always beat fifty mixed ones.</p>
<p>A wrong belief to be careful about: that re-ranking repairs a bad search. It only sorts what it gets. If the shortlist contains nothing useful, then the best useless page will be at the top afterwards.</p>
''', kw=['shortlist size', 'N', 'k', 'recall at N', 'MRR', 'latency budget'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From one line to a well-founded choice</h3>
<p>Adding a re-ranker is one of the few changes that can improve a system noticeably in an afternoon. This is why many people do it early. Do it too, but measure before and after, or you will never know whether it was worth it.</p>
<p>Later you will meet its limits. In your field words are used that the model does not know. Then you can train it further with your own pairs of questions and pages. A few thousand examples are often enough, and you find them in your log: which source did users open, and which answer did they mark as helpful.</p>
<p>And at some point you will ask what a question may cost. If the re-ranking takes 80 milliseconds and the language model 2,000, nobody will notice it. If you want to show results while somebody is typing, 80 milliseconds are too many.</p>
{ladder(
    '<p>Fast search first, careful reading of the best few second.</p>',
    '<p>Bi-encoders against cross-encoders, CrossEncoder.rank.</p>',
    '<p>N and k tuned with recall at N, MRR and latency budgets.</p>',
    '<p>Fine tuned or distilled re-rankers, LLM re-ranking where it pays, cost per question.</p>')}
{grow('Explain re-ranking.', 'Add a cross-encoder to a RAG app.', 'Tune and own the ranking stack.')}
<h3>Three values for N</h3>
<p>In the lab you compare N = 10, 20, 50 and 100. Enter the results in a small table with two columns, quality and time. The right value is then easy to see.</p>
{lab('Measure a re-ranker', 'On your lab, retrieve the top 50 with hybrid search for 30 labelled questions, re-rank with bge-reranker-v2-m3, and compare MRR and latency before and after. Repeat with N = 10, 20 and 100.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>The first pass is fast and rough, the second is slow and careful. A bi-encoder reads question and page separately, and its vectors can be stored. A cross-encoder reads both together and notices a &ldquo;not&rdquo;, but it has to read every pair anew. That is why it only gets the shortlist. N is chosen by the recall of the first pass, and k by the quality of the answers. What is missing from the shortlist cannot be brought back by any re-ranker.</p>
{recap([
    '<b>Re-ranking</b>: a careful model re-scores the top N of a fast first pass.',
    '<b>Bi-encoders</b> score separately and fast. <b>Cross-encoders</b> read both together, slower and better.',
    '<b>ColBERT</b> is late interaction, one vector per word piece.',
    '<b>Tools</b>: sentence-transformers CrossEncoder.rank, bge-reranker-v2-m3, hosted rerank APIs.',
    '<b>Tune</b> N with recall at N and k with answer quality.'],
    'Hybrid search and ranking 2.2: improving the question.')}
{files('Two tasks: re-rank a shortlist with a scorer, and mean reciprocal rank.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A re-ranker is used on', ['Every page', 'Only the top N of a first pass', 'Only the question', 'The embeddings'], 1, 'Shortlist.', 'Too slow for everything.')
K.quiz('e', 'A cross-encoder reads', ['Only the page', 'The question and page together', 'Only the question', 'Only numbers'], 1, 'Together.', 'One score per pair.')
K.quiz('e', 'Which can be pre computed and indexed?', ['Cross-encoder scores', 'Bi-encoder page vectors', 'Both', 'Neither'], 1, 'Separate encoding.', 'That is why vector search is fast.')
K.quiz('m', 'ColBERT is called', ['Early fusion', 'Late interaction', 'Sparse', 'Graph search'], 1, 'Word vectors matched later.', 'Khattab and Zaharia 2020.')
K.quiz('m', 'N too small means', ['Slower', 'The right page may never reach the re-ranker', 'Better accuracy', 'Nothing'], 1, 'Cut early.', 'Measure recall at N.')
K.quiz('m', 'CrossEncoder.rank returns', ['Vectors', 'Sorted dicts with corpus_id and score', 'A matrix', 'Nothing'], 1, 'Sorted.', 'Add return_documents for text.')
K.quiz('m', 'Re-ranker cost grows with', ['The number of stored pages', 'N and page length', 'The index type', 'Nothing'], 1, 'Per pair.', 'Only the shortlist.')
K.quiz('h', 'Why do cross-encoders handle "cannot" better?', ['Bigger vectors', 'Words of the question and page attend to each other in one pass', 'They use BM25', 'Luck'], 1, 'Joint reading.', 'Bi-encoders compress each text alone.')
K.quiz('h', 'Using one fixed re-ranker score threshold across all questions is', ['Always fine', 'Risky, scores are best compared within one question', 'Required', 'Faster'], 1, 'Calibration.', 'Check on labelled data.')
K.quiz('h', 'RankGPT showed that', ['LLMs cannot rank', 'LLMs can re-rank by ordering candidate lists', 'Re-ranking hurts', 'BM25 is best'], 1, '2023.', 'At higher cost.')
K.quiz('x', 'Interview: answers often cite a related but wrong page. What do you add first?', ['A bigger LLM', 'A cross-encoder re-ranking stage on the top 50 hybrid results, tuned with recall at N and MRR on labelled questions', 'More chunks in the prompt', 'Lower temperature'], 1, 'Ordering problem.', 'Measure before and after.')

K.calc('e', 'Right page at rank 4. Reciprocal rank?', '0.25', '1 / rank.', ['Rank 4.', '1 / 4.', eq('0.25')], check=0.25, tol=0.001)
K.calc('e', 'Ranks 1, 2 and 4 for three questions. MRR? 3 decimals.', '0.583', 'Average of 1/r.', ['1 + 0.5 + 0.25 = 1.75.', 'Divide by 3.', eq('0.583')], check=round(1.75 / 3, 3), tol=0.0005)
K.calc('m', 'Re-ranker 4 ms per pair, N = 50. Added ms?', '200', 'Multiply.', ['50 pairs.', '4 ms each.', eq('200 ms')], check=200)
K.calc('m', 'Same in batches of 25 that each take 30 ms. ms?', '60', 'Batches &times; time.', ['50 / 25 = 2 batches.', '30 ms each.', eq('60 ms')], check=60)
K.calc('h', 'Re-ranking all 10,000 pages at 4 ms each: seconds?', '40', 'Multiply.', ['10,000 &times; 4 ms.', '40,000 ms.', eq('40 s')], check=40)
K.calc('h', 'Right page inside top 50 for 46 of 50 questions. Recall at 50?', '0.92', 'Divide.', ['46 found.', '50 questions.', eq('0.92')], check=0.92, tol=0.001)

K.assign('rerankfn', 'e', 'Re-rank a shortlist',
         '<p>Write <code>rerank(question, shortlist, score, k)</code>. shortlist is a list of texts and score(question, text) returns a number. Return the k texts with the highest scores, best first, ties by original order.</p>',
         '''
def rerank(question, shortlist, score, k):
    # your code here
    pass
''', [('rerank("q", ["aa", "b", "ccc"], lambda q, t: len(t), 2)', ['ccc', 'aa']), ('rerank("q", ["x", "y"], lambda q, t: 1, 1)', ['x'])],
         '''
def rerank(question, shortlist, score, k):
    scored = [(score(question, t), -i, t) for i, t in enumerate(shortlist)]
    return [t for _, _, t in sorted(scored, reverse=True)[:k]]
''', 'Sort by (score, minus position) descending to keep ties in order.', '<p>Swap the lambda for CrossEncoder.predict in real code.</p>')
K.assign('mrrfn', 'm', 'Mean reciprocal rank',
         '<p>Write <code>mrr(results, right)</code>. results is a list of ranked id lists, right the list of correct ids, one per question. Each question scores 1 / position of its right id (from 1), or 0 if missing. Return the mean rounded to 3 decimals.</p>',
         '''
def mrr(results, right):
    # your code here
    pass
''', [('mrr([["a", "b"], ["c", "d"]], ["b", "c"])', 0.75), ('mrr([["a"]], ["z"])', 0.0), ('mrr([["x", "y", "z", "w"]], ["w"])', 0.25)],
         '''
def mrr(results, right):
    total = 0
    for ranked, r in zip(results, right):
        if r in ranked:
            total += 1 / (ranked.index(r) + 1)
    return round(total / len(results), 3)
''', 'Use list.index plus 1 for the position.', '<p>The standard number for "how high is the right answer".</p>')

K.must('Idea', 'Fast first pass (bi-encoder or hybrid) for N candidates, slow careful re-ranker for the top k.')
K.must('Kinds', 'Bi-encoder: separate, indexable. Cross-encoder: joint, best, per pair. ColBERT: late interaction.')
K.must('Tools', 'sentence_transformers.CrossEncoder(...).rank(q, docs, top_k), bge-reranker-v2-m3, hosted rerank APIs, LLM re-ranking.')
K.must('Tune', 'Recall at N for the first pass, MRR or nDCG after re-ranking, latency grows with N.')
K.must('Care', 'Compare scores within a question only. Measure on labelled questions before and after.')

T = K.topic(
    slug='rg-rerank', topic='rg-rerank', step=(2, 'Better ranking', 'rg-h2', 'Re-rank results, improve the question and measure retrieval quality.', 'Hybrid search and ranking'),
    title='Re-ranking: a careful second look', short='Re-ranking', badge='2.1', minutes=45,
    lead='Why a fast vector search misses subtle meaning, how cross-encoders read the question and page together, how ColBERT sits in between, and how to add a re-ranker with sentence-transformers and tune how many candidates it sees.',
    desc='re-ranking, reranker, cross-encoder, bi-encoder, ColBERT, late interaction, sentence-transformers CrossEncoder, bge-reranker-v2-m3, ms-marco MiniLM, Cohere rerank, RankGPT, two stage retrieval, MRR',
    summary='Two stage retrieval, bi-encoders against cross-encoders, ColBERT, CrossEncoder.rank and tuning N and k.',
    keywords=['re-ranking', 'cross-encoder', 'ColBERT', 'two stage', 'MRR'],
    recap='<p>Search wide and fast, then read the best few carefully. Tune how many get the careful read.</p>',
    added='2026-12-07')
