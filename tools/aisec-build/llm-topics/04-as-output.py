# LLM and agent security 2.1: output handling and RAG security. Checked against the OWASP Top 10 for LLM Applications
# 2025 (LLM05 Improper Output Handling, LLM08 Vector and Embedding Weaknesses, LLM09 Misinformation), the OWASP Top
# 10:2025 web list (A05 Injection), OWASP's Cross Site Scripting Prevention Cheat Sheet, MDN's Content Security Policy
# documentation, Morris et al. "Text Embeddings Reveal (Almost) As Much As Text" (2023, embedding inversion), Zou et al.
# "PoisonedRAG" (2024) and Moffatt v. Air Canada (February 2024). Defence only.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect

chapter('as-output')
K = Kit()

K.code('escape', r'''
# Model output is untrusted input to the rest of your system: escape it before it goes into a web page
import html

model_answer = 'Your order <b>shipped</b>. <img src="x" onerror="steal()">'
safe = html.escape(model_answer)
print("raw :", model_answer)
print("safe:", safe)
print("The browser now shows the tags as text instead of running them.")
''')

K.code('links', r'''
# Only allow links and images from domains you trust. Anything else could carry data out.
from urllib.parse import urlparse

ALLOWED = {"help.example.in", "cdn.example.in"}

def clean_links(urls):
    keep, drop = [], []
    for u in urls:
        host = urlparse(u).hostname or ""
        (keep if host in ALLOWED else drop).append(u)
    return keep, drop

keep, drop = clean_links([
    "https://help.example.in/refunds",
    "https://cdn.example.in/logo.png",
    "https://unknown-site.test/pixel.png?d=account-1234",
])
print("keep:", keep)
print("drop:", drop)
''')

K.code('acl', r'''
# Permission aware retrieval: filter by the user's groups BEFORE ranking, so forbidden text never reaches the model
docs = [
    {"id": 1, "text": "leave policy for all staff", "groups": {"all"}},
    {"id": 2, "text": "salary bands for managers", "groups": {"hr"}},
    {"id": 3, "text": "leave carry over rules", "groups": {"all"}},
    {"id": 4, "text": "pending layoffs plan", "groups": {"board"}},
]

def search(query, user_groups, k=2):
    allowed = [d for d in docs if d["groups"] & (user_groups | {"all"})]
    scored = sorted(allowed, key=lambda d: -sum(w in d["text"] for w in query.split()))
    return [d["id"] for d in scored[:k]]

print("staff asks about salary leave:", search("salary leave", {"staff"}))
print("hr asks about salary leave:   ", search("salary leave", {"hr"}))
''')

K.lesson('untrusted', 'Treat model output as untrusted input', f'''
<h3>The interpreter whom you cannot see</h3>
<p>You are sitting in a negotiation abroad, and an interpreter is whispering in your ear. They are brilliant. But you do not know whether somebody slipped them a note beforehand, and sometimes, when they have not understood something, they invent a little. Would you sign a contract simply because they whisper &ldquo;Sign now&rdquo;? You would nod, thank them, and check.</p>
<p>This is the attitude you need towards everything that comes out of a language model. In the last chapters you saw that a foreign text can steer it. In addition it can simply be wrong. So its output is not a message from your own house. It is like something that a stranger typed into a form.</p>
{wwh('Improper output handling is using model output in web pages, databases, shells or other systems without the checks you would give any untrusted input.',
     'Output can be steered by injection or simply be wrong, and the systems that receive it will act on it.',
     'Escape for the place it goes, use parameterised queries, never run model written commands directly, validate against a schema, and allow links only to trusted domains.')}
<p>Programmers have known for decades how to deal with input from strangers. One checks it, one packs it up, one never executes it unseen. The new thing is only that the danger now comes from behind. The front door is well guarded, but the output of one&rsquo;s own model is waved through, since it belongs to the family.</p>
{risk('Unchecked output can run scripts in users’ browsers, change or delete database records, run commands on a server, or carry private data out through a link or image address.')}
{run('escape')}
<p>Let us look closely at what happens here. A model answers a customer: &ldquo;Your order shipped.&rdquo; In the answer there are also two pieces of HTML, the language of web pages. <code>&lt;b&gt;</code> makes something bold, and that is harmless. The second one is an image with a wrong address and an instruction for the case that it cannot be loaded: <code>onerror="steal()"</code>. If you put this text into your page as it is, the browser executes it. In the name of your customer, with their session.</p>
<p>The remedy is called escaping. The character <code>&lt;</code> turns into <code>&amp;lt;</code>. For the browser this is no longer the beginning of a command but merely the picture of a pointed bracket. The customer now sees the odd characters as text, which is ugly, and nothing happens, which is good. In the row &ldquo;safe&rdquo; of the output you can follow this character by character.</p>
{see('ethical-hacking', 'eh-xss', 'Cross site scripting defence', 'The Ethical Hacking (Defence) subject covers escaping, templating and Content Security Policy in depth.')}
''', kw=['improper output handling', 'LLM05', 'cross site scripting', 'XSS', 'escaping', 'untrusted output'])

K.lesson('where', 'Safe handling for each destination', f'''
<h3>A knife is stored differently from milk</h3>
<p>In the kitchen everything has its place. Milk goes into the fridge, the knife into the block. Nobody would look for one rule for both. With the output of a model it is the same: how you have to handle it depends on where it is going.</p>
{table(['Destination', 'Danger', 'Safe handling'], [
    ['Web page', 'Scripts run in the browser', 'Escape, safe markdown renderer, Content Security Policy'],
    ['Database', 'Queries change or leak data', 'Parameterised queries, fixed query templates, read only users'],
    ['Shell or code runner', 'Commands harm the server', 'Avoid, or sandbox with no network and an allow list'],
    ['Email or chat message', 'Phishing links, data out', 'Link allow list, human approval'],
    ['Other programs (JSON)', 'Unexpected fields or values', 'Strict schema validation']])}
<p>Let us go through the rows with an example. The model has written: &ldquo;The customer O&rsquo;Brien wants to cancel.&rdquo;</p>
<p>On a web page you escape it, as we have just seen. If you would like to have bold type and lists, use a finished library that lets through only harmless things.</p>
<p>In a database the apostrophe in O&rsquo;Brien is dangerous. If you glue the sentence into a command, the text ends at the apostrophe and the rest is read as a command. So command and value go separately. It is better still if the model does not write any commands for databases at all. It chooses from five finished queries, &ldquo;orders of a customer&rdquo;, &ldquo;status of an order&rdquo;, and fills in only the number.</p>
<p>In a command line it is best not to put anything from a model at all. If it is really necessary, for example with an assistant for programmers, then it runs in a sealed off box, without a network and without secrets.</p>
<p>And if another program is to receive it, you demand a fixed form. &ldquo;Three fields: order number, eight digits. Action, one of cancel, return, question. Reason, at most 200 characters.&rdquo; If anything else comes, it is thrown away. This is called a schema, and it is one of the strongest protections of all, because it leaves so little room.</p>
{run('links')}
<p>The program deals with a special case: addresses in an answer. Three are in it. Two lead to one&rsquo;s own domain and are allowed to stay. The third is removed. Look at its end: <code>?d=account-1234</code>. There stands the account number of the customer. If the browser were to load this image, the number would be recorded by a stranger. This is the way out from the chapter on prompt injection, seen from the other side.</p>
{note('Markdown images are a quiet way out: when the chat window shows an image, the browser fetches its address, and the address can contain data. Allow images only from your own domains.', 'warn')}
<h3>Two rules for the refrigerator door</h3>
<p>First: handle it as late as possible, straight before the destination. If you escape a text when storing it and later put it in an e-mail, there will be odd characters in the e-mail. At the moment of storing you do not yet know where it is going.</p>
<p>Second: use finished tools. Do not write a function of your own that searches for <code>&lt;script&gt;</code> and removes it. There are more than a hundred ways of writing it so that your function does not notice.</p>
<h3>A mistake followed through the house</h3>
<p>Let us follow one single output through a company, so that you see how it changes its danger. The model reads an e-mail from a customer and writes a summary: &ldquo;The customer complains about order 55. She writes: =1+1 is not my idea of an invoice.&rdquo;</p>
<p>First the summary is shown on a web page. The equals sign is harmless there. Then somebody exports all the summaries as a table for the accounting department. A cell that begins with an equals sign is a formula for the table program. In our example the sign is in the middle, so nothing happens. If the sentence had begun with it, the program would have calculated. With a more malicious formula it could have loaded something from the internet. The text was the same all the time. It became dangerous only at the third station.</p>
<p>This is why the question &ldquo;Is this text safe?&rdquo; has no answer. The right question is, &ldquo;Is it safe here?&rdquo; For the web page the pointed brackets are dangerous, for the database the apostrophe, for the table the equals sign at the beginning, for the command line the semicolon. Nobody can remove everything that could be dangerous anywhere. The customer O&rsquo;Brien would lose his apostrophe, and a recipe for &ldquo;fish & chips&rdquo; would lose its middle.</p>
<p>Draw the route of the output on a sheet of paper, with a box for each station. Beside each box write what is dangerous there, and which finished tool takes care of it. If a new station is added, for example an interface to a partner, you add a new box. This drawing takes a quarter of an hour. It finds the places that everybody thought somebody else was looking after.</p>
''', kw=['Content Security Policy', 'markdown rendering', 'parameterised queries', 'sandbox', 'schema validation', 'link allow list', 'image exfiltration'])

K.lesson('rag', 'Securing retrieval: vector and embedding weaknesses', f'''
<h3>The librarian without glasses</h3>
<p>With retrieval, RAG for short, your model gets something to read before it answers. A search looks for suitable passages in your documents, and the model formulates the answer from them. This makes answers better and it opens four new doors.</p>
<p>The first is the most frequent by far. The search finds what is suitable. It does not ask who is asking.</p>
{viz('asrag')}
<p>Press Play with the default settings. A member of staff asks about &ldquo;salary and leave&rdquo;. Five documents are scored by how many words match. The two best ones go to the model: the holiday rules, and the salary bands for managers. The animation stops with a sentence that you should remember: the prompt cannot fix this. The document is already on the table.</p>
<p>Now switch on the filter and play it once more. The salary bands are never even scored. They might as well not exist. Then change the person to an HR officer. Now the document appears again, since this person is allowed to see it. Same question, same documents, and a different person receives a different answer. This is how it should be.</p>
{run('acl')}
<p>The program does this in one line: <code>allowed</code> contains only documents whose groups fit the person, and only after that is there any sorting. The staff member receives documents 1 and 3, HR receives 1 and 2. Pay attention to the order. If one first took the two best ones and then removed the forbidden ones, there would be only one left for the staff member. And if somebody forgets the second step, everything is open. &ldquo;First filter, then rank&rdquo; is safer and gives better results as well.</p>
<h3>The three other doors</h3>
<p>The second door is the storage itself. For the search texts are turned into long rows of numbers, called embeddings. They look like nonsense, and so people treat them as if they were harmless. In 2023 researchers showed that short texts can often be recovered from them almost word for word. So whoever steals the vector database has stolen the documents. Protect it just as well as the originals.</p>
<p>The third door: who may put documents in? If anybody can upload something, then somebody can upload a false document: &ldquo;The new bank account for all payments is...&rdquo; The search finds it, and the model repeats it in a tone of conviction. In a paper from 2024 with the name PoisonedRAG a handful of prepared texts among millions was enough to steer the answer to a chosen question.</p>
<p>The fourth door: several customers in one storage. If the separation is only one field in a query and somebody forgets it once, then customer A sees the contracts of customer B. A separate area for each customer is more trouble and lets you sleep better.</p>
{controls([
    ['Filter by permission before ranking', 'Forbidden text never reaches the model', 'Retriever'],
    ['Namespace per tenant', 'Customers never share an index', 'Vector database'],
    ['Encrypt and restrict the vector store', 'Embeddings treated as sensitive as the text', 'Data layer'],
    ['Control who can add documents', 'Review, source labels and signing for the corpus', 'Ingestion pipeline'],
    ['Scan documents on ingest', 'Flag hidden text and injection attempts', 'Ingestion pipeline']])}
''', kw=['RAG security', 'LLM08', 'vector database', 'access control', 'multi tenant', 'embedding inversion', 'PoisonedRAG', 'ingestion'])

K.lesson('misinfo', 'Misinformation: when the output is simply wrong', f'''
<h3>Nobody lied, and still it was wrong</h3>
<p>Not everything in this chapter needs an attacker. A man wants to fly to a funeral and asks the chatbot of Air Canada. It explains in a friendly way that he can apply for the discount within 90 days afterwards. In truth it had to be applied for beforehand. The bot did not lie. It put together a sentence that sounded as such sentences usually sound.</p>
<p>A language model has no feeling for &ldquo;I do not know that&rdquo;. It looks for the most probable continuation. If the correct answer was not in its reading material, then the most probable continuation is a well formulated mistake. And because it is so well formulated, people believe it.</p>
<p>Four things help. Give it the real source to read, and demand that it answers only from this. Have it say where it is written, with a link, so that people can check. Explicitly allow it to say &ldquo;I do not know&rdquo;. And for money, health and law let a human being have the last word.</p>
{detect([
    ['Answer cites a source that was not retrieved', 'Citation checker', 'Block or regenerate'],
    ['Claim not supported by any source', 'Groundedness check', 'Show “I am not sure” and a link to a person'],
    ['Users flag a wrong answer', 'Feedback button', 'Review, fix the source, add to the eval set'],
    ['Policy question answered without retrieval', 'Trace logs', 'Force retrieval for policy topics']])}
<h3>A check by hand</h3>
<p>How does one test whether an answer is covered by its source? Take the answer apart into single statements. &ldquo;You can return shoes within 30 days, free of charge, also in the shop.&rdquo; Those are three statements: 30 days, free of charge, in the shop. Look for each of them in the source. If it says there &ldquo;Returns within 30 days. Postage is paid by the customer&rdquo;, then the first is covered, the second contradicts, and nothing is said about the third. 1 out of 3.</p>
<p>This number is called groundedness or faithfulness. A second model can do it automatically for thousands of answers, and in that case you should check fifty of them yourself to see whether it judges as you would.</p>
{see('genai', 'ga-rageval', 'Evaluating RAG', 'The Generative AI subject shows how to measure faithfulness and citation accuracy.')}
<h3>Who says how sure it is</h3>
<p>Many teams have the idea of simply asking the model: &ldquo;How sure are you, from 0 to 100?&rdquo; It then answers &ldquo;95&rdquo;. This number is itself only an output, a probable continuation. Models often sound equally certain when they are right and when they are wrong.</p>
<p>You can find out whether the number is good for anything. Collect 200 answers with their stated certainty and have people check them. If of the answers with &ldquo;90 to 100&rdquo; about 95 per cent were right, and of those with &ldquo;50 to 60&rdquo; about half, then the number is useful, and one says that it is well calibrated. If it is 70 per cent in both groups, then throw it away.</p>
<p>There is another sign that often works better. Ask the same question five times, in slightly different words. If the answer is the same each time, that is a good sign. If the model names three different years, then it does not know it. This costs five times as much, so use it only where a mistake would be expensive.</p>
''', kw=['misinformation', 'LLM09', 'hallucination', 'grounding', 'citations', 'Air Canada', 'groundedness'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Model answers can be wrong or tricked, so check them before using them.</p>',
    '<p>Escaping, parameterised queries, schema validation, link allow lists.</p>',
    '<p>Permission aware retrieval, tenant isolation, ingestion scanning, groundedness checks.</p>',
    '<p>Data flow labels from source to sink, platform policy engines, embedding privacy research.</p>')}
{grow('Distrust output.', 'Handle it safely.', 'Design safe output platforms.')}
{deep('source and sink thinking', '<p>Security engineers trace data from sources (where it enters, such as a user or a document) to sinks (where it can do harm, such as a database or a browser). Model output is a new source of untrusted data. Every path from it to a sink needs a check that fits that sink.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We check what users type in, so nothing bad can come out.&rdquo; Between the two there is a model that nobody can look into completely, and in addition documents that no user typed in. Check at both ends. The check at the exit is even the more important one, for it does not matter to it how the bad thing came about.</p>
''', kw=['beginner', 'expert', 'source and sink'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look at an application that uses a model and follow the output to its destination. Is it shown, stored, sent, executed? For each of these ways name the suitable handling. If there is one with &ldquo;executed&rdquo; among them, begin with that one.</p>
{recap([
    '<b>Untrusted output</b>: treat model text like stranger input. OWASP LLM05.',
    '<b>Per destination</b>: escape and CSP for web, parameterised queries for SQL, no raw shell, schema validation, link allow lists.',
    '<b>RAG security</b>: filter by permission before ranking, tenant namespaces, protect embeddings, control ingestion. LLM08.',
    '<b>Misinformation</b>: ground, cite, allow “I do not know”, check support, human review for high stakes. LLM09.',
    '<b>Air Canada 2024</b>: the company owns what its bot says.'],
    'LLM and agent security 2.2: agent and tool security.')}
{files('Two tasks: filter links and filter documents by permission.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Model output should be treated as', ['Always correct', 'Untrusted input', 'Secret', 'Code to run'], 1, 'Like a stranger’s text.', 'It can be steered or wrong.')
K.quiz('e', 'Before putting model text in a web page you should', ['Run it', 'Escape it or use a safe renderer', 'Make it bold', 'Translate it'], 1, 'Stop scripts.', 'Plus a Content Security Policy.')
K.quiz('e', 'LLM05 in the OWASP 2025 list is', ['Prompt injection', 'Improper output handling', 'Misinformation', 'Supply chain'], 1, 'Output.', 'Classic web fixes apply.')
K.quiz('m', 'Why can a markdown image leak data?', ['Images are big', 'The browser fetches its address, which can contain data', 'Images are encrypted', 'It cannot'], 1, 'A way out.', 'Allow only your domains.')
K.quiz('m', 'In permission aware retrieval, filtering happens', ['After the answer', 'Before ranking, so forbidden text never reaches the model', 'Never', 'Only for admins'], 1, 'Early.', 'Prompts are not access control.')
K.quiz('m', 'Why protect embeddings like the original text?', ['They are large', 'Text can often be rebuilt from embeddings', 'They are public', 'They are random'], 1, 'Inversion.', 'Morris and colleagues, 2023.')
K.quiz('m', 'PoisonedRAG (2024) is about', ['Slow search', 'Planting false or instructive documents in the corpus', 'GPU failures', 'Bias'], 1, 'Corpus poisoning.', 'Control and scan ingestion.')
K.quiz('h', 'The safest way to let a model query a database is', ['Let it write raw SQL', 'Let it choose from fixed, parameterised query templates with a read only user', 'Give it admin rights', 'Paste output into queries'], 1, 'Fixed templates.', 'Least privilege too.')
K.quiz('h', 'A groundedness check verifies that', ['The model is fast', 'Each claim in the answer is supported by a retrieved source', 'The GPU is cool', 'The user is real'], 1, 'Support.', 'Unsupported claims get blocked or flagged.')
K.quiz('h', 'In a multi tenant RAG app, the best isolation is', ['One shared index', 'A separate namespace or index per tenant', 'No index', 'Random sharing'], 1, 'Separation.', 'Test that tenants never cross.')
K.quiz('x', 'Interview: your RAG chatbot shows answers as markdown in a web page. List the output defences.', ['None needed', 'Safe markdown renderer, escape HTML, strict Content Security Policy, link and image allow lists, citations checked against retrieved sources, permission aware retrieval, and logging of blocked links', 'Only a bigger model', 'Only a disclaimer'], 1, 'Web plus RAG.', 'Cover both the page and the retriever.')

K.calc('e', 'An answer has 5 links and 2 are on the allow list. How many are dropped?', '3', 'Subtract.', ['5 links.', 'Minus 2 allowed.', eq('3 dropped')], check=3)
K.calc('e', 'Of 4 documents, 2 are open to all staff. A staff user can retrieve what percent of them?', '50', 'Allowed over total.', ['2 / 4 = 0.5.', '&times; 100.', eq('50 percent')], check=50)
K.calc('m', 'An answer makes 8 claims and 6 are supported by sources. What is the groundedness score in percent?', '75', '6 over 8.', ['6 / 8 = 0.75.', '&times; 100.', eq('75 percent')], check=75)
K.calc('m', 'A rule blocks answers below 80 percent grounded. How many more supported claims out of 8 are needed to pass?', '1', '80 percent of 8 is 6.4.', ['Need at least 6.4, so 7.', 'Have 6.', eq('1 more')], check=1)
K.calc('h', 'A vector store has 3,000,000 chunks across 150 tenants evenly. How many chunks per tenant?', '20000', 'Divide.', ['3,000,000 / 150.', '= 20,000.', eq('20,000')], check=20000)
K.calc('h', 'A test runs 500 cross tenant queries and 2 return another tenant’s chunk. What is the leak rate in percent? Give 1 decimal.', '0.4', 'Divide.', ['2 / 500 = 0.004.', '&times; 100.', eq('0.4 percent, which must be 0')], check=0.4)

K.assign('allow', 'e', 'Keep only allowed links',
         '<p>Write <code>keep_links(urls, allowed)</code>. Return the URLs whose host (use <code>urlparse(u).hostname</code>) is in the set allowed, in order.</p>',
         '''
from urllib.parse import urlparse

def keep_links(urls, allowed):
    # your code here
    pass
''', [('keep_links(["https://a.in/x", "https://b.test/y"], {"a.in"})', ['https://a.in/x']), ('keep_links([], {"a.in"})', []), ('keep_links(["http://a.in", "https://A.in"], {"a.in"})', ['http://a.in', 'https://A.in'])],
         '''
from urllib.parse import urlparse

def keep_links(urls, allowed):
    return [u for u in urls if (urlparse(u).hostname or "") in allowed]
''', 'hostname is already lower case.', '<p>Allow lists stop data leaving through links and images.</p>')
K.assign('acl', 'm', 'Filter documents by permission',
         '<p>Write <code>visible(docs, groups)</code>. Each doc is a dict with "id" and "groups" (a list). A doc is visible if it shares a group with groups, or has the group "all". Return the visible ids in order.</p>',
         '''
def visible(docs, groups):
    # your code here
    pass
''', [('visible([{"id": 1, "groups": ["all"]}, {"id": 2, "groups": ["hr"]}], ["staff"])', [1]), ('visible([{"id": 2, "groups": ["hr"]}], ["hr"])', [2]), ('visible([], ["x"])', [])],
         '''
def visible(docs, groups):
    g = set(groups) | {"all"}
    return [d["id"] for d in docs if g & set(d["groups"])]
''', 'Add "all" to the user’s groups, then intersect.', '<p>Run this before ranking, never after.</p>')

K.must('Untrusted output', 'Model output may be steered or wrong. Treat it like stranger input. OWASP LLM05.')
K.must('Per destination', 'Web: escape, safe markdown, CSP. SQL: parameterised templates, read only. Shell: avoid or sandbox. JSON: schema. Links and images: allow list.')
K.must('RAG security', 'Filter by permission before ranking, namespace per tenant, protect embeddings (inversion, 2023), control and scan ingestion (PoisonedRAG, 2024). OWASP LLM08.')
K.must('Misinformation', 'Ground in approved sources, cite, allow “I do not know”, groundedness checks, human review for high stakes. OWASP LLM09.')
K.must('Air Canada', 'February 2024: the company is responsible for what its chatbot says.')

T = K.topic(
    slug='as-output', topic='as-output', step=(2, 'Outputs, agents and cost', 'as-l2', 'Safe outputs and retrieval, agents with tools, and runaway cost.', 'LLM and agent security'),
    title='Output handling and RAG security: safe answers from safe sources', short='Output and RAG', badge='2.1', minutes=50,
    lead='Why model output is untrusted, safe handling for web pages, databases and shells, link and image allow lists, permission aware retrieval and vector store risks, and defences against misinformation.',
    desc='improper output handling, LLM05, XSS, Content Security Policy, parameterised queries, schema validation, image exfiltration, RAG security, LLM08, vector database access control, embedding inversion, PoisonedRAG, misinformation, LLM09, groundedness, Air Canada',
    summary='Handle model output safely and secure the retrieval behind it.',
    keywords=['output handling', 'RAG security', 'XSS', 'vector database', 'misinformation'],
    recap='<p>Check model output for the place it is going, and let access control decide which documents the model can ever see.</p>',
    added='2026-12-03')
