# Hybrid search and ranking 2.2: improving the question. Checked against Gao, Ma, Lin and Callan 2022 (HyDE, Precise
# Zero-Shot Dense Retrieval without Relevance Labels, arXiv 2212.10496, ACL 2023), Zheng et al. 2023 (Take a Step Back,
# step-back prompting, Google DeepMind), Ma et al. 2023 (Query Rewriting for Retrieval-Augmented Large Language Models,
# EMNLP), Rackauckas 2024 (RAG-Fusion: multiple queries plus reciprocal rank fusion), the LangChain and LlamaIndex docs
# (MultiQueryRetriever, condense question chat engines, query routing), and Ollama's chat API with JSON output (format).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-query')
K = Kit()

K.code('condense', r'''
# Condense a follow up question with the chat history (a rule based stand in for an LLM rewrite)
import re

history = ["I bought an XJ-4471 phone last week.", "It will not turn on."]
followups = ["How long does a refund take?", "Can I return it?", "What about the charger?"]

def last_product(hist):
    for line in reversed(hist):
        m = re.search(r"\b[A-Z]{2}-\d{4}\b", line)
        if m:
            return m.group(0)
    return None

def condense(q, hist):
    prod = last_product(hist)
    if not prod:
        return q
    q = re.sub(r"\bit\b", f"the {prod}", q)
    return q if prod in q else q.rstrip("?") + f" for the {prod}?"

for q in followups:
    print(f"{q!r:34} -> {condense(q, history)!r}")
''')

K.code('multi', r'''
# Multi query retrieval: search several phrasings, fuse with reciprocal rank fusion
docs = {
    "d1": "refunds for the xj-4471 are paid within 7 days",
    "d2": "money goes back to the card you paid with",
    "d3": "returns need the original box",
    "d4": "delivery takes 2 to 5 days",
}
variants = ["xj-4471 refund time", "when do i get my money back", "how many days for a refund"]

def search(q):
    words = set(q.split())
    hits = [(len(words & set(t.split())), d) for d, t in docs.items()]
    return [d for s, d in sorted(hits, key=lambda h: (-h[0], h[1])) if s > 0]

fused = {}
for v in variants:
    ranked = search(v)
    print(f"{v!r:30} -> {ranked}")
    for r, d in enumerate(ranked, start=1):
        fused[d] = fused.get(d, 0) + 1 / (60 + r)
print("fused:", sorted(fused, key=fused.get, reverse=True))
''')

K.code('route', r'''
# Route a question to the right source before searching
ROUTES = [
    ("orders",   ["order", "delivery", "track", "shipped"]),
    ("policies", ["refund", "return", "warranty", "exchange"]),
    ("manuals",  ["battery", "charger", "screen", "settings"]),
]

def route(q):
    words = set(q.lower().replace("?", "").split())
    scored = [(len(words & set(keys)), name) for name, keys in ROUTES]
    best = max(scored)
    return best[1] if best[0] else "all sources"

for q in ["Where is my order?", "Can I return a gift?", "Battery drains fast", "Who founded the company?"]:
    print(f"{q:28} -> {route(q)}")
''')

PROMPT_TS = '''// Prompts for the three most common rewrites. A small, fast model is enough for these.
const condense = (history: string[], q: string): string =>
  `Rewrite the last question so it can be understood without the chat. Keep names and codes exactly.\\n` +
  `Chat:\\n${history.join("\\n")}\\nQuestion: ${q}\\nStandalone question:`;

const multiQuery = (q: string, n = 3): string =>
  `Write ${n} different search queries that would find pages answering this question. One per line.\\nQuestion: ${q}`;

const hyde = (q: string): string =>
  `Write a short passage that could appear in a help page answering this question. It does not need to be true.\\nQuestion: ${q}`;

console.log(condense(["I bought an XJ-4471."], "How long does a refund take?"));
console.log("---");
console.log(multiQuery("How long does a refund take?"));'''

LLM_PY = '''# uv add ollama      ollama pull llama3.2
import json, ollama

def rewrite(history, question):
    prompt = ("Rewrite the last question so it stands alone. Keep names and codes exactly. "
              "Also write 3 search queries and a one sentence hypothetical answer. "
              'Reply as JSON: {"standalone": str, "queries": [str], "hypothetical": str}\\n'
              f"Chat: {history}\\nQuestion: {question}")
    out = ollama.chat(model="llama3.2", messages=[{"role": "user", "content": prompt}], format="json")
    return json.loads(out["message"]["content"])

r = rewrite(["I bought an XJ-4471 phone."], "How long does a refund take?")
searches = [r["standalone"], *r["queries"]]        # run each with hybrid search, then fuse with RRF
hyde_vector = embed(r["hypothetical"])             # HyDE: search with the embedding of the made up answer'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'The question is often the problem', f'''
<h3>At the pharmacy</h3>
<p>A customer comes into the pharmacy and says: &ldquo;Do you have it in a smaller one too?&rdquo; The pharmacist looks up. It could be anything: a bottle, a box, a bandage. Somebody who has been standing next to them for five minutes knows that they have just been talking about a cough syrup. The pharmacist asks back: &ldquo;You mean the cough syrup, in the small bottle?&rdquo; Only now can they go to the shelf.</p>
<p>A search engine is a pharmacist who has just come through the door. It hears only the last sentence. &ldquo;How long does it take?&rdquo; is a perfectly clear question for a person who has been listening. For the search these are five little words without any content.</p>
<h3>The question is worse than the documents</h3>
<p>People who build a RAG system spend weeks on the documents. They cut them, clean them and choose the best model for them. They hardly look at the questions. Yet a search always compares two things, and if one of them is poor, the best care for the other does not help.</p>
<p>Real questions have typical weaknesses. They refer to something said earlier: &ldquo;it&rdquo;, &ldquo;that one&rdquo;, &ldquo;and for my wife&rdquo;. They use other words than the document: the customer says &ldquo;my phone is dead&rdquo;, and the manual says &ldquo;device does not power on&rdquo;. They are too short: &ldquo;battery&rdquo;. Or they contain two questions at once: &ldquo;Which one lasts longer, and can I change the battery myself?&rdquo;</p>
<p>For each of these weaknesses there is a remedy, and all of them have the same form: before the search, the question is improved. This is called query transformation. It is usually done by a small language model, which takes a fraction of a second.</p>
{wwh('Query transformation rewrites, expands, decomposes or routes the user’s question before retrieval, usually with a small language model.',
     'Many retrieval failures are question failures: pronouns, vocabulary mismatch and compound questions. Fixing the question is cheap and effective.',
     'Condense follow ups with the chat history, generate several queries and fuse, try HyDE for short or vague questions, decompose multi part questions, and route to the right source.')}
<h3>One question, several treatments</h3>
{viz('rgquery')}
<p>The conversation begins with &ldquo;I bought an XJ-4471 phone last week&rdquo;. Then comes the question &ldquo;How long does it take?&rdquo;. In the first run the question is searched for exactly as it was typed. The result is empty. No page has a word in common with it. Not even the best search engine could do anything with it.</p>
<p>Now choose the other treatments one after another. If the question is condensed with the help of the conversation, the product appears in it, and suddenly pages are found. With several wordings the result becomes broader. Compare for each one which question is really sent to the search. It is in the second step.</p>
''', kw=['query transformation', 'query rewriting', 'follow up questions', 'vocabulary mismatch'])

K.lesson('condense', 'Follow ups: make the question stand alone', f'''
<h3>A question that can stand on its own</h3>
<p>The most useful treatment is also the simplest. A language model gets the conversation so far and the last question, and rewrites the question so that a stranger could understand it. This is called condensing, because the whole conversation is pressed into one sentence.</p>
{run('condense')}
<p>The program does it with simple rules in place of a language model, so that you can follow it. It looks for the last product code in the conversation. Then it replaces &ldquo;it&rdquo; by the product, or adds the product at the end. &ldquo;Can I return it?&rdquo; becomes &ldquo;Can I return the XJ-4471?&rdquo;. &ldquo;What about the charger?&rdquo; becomes &ldquo;What about the charger for the XJ-4471?&rdquo;.</p>
<p>A real language model does the same with much more understanding. It also recognises &ldquo;the second one&rdquo;, &ldquo;the same for my brother&rdquo; or &ldquo;and in winter?&rdquo;. Rules would soon reach their limit there.</p>
<h3>Three rules for the instruction</h3>
<p>What you tell the model decides about the quality. Three sentences belong in every such instruction.</p>
<p>Keep names, numbers and codes exactly as they are. Language models like to tidy up, and XJ-4471 may turn into &ldquo;the XJ model&rdquo;. With that the most valuable word for the search is gone.</p>
<p>Do not answer the question. Models want to help, and sometimes the answer comes back in place of the rewritten question. Then you are searching for an invented answer.</p>
<p>If the question can already stand on its own, return it unchanged. Otherwise the model improves things that were fine, and each change is a chance for an error.</p>
<h3>Not the entire conversation</h3>
<p>If somebody has been writing for an hour, you do not need all of it. The last four to six messages are enough in most cases. More text makes the call slower and leads to a mistake that is easily overlooked: the user has changed the subject, but the model still mixes the old product into the new question. &ldquo;And what are your opening hours?&rdquo; then becomes &ldquo;What are the opening hours for the XJ-4471?&rdquo;.</p>
{note('Log both the original and the rewritten question. When an answer is wrong, the rewrite is the first thing to check.', 'tip')}
<p>This log will help you a great deal when you look for errors later. In most cases of &ldquo;the bot suddenly talks nonsense&rdquo; the rewritten question is already wrong, and everything after it was correct.</p>
<p>For the answer, by the way, you should give the language model the original question with the conversation, not only the rewritten one. The rewritten question is made for the search. The user wants an answer to what they really asked.</p>
''', kw=['condense question', 'standalone question', 'chat history', 'pronouns', 'coreference'])

K.lesson('expand', 'Several phrasings and hypothetical answers', f'''
<h3>Asking the same thing in several ways</h3>
<p>You have lost your keys and ask at home: &ldquo;Has anyone seen my keys?&rdquo; Nobody answers. Then you ask: &ldquo;Was there something on the kitchen table?&rdquo; &ldquo;The one with the blue ribbon?&rdquo; Suddenly someone remembers. You did not ask for anything else. You only used other words.</p>
<p>The first method is called multi query. A language model writes three to five variants of the question, each is searched for, and the lists are joined with RRF.</p>
{run('multi')}
<p>The first wording finds d1, the second finds d2, the third finds d1 and d4. No single one found all of them. Together the order is d1, d2, d4. The page d1 was in two lists and is therefore in first place.</p>
<p>You also see the price. d4 is about delivery and has nothing to do with the question. It came in because the third wording contained the word &ldquo;days&rdquo;. More wordings bring more hits, and also more wrong ones. This is why re-ranking fits so well after it: first cast the net widely, then sort carefully.</p>
<h3>Searching with an invented answer</h3>
<p>The second method sounds absurd at first. You ask the language model to invent an answer, and then search with the invented answer in place of the question. It is called HyDE, hypothetical document embeddings, and was published by Luyu Gao and others in 2022.</p>
<p>Why should this work? A question and an answer look different. &ldquo;How long does a refund take?&rdquo; is short and ends with a question mark. The page we are looking for says: &ldquo;Refunds are credited to your card within 7 working days after the goods have been received.&rdquo; An invented answer such as &ldquo;The refund usually takes 14 days and is paid to the original card&rdquo; is wrong in its content. But it looks like the page. It contains &ldquo;paid&rdquo;, &ldquo;card&rdquo; and &ldquo;days&rdquo;, and its vector lies close to the real page.</p>
<p>The invented answer is only used for searching. It is never shown to anybody. The real page is found with it, and only that goes into the prompt.</p>
<p>HyDE helps most with short, vague questions. With questions about rare names it is dangerous. The model does not know the XJ-4471 and invents a coffee machine. Then you search for coffee machines.</p>
<h3>A step back</h3>
<p>The third method first asks a more general question. For &ldquo;Can I return opened headphones after 20 days, if they were a gift?&rdquo; it would be &ldquo;What are the rules for returns?&rdquo;. The page with the general rules often contains exactly what you need to answer the special case, although it mentions neither headphones nor gifts. Both questions are searched for, the special and the general one. The method comes from a paper by Google DeepMind of 2023 and is called step back prompting.</p>
{versus('Expansion methods', ['Method', 'How', 'Best for', 'Watch out'], [
    ['Multi query', 'Several phrasings, fused with RRF', 'Vocabulary mismatch', 'More searches per question'],
    ['HyDE', 'Search with an invented answer', 'Short or vague questions', 'Invented details can mislead'],
    ['Step back', 'Ask a broader question too', 'Questions that need background', 'Extra model call'],
    ['Synonyms', 'Add known synonyms to keyword search', 'Domain jargon', 'Needs a maintained list']],
    'Measure each on labelled questions. They add latency and cost.')}
{ts('rewrite_prompts.ts', PROMPT_TS, {2: 'Condense: keep names and codes exactly.', 6: 'Multi query: one query per line is easy to split.', 9: 'HyDE: the passage need not be true, only answer shaped.'})}
<p>The program shows the three instructions as they are sent to a model. They are short, and that is intentional. For rewriting you do not need a large model. A small, fast one is enough and answers in a fraction of the time.</p>
''', kw=['multi query', 'RAG Fusion', 'HyDE', 'hypothetical document', 'step back prompting', 'query expansion'])

K.lesson('split', 'Decompose and route', f'''
<h3>Two questions in one sentence</h3>
<p>&ldquo;Does the battery of the XJ-4471 last longer than that of the XJ-5000?&rdquo; No page in your collection answers this question. There is one page about one phone and one about the other. If you search with the whole sentence, you will get pages that contain both names, perhaps an advertisement. What you need is not there.</p>
<p>If you divide the question into &ldquo;How long does the battery of the XJ-4471 last?&rdquo; and &ldquo;How long does the battery of the XJ-5000 last?&rdquo;, each search finds its page. Both go into the prompt, and the language model compares them. This is called decomposition.</p>
<p>You recognise such questions by words like &ldquo;compare&rdquo;, &ldquo;difference&rdquo;, &ldquo;both&rdquo; and &ldquo;and&rdquo;. There is a second kind, where the parts depend on each other: &ldquo;Who is the head of the department that approved my application?&rdquo; First you have to find out which department it was. Only then can you ask for the head. Here the searches have to run one after another, and each uses the result of the previous one. This leads to agents, which decide for themselves which search comes next.</p>
<h3>The porter at the entrance</h3>
<p>In a large office building there is a porter. They do not know the answer to your question, but they know which floor you have to go to. This saves you from knocking at every door.</p>
<p>A router is such a porter. It decides in which source to search. Questions about orders go to the order database, questions about returns go to the rules, and questions about the battery go to the manuals.</p>
{run('route')}
<p>The program counts for each source how many of its key words occur in the question. &ldquo;Where is my order?&rdquo; goes to orders, &ldquo;Battery drains fast&rdquo; goes to the manuals. For the question about the founder of the company no word matches, and then everything is searched. This last case is important. A router that has to decide even when it is unsure sends people through the wrong door, and there they find nothing. So always leave a way open for &ldquo;I do not know&rdquo;.</p>
<p>Rules like these are quick, cost nothing and can be explained. They reach their limit when people say things differently. &ldquo;My parcel has been stuck for a week&rdquo; contains neither order nor delivery. A small model that has been trained with examples, or a language model with a list to choose from, does better there.</p>
<p>A router can also decide that no search is necessary at all. For &ldquo;thank you, that helped&rdquo; nobody has to look anything up.</p>
<h3>Everything in a single call</h3>
<p>Each of these steps needs a call to a model, and each call costs time. You can combine several into one.</p>
{show('rewrite_with_llm.py', LLM_PY, {6: 'One call returns all three rewrites as JSON.', 8: 'format="json" asks Ollama for valid JSON.', 12: 'Search the standalone question and each variant, then fuse.', 13: 'HyDE uses the embedding of the hypothetical answer.'}, 'python')}
<p>The model returns the condensed question, three search queries and an invented answer in one go, as JSON. Your program then searches with all of them and joins the lists. Always check whether the answer really is valid JSON, and use the original question if it is not. A failed improvement must never lead to the user getting nothing.</p>
{see('genai', 'ga-advrag', 'Generative AI: advanced RAG', 'How query transforms fit with agents and multi step retrieval.')}
<h3>Conditions that are hidden in the sentence</h3>
<p>&ldquo;Which refund rules were published after January 2025 for customers in India?&rdquo; This sentence contains two completely different things. One part has a meaning: refund rules. The other part consists of conditions: after January 2025, and India. For meaning, a vector is the right tool. For conditions it is a bad one.</p>
<p>Why? The vector of &ldquo;2025&rdquo; lies very close to the vector of &ldquo;2024&rdquo;. For the model both are years, and that is nearly the same thing. &ldquo;After January 2025&rdquo; is a comparison, and no embedding can calculate a comparison. If you search with the whole sentence, you will get refund rules from all years and all countries, with a slight preference for texts in which the word India happens to appear.</p>
<p>So let a small language model take the sentence apart before the search. It receives a list of the fields that exist in your database, such as <code>country</code> with the permitted values, <code>published</code> as a date, and <code>product</code>. It returns two things: the part for the meaning, &ldquo;refund rules&rdquo;, and the conditions, <code>country = India</code> and <code>published &gt; 2025-01-31</code>. The first goes into the vector search, the second into the WHERE. This method is often called self-query, because the question itself delivers its filter.</p>
<p>Three precautions are part of it. First: give the model the permitted values. Otherwise it writes &ldquo;India&rdquo; at one time and &ldquo;IN&rdquo; at another, and with the wrong spelling your filter finds nothing at all. Second: check what comes back before it gets into the database. Only fields from your list are allowed, and the values are passed as parameters and never inserted into the SQL text. Third: have a way back. If the search with the filter brings no result, try it once without, and tell the user so: &ldquo;I found nothing from after January 2025. The most recent rule is from November 2024.&rdquo;</p>
<p>One field must never come from the question, no matter how nicely it is asked: the permission. &ldquo;Show me the documents of the management&rdquo; is a wish and not a right. Who may see what is decided by the login alone.</p>
''', kw=['query decomposition', 'sub questions', 'routing', 'router', 'JSON output', 'Ollama format json'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Less is often more</h3>
<p>It is tempting to switch on everything in this chapter. The question is condensed, divided, written in five ways, answered hypothetically and searched for in eight places. The demo looks impressive, and each question takes six seconds and costs four times as much.</p>
<p>So begin with one thing. If your application is a chat, begin with condensing, since without it the second question of every conversation goes wrong. After that take the log and look at the questions for which nothing good was found. Sort them. If most of them use other words than your documents, try multi query. If many contain two questions, try dividing. If the list has only three such cases, leave it alone.</p>
<p>A wrong belief: a rewritten question can only be better. Each rewriting can also lose something. This is why you often search with both, the original and the rewritten one, and join the lists. Then the original still counts if the rewriting goes wrong.</p>
{ladder(
    '<p>Clear questions find better pages.</p>',
    '<p>Condensing, multi query with RRF, HyDE.</p>',
    '<p>Decomposition, routing, JSON rewrites, measured on labelled questions.</p>',
    '<p>Adaptive retrieval: deciding per question whether, where and how often to search.</p>')}
{grow('Explain why the question matters.', 'Add condensing and multi query to an app.', 'Design adaptive retrieval for a product.')}
<h3>Real follow-up questions</h3>
<p>For the lab you need questions that were asked in the middle of a conversation. If you do not have a log, ask two friends to have a short chat about a product. You will be surprised by how rarely a second question can stand on its own.</p>
{lab('Rewrite and measure', 'Take 20 follow up questions from a real chat log in your lab. Search each as typed and after condensing with llama3.2. Count how often the right chunk is in the top 5 before and after.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Many failed searches are due to the question and not to the documents. Condensing makes a question that can stand on its own out of a follow-up. Several wordings find what one alone overlooks. An invented answer resembles the page you are looking for more than the question does. Compound questions are divided, and a router chooses the right source. Each step costs a call, so measure whether it is worth it, and keep the original.</p>
{recap([
    '<b>Condense</b> follow ups into standalone questions with the chat history.',
    '<b>Multi query</b>: several phrasings, fused with RRF.',
    '<b>HyDE</b>: search with the embedding of a made up answer.',
    '<b>Decompose</b> compound questions. <b>Route</b> to the right source.',
    '<b>Measure</b> every transform. Each costs a model call and time.'],
    'Hybrid search and ranking 2.3: measuring retrieval.')}
{files('Two tasks: replace a pronoun with the last named product, and fuse several result lists.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why rewrite "How long does it take?" before searching?', ['To shorten it', '"it" refers to something earlier in the chat that search cannot see', 'To translate it', 'For style'], 1, 'Context.', 'Condense with the history.')
K.quiz('e', 'Multi query retrieval', ['Searches one phrasing twice', 'Searches several phrasings and fuses the results', 'Uses many databases', 'Asks the user again'], 1, 'Phrasings.', 'Fuse with RRF.')
K.quiz('e', 'HyDE searches with', ['The question', 'An invented answer passage', 'Keywords only', 'The chat history'], 1, 'Hypothetical document.', 'Gao et al. 2022.')
K.quiz('m', 'When should names and codes change in a rewrite?', ['Always', 'Never, keep them exactly', 'Only codes', 'Only names'], 1, 'Exact.', 'Tell the model so.')
K.quiz('m', 'Step back prompting first asks', ['A narrower question', 'A broader, more general question', 'The user', 'Nothing'], 1, 'Background.', 'DeepMind 2023.')
K.quiz('m', 'Routing decides', ['The answer', 'Which source to search, or whether to search', 'The model size', 'The font'], 1, 'Where.', 'Orders, policies or manuals.')
K.quiz('m', 'Decomposition helps with', ['Typos', 'Questions that contain several questions', 'Speed', 'Short questions'], 1, 'Compound questions.', 'One search per part.')
K.quiz('h', 'A risk of HyDE is', ['Too fast', 'The invented passage can contain wrong details that pull the wrong pages', 'It needs SQL', 'None'], 1, 'Hallucinated details.', 'Measure it on your data.')
K.quiz('h', 'Why log both original and rewritten questions?', ['Storage', 'A bad rewrite is a common cause of wrong answers, and you need both to debug', 'Law', 'Speed'], 1, 'Debugging.', 'Check the rewrite first.')
K.quiz('h', 'Multi query with 4 variants and hybrid search runs how many searches per question?', ['1', '4', '8, one keyword and one vector each', '16'], 2, 'Per variant two.', 'Cost and latency grow.')
K.quiz('x', 'Interview: chat RAG answers the first question well but fails on follow ups. Fix?', ['Bigger index', 'Condense each follow up into a standalone question with the chat history before retrieval, log both, and measure on real follow ups', 'Lower temperature', 'Delete history'], 1, 'Condense.', 'The classic chat RAG fix.')

K.calc('e', '3 variants, each searched with hybrid search (2 searches). Searches?', '6', 'Multiply.', ['3 variants.', '2 each.', eq('6')], check=6)
K.calc('e', 'Rewrite call 300 ms, search 40 ms. Added ms for one condense?', '300', 'Only the rewrite is extra.', ['Search runs anyway.', 'Rewrite is new.', eq('300 ms')], check=300)
K.calc('m', 'Right chunk in top 5 for 11 of 20 before condensing, 17 after. Gain in points?', '30', 'Percent difference.', ['55% before.', '85% after.', eq('30 points')], check=30)
K.calc('m', 'RRF: a page ranked 1, 2 and 1 in three lists, k = 60. 5 decimals.', '0.04892', 'Sum 1/(60+r).', ['1/61 + 1/62 + 1/61.', '0.016393 + 0.016129 + 0.016393.', eq('0.04892')], check=round(2 / 61 + 1 / 62, 5), tol=0.00001)
K.calc('h', '10,000 questions a day, rewrite costs 0.0002 dollars each. Dollars per 30 days?', '60', 'Multiply.', ['10,000 &times; 0.0002 = 2 dollars a day.', '30 days.', eq('60 dollars')], check=60)
K.calc('h', 'Parallel searches 40 ms each, 3 variants in parallel plus 5 ms fusion. ms?', '45', 'Parallel means the slowest.', ['All three take 40 ms at once.', 'Add fusion.', eq('45 ms')], check=45)

K.assign('pron', 'e', 'Make a follow up stand alone',
         '<p>Write <code>standalone(question, product)</code>. If product is None return the question unchanged. Otherwise replace the whole word <code>it</code> (lower case) with <code>the PRODUCT</code>. If the product still does not appear, add <code> for the PRODUCT</code> before the final question mark. Use the re module.</p>',
         '''
import re

def standalone(question, product):
    # your code here
    pass
''', [('standalone("Can I return it?", "XJ-4471")', 'Can I return the XJ-4471?'), ('standalone("How long does a refund take?", "XJ-4471")', 'How long does a refund take for the XJ-4471?'), ('standalone("Hi?", None)', 'Hi?')],
         '''
import re

def standalone(question, product):
    if product is None:
        return question
    q = re.sub(r"\\bit\\b", f"the {product}", question)
    if product not in q:
        q = q.rstrip("?") + f" for the {product}?"
    return q
''', 'Use re.sub with word boundaries, then check whether the product appears.', '<p>Real systems ask a small LLM, but the goal is the same.</p>')
K.assign('fuse', 'm', 'Fuse several result lists',
         '<p>Write <code>fuse(lists, k=60)</code> that returns ids sorted by summed 1 / (k + rank), rank from 1, highest first, ties by id.</p>',
         '''
def fuse(lists, k=60):
    # your code here
    pass
''', [('fuse([["d1", "d2"], ["d2", "d1"], ["d1"]])', ['d1', 'd2']), ('fuse([["x"], ["y"]])', ['x', 'y'])],
         '''
def fuse(lists, k=60):
    s = {}
    for ranked in lists:
        for r, d in enumerate(ranked, start=1):
            s[d] = s.get(d, 0) + 1 / (k + r)
    return sorted(s, key=lambda d: (-s[d], d))
''', 'Same RRF as the hybrid chapter.', '<p>Multi query retrieval is RRF over the lists from each phrasing.</p>')

K.must('Why', 'Pronouns, vocabulary mismatch and compound questions break retrieval. Fix the question first.')
K.must('Condense', 'Rewrite follow ups into standalone questions with the chat history, names and codes kept exactly.')
K.must('Expand', 'Multi query plus RRF (RAG Fusion), HyDE (2022) with an invented answer, step back (2023) for background.')
K.must('Split and route', 'Decompose compound questions. Route to the right source or skip retrieval.')
K.must('Measure', 'Each transform adds a model call and searches. Keep only those that raise hit rate on labelled questions.')

T = K.topic(
    slug='rg-query', topic='rg-query', step=(2, 'Better ranking', 'rg-h2', 'Re-rank results, improve the question and measure retrieval quality.', 'Hybrid search and ranking'),
    title='Improving the question', short='Query rewriting', badge='2.2', minutes=40,
    lead='Why many retrieval failures are really question failures, and how condensing follow ups, multi query fusion, HyDE, step back prompting, decomposition and routing fix them, with prompts and code.',
    desc='query rewriting, query transformation, condense question, standalone question, multi query, RAG Fusion, HyDE, hypothetical document embeddings, step back prompting, query decomposition, query routing',
    summary='Condensing, multi query, HyDE, step back, decomposition and routing, measured.',
    keywords=['query rewriting', 'HyDE', 'multi query', 'routing', 'condense'],
    recap='<p>Fix the question before you search, and keep only the fixes that measurably help.</p>',
    added='2026-12-07')
