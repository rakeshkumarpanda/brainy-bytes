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
{talk('Search and retrieval sit under a large share of today’s AI products, from support bots to coding assistants to internal knowledge tools. The people who build them have many job titles. An AI engineer wires models, retrieval and tools into products. A search relevance engineer tunes ranking and measures it. An ML or platform engineer runs the databases, pipelines and monitoring. Every one of these roles values the same core: knowing how retrieval works, measuring it honestly, and shipping it safely. The animation maps the core skills for three roles to the parts of this subject.')}
{wwh('RAG and vector search skills apply to AI engineering, search relevance, ML and data platform roles, and to solutions roles at database and AI companies.',
     'Companies need people who can make AI answers correct, current and safe, not only clever.',
     'Learn the core in this subject, build the capstone, publish results with numbers, and practise explaining trade offs.')}
{viz('rgcareer')}
''', kw=['careers', 'AI engineer', 'search relevance engineer', 'ML engineer', 'jobs'])

K.lesson('roles', 'Roles and what they ask for', f'''
{talk('Job posts change words often, but the asks repeat. Embeddings and similarity. A vector store, very often PostgreSQL with pgvector or a managed service. Hybrid search and re-ranking. Chunking and ingestion of messy documents. Evaluation with golden sets. And production basics: freshness, latency, cost, permissions and monitoring. Read a few posts for the role you want, list the skills, and compare with your own list. The program in the TypeScript box does exactly that against this subject.')}
{table(['Role', 'Day to day', 'Parts of this subject that matter most'], [
    ['AI or RAG engineer', 'Builds assistants and search features end to end', 'All, especially Building RAG systems'],
    ['Search relevance engineer', 'Tunes ranking, runs experiments, owns metrics', 'Foundations, Inside vector search, Hybrid search and ranking'],
    ['ML or platform engineer', 'Runs vector stores, pipelines, monitoring and cost', 'pgvector and vector databases, Production and careers'],
    ['Data engineer', 'Ingestion, sync and quality of the source data', 'Building RAG systems, freshness'],
    ['Solutions engineer', 'Helps customers design and adopt a product', 'The whole subject, plus clear explanations']])}
{ts('skill_gaps.ts', GAP_TS, {2: 'Where each skill is taught in this subject.', 10: 'Lower case both sides so Embeddings and embeddings match.', 13: 'Skills you lack, with the part to study.'})}
''', kw=['job roles', 'skills', 'job posts', 'skill gaps'])

K.lesson('sources', 'Keep learning', f'''
{talk('This field moves quickly, so learn from primary sources. Read the pgvector README when a release comes out, the documentation of the vector database you use, and the papers behind the methods, such as HNSW, BM25, ColBERT style late interaction, HyDE and GraphRAG. Benchmarks such as BEIR and the MTEB leaderboard show how retrieval models compare. For a guided course, DeepLearning.AI offers Retrieval Augmented Generation, taught by Zain Hasan in five modules and also available on Coursera. Most of all, keep building and measuring.')}
{run('plan')}
{stack([
    ['pgvector README', 'The reference for every pgvector feature and setting', 'Before tuning or upgrading'],
    ['Your vector database docs', 'Current APIs and limits', 'Before writing production code'],
    ['MTEB leaderboard and BEIR', 'How embedding and retrieval models compare', 'Choosing a model'],
    ['DeepLearning.AI RAG course', 'A guided five module course, also on Coursera', 'A structured second pass'],
    ['Papers', 'HNSW, BM25, HyDE, GraphRAG, Lost in the Middle', 'Understanding why methods work']])}
''', kw=['learning resources', 'pgvector README', 'MTEB', 'BEIR', 'DeepLearning.AI', 'papers'])

K.lesson('jobtalk', 'Interviews', f'''
{talk('Interviews for these roles mix three things. Concepts: explain HNSW, hybrid search, nDCG or chunking trade offs in plain words. System design: design a RAG assistant for a given company, out loud, from clarifying questions to monitoring. And your project: walk through your capstone with numbers. The interview questions page for this subject has practice questions with answers. The outline below is a solid skeleton for any RAG design question.')}
{run('design')}
{steps('Answering a design question', ['<b>Clarify.</b> Users, documents, change rate, permissions, targets.', '<b>Sketch.</b> Ingest, retrieve, answer, measure, protect.', '<b>Choose.</b> Name tools and settings and say why, with the trade off.', '<b>Measure.</b> How you will know it works, and how you will know it broke.', '<b>Risks.</b> Permissions, injection, stale content, cost.'])}
{note('Say the numbers you would watch, such as recall@5, groundedness, no answer rate and p95. It shows you think like an owner.', 'tip')}
''', kw=['interviews', 'system design', 'RAG design question', 'portfolio walkthrough'])

K.lesson('revise', 'Revision: the whole subject on one page', f'''
{talk('Here is everything in one table. Use it to revise before an interview, or to find the chapter to reread when something at work does not behave.')}
{table(['Part', 'Key ideas'], [
    ['Foundations', 'RAG loop, keyword search and BM25, embeddings, cosine and dot product, your lab'],
    ['Inside vector search', 'Exact k nearest neighbours, IVF, HNSW, quantisation, recall benchmarks, filtering'],
    ['pgvector and vector databases', 'vector types, HNSW and IVFFlat indexes, a RAG app, Pinecone, choosing a database, scaling'],
    ['Hybrid search and ranking', 'Sparse vectors, hybrid search with RRF, re-ranking, query rewriting, retrieval metrics'],
    ['Building RAG systems', 'Ingestion, chunking, the full pipeline with citations, RAG evaluation, GraphRAG'],
    ['Production and careers', 'Freshness, speed and cost, security, monitoring, capstone, careers']])}
''', kw=['revision', 'summary of subject'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners finish the Foundations and can explain RAG. Intermediate learners build a hybrid search app with citations. Professionals ship the capstone with a CI gate and monitoring. Experts lead retrieval design for a product and teach others.')}
{ladder(
    '<p>Explain RAG, embeddings and keyword search.</p>',
    '<p>Build hybrid search with citations on pgvector.</p>',
    '<p>Ship the capstone with evaluation, freshness, security and monitoring.</p>',
    '<p>Lead retrieval design, mentor others, and publish measured studies.</p>')}
{grow('Finish the subject and the quizzes.', 'Ship the capstone publicly.', 'Lead a retrieval project at work or in open source.')}
{lab('Your next three months', 'Run the study plan program with your own hours per week. Put the dates in a calendar, book a mock interview with a friend for the last week, and practise the design outline out loud.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
