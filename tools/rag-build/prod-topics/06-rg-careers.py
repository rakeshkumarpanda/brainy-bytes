# Production 2.3: careers and revision. Built from this subject's own chapters plus widely published role descriptions for
# AI engineer, search relevance engineer, ML engineer and data or platform engineer. The DeepLearning.AI course
# "Retrieval Augmented Generation" (taught by Zain Hasan, five modules, also on Coursera) was checked on its course page in
# December 2026. No salary figures are given, because they change fast and differ by city and company.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-careers')
K = Kit()

K.code('plan', r'''
# A study plan: spread the six parts of this subject over the weeks you have
parts = [("Foundations", 5), ("Inside vector search", 6), ("pgvector and vector databases", 6),
         ("Hybrid search and ranking", 5), ("Building RAG systems", 5), ("Production and careers", 6)]
hours_per_chapter = 2          # reading, animations, labs and exercises, a guide only
hours_per_week = 6

week, left = 1, hours_per_week
for name, chapters in parts:
    need = chapters * hours_per_chapter
    start = week
    while need > 0:
        used = min(need, left)
        need -= used
        left -= used
        if left == 0:
            week, left = week + 1, hours_per_week
    end = week if left < hours_per_week else week - 1
    print(f"weeks {start:2}-{end:2}  {name}")
print(f"about {sum(c for _, c in parts) * hours_per_chapter} hours in total")
''')

K.code('design', r'''
# A system design answer outline for "Design a RAG assistant for 50,000 support articles"
outline = {
    "1 Clarify": ["users and languages", "how often articles change", "who may see what", "latency and cost targets"],
    "2 Ingest": ["parse HTML and PDF", "heading aware chunks", "content hashes, deletes"],
    "3 Retrieve": ["pgvector HNSW plus full text", "RRF fusion", "cross encoder re-rank of 50"],
    "4 Answer": ["context budget and ordering", "citations checked", "I do not know path"],
    "5 Measure": ["golden set, recall@5, groundedness", "CI gate", "dashboards and alerts"],
    "6 Risks": ["permissions in the query", "prompt injection in articles", "stale content"],
}
for step, points in outline.items():
    print(step)
    for p in points:
        print("   -", p)
''')

GAP_TS = '''// Which skills from a job post are you missing, and where in this subject are they taught?
const taught: Record<string, string> = {
  embeddings: "Foundations", pgvector: "pgvector and vector databases", hnsw: "Inside vector search",
  "hybrid search": "Hybrid search and ranking", reranking: "Hybrid search and ranking",
  chunking: "Building RAG systems", evaluation: "Building RAG systems", monitoring: "Production and careers",
};

function gaps(jobPost: string[], mine: string[]): string[] {
  const have = new Set(mine.map(s => s.toLowerCase()));
  return jobPost
    .map(s => s.toLowerCase())
    .filter(s => !have.has(s))
    .map(s => `${s} -> ${taught[s] ?? "outside this subject"}`);
}

console.log(gaps(["Embeddings", "pgvector", "Hybrid search", "Evaluation", "Kubernetes"], ["embeddings", "pgvector"]));'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Jobs that use what you learned', f'''
<h3>The plumber and the pipes</h3>
<p>People need water, and so they need plumbers. Taps come into fashion and go out again, gold, matt black, with a sensor. The pipes behind the wall are always needed. Whoever understands the pipes has work, whatever the taps look like.</p>
<p>In the world of artificial intelligence the taps change every few months: a new model, a new name, a new application. What lies behind the wall remains. A company has knowledge in thousands of documents, and somebody has to make sure that the right piece reaches the right person or the right model at the right moment, up to date, permitted and verifiable. That is what you have learned in this subject.</p>
<h3>Where this work is done</h3>
<p>Search and retrieval are contained in more products than you can see from the outside. Assistants for customers are obvious. But a programming assistant that finds the matching files in a project does retrieval as well. So does a tool for lawyers that finds similar judgements, a shop that shows &ldquo;similar articles&rdquo;, a system in a hospital that brings the matching guidelines to a diagnosis, and a programme that discovers duplicate insurance claims.</p>
{wwh('RAG and vector search skills apply to AI engineering, search relevance, ML and data platform roles, and to solutions roles at database and AI companies.',
     'Companies need people who can make AI answers correct, current and safe, not only clever.',
     'Learn the core in this subject, build the capstone, publish results with numbers, and practise explaining trade offs.')}
{viz('rgcareer')}
<p>In the animation you choose a role and tick what you can already do. It shows for each skill in which part of this subject it is taught, and at the end how many are missing. Be honest when ticking. &ldquo;I have read about it&rdquo; is not the same as &ldquo;I have built it and measured it&rdquo;. Do it again after your project, and you will see what has changed.</p>
''', kw=['careers', 'AI engineer', 'search relevance engineer', 'ML engineer', 'jobs'])

K.lesson('roles', 'Roles and what they ask for', f'''
<h3>Five people around one table</h3>
<p>Imagine the team that builds the assistant for a large company.</p>
<p>The AI engineer builds the application. They connect the search, the model and the surface, write the instructions and take care of the citations. In the morning they read twenty conversations of the previous day, and in the afternoon they build an improvement.</p>
<p>The search relevance engineer is concerned with a single question: are the right things at the top. They look after the golden set, try out weights and re-rankers, and do not believe any improvement that has not been measured. This profession existed long before language models, in shops and in search engines.</p>
<p>The platform engineer makes sure that everything runs. How large is the index, does it fit into the memory, what happens if a server fails, what does it cost per month. They are the one who is called at night, and that is why they do everything so that nobody has to call.</p>
<p>The data engineer brings the documents in. They know that one department still uses a program from 2004 that exports only strange files. They build the pipes through which changes flow, and they notice when one is blocked.</p>
<p>The solutions engineer talks to customers. They must be able to understand technology and explain it in such a way that a head of department gets it. If you like explaining, this is a profession for which few people are truly good.</p>
{table(['Role', 'Day to day', 'Parts of this subject that matter most'], [
    ['AI or RAG engineer', 'Builds assistants and search features end to end', 'All, especially Building RAG systems'],
    ['Search relevance engineer', 'Tunes ranking, runs experiments, owns metrics', 'Foundations, Inside vector search, Hybrid search and ranking'],
    ['ML or platform engineer', 'Runs vector stores, pipelines, monitoring and cost', 'pgvector and vector databases, Production and careers'],
    ['Data engineer', 'Ingestion, sync and quality of the source data', 'Building RAG systems, freshness'],
    ['Solutions engineer', 'Helps customers design and adopt a product', 'The whole subject, plus clear explanations']])}
<p>In small companies one person does all of this. That is strenuous and an excellent school. In large ones you do one part and do it deeply.</p>
<h3>Reading job advertisements</h3>
<p>Advertisements are often wish lists. If it says fifteen requirements, hardly anyone fulfils all of them, and the company knows that. With about two thirds you should apply. Look at which terms are repeated in ten advertisements for the same role. These are the real requirements. What appears in only one is a wish.</p>
{ts('skill_gaps.ts', GAP_TS, {2: 'Where each skill is taught in this subject.', 10: 'Lower case both sides so Embeddings and embeddings match.', 13: 'Skills you lack, with the part to study.'})}
<p>The program compares the words of an advertisement with your own and says where you can learn what is missing. &ldquo;Hybrid search&rdquo; and &ldquo;Evaluation&rdquo; are missing in the example, and the parts are named. &ldquo;Kubernetes&rdquo; is not taught in this subject, and it says so. Make yourself such a list from ten real advertisements. It is the best curriculum you can get, since it was written by the people who will pay you.</p>
<p>The names of the professions change quickly. What is called AI engineer today may be called something else in three years. So search by activities and not only by titles.</p>
''', kw=['job roles', 'skills', 'job posts', 'skill gaps'])

K.lesson('sources', 'Keep learning', f'''
<h3>Drink from the spring</h3>
<p>The farther a piece of news has travelled, the more has been added to it. Somebody publishes a paper. Somebody else writes an article about it, a third makes a video about the article, and in the video the method is &ldquo;ten times better&rdquo;, although the paper said &ldquo;10 percent better in one of four tests&rdquo;. Go to the source whenever it matters.</p>
{stack([
    ['pgvector README', 'The reference for every pgvector feature and setting', 'Before tuning or upgrading'],
    ['Your vector database docs', 'Current APIs and limits', 'Before writing production code'],
    ['MTEB leaderboard and BEIR', 'How embedding and retrieval models compare', 'Choosing a model'],
    ['DeepLearning.AI RAG course', 'A guided five module course, also on Coursera', 'A structured second pass'],
    ['Papers', 'HNSW, BM25, HyDE, GraphRAG, Lost in the Middle', 'Understanding why methods work']])}
<p>The README of pgvector is surprisingly readable. In half an hour you have read everything about a tool with which you may work for years. Do the same with the documentation of the database that you use. Most of the questions that people ask in forums are answered there in the first ten pages.</p>
<p>Papers look frightening the first time. Do not read them from front to back. Read the summary, then the pictures, then the conclusion. If it is still interesting then, read how the experiment was set up. You can skip the formulas at first. The papers on HNSW and on Lost in the Middle are well suited as a beginning.</p>
<h3>A plan with your own hours</h3>
{run('plan')}
<p>This subject has 33 chapters. The program reckons with two hours for each, including the exercises, and with six hours per week. This comes to eleven weeks. Enter your own hours. The number is an estimate and not a promise. For some chapters you will need half an hour, for others three evenings.</p>
<p>Two hours three times a week bring more than one long Saturday. What you learned on Tuesday settles until Thursday, and on Thursday you notice what you had not understood after all. Explain each chapter to somebody in three sentences when you have finished it, even if it is only your cat. If you get stuck, you know where you have to look once more.</p>
''', kw=['learning resources', 'pgvector README', 'MTEB', 'BEIR', 'DeepLearning.AI', 'papers'])

K.lesson('jobtalk', 'Interviews', f'''
<h3>Three kinds of questions</h3>
<p>In interviews for these professions three things usually come up, and you can prepare for each of them.</p>
<p>The first are concepts. &ldquo;Explain to me how HNSW works.&rdquo; Here nobody wants to hear the paper recited. They want to know whether you have understood it. Begin with a picture, such as motorways and side streets, then say how it really works, then what it costs. If you finish with &ldquo;and I would not use it if there were only 10,000 vectors&rdquo;, then you have shown more than with any formula.</p>
<p>The second are designs. &ldquo;Design an assistant for 50,000 support articles.&rdquo; This question has no right solution. What is watched is how you think.</p>
{run('design')}
<p>The outline has six steps, and the first is the one that most people skip: ask. Who uses it? How often do the articles change? May everyone see everything? In an exam asking back looks like weakness. In this conversation it is the best thing you can do, because without the answers you would be building something at random. Then go through the steps and give a reason for every choice. Not &ldquo;I take pgvector&rdquo;, but &ldquo;I take pgvector, because the articles are already in PostgreSQL and 50,000 articles make perhaps 400,000 chunks. That fits easily into the memory.&rdquo;</p>
{steps('Answering a design question', ['<b>Clarify.</b> Users, documents, change rate, permissions, targets.', '<b>Sketch.</b> Ingest, retrieve, answer, measure, protect.', '<b>Choose.</b> Name tools and settings and say why, with the trade off.', '<b>Measure.</b> How you will know it works, and how you will know it broke.', '<b>Risks.</b> Permissions, injection, stale content, cost.'])}
<p>The third is your project. You will be asked: what was the most difficult part? What did not work? What would you do differently today? Prepare an honest story for each of these. &ldquo;At first the recall was 0.62. I looked at the failed questions and saw that most of them contained form numbers. With word search it rose to 0.84.&rdquo; This is a good story. It has a problem, an investigation, a measure and a number.</p>
{note('Say the numbers you would watch, such as recall@5, groundedness, no answer rate and p95. It shows you think like an owner.', 'tip')}
<h3>If you do not know something</h3>
<p>It will happen. Say so, and then think aloud: &ldquo;I have not worked with DiskANN. From the name I assume that it keeps the index on the disk. Then I would expect the number of accesses to be the problem.&rdquo; This is far better than a made-up answer. You have spent a whole subject teaching a machine to say &ldquo;I do not know&rdquo;. It suits people as well.</p>
<p>For practice there is a page with interview questions for this subject. Do not only read the answers. Cover them up, answer aloud, and then compare.</p>
<h3>A design question, answered aloud</h3>
<p>So that you can imagine how such a conversation goes, here is a short version. The task is: &ldquo;Design an assistant for our 50,000 support articles.&rdquo;</p>
<p>You begin by asking. &ldquo;Who asks, customers or your own staff?&rdquo; Customers. &ldquo;In how many languages?&rdquo; Three. &ldquo;How often do the articles change?&rdquo; About 200 per day. &ldquo;Are there articles that not everybody may see?&rdquo; Yes, some are only for business customers. &ldquo;How many questions per day do you expect?&rdquo; About 20,000. &ldquo;What is worse for you, no answer or a wrong one?&rdquo; A wrong one.</p>
<p>Now you calculate aloud. &ldquo;50,000 articles with about 8 pieces each make 400,000 pieces. With 1,024 numbers as halfvec that is about one gigabyte for the index. It fits on a single PostgreSQL server. 20,000 questions per day are on average one every four seconds, and even at the busiest time a few per second. So I do not need anything distributed.&rdquo;</p>
<p>Then you go through the chain. &ldquo;I read the articles in as they are saved, with a fingerprint and with a weekly complete comparison. I cut at headings and put the title in front. I search by meaning and by words, since customers type in error codes, and I filter by the type of customer in the query. I have the best 50 re-ranked and give 5 to the model. Because a wrong answer is worse than none for you, I set the limit high and prefer to pass the customer on to a person.&rdquo;</p>
<p>Then comes the part that many leave out. &ldquo;I would begin with 100 real questions from your tickets, in all three languages. I watch the recall at 5, the share without an answer and the time up to the first word. The greatest risk I see is articles that contradict each other, because 50,000 is a lot. I would therefore show the date with every source.&rdquo;</p>
<p>This takes about five minutes to say. It contains no secret knowledge. All of it was in this subject. What impresses people is that each decision has a reason that comes from one of their own answers.</p>
''', kw=['interviews', 'system design', 'RAG design question', 'portfolio walkthrough'])

K.lesson('revise', 'Revision: the whole subject on one page', f'''
<h3>Everything once more, as one story</h3>
<p>Before you use the table, read this short story once. If you can say more about each sentence, you have mastered the subject.</p>
<p>A company has documents. They are read in, cleaned and cut into pieces that each make sense on their own. An embedding model turns every piece into a vector, and pieces with a similar meaning lie close to each other. The vectors are in a database, and an index such as HNSW finds the nearest ones without looking at all of them. That makes it fast and a tiny bit inaccurate, and so the recall is measured.</p>
<p>A question arrives. If it refers to something said earlier, it is rewritten. It is searched for twice, by meaning and by words, and only among what the person asking may read. The two lists are joined by RRF. A re-ranker reads the best fifty carefully and puts them in order. The best five go into the prompt, without duplicates and within a budget. The language model answers only from them, names its sources, or says that it does not know. The sources are checked, and the answer appears while it is being written.</p>
<p>In the background, changes and deletions flow into the index. Every question leaves a trace. A few numbers are watched daily, bad cases go into the golden set, and every change has to pass through a gate before it goes live.</p>
{table(['Part', 'Key ideas'], [
    ['Foundations', 'RAG loop, keyword search and BM25, embeddings, cosine and dot product, your lab'],
    ['Inside vector search', 'Exact k nearest neighbours, IVF, HNSW, quantisation, recall benchmarks, filtering'],
    ['pgvector and vector databases', 'vector types, HNSW and IVFFlat indexes, a RAG app, Pinecone, choosing a database, scaling'],
    ['Hybrid search and ranking', 'Sparse vectors, hybrid search with RRF, re-ranking, query rewriting, retrieval metrics'],
    ['Building RAG systems', 'Ingestion, chunking, the full pipeline with citations, RAG evaluation, GraphRAG'],
    ['Production and careers', 'Freshness, speed and cost, security, monitoring, capstone, careers']])}
<p>Use the table backwards as well. If something is wrong at work, look for the symptom. Answers that are out of date: freshness. Product numbers are not found: hybrid search. The page was found, and the answer is still wrong: pipeline and evaluation. Suddenly slow: memory and indexes.</p>
''', kw=['revision', 'summary of subject'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>What comes afterwards</h3>
<p>You are at the end of a long subject. You know more about retrieval now than most people who are building an assistant at this moment. What is still missing is experience, and that comes only by doing.</p>
<p>So begin with the project from the last chapter, if you have not done it yet. Show it to somebody. Help a colleague or a club with a real collection of documents. Answer questions from others in a forum, because nothing shows your own gaps as clearly as somebody else&rsquo;s question.</p>
{ladder(
    '<p>Explain RAG, embeddings and keyword search.</p>',
    '<p>Build hybrid search with citations on pgvector.</p>',
    '<p>Ship the capstone with evaluation, freshness, security and monitoring.</p>',
    '<p>Lead retrieval design, mentor others, and publish measured studies.</p>')}
<p>A wrong belief to finish with: one must learn everything first before applying. Nobody knows everything in this field, and in a year there will be new things. The people who get on are those who have built something, measured it, and can say clearly what they found out.</p>
{grow('Finish the subject and the quizzes.', 'Ship the capstone publicly.', 'Lead a retrieval project at work or in open source.')}
<h3>Three months, in your calendar</h3>
<p>A plan without dates is a wish. Enter the weeks in your calendar today, and also the evening on which a friend plays the interviewer. If a week falls through, move everything by one, and do not give up the rest.</p>
{lab('Your next three months', 'Run the study plan program with your own hours per week. Put the dates in a calendar, book a mock interview with a friend for the last week, and practise the design outline out loud.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Retrieval is contained in very many products, and the skills behind it remain while the models change. The roles differ in their emphasis, but they all need the search, honest measuring and safe operation. Learn from primary sources and with a plan that fits your week. In an interview ask first, give reasons for every choice, name numbers, and say when you do not know something. And above all build something that can be shown.</p>
{recap([
    'RAG skills serve <b>AI engineers</b>, <b>search relevance engineers</b>, <b>ML and platform engineers</b> and more.',
    'Job posts repeat the core: embeddings, a vector store, hybrid search, chunking, evaluation and production basics.',
    'Learn from <b>primary sources</b>: pgvector README, database docs, papers, MTEB and BEIR.',
    'Interviews: concepts, system design, and your project with numbers.',
    'Use the one page revision table to find what to reread.'],
    '')}
{files('Two tasks: skill gaps against a job post, and weeks needed for a study plan.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which role tunes ranking and owns search metrics?', ['Designer', 'Search relevance engineer', 'Accountant', 'Recruiter'], 1, 'Relevance.', 'Experiments and metrics.')
K.quiz('e', 'The best proof of skill for a job is often', ['A long CV', 'A published project with measured results', 'A list of tools', 'A badge alone'], 1, 'Proof.', 'Capstone with numbers.')
K.quiz('e', 'Where do you check the current pgvector features?', ['Old blogs', 'The pgvector README', 'Social media', 'Guessing'], 1, 'Primary source.', 'It changes with releases.')
K.quiz('e', 'MTEB is', ['A database', 'A leaderboard comparing embedding models', 'A chunker', 'A cloud'], 1, 'Benchmarks.', 'Retrieval tasks report nDCG@10.')
K.quiz('m', 'A good first step in a RAG system design interview is', ['Name a database', 'Clarify users, documents, change rate, permissions and targets', 'Write code', 'Pick a model'], 1, 'Clarify.', 'Then sketch.')
K.quiz('m', 'Why mention metrics in a design answer?', ['To sound clever', 'It shows how you would know the system works and when it breaks', 'Required', 'Length'], 1, 'Ownership.', 'Recall, groundedness, p95.')
K.quiz('m', 'An ML or platform engineer on a RAG team mostly owns', ['Logos', 'Vector stores, pipelines, monitoring and cost', 'Sales', 'Prompts only'], 1, 'Operations.', 'Production part.')
K.quiz('m', 'The DeepLearning.AI RAG course has how many modules?', ['2', '5', '10', '20'], 1, 'Course page.', 'Also on Coursera.')
K.quiz('h', 'Why are no salary figures in this chapter?', ['Secret', 'They change fast and differ by city and company, so they would mislead', 'Not allowed', 'No one knows'], 1, 'Accuracy.', 'Check current local sources.')
K.quiz('h', 'A job post asks for Kubernetes, which this subject does not cover. Best response?', ['Ignore it', 'Note it as a gap and learn it separately, while showing strength in the retrieval core', 'Lie', 'Give up'], 1, 'Gaps.', 'Plan to learn it.')
K.quiz('x', 'Interview: what makes a RAG system production ready?', ['A big model', 'Fresh and permission filtered retrieval, cited and grounded answers, a golden set in CI, cost and latency budgets, and monitoring with alerts', 'A nice UI', 'Many documents'], 1, 'All of production.', 'Freshness to monitoring.')

K.calc('e', '33 chapters, 2 hours each. Hours?', '66', 'Multiply.', ['33 &times; 2.', 'A guide.', eq('66 hours')], check=66)
K.calc('e', '66 hours at 6 hours a week. Weeks?', '11', 'Divide.', ['66 / 6.', 'Exact.', eq('11 weeks')], check=11)
K.calc('m', 'Job post lists 8 skills, you have 5. Percent covered, 1 decimal?', '62.5', 'Share.', ['5 / 8.', 'Times 100.', eq('62.5%')], check=62.5)
K.calc('m', '66 hours at 4 hours a week. Weeks, rounded up?', '17', 'Divide and round up.', ['66 / 4 = 16.5.', 'Round up.', eq('17 weeks')], check=17)
K.calc('h', 'Capstone: 5 milestones of 8 hours plus 6 hours for the README and demo. Hours?', '46', 'Add.', ['5 &times; 8 = 40.', 'Plus 6.', eq('46 hours')], check=46)
K.calc('h', 'Practise 2 design questions a week for 6 weeks, 45 minutes each. Hours?', '9', 'Count then convert.', ['12 questions.', '12 &times; 0.75.', eq('9 hours')], check=9)

K.assign('gaps', 'e', 'Skill gaps',
         '<p>Write <code>gaps(job, mine)</code> that returns, in the order of <code>job</code>, the skills from the job list that are not in <code>mine</code>, comparing in lower case.</p>',
         '''
def gaps(job, mine):
    # your code here
    pass
''', [('gaps(["Embeddings", "pgvector", "Evaluation"], ["pgvector"])', ['Embeddings', 'Evaluation']), ('gaps(["A"], ["a"])', []), ('gaps([], ["x"])', [])],
         '''
def gaps(job, mine):
    have = {m.lower() for m in mine}
    return [s for s in job if s.lower() not in have]
''', 'Build a lower case set of your skills, then filter the job list.', '<p>Run it against three real job posts.</p>')
K.assign('weeks', 'm', 'Weeks for a study plan',
         '<p>Write <code>weeks_needed(chapters, hours_each, per_week)</code> that returns the whole number of weeks needed, rounding up.</p>',
         '''
import math

def weeks_needed(chapters, hours_each, per_week):
    # your code here
    pass
''', [('weeks_needed(33, 2, 6)', 11), ('weeks_needed(33, 2, 4)', 17), ('weeks_needed(1, 1, 10)', 1)],
         '''
import math

def weeks_needed(chapters, hours_each, per_week):
    return math.ceil(chapters * hours_each / per_week)
''', 'Total hours divided by hours a week, rounded up.', '<p>Plan, then put the dates in a calendar.</p>')

K.must('Roles', 'AI engineer, search relevance engineer, ML or platform engineer, data engineer, solutions engineer.')
K.must('Core asks', 'Embeddings, a vector store, hybrid search, chunking, evaluation, and production basics.')
K.must('Sources', 'pgvector README, your database docs, papers, MTEB and BEIR. DeepLearning.AI RAG course for a guided pass.')
K.must('Interviews', 'Concepts in plain words, a clarify first design outline, and your capstone with numbers.')
K.must('Proof', 'A public project with a results table beats a list of tools.')

T = K.topic(
    slug='rg-careers', topic='rg-careers', step=(2, 'Watch, build and grow', 'rg-r2', 'Monitor a live system, build a capstone project and plan your career.', 'Production and careers'),
    title='Careers and revision', short='Careers', badge='2.3', minutes=35,
    lead='Where RAG and vector search skills take you: the roles, what job posts ask for, how to keep learning from primary sources, how to answer a RAG system design question, and the whole subject on one revision page.',
    desc='careers, AI engineer, search relevance engineer, ML engineer, platform engineer, job skills, system design interview, learning resources, MTEB, BEIR, DeepLearning.AI, revision',
    summary='Roles, skills, learning sources, interviews and a one page revision.',
    keywords=['careers', 'AI engineer', 'interviews', 'system design', 'revision'],
    recap='<p>Learn the core, prove it with a measured project, and keep learning from primary sources.</p>',
    added='2026-12-07')
