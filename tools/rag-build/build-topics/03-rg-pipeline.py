# Building RAG systems 2.1: the full pipeline. Checked against Liu et al. 2023 (Lost in the Middle: How Language Models Use Long
# Contexts, arXiv 2307.03172, TACL 2024: accuracy is highest when the relevant passage is at the start or end of the
# context), the Ollama API docs (chat with stream=True, format with a JSON schema), the PostgreSQL docs for window
# functions (row_number is computed after WHERE), and the earlier chapters of this subject for retrieval and re-ranking.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-pipeline')
K = Kit()

K.code('assemble', r'''
# Context assembly: remove duplicates, keep within a token budget, put the best passages at the edges
hits = [  # (score, source, text) after hybrid search and re-ranking, best first
    (0.92, "refunds.md#2", "Refunds for the XJ-4471 are paid within 7 days of the return."),
    (0.88, "refunds.md#3", "Money goes back to the card you paid with."),
    (0.88, "faq.md#9",     "Money goes back to the card you paid with."),
    (0.61, "returns.md#1", "Returns need the original box and receipt."),
    (0.40, "battery.md#1", "The XJ-4471 battery lasts about two days."),
]
BUDGET = 30          # tokens allowed for sources in this tiny example
MIN_SCORE = 0.5

def tokens(text):
    return len(text.split())                 # a rough count, real code uses the model tokenizer

seen, picked, used = set(), [], 0
for score, src, text in hits:
    if score < MIN_SCORE or text in seen:
        continue
    if used + tokens(text) > BUDGET:
        break
    seen.add(text)
    picked.append((src, text))
    used += tokens(text)

# best first and second best last: models read the start and end of a prompt most reliably
order = picked[0::2] + picked[1::2][::-1]
for n, (src, text) in enumerate(order, start=1):
    print(f"[{n}] ({src}) {text}")
print("tokens used:", used)
''')

K.code('pipeline', r'''
# The whole pipeline as small steps. Each function stands in for a chapter of this course.
DOCS = {
    "refunds.md": "Refunds for the XJ-4471 are paid within 7 days of the return.",
    "card.md": "Money goes back to the card you paid with.",
    "battery.md": "The XJ-4471 battery lasts about two days.",
}
STOP = {"the", "a", "for", "of", "to", "how", "long", "does", "do", "is", "an", "it", "with", "you", "are"}

def words(s):
    return {w.strip(".,?").lower() for w in s.split()} - STOP

def condense(question, history):             # query rewriting chapter
    product = "XJ-4471" if any("XJ-4471" in h for h in history) else None
    return question.rstrip("?") + f" for the {product}?" if product and product not in question else question

def retrieve(q, k=3):                        # hybrid and re-ranking chapters
    scored = [(len(words(q) & words(t)), src) for src, t in DOCS.items()]
    return [src for s, src in sorted(scored, reverse=True) if s > 0][:k]

def build_prompt(q, sources):
    lines = [f"[{n}] {DOCS[s]}" for n, s in enumerate(sources, start=1)]
    return ("Answer only from the sources and cite them like [1]. "
            "If they do not contain the answer, say you do not know.\n" + "\n".join(lines) + f"\nQuestion: {q}")

def generate(prompt, sources):               # a real app calls a language model here
    return "Refunds are paid within 7 days [1]." if sources else "I do not know."

def check(answer, sources):
    cited = {int(c) for c in __import__("re").findall(r"\[(\d+)\]", answer)}
    return all(1 <= c <= len(sources) for c in cited)

history = ["I bought an XJ-4471."]
q = condense("How long does it take to get a refund?", history)
src = retrieve(q)
prompt = build_prompt(q, src)
answer = generate(prompt, src)
print("standalone:", q)
print("sources:   ", src)
print(prompt)
print("answer:    ", answer, "| citations ok:", check(answer, src))
''')

CITE_TS = '''// Turn [n] markers in an answer into links, and flag any number that has no source
type Source = { n: number; title: string; url: string };

function linkCitations(answer: string, sources: Source[]): { html: string; bad: number[] } {
  const byN = new Map(sources.map(s => [s.n, s]));
  const bad: number[] = [];
  const html = answer.replace(/\\[(\\d+)\\]/g, (m, d) => {
    const s = byN.get(Number(d));
    if (!s) { bad.push(Number(d)); return m; }
    return `<a href="${s.url}" title="${s.title}">[${d}]</a>`;
  });
  return { html, bad };
}

const sources = [{ n: 1, title: "Refund policy", url: "/help/refunds#2" }];
console.log(linkCitations("Refunds take 7 days [1].", sources));
console.log(linkCitations("You also get a gift [2].", sources).bad);'''

STREAM_PY = '''# uv add ollama      ollama pull llama3.2
import ollama

def answer(question, sources):
    numbered = "\\n".join(f"[{n}] {s}" for n, s in enumerate(sources, start=1))
    prompt = ("Answer only from the sources and cite them like [1]. "
              "If they do not answer the question, say you do not know.\\n"
              f"{numbered}\\nQuestion: {question}")
    stream = ollama.chat(model="llama3.2", messages=[{"role": "user", "content": prompt}], stream=True)
    for part in stream:                       # words appear as soon as they are generated
        print(part["message"]["content"], end="", flush=True)

answer("How long does a refund take?", ["Refunds for the XJ-4471 are paid within 7 days."])'''

KB = '''
CREATE TABLE kb (id int PRIMARY KEY, source text, body text, embedding vector(3));
INSERT INTO kb VALUES
 (1, 'refunds.md', 'Refunds for the XJ-4471 are paid within 7 days.', '[0.9,0.1,0.0]'),
 (2, 'refunds.md', 'Money goes back to the card you paid with.', '[0.7,0.3,0.1]'),
 (3, 'battery.md', 'The XJ-4471 battery lasts about two days.', '[0.0,0.2,0.9]'),
 (4, 'delivery.md', 'Delivery takes 2 to 5 days.', '[0.3,0.9,0.1]');
'''

NUMBERED = '''SELECT row_number() OVER (ORDER BY dist) AS n, source, body, round(dist::numeric, 3) AS dist
FROM (
  SELECT source, body, embedding <=> '[0.85,0.2,0.05]' AS dist
  FROM kb
  ORDER BY dist
  LIMIT 3
) top
WHERE dist < 0.2
ORDER BY n;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Putting every piece together', f'''
<h3>The relay race</h3>
<p>In a relay race four runners hand over a baton. Each one of them can be excellent. If the baton is dropped at the handover, the race is lost. Coaches therefore practise the handovers more than the running itself.</p>
<p>You have now got to know all the runners. Documents are cleaned and cut. Questions are rewritten. Two searches bring candidates, a careful model sorts them. What is still missing is the race: all of it one after the other, for every question, in one or two seconds. This chain is called a pipeline.</p>
<p>Most of the errors in a finished system do not arise within one step. They arise in between. The search returns ten texts, but the next step expects only the text and loses the source. The re-ranking works with the original question, while the search used the rewritten one. The prompt is cut off because the texts are too long, and exactly the best one was at the end. Each part has passed its test, and still the answer is wrong.</p>
{wwh('The RAG pipeline is the full chain from user question to cited answer: rewrite, retrieve, re-rank, assemble context, generate, verify and display.',
     'Each part works in isolation, but the answer is only as good as the weakest link, and the joins between parts are where many bugs live.',
     'Keep each stage a small function with logged inputs and outputs, set a relevance floor and a token budget, ask for citations, and verify them before display.')}
<h3>One question from beginning to end</h3>
{viz('rgpipeline')}
<p>The animation follows the question about the refund for the XJ-4471. Five pages are compared, and two have enough in common to go on. They receive numbers. The language model is told to answer only from them, to state the number, and to say so if it finds nothing. It answers &ldquo;Refunds are paid within 7 days of the return [1]&rdquo;. In the last step the program checks whether there is a source with the number 1.</p>
<p>Now use the second suggestion, a question that none of the pages can answer. Follow what happens then. No page reaches the required value, the prompt contains no source, and the answer is that the system does not know. This is the most important test for any RAG system. A system that never says &ldquo;I do not know&rdquo; cannot be trusted when it does say something.</p>
<h3>Seven stations</h3>
<p>Remember the order, because the following lessons refer to it. Rewrite makes the question clear. Retrieve fetches candidates. Re-rank puts them in order. Assemble chooses what goes into the prompt. Generate lets the model write. Verify checks the citations. Display shows the answer with links.</p>
<p>The first three were subjects of the previous chapters. We now take a closer look at the other four.</p>
{see('rag', 'rg-pgapp', 'pgvector and vector databases 1.3: a RAG app', 'The database side of the same pipeline in Python and TypeScript.')}
''', kw=['RAG pipeline', 'end to end', 'architecture', 'orchestration'])

K.lesson('assemble', 'Choosing what goes into the prompt', f'''
<h3>Packing a rucksack</h3>
<p>You are packing for a hike. The rucksack is small. You do not simply put in the things that are lying at the top. You ask of each thing whether you really need it. You do not take two rain jackets. And you pack it so that you can reach the most important things quickly.</p>
<p>The prompt is the rucksack. The step in which you decide what goes in is called context assembly. There are four rules.</p>
<p>The first rule: leave out what does not fit well enough. The search always returns something, even for a completely foreign question. Therefore set a lower limit. What is below it does not go in, even if the rucksack is then half empty. An unsuitable text is worse than none, because the model tries to make something out of it.</p>
<p>The second: nothing twice. In companies the same paragraph is often in the handbook, in the FAQ and in an e-mail. Three times the same text brings nothing new and takes away space from others.</p>
<p>The third: observe a budget. The model has a limit for how much it can read, and each token costs money. You also have to leave room for the instructions, the conversation so far and the answer. So decide in advance: 3,000 tokens for sources, for example, and no more.</p>
<p>The fourth is about the order, and it surprises most people.</p>
<h3>Lost in the middle</h3>
<p>If somebody reads you a list of twenty names, which ones will you remember? Probably the first and the last. Something similar was observed with language models. In 2023 Nelson Liu and others placed the text with the right answer at different positions of a long prompt. If it was at the very beginning or at the very end, the models used it well. In the middle they overlooked it noticeably more often. The paper is called &ldquo;Lost in the Middle&rdquo;.</p>
<p>Newer models have become better at this. Still, it costs nothing to put the best text at the beginning and the second best at the end, with the weaker ones in between.</p>
{run('assemble')}
<p>Follow all four rules in the output. The battery page has 0.40 and is below the limit of 0.5, so it is gone. The page about the card was there twice, once from refunds.md and once from faq.md, and only one was taken. Three texts with 28 tokens fit into the budget of 30. And the order is: the best at the front, the second best at the end, and the third, &ldquo;original box&rdquo;, in the middle.</p>
{pg('Numbered sources with a relevance floor', NUMBERED, {1: 'row_number gives the [n] each source will have in the prompt.', 3: 'Cosine distance to the question vector.', 6: 'Take the three nearest first.', 8: 'Then drop anything too far away. row_number runs after this filter, so numbering stays 1, 2, 3.'}, setup_sql=KB)}
<p>You can do part of this already in the database. The query fetches the three nearest, throws out those with a distance of 0.2 or more and numbers the rest. In the output only two are left. The number <code>n</code> is later the one that the model writes in square brackets. It is important that the numbering comes only after the throwing out. Otherwise there would be sources 1 and 3, and a 2 would be missing.</p>
{pglab('Only close enough passages', 'Return <b>id</b> and <b>source</b> of every row in <code>kb</code> whose cosine distance (<code>&lt;=&gt;</code>) to <code>[0.1,0.2,0.95]</code> is below 0.1, nearest first.',
       "SELECT id, source\nFROM kb\nORDER BY embedding <=> '[0.1,0.2,0.95]'\nLIMIT 3;",
       "SELECT id, source\nFROM kb\nWHERE embedding <=> '[0.1,0.2,0.95]' < 0.1\nORDER BY embedding <=> '[0.1,0.2,0.95]';",
       setup_sql=KB, hint='Put the same distance expression in WHERE with &lt; 0.1 and in ORDER BY.')}
<h3>Where should the limit be</h3>
{note('Pick the relevance floor from data. Look at the scores of right and wrong passages on your golden set and choose a value that separates them.', 'tip')}
<p>In concrete terms: take 50 questions with known answers, note the value of the right text for each, and also the value of the best text for 50 questions that have no answer. Draw both groups on a line. Between them there is an area where they overlap a little. Put the limit there. If you place it higher, the system will say &ldquo;I do not know&rdquo; more often. If you place it lower, it will invent more often. Which of the two is worse depends on what you are building. For medicine the first is right, for film recommendations perhaps the second.</p>
<h3>When the sources contradict each other</h3>
<p>The search has worked well and delivered two suitable texts. The first says: &ldquo;Refunds are paid within 7 days.&rdquo; The second says: &ldquo;Refunds are paid within 14 days.&rdquo; Both have a high value. What should the model do now?</p>
<p>If you do not tell it, it will choose one, usually the one that is first, and will write it down with complete confidence. The user will never learn that there was a second statement. This is one of the most unpleasant errors, because the answer has a source and looks perfectly correct.</p>
<p>The contradiction usually has a simple reason. One text is older. Or one applies to India and the other to Germany. Or one is about phones and the other about gift cards. The information needed for this is not in the sentence itself but around it. So give the model more than just the bare text. Write the title, the date and the area of validity in front of every source: &ldquo;[1] Refund policy, India, as of March 2026&rdquo;. Now it has something by which it can decide.</p>
<p>After that add a fourth rule to the three rules in the instruction: &ldquo;If the sources contradict each other, prefer the most recent one and mention the difference.&rdquo; The answer could then be: &ldquo;Refunds are paid within 7 days [1]. An older page still says 14 days [2].&rdquo; This is honest, and it has another advantage. Someone reads it and removes the old page.</p>
<p>Such cases are worth collecting. If your log shows that two documents are often found together and contradict each other, then it is not your program that is broken but the documentation. The people responsible for it are usually grateful for the hint, since nobody can keep a thousand pages in their head.</p>
''', kw=['context assembly', 'token budget', 'deduplication', 'relevance threshold', 'lost in the middle', 'ordering'])

K.lesson('generate', 'Prompting, citations and saying no', f'''
<h3>Three sentences that carry the whole thing</h3>
<p>The instruction to the language model can be short. Three rules must be in it.</p>
<p>Answer only from the sources. Without this sentence the model mixes what it has read with what it once learned. The latter may be outdated or concern a completely different company.</p>
<p>State the source after every statement, like [1]. This forces the model to stay close to the text, and it gives the reader the possibility to check.</p>
<p>If the sources do not contain the answer, say that you do not know. Models are trained to be helpful, and an &ldquo;I do not know&rdquo; does not come by itself. You have to permit it expressly.</p>
{run('pipeline')}
<p>In this program all the stations are small functions, and each one takes over the task of a whole chapter. &ldquo;How long does it take to get a refund?&rdquo; becomes a question with the product name. The search finds two pages. The prompt contains both with numbers. The answer cites [1], and the check confirms that there is such a source.</p>
<p>You may be wondering about the second source, the battery. It got in because it also contains XJ-4471. This happens often: a rare word matches, but the subject does not. A re-ranker would have removed it, and so would a limit. In this example the model ignored it.</p>
<h3>Checking the citations</h3>
{ts('citations.ts', CITE_TS, {7: 'Find every [n] in the answer.', 9: 'A number with no source is recorded as bad.', 10: 'A good citation becomes a link to the source page.'})}
<p>The function looks for every number in square brackets and turns it into a link. If there is no source with this number, it is noted in the list <code>bad</code>. In the second example the model claims &ldquo;You also get a gift [2]&rdquo;, although there is only one source. Such an invented number is a strong warning sign. The sentence in front of it is probably invented as well.</p>
<p>What should you do with it? The careful solution: do not show the sentence, or ask the model once more with the note that source 2 does not exist. The weak solution would be to just remove the number and leave the sentence standing. Then the reader has a false statement without a warning.</p>
<p>A correct number does not yet prove that the statement is right. It only says that the source exists. Whether it really says that is examined by the next chapter.</p>
<h3>Show the answer while it is being written</h3>
{show('stream_answer.py', STREAM_PY, {6: 'The three rules: only the sources, cite, and admit when you do not know.', 9: 'stream=True returns pieces as they are generated.', 10: 'Print each piece straight away so the user sees progress.'}, 'python')}
<p>With <code>stream=True</code> the model does not return the whole text at the end but every piece as soon as it is ready. For the person in front of the screen this is a great difference. Two seconds of an empty page feel long. Two seconds during which text appears feel like a conversation.</p>
<p>There is a contradiction here with the previous section. If you show the text while it is being written, how can you check the citations beforehand? You can check them on the fly: hold back the text from an opening bracket until the closing one has come, check the number, and only then show it. For very sensitive applications do without streaming and check the whole answer first.</p>
{see('genai', 'ga-rag', 'Generative AI: the RAG prompt', 'More on grounding prompts and when to choose RAG over long context or fine tuning.')}
<h3>Half an answer</h3>
<p>Between &ldquo;I know it&rdquo; and &ldquo;I do not know it&rdquo; there is a third case, and it is more frequent than one thinks. The customer asks: &ldquo;How long does a refund take, and do I have to pay for the return?&rdquo; In the sources there is only something about the duration. About the cost there is nothing.</p>
<p>A system without preparation reacts in one of two bad ways. Either it says that it does not know, although it could have answered half of the question. Or it answers the first part correctly and invents the second, because a complete answer looks nicer.</p>
<p>The good answer is: &ldquo;Refunds are paid within 7 days [1]. I found nothing about the cost of the return. Our service team can tell you that.&rdquo; To get this, you have to say it in the instruction: &ldquo;If only a part of the question can be answered, answer this part and say clearly which part is missing.&rdquo;</p>
<p>Test this with questions of your own. Take ten questions from your golden set and attach a second one to each, which your documents do not answer. Read the ten answers. You will find out quickly whether your model admits the gap or fills it.</p>
<p>The third case has something to do with the tone as well. &ldquo;I do not know&rdquo; as a bare sentence is a closed door. A good assistant says what it has found that is related, and where one can ask further. A person who has been sent on in a friendly way will come back. A person who has only been turned away will not.</p>
''', kw=['RAG prompt', 'citations', 'grounding', 'refusal', 'I do not know', 'streaming', 'Ollama'])

K.lesson('ops', 'Logging every stage', f'''
<h3>The flight recorder</h3>
<p>Every aircraft has a device that records everything: speed, height, every movement of the controls. Nobody looks at it as long as everything goes well. After an accident it is the first thing that is looked for, because without it one could only guess.</p>
<p>Your pipeline needs such a recorder. For every question write down what each station received and what it passed on.</p>
{table(['Stage', 'Log this', 'A failure looks like'], [
    ['Rewrite', 'Original and standalone question', 'A product code changed or dropped'],
    ['Retrieve', 'Ids and scores from keyword and vector search', 'The right page is not in either list'],
    ['Re-rank', 'Ids and new scores', 'The right page found, then pushed out'],
    ['Assemble', 'Ids that made it into the prompt, tokens used', 'Budget spent on duplicates'],
    ['Generate', 'Prompt, answer, model, time', 'Answer ignores or contradicts the sources'],
    ['Verify', 'Citation check result', 'A citation number with no source']])}
<h3>An investigation, step by step</h3>
<p>A customer writes: &ldquo;I asked how long the refund for my XJ-4471 takes, and your assistant said 14 days. It is 7.&rdquo;</p>
<p>Without a log you try the question yourself, get &ldquo;7 days&rdquo;, shrug your shoulders and close the ticket. With a log you open the record of that question and go through it from the top.</p>
<p>The rewritten question: &ldquo;How long does a refund take for the XJ-5000?&rdquo; Here it already is. The customer had mentioned another phone earlier in the conversation, and the rewriting chose the wrong one. Everything after that was correct. The search found the page of the XJ-5000, and there it really does say 14 days.</p>
<p>If the rewritten question had been right, you would have looked at the search results. Is the right page among the fifty candidates? If not, the search is at fault. If it is, but no longer after the re-ranking, then that one is at fault. If it was in the prompt, and the model still wrote 14, then it is the model or the instruction. In every case you know after two minutes which part you have to work on. And the question goes into your golden set, so that this error never comes back unnoticed.</p>
<h3>Every step on its own</h3>
<p>For such an investigation to be possible, the steps have to be separate functions, with a clear input and a clear output. A single long function that does everything cannot be examined. As a rule: you should be able to call each step on its own with stored data from the log. Then you can try out whether a new re-ranker would have solved yesterday&rsquo;s case, without a single user noticing.</p>
{note('Logs contain user questions and document text. Treat them with the same access rules as the documents themselves.', 'warn')}
<p>Also think of what happens when a step fails. If the re-ranker does not answer, take the order of the first search. If the rewriting fails, take the original question. If the language model does not answer, show the pages found with the note that no summary is possible at the moment. A slightly poorer answer is almost always better than an error page.</p>
''', kw=['logging', 'tracing', 'debugging', 'latency per stage'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Building it, then understanding it</h3>
<p>The first version is written in an afternoon: search, paste, ask. It already amazes people. The second takes weeks and looks almost the same from the outside. But it says &ldquo;I do not know&rdquo; at the right moment, it cites correctly, and if something goes wrong, somebody finds out why.</p>
<p>Then comes the temptation to have the system decide everything itself. If the first search brings nothing, let it try another. If the question is unclear, let it ask. This is a good direction, and it is called agentic RAG. But build it only when the simple chain works and is measured. An agent on a bad search only makes bad searches more often.</p>
{ladder(
    '<p>Search, paste, ask.</p>',
    '<p>Rewrite, hybrid search, re-rank, cite.</p>',
    '<p>Floors, budgets, ordering, verification, streaming and stage logs.</p>',
    '<p>Adaptive pipelines that search again, ask for clarification or hand over to a person.</p>')}
<p>A wrong belief that many people have at the beginning: the language model is the most important part. Try it out. Give a small model the right three paragraphs and a large one the wrong ones. The small one wins every time. The chain in front of the model decides about most of the quality.</p>
{grow('Explain the stages of a RAG pipeline.', 'Build the full pipeline on your lab data.', 'Design a pipeline with logging and fallbacks for a product.')}
<h3>Your own ask()</h3>
<p>In the lab you put together what you have written in the past chapters. Do include the two questions without an answer. How your system behaves there tells you more than the other eight.</p>
{lab('Wire it all together', 'Combine your code from the pgvector app, hybrid search, re-ranking and query rewriting chapters into one ask() function. Log each stage to a JSON line per question. Ask 10 questions, including 2 the documents cannot answer, and read the logs.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>A RAG pipeline is a chain: rewrite, retrieve, re-rank, assemble, generate, verify, display. Most errors happen at the handovers. When assembling, leave out weak and duplicate texts, keep to a budget, and put the best ones at the beginning and at the end. The instruction demands answers from the sources, citations and an honest &ldquo;I do not know&rdquo;. Citations are checked before they are shown. A log of every step turns guessing into finding.</p>
{recap([
    'The pipeline: <b>rewrite, retrieve, re-rank, assemble, generate, verify, display</b>.',
    'Assembly uses a <b>relevance floor</b>, <b>removes duplicates</b> and keeps a <b>token budget</b>.',
    'Put the strongest passages at the <b>start and end</b> (lost in the middle, 2023).',
    'Prompt rules: only the sources, <b>cite</b>, and <b>say you do not know</b>. Check citations before display.',
    '<b>Log every stage</b> so a wrong answer can be traced to its cause.'],
    'Building RAG systems 2.2: evaluating RAG end to end.')}
{files('Two tasks: assemble context within a budget, and check citation numbers.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why set a relevance floor?', ['To save disk', 'A weak passage can mislead the model more than no passage', 'It is required by SQL', 'Speed only'], 1, 'Bad context.', 'Drop what is too far.')
K.quiz('e', 'The prompt rule that stops a bot inventing policies is', ['Be brief', 'Say you do not know when the sources do not answer', 'Use bullet points', 'Be polite'], 1, 'Refusal.', 'Grounding.')
K.quiz('e', 'Why stream the answer?', ['Cheaper', 'Users see words straight away, so the wait feels shorter', 'More accurate', 'Required'], 1, 'Perceived speed.', 'stream=True.')
K.quiz('e', 'Duplicate passages in the prompt', ['Help', 'Waste the token budget', 'Are required', 'Improve citations'], 1, 'Budget.', 'Remove them.')
K.quiz('m', 'Lost in the middle means models', ['Forget the question', 'Use information at the start and end of a long context better than in the middle', 'Lose tokens', 'Skip the sources'], 1, 'Position.', 'Liu et al. 2023.')
K.quiz('m', 'An answer cites [4] but only 3 sources were sent. You should', ['Show it', 'Treat it as invalid and warn or retry', 'Add a fourth source', 'Ignore it'], 1, 'Verify.', 'Citations must point somewhere.')
K.quiz('m', 'row_number() OVER (ORDER BY dist) with WHERE dist &lt; 0.2 numbers', ['All rows', 'Only rows that pass the WHERE filter', 'Random rows', 'Nothing'], 1, 'Window after WHERE.', 'Numbers stay 1, 2, 3.')
K.quiz('m', 'The token budget must leave room for', ['Nothing', 'Instructions, chat history and the answer', 'Embeddings', 'Indexes'], 1, 'Whole prompt.', 'Plus the reply.')
K.quiz('h', 'The right page appears in vector results but not in the prompt. Which stage do you inspect?', ['Ingestion', 'Re-ranking and assembly', 'Embedding', 'Display'], 1, 'Found then dropped.', 'Check logs.')
K.quiz('h', 'Why log scores, not only ids?', ['Storage', 'Scores show how close a miss was and help set floors', 'Required by law', 'Speed'], 1, 'Tuning.', 'Pick floors from data.')
K.quiz('x', 'Interview: walk through your RAG pipeline for a support bot.', ['Search and ask', 'Condense follow ups, hybrid search with RRF, cross encoder re-rank, floor, dedupe and budget, grounded prompt with citations, verify, stream, and log every stage', 'Fine tune only', 'Long context only'], 1, 'Every stage.', 'With logs.')

K.calc('e', 'Budget 3,000 tokens, passages of 400 tokens each. Passages that fit?', '7', 'Whole passages.', ['3,000 / 400 = 7.5.', 'Round down.', eq('7')], check=7)
K.calc('e', '5 hits, 2 below the floor, 1 duplicate. Passages left?', '2', 'Subtract.', ['5 - 2 = 3.', '3 - 1 = 2.', eq('2')], check=2)
K.calc('m', 'Context window 8,000 tokens. Instructions 300, history 700, answer reserve 1,000. Tokens for sources?', '6000', 'Subtract the rest.', ['300 + 700 + 1,000 = 2,000.', '8,000 - 2,000.', eq('6,000')], check=6000)
K.calc('m', 'Rewrite 300 ms, search 60 ms, re-rank 150 ms, first token 400 ms. ms until the first word appears?', '910', 'Add the stages before streaming starts.', ['300 + 60 + 150 = 510.', 'Plus 400.', eq('910 ms')], check=910)
K.calc('h', 'Edge ordering of 4 passages ranked 1 to 4 as picked[0::2] + reversed(picked[1::2]). Rank in the last position?', '2', 'Evens reversed at the end.', ['picked[0::2] = ranks 1 and 3.', 'picked[1::2] reversed = ranks 4 and 2.', eq('order 1, 3, 4, 2')], check=2)
K.calc('h', '1 in 50 answers had a bad citation before checks. 20,000 answers a day. Bad citations caught per day?', '400', 'Share times total.', ['20,000 / 50.', 'All caught by the check.', eq('400')], check=400)

K.assign('budget', 'e', 'Assemble context within a budget',
         '<p>Write <code>assemble(hits, budget, floor)</code>. <code>hits</code> is a list of <code>(score, text)</code>, best first. Skip hits with score below <code>floor</code> and texts already taken. Count tokens as words. Stop at the first hit that would go over the budget. Return the list of texts.</p>',
         '''
def assemble(hits, budget, floor):
    # your code here
    pass
''', [('assemble([(0.9, "a b"), (0.8, "a b"), (0.7, "c d e"), (0.6, "f")], 5, 0.5)', ['a b', 'c d e']), ('assemble([(0.9, "x y z"), (0.4, "w")], 10, 0.5)', ['x y z']), ('assemble([(0.9, "a b c")], 2, 0.1)', [])],
         '''
def assemble(hits, budget, floor):
    out, used = [], 0
    for score, text in hits:
        if score < floor or text in out:
            continue
        n = len(text.split())
        if used + n > budget:
            break
        out.append(text)
        used += n
    return out
''', 'Skip, then check the budget, then add.', '<p>This is the assembly step from the lesson.</p>')
K.assign('cites', 'm', 'Check citation numbers',
         '<p>Write <code>bad_citations(answer, n_sources)</code> that returns a sorted list of the distinct numbers in <code>[n]</code> markers that are not between 1 and <code>n_sources</code>. Use the re module.</p>',
         '''
import re

def bad_citations(answer, n_sources):
    # your code here
    pass
''', [('bad_citations("A [1] and B [3].", 2)', [3]), ('bad_citations("Fine [1][2].", 2)', []), ('bad_citations("[0] [5] [5]", 4)', [0, 5])],
         '''
import re

def bad_citations(answer, n_sources):
    nums = {int(d) for d in re.findall(r"\\[(\\d+)\\]", answer)}
    return sorted(n for n in nums if not 1 <= n <= n_sources)
''', 'findall the digits, make a set, keep the ones out of range.', '<p>Run this before showing any answer.</p>')

K.must('Stages', 'Rewrite, retrieve, re-rank, assemble, generate, verify, display.')
K.must('Assembly', 'Relevance floor, no duplicates, a token budget that leaves room for history and the answer.')
K.must('Order', 'Strongest passages at the start and end of the context (Liu et al. 2023).')
K.must('Grounding', 'Only the sources, cite like [1], say you do not know. Verify citations before display.')
K.must('Logs', 'Log every stage with ids, scores and times so failures can be traced.')

T = K.topic(
    slug='rg-pipeline', topic='rg-pipeline', step=(2, 'Answers you can trust', 'rg-b2', 'Wire the full pipeline with citations, evaluate it end to end, and add graph based retrieval.', 'Building RAG systems'),
    title='The full RAG pipeline', short='Full pipeline', badge='2.1', minutes=45,
    lead='How the parts become one system: rewriting, hybrid retrieval and re-ranking feeding a context assembly step with a relevance floor, duplicates removed and a token budget, then a grounded prompt, verified citations, streaming and per stage logs.',
    desc='RAG pipeline, context assembly, token budget, relevance threshold, deduplication, lost in the middle, citations, grounding, refusal, streaming, logging, tracing',
    summary='Rewrite, retrieve, re-rank, assemble, generate, verify, display, with logs.',
    keywords=['RAG pipeline', 'context assembly', 'citations', 'streaming', 'lost in the middle'],
    recap='<p>Chain small, logged stages and verify citations before anything reaches the user.</p>',
    added='2026-12-07')
