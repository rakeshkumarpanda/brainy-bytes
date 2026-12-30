# RAG 2.1: better retrieval. Checked against Robertson and Zaragoza 2009 (The Probabilistic Relevance Framework: BM25
# and beyond, k1 usually 1.2 to 2.0, b = 0.75), the Lucene BM25 IDF form ln(1 + (N - n + 0.5) / (n + 0.5)), Cormack,
# Clarke and Buettcher 2009 (reciprocal rank fusion with k = 60), Nogueira and Cho 2019 (passage reranking with BERT),
# the sentence-transformers CrossEncoder documentation (cross-encoder/ms-marco-MiniLM-L-6-v2), the rank_bm25 package
# (BM25Okapi), Gao et al. 2022 (HyDE, hypothetical document embeddings), Carbonell and Goldstein 1998 (maximal
# marginal relevance) and Khattab and Zaharia 2020 (ColBERT late interaction).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-retrieve')
K = Kit()

K.code('bm25', r'''
# BM25 keyword scoring on a tiny corpus (k1 = 1.5, b = 0.75)
import math
docs = ["error code E42 on the printer", "the printer is out of paper",
        "reset your password from settings", "E42 means the paper tray is open"]
toks = [d.lower().split() for d in docs]
N, avgdl = len(toks), sum(len(t) for t in toks) / len(toks)
k1, b = 1.5, 0.75

def idf(term):
    n = sum(1 for t in toks if term in t)
    return math.log(1 + (N - n + 0.5) / (n + 0.5))

def bm25(query, t):
    s = 0.0
    for q in query.lower().split():
        f = t.count(q)
        s += idf(q) * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / avgdl))
    return s

query = "E42 printer"
for d, t in sorted(zip(docs, toks), key=lambda p: -bm25(query, p[1])):
    print(f"{bm25(query, t):.3f}  {d}")
''')

K.code('rrf', r'''
# Reciprocal rank fusion of a keyword list and a vector list
keyword = ["D3", "D1", "D5", "D7"]
vector = ["D1", "D4", "D3", "D2"]

def rrf(lists, k=60):
    score = {}
    for ranking in lists:
        for rank, doc in enumerate(ranking, start=1):
            score[doc] = score.get(doc, 0) + 1 / (k + rank)
    return sorted(score.items(), key=lambda p: -p[1])

for doc, s in rrf([keyword, vector]):
    print(doc, round(s, 4))
''')

K.code('mmr', r'''
# Maximal marginal relevance: pick results that are relevant AND not repeats of each other
relevance = {"A": 0.90, "B": 0.89, "C": 0.70, "D": 0.60}       # similarity to the query
same = {("A", "B"): 0.98, ("A", "C"): 0.20, ("A", "D"): 0.30,     # similarity between results
        ("B", "C"): 0.25, ("B", "D"): 0.30, ("C", "D"): 0.10}
sim = lambda x, y: same.get((x, y), same.get((y, x), 1.0))

def mmr(k, lam=0.5):
    chosen, left = [], sorted(relevance)
    while left and len(chosen) < k:
        best = max(left, key=lambda d: lam * relevance[d] - (1 - lam) * max([sim(d, c) for c in chosen] or [0]))
        chosen.append(best)
        left.remove(best)
    return chosen

print("plain top 3:", sorted(relevance, key=relevance.get, reverse=True)[:3])
print("MMR top 3  :", mmr(3))
''')

RERANK = '''from sentence_transformers import CrossEncoder

reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
query = "printer shows E42"
candidates = [                      # for example the top 20 from hybrid search
    "E42 means the paper tray is open.",
    "The printer is out of paper.",
    "Reset your password from settings.",
]
scores = reranker.predict([(query, c) for c in candidates])
for score, text in sorted(zip(scores, candidates), reverse=True):
    print(round(float(score), 2), text)'''

HYBRID = '''from rank_bm25 import BM25Okapi

corpus = ["error code E42 on the printer", "the printer is out of paper",
          "reset your password from settings", "E42 means the paper tray is open"]
bm25 = BM25Okapi([d.lower().split() for d in corpus])
kw_scores = bm25.get_scores("e42 printer".split())
keyword_rank = [corpus[i] for i in sorted(range(len(corpus)), key=lambda i: -kw_scores[i])]
# vector_rank = your vector store results for the same query, best first
# fused = rrf([keyword_rank, vector_rank])'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why plain vector search is not enough', f'''
<h3>Two sisters at the lost keys</h3>
<p>Two sisters look after the keys in a large boarding house. If a guest asks, &ldquo;Do you have something for the little room at the end of the corridor, where it smells of apples?&rdquo; then the elder one knows at once which room is meant. If somebody asks for &ldquo;27 B&rdquo;, she gets confused and brings 72 B, since to her both are &ldquo;the ones up under the roof&rdquo;. The younger one is the other way round. &ldquo;27 B&rdquo;: here you are, in two seconds. &ldquo;The room with the smell of apples&rdquo;: she only shrugs her shoulders.</p>
<p>One of them alone is a nuisance. Together they are the best key service in the town.</p>
<p>The search by meaning from the last chapters is the elder sister. It understands &ldquo;money back&rdquo; when the page is called &ldquo;Refund policy&rdquo;. But for &ldquo;error E42&rdquo; it brings something about errors in general. To it E42 and E24 are nearly the same, some short thing with a number. The good old search by words is the younger sister.</p>
{wwh('Better retrieval combines keyword and vector search, reranks candidates with a stronger model, and improves the query itself.',
     'If the right chunk is not retrieved, no prompt and no model can save the answer. Retrieval quality sets the ceiling for RAG quality.',
     'Run BM25 and vector search, fuse with reciprocal rank fusion, rerank the top 20 to 50 with a cross encoder, keep the best few, and rewrite unclear queries.')}
{scene('asking at a hardware shop', '<p>Ask for “that thing to fix a dripping tap” and a good shopkeeper understands the meaning. Ask for “washer size 1/2 inch” and they need the exact item. A shop that only does one of these sends you home with the wrong part.</p>')}
<h3>The plan for this chapter</h3>
<p>First you get to know the younger sister. She is called BM25 and is thirty years old, and she is still astonishingly good. Then we put the answers of the two together. After that an examiner comes along who looks at the best ones once more in detail. And at the end we improve the question itself, since people ask badly. They are in a hurry, and they are on the bus.</p>
<p>Each of these four steps makes the search noticeably better. If you only have time for one, then take the second.</p>
''', kw=['retrieval quality', 'exact match', 'keyword search', 'vector search', 'hybrid', 'reranking'])

K.lesson('bm25', 'BM25: smart keyword search', f'''
<h3>Three rules of a good detective</h3>
<p>A detective has a sentence from a letter: &ldquo;Meet me at the station with the zither.&rdquo; He goes through the neighbourhood. &ldquo;Do you know anybody who has something to do with a station?&rdquo; Everybody does. &ldquo;With a zither?&rdquo; There are two. The rare word is worth more than the frequent one. This is the first rule.</p>
<p>In one flat there lie eight zithers. Does this make it eight times as suspicious as one zither? No. One was already interesting, two a bit more, and from the fifth on nothing new is added. The second rule.</p>
<p>And in one flat there are 10,000 books. In one of them there is certainly a zither somewhere, and a station too. That does not mean anything, because there is something of everything there. In a small room with twelve things, one of them a zither, it means a lot. The third rule.</p>
<p>BM25 is precisely these three rules, as a formula.</p>
{fx('BM25 score of document D for query Q', 'score(D, Q) = sum over terms q of IDF(q) &times; f(q, D) &times; (k<sub>1</sub> + 1) / (f(q, D) + k<sub>1</sub> &times; (1 &minus; b + b &times; |D| / avgdl))', 'f(q, D) is how often q appears in D, |D| is the length of D, avgdl the average length. IDF(q) = ln(1 + (N &minus; n<sub>q</sub> + 0.5) / (n<sub>q</sub> + 0.5)).', key=True)}
<h3>The formula in words</h3>
<p>For each word of the question you calculate a number, and then you add them up. IDF is the first rule: how rare is the word? The fraction in the middle is the second: how often does it occur here, with a brake called k1. And the part with b is the third: how long is this text in comparison with the others?</p>
<p>k1 is mostly between 1.2 and 2.0, b is 0.75. Hardly anybody has to change these.</p>
{run('bm25')}
<h3>Four lines from the help desk</h3>
<p>The question is &ldquo;E42 printer&rdquo;. There are four texts.</p>
<p>The first, &ldquo;error code E42 on the printer&rdquo;, has both words. 1.386. The second has only the printer: 0.693. The third text begins with E42 but is a bit longer than the average, so it gets a little less: 0.645. The fourth, about passwords, has neither: 0.</p>
<p>Let us check one of them. E42 is in 2 out of 4 texts. ln(1 + (4 − 2 + 0.5) ÷ (2 + 0.5)) = ln(2) = 0.693. The first text has six words, precisely as many as the average, so the brake does nothing. 0.693 for E42 and 0.693 for the printer: 1.386. It is right.</p>
<p>Look at the third one. &ldquo;E42 means the paper tray is open.&rdquo; This is actually the answer to the question! It is only in third place, since the word &ldquo;printer&rdquo; is missing. The younger sister does not know that a paper tray belongs to a printer. The elder one would know it.</p>
{note('BM25 needs no training and no GPU, and it is strong on ids, codes, names and rare terms. That is exactly where embeddings are weakest.', 'tip')}
<h3>What it cannot do</h3>
<p>It does not know that &ldquo;car&rdquo; and &ldquo;vehicle&rdquo; are the same. It does not know &ldquo;running&rdquo; if you type &ldquo;run&rdquo;, unless somebody has taught it. A typing mistake, and it finds nothing. In return it is quick, it costs nothing, it needs no model, and you can always say why something was found. With an embedding you can never say that.</p>
<h3>A second calculation, with a long text</h3>
<p>What does the third rule do? Imagine a text with 60 words in which E42 occurs once, and an average of 6. The brake then becomes 1 + 1.5 × (0.25 + 0.75 × 10) = 12.6. So E42 brings 0.693 × 2.5 ÷ 12.6 = 0.14 instead of 0.693. A fifth of it.</p>
<p>This is fair. In a text with 60 words an E42 can stand somewhere by the way. In one with six words it is what it is about.</p>
<p>And the second rule? If E42 occurs three times in a text of average length, then it brings 0.693 × 7.5 ÷ 4.5 = 1.155. Not three times 0.693, but only 1.7 times. Whoever writes the word a hundred times gets at most 2.5 times as much. In the early days of the internet people wrote &ldquo;cheap flights&rdquo; 500 times in white letters on a white background. It is against this that the brake helps.</p>
''', kw=['BM25', 'keyword search', 'IDF', 'term frequency', 'k1', 'b', 'Lucene', 'Elasticsearch', 'rank_bm25'])

K.lesson('hybrid', 'Hybrid search with reciprocal rank fusion', f'''
<h3>Two juries, one winner</h3>
<p>At a baking competition there are two juries. One gives points from 1 to 10, the other from 1 to 1,000. If you simply add them up, the second one alone decides. If you ask a mathematician, they convert them, and then somebody gives everybody a 9 out of kindness, and it is all wrong again.</p>
<p>A sensible chairwoman does it differently. &ldquo;I do not want to know your points. Just tell me: who was first, who was second, who was third?&rdquo; One can compare places. This is all there is to reciprocal rank fusion, in short RRF.</p>
{fx('Reciprocal rank fusion', 'RRF(d) = sum over lists of 1 / (k + rank(d))', 'k is usually 60. A document missing from a list gets nothing from it.', key=True)}
<h3>Points for the place</h3>
<p>For each list a document gets 1 divided by (60 + its place). First place: 1 ÷ 61 = 0.0164. Second: 0.0161. Third: 0.0159. Then one adds up the lists. Whoever is missing in one gets nothing from it.</p>
<p>Why 60? So that the first place does not count enormously more than the second. With 60 the difference is tiny. This has a nice consequence: being in both lists is worth nearly double. Being in one at the very top is worth less than being in both at the third place.</p>
{viz('garrf')}
<h3>The animation</h3>
<p>The search by words says D3, D1, D5, D7. The search by meaning says D1, D4, D3, D2.</p>
<p>D3 is first and third: 0.0164 + 0.0159 = 0.0323. D1 is second and first: 0.0161 + 0.0164 = 0.0325. So D1 wins by a hair. Then for a long time nothing. D4 with 0.0161 is in only one list.</p>
<p>Now set the 60 to 1. First place then gives 1 ÷ 2 = 0.5, second 0.33, third 0.25. Suddenly the top places count for a great deal, and a single jury can push its favourite through.</p>
{run('rrf')}
{api('hybrid.py', HYBRID, {1: 'pip install rank_bm25', 5: 'Build a BM25 index from tokenised documents.', 6: 'Keyword scores for the query.', 9: 'Fuse with the vector ranking using RRF.'})}
<h3>In a real program</h3>
<p>A small package does the search by words. Three lines. The search by meaning you already have. Then the function from above. Most of the well-known databases can now do it by themselves. You set a switch, and it is called &ldquo;hybrid&rdquo;.</p>
<p>If you take only one improvement with you from this whole section, let it be this one. It is cheap, it can hardly do any harm, and it catches precisely the questions that embarrass you most: the ones with a number in them.</p>
''', kw=['hybrid search', 'reciprocal rank fusion', 'RRF', 'k = 60', 'fusion', 'Cormack 2009'])

K.lesson('rerank', 'Reranking with cross encoders', f'''
<h3>400 applications and a day of interviews</h3>
<p>400 people apply for a job. Nobody holds 400 interviews. An assistant goes through the papers, half a minute each, and picks out 20. The boss talks to these 20 for an hour each. The assistant sometimes makes mistakes. But as long as the right person is among the 20, this does not matter.</p>
<p>The search so far is the assistant. It has seen the question and the text separately, each turned into numbers on its own, and compared the two lists. That is fast. But they have never sat in one room.</p>
<p>A reranker is the boss. It reads the question and one text together, word by word, and says how well they fit. The technical word for it is cross encoder.</p>
{versus('Bi encoder and cross encoder', ['', 'Bi encoder (embeddings)', 'Cross encoder (reranker)'], [
    ['Input', 'Question and chunk encoded separately', 'Question and chunk read together'],
    ['Speed', 'Very fast, vectors precomputed', 'Slow, runs once per pair'],
    ['Accuracy', 'Good', 'Better'],
    ['Use', 'First stage over millions', 'Second stage over the top 20 to 50']],
    'Retrieve widely and fast, then rerank a short list carefully.')}
<h3>An example of why it is better</h3>
<p>The question: &ldquo;Can I return shoes that I have already worn?&rdquo; Two texts. One: &ldquo;Shoes can be returned within 30 days.&rdquo; Two: &ldquo;Items must be unused. Worn articles are excluded from return.&rdquo;</p>
<p>To the quick search the first looks better. Shoes, returned. The second does not mention shoes at all. The reranker reads both together with the question and notices the &ldquo;already worn&rdquo;. It puts the second one at the top. And this is the one with the answer.</p>
{api('rerank.py', RERANK, {3: 'A small open reranker trained on MS MARCO search data.', 10: 'Score each (question, chunk) pair together.', 11: 'Sort by score and keep the best few for the prompt.'})}
<h3>The program</h3>
<p>A small open model, trained with real questions from a search engine. It gets pairs, question and text, and returns a number for each. Then it is sorted, and the best few go into the prompt.</p>
<p>It is slow in the sense that it has to run through the model once for each pair. 30 pairs take perhaps a tenth of a second to half a second on a small computer. With 100,000 pairs it would take an hour. This is why it is always the second step and never the first.</p>
<h3>The order of magnitude</h3>
<p>A common setup: 50 are fetched, 25 from each sister. The reranker looks at all 50. The best 5 go to the model. You have widened the net at the front and narrowed the gap at the back.</p>
<p>This also saves money. Five good pieces instead of 20 mediocre ones, that is a quarter of the text with each question. The reranker often pays for itself.</p>
<p>And it gives you something that the other searches do not have: a number that you can rely on to some extent. If even the best one has only 0.1, then there is probably nothing in your documents about it. Then rather say so.</p>
<h3>Where the time goes</h3>
<p>Let us add up for one question. Turning the question into numbers: 20 thousandths of a second. Search by meaning: 10. Search by words: 5. Putting together: nothing worth mentioning. Reranking 50 texts: 200. Then the model writes for two seconds.</p>
<p>So the reranker is by far the slowest part of the search, and yet it is only a tenth of the whole. Nobody will notice it. If you wanted to rerank 500, it would be two seconds. That one would notice.</p>
<p>It is similar in many programs. Before you make something faster, add up where the time goes. Whoever turns the 5 into 3 has worked hard and achieved nothing.</p>
''', kw=['reranking', 'cross encoder', 'bi encoder', 'two stage retrieval', 'ColBERT', 'late interaction', 'MS MARCO', 'Cohere Rerank'])

K.lesson('query', 'Smarter queries and diverse results', f'''
<h3>The guest who mumbles</h3>
<p>A guest in a restaurant says, &ldquo;And without the thing?&rdquo; The waiter knows that ten minutes ago they were talking about the salad with walnuts, and that the guest has an allergy. He calls into the kitchen, &ldquo;One salad, without nuts!&rdquo; If he had only passed on, &ldquo;Without the thing,&rdquo; the cook would have thrown a spoon.</p>
<p>People ask like this. &ldquo;And what about returns?&rdquo; &ldquo;Does it work with the new one too?&rdquo; If you search with it as it is, then the search finds texts in which there is something about &ldquo;thing&rdquo;.</p>
{table(['Technique', 'What it does', 'When it helps'], [
    ['Query rewriting', 'Makes a full search query from the chat', 'Follow up questions, pronouns'],
    ['Multi query', 'Searches several phrasings, merges results', 'Vague questions'],
    ['Decomposition', 'Splits into sub questions', 'Questions with two or more parts'],
    ['HyDE', 'Embeds a pretend answer instead of the question', 'Short questions, specialist language'],
    ['Metadata filters', 'Limits by date, product, language or access', 'Large mixed collections'],
    ['MMR', 'Balances relevance and variety', 'Many near duplicate chunks']])}
<h3>Six ways of helping</h3>
<p>Rewriting: a small model reads the conversation and makes a complete question out of it. &ldquo;Return policy for electronics bought online.&rdquo; For a chat you nearly always need this. It costs hardly anything.</p>
<p>Several versions: it writes the same question in three ways, one searches with all of them and puts the lists together with RRF. Good if people do not know what the thing is called.</p>
<p>Taking apart: &ldquo;Which is cheaper, A or B, and how long does each take?&rdquo; are four small questions.</p>
<p>HyDE: this one is funny. One has an answer invented, &ldquo;Shoes that have been worn cannot be exchanged as a rule...&rdquo;, and searches with that. It does not matter whether it is right. It sounds like what is in the documents, and a question does not sound like that.</p>
<p>Filters: if &ldquo;2024&rdquo; is in the question, then search only in 2024.</p>
<p>And variety, which is the next program.</p>
{run('mmr')}
<h3>Five times the same photograph</h3>
<p>You ask a friend for three holiday photographs, and they send you three of the same sunset, one second apart. All of them are excellent. You would still have liked to see the hotel too.</p>
<p>A, B, C and D have 0.90, 0.89, 0.70 and 0.60. The simple way takes A, B, C. But A and B are nearly the same, 0.98 similar. B tells you nothing new.</p>
<p>MMR takes away points for repetition. A is first. Then: B gets half of 0.89 minus half of 0.98, that is minus 0.045. C gets half of 0.70 minus half of 0.20, that is 0.25. D: 0.15. So C is next. Then D. Out come A, C, D, three different facts instead of two and a half.</p>
<p>In companies this happens constantly. The same paragraph is in the handbook, in the e-mail, in the slides and in the handbook from last year. Four of your five places are taken by it.</p>
<h3>What can go wrong when rewriting</h3>
<p>A helper who rewrites questions can also rewrite them wrongly. Somebody asks, &ldquo;And if I am under 18?&rdquo; The conversation was about opening an account. The helper makes &ldquo;Opening an account for minors&rdquo; out of it. Good. But if the last subject was cash cards, it may guess wrong, and then everything that follows is very precise and about the wrong thing.</p>
<p>So keep the original question, and search with both. If the rewriting was good, both lists agree. If not, then at least the original is still there. And write the rewritten question into your log. When somebody complains, it is the first line that you should look at.</p>
''', kw=['query rewriting', 'multi query', 'query decomposition', 'HyDE', 'metadata filters', 'MMR', 'maximal marginal relevance', 'diversity'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Keyword search finds exact words, vector search finds meaning. Use both.</p>',
    '<p>BM25, hybrid search with RRF, cross encoder reranking of the top candidates, MMR for variety.</p>',
    '<p>Query rewriting, metadata filters, candidate counts chosen by recall and latency, contextual chunks plus reranking.</p>',
    '<p>Fine tuned embedders and rerankers on in domain pairs, ColBERT style late interaction, learned sparse retrieval.</p>')}
{grow('Combine keyword and vector search.', 'Fuse, rerank and diversify results.', 'Tune and train a retrieval stack.')}
<h3>A second example: the spare parts of Mr Nakamura</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Nakamura repairs old sewing machines in Osaka. In his shed there are 40,000 parts from three estates, and in his computer there is a list which his son has made. For two years they have had a search in which one can simply write what one needs.</p>
<p>An e-mail comes from Portugal. &ldquo;I am looking for the small bent hook that catches the thread at the bottom, for my mother&rsquo;s machine.&rdquo; The search finds it straight away. It is called &ldquo;looper&rdquo;, and the word had not been in the e-mail. Mr Nakamura is impressed.</p>
<p>The next day a colleague from Kyoto writes. &ldquo;Please 2 x 15-91-B.&rdquo; The search brings 15-88-A, 15-91, 66-B and a book about sewing. 15-91-B is not there. &ldquo;It lies in drawer 212,&rdquo; says Mr Nakamura. &ldquo;I could have told it that with my eyes shut.&rdquo; His son finds out that for the search all of these are &ldquo;some number for a sewing machine&rdquo;.</p>
<p>He digs out the old search again, the one with the exact letters. It finds 15-91-B at once. And for the bent hook, nothing. So now both run. Each makes a list of ten. How to put them together? The one gives points up to 14, the other up to 1. The son tries out for an evening how to convert them. Then his daughter, who is eleven and collects medals from skating, says, &ldquo;Just take the places.&rdquo; From then on it is right.</p>
<p>But ten times two are twenty parts, and Mr Nakamura does not want to look at twenty. Something is added which takes a proper look at the twenty. A customer had written, &ldquo;Presser foot for buttonholes, but not the one with the lever.&rdquo; In first place there had always been the one with the lever, since &ldquo;lever&rdquo; and &ldquo;buttonholes&rdquo; matched so well. The careful one reads the &ldquo;not&rdquo;. It puts the other one at the top. It takes half a second longer. &ldquo;I also need half a second for this,&rdquo; says Mr Nakamura.</p>
<p>In the summer they notice that the customers have started writing in chats. &ldquo;And in black?&rdquo; &ldquo;Does it also fit the one from yesterday?&rdquo; The search finds black thread. The son has the whole conversation read, and out of it a proper question is made: &ldquo;Presser foot for buttonholes, model 201, black.&rdquo; He writes this question very small under the answer, in grey. Sometimes the customers correct it. &ldquo;No, the 221.&rdquo; This is worth its place on the screen.</p>
<p>One last thing bothers Mr Nakamura. If somebody asks for a bobbin, five results come, and all five are the same bobbin, from five different boxes. Now only one of them is shown, and next to it a second kind, a third, and a screwdriver that one needs for it. A customer from Lisbon buys all four. It was the one with her mother&rsquo;s machine.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Vector search has replaced keyword search.&rdquo; It sounded like that for a year, and then people came back. In nearly every serious comparison the two together are better than each on its own. Old does not mean out of date. The thirty-year-old formula still finds what a model with a billion parameters overlooks, and it does so in a thousandth of a second, without any electricity bill worth mentioning.</p>
{lab('Hybrid beats either alone', 'Make a list of 30 short help desk answers, including some with codes like E42 or ids. Write 10 test questions with the correct answer for each. Measure how often the right answer is in the top 3 with BM25 alone, with vectors alone, and with RRF fusion of both. Then add a cross encoder reranker and measure again.')}
''', kw=['beginner', 'expert', 'learned sparse retrieval', 'fine tuned embeddings'])

K.lesson('recap', 'Chapter summary', f'''
<p>Search on your own computer for a file whose name you no longer know, only what it was about. Then for one of which you only know the name. Notice which search helps with which one.</p>
<p>Then calculate by hand with k = 60: a document is in fifth place in both lists. Another is first in one and is missing from the other. Which one wins? You should get 0.0308 against 0.0164. Think about whether you find this fair. With part numbers it is not always.</p>
{recap([
    '<b>BM25</b>: rare words count more, repeats saturate (k1), long documents normalised (b = 0.75).',
    '<b>Hybrid</b>: keyword plus vector, fused by rank with RRF = sum of 1 / (60 + rank).',
    '<b>Rerank</b>: cross encoder over the top 20 to 50. Accurate but slow. ColBERT is a middle path.',
    '<b>Queries</b>: rewrite, multi query, decompose, HyDE, metadata filters.',
    '<b>Variety</b>: MMR avoids near duplicate chunks.'],
    'RAG 2.2: measuring retrieval and answers so you know what to fix.')}
{files('Two tasks: implement RRF and BM25 inverse document frequency.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which search is best at exact codes like E42?', ['Vector search', 'Keyword search such as BM25', 'Image search', 'Random search'], 1, 'Exact words.', 'Embeddings blur rare tokens.')
K.quiz('e', 'Hybrid search combines', ['Two databases', 'Keyword and vector search', 'Two LLMs', 'Text and images only'], 1, 'Both kinds.', 'Then fuses the rankings.')
K.quiz('e', 'A reranker is used on', ['Every document', 'A short list of top candidates', 'Only the question', 'Nothing'], 1, 'Second stage.', 'It is accurate but slow.')
K.quiz('m', 'In BM25, why do rare words count more?', ['They are longer', 'Inverse document frequency gives them more weight', 'Random choice', 'They are capitalised'], 1, 'IDF.', 'A rare word says more about which document matches.')
K.quiz('m', 'Why fuse by rank instead of adding raw scores?', ['Ranks are prettier', 'The two methods score on different scales', 'Scores are secret', 'It is required'], 1, 'Scales differ.', 'RRF uses only positions.')
K.quiz('m', 'A cross encoder differs from embeddings because it', ['Uses no model', 'Reads the question and the chunk together', 'Is faster', 'Stores vectors'], 1, 'Joint reading.', 'More accurate, slower.')
K.quiz('m', 'HyDE embeds', ['The raw question', 'A pretend answer written by a model', 'A random document', 'Only keywords'], 1, 'Hypothetical document.', 'Answers resemble stored documents.')
K.quiz('h', 'With RRF and k = 60, what does rank 1 in one list contribute?', ['1', '1/61', '1/60', '60'], 1, '1/(k + rank).', '1/(60 + 1).')
K.quiz('h', 'Top results are five near copies. Which technique helps?', ['BM25', 'Maximal marginal relevance', 'Larger chunks', 'Higher temperature'], 1, 'Variety.', 'MMR penalises similarity to chosen results.')
K.quiz('h', 'BM25’s b parameter controls', ['Rare word weight', 'Length normalisation', 'Number of results', 'Embedding size'], 1, 'Length.', 'b = 0.75 is a common default.')
K.quiz('x', 'Interview: support search misses product codes and also misses paraphrased questions. Design?', ['Vector only', 'Hybrid BM25 plus vectors with RRF, cross encoder reranking of the top 30, query rewriting, measured recall', 'Keyword only', 'Bigger LLM'], 1, 'Full stack.', 'Each piece fixes a different failure.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'RRF with k = 60: a document is rank 1 in both lists. Its score? Give 4 decimals.', '0.0328', 'Two times 1/61.', ['Each list: 1/61 = 0.01639.', 'Two lists.', eq('2 &times; 0.01639 = 0.0328')], check=0.0328)
K.calc('e', 'A reranker scores 30 candidates at 8 ms each, one after another. Total milliseconds?', '240', 'Multiply.', ['30 pairs.', '8 ms each.', eq('240 ms')], check=240)
K.calc('m', 'RRF, k = 60: document X is rank 2 in keywords and missing from vectors. Score? Give 4 decimals.', '0.0161', '1/(60 + 2).', ['Keyword part: 1/62 = 0.01613.', 'Vector part: 0.', eq('0.0161')], check=0.0161)
K.calc('m', 'BM25 IDF with N = 4 documents and a term in n = 1 document: ln(1 + (4 &minus; 1 + 0.5) / (1 + 0.5)). Give 3 decimals.', '1.204', 'Compute the fraction first.', ['(3.5) / (1.5) = 2.333.', '1 + 2.333 = 3.333.', eq('ln(3.333) = 1.204')], check=1.204)
K.calc('h', 'Same corpus, a term in all 4 documents. IDF = ln(1 + 0.5 / 4.5)? Give 3 decimals.', '0.105', 'Common words get little weight.', ['0.5 / 4.5 = 0.111.', '1 + 0.111 = 1.111.', eq('ln(1.111) = 0.105')], check=0.105)
K.calc('h', 'Recall@5 is 70% with vectors, 64% with BM25 and 82% with hybrid. How many percentage points does hybrid add over the better single method?', '12', 'Compare with the best single.', ['Best single: 70%.', 'Hybrid: 82%.', eq('82 &minus; 70 = 12 points')], check=12)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('fuse', 'e', 'Reciprocal rank fusion',
         '<p>Write <code>rrf(lists, k)</code>. lists is a list of rankings, each a list of document ids best first. Each list adds 1 / (k + rank) to a document, with rank starting at 1. Return the ids sorted by fused score, highest first, breaking ties by id in alphabetical order.</p>',
         '''
def rrf(lists, k):
    # your code here
    pass
''', [('rrf([["D3", "D1", "D5"], ["D1", "D4", "D3"]], 60)', ['D1', 'D3', 'D4', 'D5']), ('rrf([["a"], ["b"]], 60)', ['a', 'b']), ('rrf([["x", "y"]], 1)', ['x', 'y'])],
         '''
def rrf(lists, k):
    score = {}
    for ranking in lists:
        for rank, doc in enumerate(ranking, start=1):
            score[doc] = score.get(doc, 0) + 1 / (k + rank)
    return sorted(score, key=lambda d: (-round(score[d], 12), d))
''', 'A dict of running scores, enumerate from 1, then sort by minus the score and the id.', '<p>Many search engines fuse hybrid results this way.</p>')
K.assign('idf', 'm', 'BM25 inverse document frequency',
         '<p>Write <code>idf_table(docs)</code>. docs is a list of strings. Split each on spaces in lower case. For every distinct term return ln(1 + (N &minus; n + 0.5) / (n + 0.5)) rounded to 3 decimals, where N is the number of documents and n the number containing the term. Return a dict.</p>',
         '''
import math

def idf_table(docs):
    # your code here
    pass
''', [('idf_table(["a b", "a c"])', {'a': 0.182, 'b': 0.693, 'c': 0.693}), ('idf_table(["x"])', {'x': 0.288})],
         '''
import math

def idf_table(docs):
    sets = [set(d.lower().split()) for d in docs]
    N = len(sets)
    terms = set().union(*sets) if sets else set()
    out = {}
    for t in terms:
        n = sum(1 for s in sets if t in s)
        out[t] = round(math.log(1 + (N - n + 0.5) / (n + 0.5)), 3)
    return out
''', 'Use a set of words per document, count documents per term, then apply the formula.', '<p>IDF is the part of BM25 that makes rare words matter.</p>')

K.must('BM25', 'sum IDF(q) &times; f(k1+1) / (f + k1(1 &minus; b + b|D|/avgdl)). k1 1.2 to 2.0, b 0.75. Strong on codes, ids, names.')
K.must('Hybrid', 'Keyword plus vector. RRF(d) = sum 1/(k + rank), k = 60 (Cormack 2009). Scale free.')
K.must('Rerank', 'Cross encoder reads question and chunk together, run on the top 20 to 50. Bi encoder first, cross encoder second. ColBERT late interaction in between.')
K.must('Queries', 'Rewrite follow ups, multi query, decompose, HyDE (embed a pretend answer, Gao 2022), metadata filters.')
K.must('MMR', 'Pick relevant results that differ from those already chosen. Avoids near duplicates in the prompt.')

T = K.topic(
    slug='ga-retrieve', topic='ga-retrieve', step=(2, 'Better retrieval and answers', 'ga-r2', 'Hybrid search and reranking, measuring RAG, and advanced patterns such as corrective, agentic and graph RAG.', 'Retrieval augmented generation'),
    title='Better retrieval: BM25, hybrid search and reranking', short='Hybrid search and reranking', badge='2.1', minutes=55,
    lead='Why vector search alone misses things, BM25 keyword scoring you can run, hybrid search with reciprocal rank fusion you can play with, cross encoder reranking, and smarter queries with HyDE and MMR.',
    desc='BM25, keyword search, IDF, k1, b, hybrid search, reciprocal rank fusion, RRF, reranking, cross encoder, bi encoder, ColBERT, query rewriting, multi query, decomposition, HyDE, metadata filters, MMR, maximal marginal relevance',
    summary='BM25, hybrid search with RRF, cross encoder reranking, query rewriting, HyDE and MMR.',
    keywords=['BM25', 'hybrid search', 'RRF', 'reranking', 'HyDE'],
    recap='<p>Search by words and by meaning, fuse by rank, rerank a short list carefully, and fix vague queries before you search.</p>',
    added='2026-12-02')
