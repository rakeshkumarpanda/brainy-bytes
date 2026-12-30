# RAG 2.2: evaluating RAG. Checked against Manning, Raghavan and Schuetze, Introduction to Information Retrieval
# (precision, recall, mean reciprocal rank), Jarvelin and Kekalainen 2002 (cumulated gain, nDCG with log2 discount),
# Es et al. 2023 (RAGAS: faithfulness, answer relevancy, context precision and context recall), the TruLens
# documentation (the RAG triad: context relevance, groundedness, answer relevance), Zheng et al. 2023 (Judging
# LLM-as-a-judge with MT-Bench and Chatbot Arena: position, verbosity and self enhancement biases) and the Claude API
# structured output documentation for the judge example.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-rageval')
K = Kit()

K.code('ret', r'''
# Retrieval metrics over a small test set: precision@k, recall@k, hit rate and MRR
tests = [   # (retrieved ids best first, truly relevant ids)
    (["c7", "c2", "c9"], {"c2", "c4"}),
    (["c1", "c5", "c3"], {"c1"}),
    (["c8", "c6", "c0"], {"c4"}),
]
k = 3
P, R, H, RR = [], [], [], []
for got, rel in tests:
    top = got[:k]
    hits = [d for d in top if d in rel]
    P.append(len(hits) / k)
    R.append(len(hits) / len(rel))
    H.append(1 if hits else 0)
    first = next((i for i, d in enumerate(top, 1) if d in rel), None)
    RR.append(1 / first if first else 0)
avg = lambda xs: round(sum(xs) / len(xs), 3)
print("precision@3", avg(P), " recall@3", avg(R), " hit rate", avg(H), " MRR", avg(RR))
''')

K.code('ndcg', r'''
# nDCG: graded relevance (2 = perfect, 1 = partly useful, 0 = useless), discounted by position
import math
def dcg(gains):
    return sum(g / math.log2(i + 1) for i, g in enumerate(gains, start=1))

ranked = [1, 2, 0, 1]                    # relevance of results in the order we returned them
ideal = sorted(ranked, reverse=True)     # best possible order: [2, 1, 1, 0]
print("DCG ", round(dcg(ranked), 3))
print("IDCG", round(dcg(ideal), 3))
print("nDCG", round(dcg(ranked) / dcg(ideal), 3))
''')

K.code('ground', r'''
# A rough groundedness check: is each answer sentence backed by words in the sources?
# (Real systems use an LLM judge or an entailment model. This only shows the idea.)
import re
sources = "Students can borrow up to 3 books for 14 days. A late book costs 2 rupees per day."
answer = "You can borrow 3 books for 14 days. Late books cost 2 rupees a day. Fines are waived in May."
src = set(re.findall(r"[a-z0-9]+", sources.lower()))
for sent in re.split(r"(?<=\.)\s+", answer):
    words = [w for w in re.findall(r"[a-z0-9]+", sent.lower()) if len(w) > 2]
    share = sum(w in src for w in words) / len(words)
    print(f"{share:4.0%} supported  {sent}")
''')

JUDGE = '''import anthropic
from pydantic import BaseModel

class Verdict(BaseModel):
    supported_claims: list[str]
    unsupported_claims: list[str]
    faithful: bool

client = anthropic.Anthropic()

def judge(sources, answer):
    reply = client.messages.parse(
        model="claude-sonnet-5-6",
        max_tokens=4000,
        system="You check whether an answer is fully supported by the sources. "
               "Split the answer into claims. A claim is supported only if the sources state it.",
        messages=[{"role": "user", "content":
                   f"<sources>{sources}</sources>\\n<answer>{answer}</answer>"}],
        output_format=Verdict,
    )
    return reply.parsed_output

v = judge("Students can borrow 3 books for 14 days.", "You can borrow 3 books. Fines are waived in May.")
print(v.faithful, v.unsupported_claims)'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why RAG needs measuring', f'''
<h3>The bathroom mirror and the photograph</h3>
<p>In the bathroom mirror in the morning you look the way you always look. Then somebody shows you a photograph from yesterday&rsquo;s party, taken from the side. &ldquo;That is how I stand?&rdquo; The mirror shows what you expect. The photograph shows what is there.</p>
<p>If you try out your own assistant, that is the bathroom mirror. You know the documents. You unconsciously ask in such a way that it works. You use the right words. Five questions, five good answers, &ldquo;It works!&rdquo; Then other people come.</p>
<p>And then you change something. The pieces are a little larger. Your five questions still work. Three others, which somebody asks every day, no longer do. You do not notice it. Nobody notices it, until somebody complains.</p>
{wwh('RAG evaluation measures retrieval (were the right chunks found) and generation (is the answer faithful, relevant and correct) on a fixed test set.',
     'Every change to chunking, embeddings, search or prompts can help some questions and hurt others. Numbers catch regressions and show which part to fix.',
     'Build a test set of real questions with relevant chunk ids and reference answers, compute retrieval metrics, judge answers for faithfulness and relevance, and track the scores for every change.')}
{scene('a teacher marking an open book test', '<p>A teacher checks two things: did the student open the right page, and did the student copy the facts correctly without inventing extra ones? A wrong page and a wrong copy need different help. RAG evaluation checks both.</p>')}
<h3>Two halves, two marks</h3>
<p>With RAG there are two places at which it can go wrong, and one must never mix them up. Was the right page found? And: was what is on it repeated correctly?</p>
<p>If you only give one overall mark, you know that you have a four. You do not know why. If the finding has a one and the repeating a five, then you know what to do tomorrow. The other way round you know it too, and it is something completely different.</p>
<p>This is why the chapter has two parts. First the finding, with numbers that one can calculate. Then the answering, for which one needs judgement.</p>
<h3>How much a measurement costs</h3>
<p>It sounds like a lot of work. Let us calculate honestly. 50 questions, for each one looking up the right page and writing down a short answer: about three minutes each. That is two and a half hours, once.</p>
<p>After that each run costs a few cents and a minute. You can try out six settings before lunch. Without the questions you would have an opinion before lunch.</p>
<p>The two and a half hours are the best invested ones of the whole project, and they are the ones that nearly everybody leaves out, since they do not look like programming. Take a colleague from the department along, order some food, and do it in one go.</p>
''', kw=['RAG evaluation', 'test set', 'retrieval metrics', 'generation metrics', 'regression'])

K.lesson('retrieval', 'Retrieval metrics: precision, recall, MRR and nDCG', f'''
<h3>Looking for mushrooms</h3>
<p>You come back from the wood with a basket. Two questions. How many of the ones in the basket are edible? And how many of the edible ones that were in the wood have you got?</p>
<p>Somebody who is very careful has three in the basket, all of them edible, but has left 40 standing. Somebody who is greedy has 60, among them all the 43 good ones, and 17 that you had better not eat. The first question is called precision, the second is called recall.</p>
{viz('garagmet')}
<h3>The animation</h3>
<p>Five pieces came back: c7, c2, c9, c4, c1. The really right ones are c2, c4 and c8.</p>
<p>Go through it with your finger. c7: no. c2: yes. c9: no. c4: yes. c1: no. Two hits.</p>
<p>Precision: 2 out of 5 in the basket, so 0.40. Recall: 2 out of 3 in the wood, so 0.67. c8 was never found. And the first hit was in second place, so 1 divided by 2 = 0.50. This third number says how long you have to search until something useful comes.</p>
{fxs(fx('Precision and recall at k', 'P@k = relevant in top k / k &nbsp;&nbsp; R@k = relevant in top k / all relevant', 'Precision measures cleanliness, recall measures completeness.', key=True),
     fx('Mean reciprocal rank', 'MRR = average over questions of 1 / rank of the first relevant result', 'Counts 0 when nothing relevant was found.', key=True),
     fx('nDCG at k', 'DCG = sum of gain<sub>i</sub> / log<sub>2</sub>(i + 1), nDCG = DCG / ideal DCG', 'Between 0 and 1. 1 means the best possible order.'))}
<h3>Which one matters</h3>
<p>For a person who looks at a list of results the first places are important. For RAG it is recall. What was not found the model cannot know. A bit of rubbish in between it can mostly step over. So if you may only write one number on the wall, then recall@5: in how many of the questions was what is needed among the first five?</p>
{run('ret')}
<h3>Three questions, averaged</h3>
<p>The first question: one of two found, in second place. Recall 0.5, reciprocal rank 0.5. The second: the only one, in first place. 1 and 1. The third: nothing. 0 and 0.</p>
<p>On average: recall (0.5 + 1 + 0) ÷ 3 = 0.5. MRR the same, 0.5. Precision 0.222. And hit rate 0.667, since for two of three at least something was found.</p>
<p>Do not only look at the average. The third question has zero! An average hides this. Always print the worst five as well, with the question. Reading these five brings you more than any number.</p>
{run('ndcg')}
<h3>When there is more than yes and no</h3>
<p>Some pieces are perfect, others only help a bit. So one gives points: 2, 1 or 0. And what is further down counts less, since people and models look at it with less attention.</p>
<p>Our order was 1, 2, 0, 1. The points are divided by a number that grows with the place: 1 ÷ 1 = 1, then 2 ÷ 1.585 = 1.262, then 0, then 1 ÷ 2.322 = 0.431. Together 2.693. The best possible order would have been 2, 1, 1, 0, and that gives 3.131. So we have reached 2.693 ÷ 3.131 = 0.86.</p>
<p>86% of what would have been possible. The two in second place should have been at the top.</p>
<p>You need this measure if you compare rerankers. For the beginning recall is enough.</p>
<h3>The two pull in opposite directions</h3>
<p>If you fetch more pieces, recall can only rise. In the mushroom wood: whoever picks everything has all the edible ones too. But precision falls. With 3 pieces perhaps 0.5 and 0.6. With 10 pieces perhaps 0.2 and 0.9.</p>
<p>So never say one of the numbers without the number of pieces. &ldquo;Our recall is 0.9&rdquo; means nothing. &ldquo;Recall@5 is 0.9&rdquo; means something. And if somebody shows you a new method that has a higher recall, then ask first whether they are simply fetching more.</p>
''', kw=['precision at k', 'recall at k', 'hit rate', 'MRR', 'mean reciprocal rank', 'nDCG', 'graded relevance'])

K.lesson('generation', 'Generation metrics: faithfulness and relevance', f'''
<h3>The interpreter at the police station</h3>
<p>A tourist has lost her bag and tells the story in Finnish. The interpreter translates. Three things can go wrong. He can add something: &ldquo;And there was a man with a beard.&rdquo; Nobody has said that. He can answer something that was not asked: the policeman wants to know when, and he tells where. And he can get it right, but the tourist herself was mistaken.</p>
<p>These are the three questions about an answer. Is it faithful, so is everything in it covered by the sources? Is it relevant, so does it answer what was asked? And is it correct, compared with what somebody knows who really knows it?</p>
{run('ground')}
<h3>A simple check for additions</h3>
<p>The sources say: up to 3 books for 14 days, and a late book costs 2 rupees per day. The answer has three sentences.</p>
<p>&ldquo;You can borrow 3 books for 14 days.&rdquo; 83% of the words are in the sources. &ldquo;Late books cost 2 rupees a day.&rdquo; 80%. &ldquo;Fines are waived in May.&rdquo; 0%. Not a word of it is there. It has been invented.</p>
<p>The program only counts words. So it can be fooled in both directions. &ldquo;You cannot borrow 3 books for 14 days&rdquo; would also get a high number, although it says the opposite. And &ldquo;Three volumes for a fortnight&rdquo; would get zero, although it is right. It shows the idea and is not enough for real life. For that one needs somebody who understands.</p>
{table(['Metric', 'Question it answers', 'Needs'], [
    ['Context precision', 'Are the retrieved chunks relevant?', 'Question, chunks'],
    ['Context recall', 'Did we retrieve everything the reference answer needs?', 'Chunks, reference answer'],
    ['Faithfulness (groundedness)', 'Is every claim supported by the chunks?', 'Answer, chunks'],
    ['Answer relevance', 'Does the answer address the question?', 'Question, answer'],
    ['Correctness', 'Does it match the reference answer?', 'Answer, reference answer']])}
<h3>Reading the table with an example</h3>
<p>The question: &ldquo;How much does a late book cost?&rdquo;</p>
<p>Context precision: were the pieces that were found about fines at all? Context recall: was the one with the 2 rupees among them? Faithfulness: is there something in the answer that is not in the pieces? Relevance: is there a number in it, or a lecture about libraries? Correctness: is the number 2?</p>
<p>If you get a bad one somewhere, then you know at once where to look. Bad context recall: work on the search. Good context but bad faithfulness: work on the prompt or the model. This is a table for finding faults and not for showing around.</p>
<h3>Faithful and wrong at the same time</h3>
<p>If the handbook is out of date and says 1 rupee, and the assistant says 1 rupee, then it is perfectly faithful. And wrong. No measurement of the assistant will ever show you this. Here the source is at fault. This is why there should be a few questions in every test for which a person from the department has written the answer.</p>
<h3>Taking an answer apart by hand</h3>
<p>Do it once yourself, it takes five minutes. The answer is, &ldquo;Late books cost 2 rupees per day, at most 60, and after a month your card is blocked.&rdquo;</p>
<p>Take it apart into single claims. One: 2 rupees per day. Two: at most 60. Three: after a month the card is blocked. Now look for each one in the sources. The first is there. The second is there, on another page. The third is not there. Somebody might think that it follows from it. It does not.</p>
<p>So two out of three are covered, 67%. This is precisely what the well-known measuring tools do. A model takes the answer apart, and a second look checks each part. If you have done it by hand ten times, then you will know what you may expect from them, and where they trip up: mostly with the word &ldquo;not&rdquo;, and with numbers.</p>
''', kw=['faithfulness', 'groundedness', 'answer relevance', 'context precision', 'context recall', 'RAGAS', 'TruLens', 'RAG triad', 'correctness'])

K.lesson('judge', 'LLM as a judge, carefully', f'''
<h3>The figure skating judges</h3>
<p>In figure skating nine people sit at the edge of the rink. They are experts, and still they have habits. They like the skater who came last because she is fresh in their memory. They like a style that resembles their own. And if one of them gives very high marks, the others drift along. So there are rules. Sheets with separate points for jumps, steps, expression. The highest and the lowest mark are crossed out. And now and then somebody checks the judges.</p>
<p>A person can check 50 answers in an afternoon. If you have 2,000 per week, a model has to help. A strong model gets the sources, the answer and clear instructions, and judges. This is called LLM as a judge. It is good. And it has habits.</p>
{api('judge.py', JUDGE, {4: 'A structured verdict: lists of claims plus a yes or no.', 14: 'A narrow, clear rubric: support by the sources only.', 18: 'Sources and answer in separate tags.', 19: 'parse returns a validated Verdict object.'})}
<h3>A judge who has to write down their reasons</h3>
<p>Look at what is demanded. Not &ldquo;Give a mark from 1 to 10&rdquo;. But: a list of the claims that are covered, a list of those that are not, and only then yes or no. It has to look first and decide afterwards. And you can check the list. &ldquo;Fines are waived in May&rdquo; is on the second one. You can see at a glance whether this is right.</p>
<p>A mark of 7 cannot be checked by anybody. What is a 7? Ask the same model tomorrow, and it says 8.</p>
<h3>Its three habits</h3>
<p>In 2023 a team examined this thoroughly. If you show the judge two answers, it prefers the first one a little. Just because it is first. If one is longer, it prefers this one, even if there is only padding in it. And it likes the style that it would write in itself.</p>
<p>There is a remedy for each. Show the pair twice, the other way round the second time, and count it only if both times the same one wins. Write into the instructions, &ldquo;Length is not an advantage.&rdquo; And ask about one single thing each time and not about &ldquo;quality&rdquo;.</p>
{steps('Trusting a judge', [
    'Write a rubric for one property, such as faithfulness.',
    'Label 50 to 100 answers by hand.',
    'Run the judge on the same answers and measure agreement.',
    'Fix the rubric where the judge disagrees with people.',
    'Recheck agreement now and then, and whenever the judge model changes.'])}
<h3>Who checks the judge</h3>
<p>You do. Take 60 answers and judge them yourself, before you look at what it says. Then compare. If you agree in 55 of 60 cases, you can let it work alone. If it is 40, then read the 20 on which you differ. Mostly the instructions were unclear. Sometimes, and this is embarrassing, the judge was right.</p>
{see('genai', 'ga-eval', 'Evaluation in the Production section', 'Evaluation for all LLM apps: test sets, judges, A and B tests and monitoring.')}
''', kw=['LLM as a judge', 'rubric', 'position bias', 'verbosity bias', 'self enhancement bias', 'agreement', 'human labels'])

K.lesson('testset', 'Building the test set', f'''
<h3>The driving examiner&rsquo;s route</h3>
<p>A driving examiner has a route. A normal roundabout, a steep street for starting off, a place where a sign is hidden behind a tree, and one where there is nothing at all but where everybody gets nervous. Each pupil drives the same one. Otherwise one could not compare them. And each time that something new happens in the town, a bend is added.</p>
<p>Your set of questions is this route.</p>
{steps('A first RAG test set in a day', [
    'Collect 50 to 200 real or realistic questions.',
    'For each, find the chunk ids that answer it, or mark it as unanswerable.',
    'Write a short reference answer.',
    'Run retrieval and generation, and save every result with the settings used.',
    'Compare scores across versions and read the worst failures by hand.'])}
<h3>What belongs in it</h3>
<p>Take the questions from life. From the search field, from e-mails, from the person who has been sitting at the counter for years. If you make them up yourself, then they are in complete sentences and use the right words.</p>
<p>A good mixture for 50 questions: 25 quite ordinary ones. 10 with odd words or typing mistakes. 5 for which one needs two places. 5 to which there is no answer. And 5 that you are afraid of.</p>
<p>The ones without an answer are the most important. An assistant that always says something gets full marks in all the others. Only here does it show what it is made of.</p>
<h3>Letting a model write them</h3>
<p>If there are no real questions yet, a model can suggest some: &ldquo;Here is a paragraph. Which question would somebody ask to which this is the answer?&rdquo; It is quick. But the questions sound like the paragraph. &ldquo;Within how many working days are refunds paid?&rdquo; Nobody asks like that. They ask, &ldquo;Where is my money??&rdquo;</p>
<p>So have them written, and then rewrite them yourself until they sound like your neighbour. And throw away half of them.</p>
<h3>Do not change the route</h3>
<p>While you are comparing, the set stays as it is. If you take out a question that always goes wrong, then the number rises, and nothing has got better. It happens to serious people. Add new ones, but note the date, and calculate the old number again on the new set.</p>
{lab('Score your handbook bot', 'Use the handbook bot from RAG 1.2. Write 20 questions, including 4 that the handbook cannot answer. Label the relevant chunk ids. Compute recall@3 and MRR with the ret program. Then judge faithfulness of each answer by hand. Change one setting, such as chunk size, and run everything again to see which numbers move.')}
<h3>Growing with the mistakes</h3>
<p>Every complaint is a present. &ldquo;It told me the wrong opening time.&rdquo; Put the question on the list, with the right page. Then repair it. From now on this mistake cannot come back without your noticing.</p>
<p>After a year the list has 150 questions, and each of them has a story. New colleagues learn more about the subject from it than from the handbook. Once a year go through and throw out what no longer applies, because the rule has changed. Write a date next to each one as well. A test with outdated answers punishes the assistant for being right.</p>
''', kw=['test set', 'golden set', 'reference answer', 'unanswerable questions', 'synthetic questions', 'labelling'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Check whether the right page was found and whether the answer copied it correctly.</p>',
    '<p>Precision@k, recall@k, MRR, nDCG, faithfulness and relevance on a labelled test set.</p>',
    '<p>Automatic evaluation runs on every change, judges checked against human labels, dashboards of scores per version.</p>',
    '<p>Evaluation of multi step and agentic retrieval, online signals such as thumbs and escalations, and quality against cost and latency.</p>')}
{grow('Check answers and sources.', 'Measure retrieval and generation separately.', 'Run continuous, calibrated RAG evaluation.')}
<h3>A second example: Grandpa Vasquez and the allotment society</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The allotment society in Valencia has rules on 90 pages. How high a hedge may be, when one may use a drill, who owns the water. Since the spring there has been a helper on the website that one can ask. The chairman, Mr Vasquez, tries it out. &ldquo;How high may my hedge be?&rdquo; &ldquo;1.20 metres, page 12.&rdquo; He nods. Four more questions, four times right. At the meeting he says, &ldquo;It works perfectly.&rdquo;</p>
<p>In June there are complaints. Mrs Ortega has had a tree felled, since the helper had said so. Mr Vasquez is at a loss. &ldquo;But I tried it out!&rdquo;</p>
<p>His granddaughter Carmen studies statistics. &ldquo;You asked like a chairman,&rdquo; she says. She goes round the gardens with a notepad for a weekend and writes down what people really want to know, in their own words. &ldquo;Can I chop down that thing by the fence?&rdquo; &ldquo;My neighbour is playing the trumpet!&rdquo; &ldquo;do i have to pay for water when im not there&rdquo;. 60 questions. For each one Mr Vasquez has to say on which page it is. For seven of them he says, &ldquo;It is not written anywhere.&rdquo;</p>
<p>Now they let the helper compete. Carmen makes two columns. In the first she writes: was the right page found? In the second: was it repeated correctly? For the hedge both are fine. For the tree the first column says no. It had found page 40, &ldquo;Fruit trees may be cut back.&rdquo; The right one would have been page 41, &ldquo;Felling only with permission.&rdquo; It had not even seen page 41.</p>
<p>Of 60 questions the right page was found for 38. And if it was found, the answer was right 35 times. &ldquo;So it reads well and searches badly,&rdquo; says Carmen. Mr Vasquez had wanted to buy a more expensive model. He does not.</p>
<p>They cut the rules up again, by paragraphs, with the heading on top. 49. They let it search by words as well, because of &ldquo;trumpet&rdquo;. 53. One of the changes makes it worse, from 53 to 50. They take it back. Without the list they would not have noticed it and would have been proud of it.</p>
<p>The seven questions without an answer are a chapter of their own. For five of them it had simply made something up. &ldquo;Trumpets are allowed until 10 p.m.&rdquo; It is a nice rule. It does not exist. They change the instructions, and now it says, &ldquo;There is nothing about this in the rules. Please talk to Mr Vasquez.&rdquo; Then it says so once too often, with the hedge as well. They look for the middle.</p>
<p>Later there are 300 questions a week. A second model looks through the answers and marks what is not covered by the pages. For the first 60 Mr Vasquez does it too, without looking at the result. They agree on 54. In four cases it was too strict. In two he had overlooked something. He has had this framed.</p>
<p>Each month they add the three strangest questions of the month to the list. By now there are 81. The last one is, &ldquo;Does the helper have a garden?&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;We have a score of 92%, so we are ready.&rdquo; 92% of what? Of 25 easy questions? And what happens in the other 8%? With a recipe assistant 8% mistakes are funny. With medicines they are not. A number without its questions says nothing. Ask for three things each time: show me the questions, show me the worst five, and tell me what a mistake costs. Whoever cannot show you these does not have a score but a decoration.</p>
''', kw=['beginner', 'expert', 'continuous evaluation', 'online metrics'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write ten questions about the instruction manual of your washing machine, two of them without an answer in it. Look up the pages for them. Then have a friend search, with three minutes in total. Note for each one: was the right page opened? Was the answer right?</p>
<p>Work out recall and the share of correct answers. Then think about which of the two you would improve if you had only one hour. This consideration is worth more than both of the numbers.</p>
{recap([
    '<b>Two halves</b>: retrieval (right chunks?) and generation (faithful, relevant, correct?). Measure both.',
    '<b>Retrieval</b>: precision@k, recall@k (matters most), hit rate, MRR, nDCG.',
    '<b>Generation</b>: faithfulness or groundedness, answer relevance, correctness. RAGAS and the TruLens RAG triad.',
    '<b>LLM judge</b>: narrow rubric, structured verdict, watch position, length and self bias, check against people.',
    '<b>Test set</b>: real questions, relevant ids, reference answers, unanswerable cases. Keep it fixed and growing.'],
    'RAG 2.3: advanced RAG patterns: corrective, agentic and graph RAG.')}
{files('Two tasks: compute MRR over a test set and nDCG for one ranking.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does recall@k measure?', ['How fast search is', 'The share of all relevant chunks found in the top k', 'Answer length', 'Cost'], 1, 'Completeness.', 'Relevant found over all relevant.')
K.quiz('e', 'Faithfulness checks that', ['The answer is long', 'Every claim is supported by the retrieved sources', 'The question is polite', 'Search is fast'], 1, 'Grounded.', 'No invented claims.')
K.quiz('e', 'What is a test set in RAG evaluation?', ['Random text', 'Questions with relevant chunk ids and reference answers', 'The vector index', 'The model weights'], 1, 'Labelled questions.', 'It makes changes comparable.')
K.quiz('m', 'First relevant result at rank 4. Reciprocal rank?', ['4', '0.25', '0.5', '1'], 1, '1 / rank.', '1/4 = 0.25.')
K.quiz('m', 'For RAG, which retrieval metric usually matters most?', ['Precision', 'Recall', 'Speed only', 'Index size'], 1, 'Cannot use what is missing.', 'The model needs the relevant chunk in the prompt.')
K.quiz('m', 'nDCG is useful when', ['Relevance is graded, not just yes or no', 'There are no labels', 'Only one result exists', 'Text is short'], 0, 'Graded gains.', 'It discounts gains lower in the list.')
K.quiz('m', 'The TruLens RAG triad is', ['Speed, cost, memory', 'Context relevance, groundedness, answer relevance', 'Recall, F1, BLEU', 'Train, test, validate'], 1, 'Three checks.', 'One for retrieval, two for the answer.')
K.quiz('h', 'A known bias of LLM judges is', ['Preferring shorter answers always', 'Preferring the first answer shown or longer answers', 'Refusing to judge', 'Always scoring 0'], 1, 'Position and verbosity.', 'Zheng et al. 2023.')
K.quiz('h', 'How do you check that a judge can be trusted?', ['Ask the judge', 'Compare its verdicts with human labels on a sample', 'Use a bigger judge only', 'Never check'], 1, 'Agreement.', 'Measure agreement with people.')
K.quiz('h', 'Why include unanswerable questions in the test set?', ['To fill space', 'To check the system says it does not know instead of inventing', 'To lower scores', 'They are easier'], 1, 'Honesty test.', 'Refusing correctly is a feature.')
K.quiz('x', 'Interview: faithfulness is high but users complain answers are useless. Likely cause?', ['The judge is broken for sure', 'Retrieval returns relevant looking but unhelpful chunks, or answers do not address the question: check recall and answer relevance', 'Temperature', 'Too many GPUs'], 1, 'Faithful is not enough.', 'An answer can be grounded in the wrong chunks or miss the point.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Top 5 results contain 2 relevant chunks. Precision@5?', '0.4', 'Relevant over k.', ['2 relevant.', 'k = 5.', eq('2 / 5 = 0.4')], check=0.4)
K.calc('e', 'There are 3 relevant chunks and 2 are in the top 5. Recall@5? Give 3 decimals.', '0.667', 'Found over all relevant.', ['Found 2.', 'Relevant 3.', eq('2 / 3 = 0.667')], check=0.667)
K.calc('m', 'Three questions: first relevant at rank 1, at rank 3, and not found. MRR? Give 3 decimals.', '0.444', 'Average the reciprocal ranks.', ['1, 1/3 and 0.', 'Sum 1.333.', eq('1.333 / 3 = 0.444')], check=0.444)
K.calc('m', 'A judge finds 7 of 8 claims supported. Faithfulness in percent?', '87.5', 'Supported over total.', ['7 / 8.', '= 0.875.', eq('87.5%')], check=87.5)
K.calc('h', 'Gains in returned order [2, 0, 1]. DCG = 2/log2(2) + 0/log2(3) + 1/log2(4). Give 2 decimals.', '2.5', 'log2(2) = 1, log2(4) = 2.', ['2 / 1 = 2.', '0 + 1 / 2 = 0.5.', eq('DCG = 2.5')], check=2.5)
K.calc('h', 'Same gains, ideal order [2, 1, 0] has DCG = 2 + 1/log2(3) = 2.631. nDCG? Give 3 decimals.', '0.95', 'DCG over ideal.', ['DCG 2.5.', 'Ideal 2.631.', eq('2.5 / 2.631 = 0.950')], check=0.95)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('mrr', 'e', 'Mean reciprocal rank',
         '<p>Write <code>mrr(results)</code>. results is a list of pairs [retrieved, relevant], where retrieved is a list of ids best first and relevant a list of ids. For each pair take 1 / rank of the first retrieved id that is relevant (0 if none). Return the average rounded to 3 decimals, or 0.0 for an empty list.</p>',
         '''
def mrr(results):
    # your code here
    pass
''', [('mrr([[["a", "b"], ["b"]], [["c"], ["c"]]])', 0.75), ('mrr([[["x", "y", "z"], ["q"]]])', 0.0), ('mrr([])', 0.0), ('mrr([[["a", "b", "c"], ["c", "b"]]])', 0.5)],
         '''
def mrr(results):
    if not results:
        return 0.0
    total = 0.0
    for retrieved, relevant in results:
        rel = set(relevant)
        for rank, d in enumerate(retrieved, start=1):
            if d in rel:
                total += 1 / rank
                break
    return round(total / len(results), 3)
''', 'Loop with enumerate from 1 and break at the first hit.', '<p>MRR is a standard retrieval metric in search and RAG.</p>')
K.assign('ndcg', 'm', 'nDCG for one ranking',
         '<p>Write <code>ndcg(gains)</code>. gains lists the relevance of each returned result in order (numbers 0 or more). DCG = sum of gain / log2(position + 1) with positions from 1. Return DCG divided by the DCG of the gains sorted high to low, rounded to 3 decimals. Return 0.0 if the ideal DCG is 0.</p>',
         '''
import math

def ndcg(gains):
    # your code here
    pass
''', [('ndcg([2, 0, 1])', 0.95), ('ndcg([3, 2, 1])', 1.0), ('ndcg([0, 0])', 0.0), ('ndcg([0, 1])', 0.631)],
         '''
import math

def ndcg(gains):
    dcg = lambda g: sum(x / math.log2(i + 1) for i, x in enumerate(g, start=1))
    ideal = dcg(sorted(gains, reverse=True))
    return round(dcg(gains) / ideal, 3) if ideal else 0.0
''', 'Write a small dcg helper and call it twice.', '<p>nDCG is the usual metric when relevance has grades.</p>')

K.must('Two halves', 'Retrieval: right chunks found? Generation: faithful, relevant, correct? Measure separately to know what to fix.')
K.must('Retrieval metrics', 'P@k = hits/k, R@k = hits/relevant (most important for RAG), hit rate, MRR = mean 1/first rank, nDCG for graded relevance.')
K.must('Generation metrics', 'Faithfulness or groundedness, answer relevance, correctness, context precision and recall (RAGAS, Es 2023). TruLens RAG triad.')
K.must('LLM judge', 'One property per rubric, structured verdict, list unsupported claims. Biases: position, length, self (Zheng 2023). Check against human labels.')
K.must('Test set', '50 to 200 real questions, relevant ids, reference answers, unanswerable ones. Fixed for comparisons, grown from production failures.')

T = K.topic(
    slug='ga-rageval', topic='ga-rageval', step=(2, 'Better retrieval and answers', 'ga-r2', 'Hybrid search and reranking, measuring RAG, and advanced patterns such as corrective, agentic and graph RAG.', 'Retrieval augmented generation'),
    title='Evaluating RAG: retrieval and answer quality', short='Evaluating RAG', badge='2.2', minutes=50,
    lead='Why a demo is not proof, precision, recall, MRR and nDCG with an animation you can feed, faithfulness and relevance of answers, LLM as a judge and its biases, and building the test set that makes it all work.',
    desc='RAG evaluation, precision at k, recall at k, hit rate, MRR, nDCG, faithfulness, groundedness, answer relevance, context precision, context recall, RAGAS, TruLens, RAG triad, LLM as a judge, judge bias, test set, golden set, reference answers',
    summary='Retrieval metrics, faithfulness and relevance of answers, LLM judges and RAG test sets.',
    keywords=['RAG evaluation', 'MRR', 'nDCG', 'faithfulness', 'LLM as a judge'],
    recap='<p>Measure whether the right chunks were found and whether the answer used them faithfully, on a fixed set of real questions, for every change.</p>',
    added='2026-12-02')
