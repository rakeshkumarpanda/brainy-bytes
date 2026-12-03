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
{talk('Whatever a model writes might have been steered by a user or by a hidden instruction, or it might simply be wrong. So everything downstream must treat model output like text typed by a stranger. If you paste it into a web page without escaping, it can run scripts in the user’s browser, which is cross site scripting. If you run it as SQL or a shell command, it can change or delete data. OWASP calls this improper output handling, LLM05 in the 2025 list. The fixes are the same ones web developers have used for years.')}
{wwh('Improper output handling is using model output in web pages, databases, shells or other systems without the checks you would give any untrusted input.',
     'Output can be steered by injection or simply be wrong, and the systems that receive it will act on it.',
     'Escape for the place it goes, use parameterised queries, never run model written commands directly, validate against a schema, and allow links only to trusted domains.')}
{risk('Unchecked output can run scripts in users’ browsers, change or delete database records, run commands on a server, or carry private data out through a link or image address.')}
{run('escape')}
{see('ethical-hacking', 'eh-xss', 'Cross site scripting defence', 'The Ethical Hacking (Defence) subject covers escaping, templating and Content Security Policy in depth.')}
''', kw=['improper output handling', 'LLM05', 'cross site scripting', 'XSS', 'escaping', 'untrusted output'])

K.lesson('where', 'Safe handling for each destination', f'''
{talk('The right check depends on where the output goes. In a web page, escape it or render markdown with a safe library that strips scripts, and set a Content Security Policy so the browser blocks anything you did not allow. In a database, never paste output into a query string. Use parameterised queries, and let the model pick from fixed options instead of writing SQL. In a shell, do not run model written commands at all, or run them inside a locked down sandbox with an allow list. For structured data, validate the output against a schema and reject anything that does not fit.')}
{table(['Destination', 'Danger', 'Safe handling'], [
    ['Web page', 'Scripts run in the browser', 'Escape, safe markdown renderer, Content Security Policy'],
    ['Database', 'Queries change or leak data', 'Parameterised queries, fixed query templates, read only users'],
    ['Shell or code runner', 'Commands harm the server', 'Avoid, or sandbox with no network and an allow list'],
    ['Email or chat message', 'Phishing links, data out', 'Link allow list, human approval'],
    ['Other programs (JSON)', 'Unexpected fields or values', 'Strict schema validation']])}
{run('links')}
{note('Markdown images are a quiet way out: when the chat window shows an image, the browser fetches its address, and the address can contain data. Allow images only from your own domains.', 'warn')}
''', kw=['Content Security Policy', 'markdown rendering', 'parameterised queries', 'sandbox', 'schema validation', 'link allow list', 'image exfiltration'])

K.lesson('rag', 'Securing retrieval: vector and embedding weaknesses', f'''
{talk('Retrieval augmented generation, or RAG, adds documents to the prompt so answers are grounded. That creates new risks, listed as LLM08 in 2025. Without access control, the search can pull a document the user is not allowed to see, and the model will happily summarise it. In shared systems, one customer’s data can leak into another’s results. Embeddings themselves are sensitive: research in 2023 showed text can often be rebuilt from its embedding, so protect vector databases like the original documents. And anyone who can add documents can plant false facts or hidden instructions, which researchers called PoisonedRAG in 2024.')}
{viz('asrag')}
{run('acl')}
{controls([
    ['Filter by permission before ranking', 'Forbidden text never reaches the model', 'Retriever'],
    ['Namespace per tenant', 'Customers never share an index', 'Vector database'],
    ['Encrypt and restrict the vector store', 'Embeddings treated as sensitive as the text', 'Data layer'],
    ['Control who can add documents', 'Review, source labels and signing for the corpus', 'Ingestion pipeline'],
    ['Scan documents on ingest', 'Flag hidden text and injection attempts', 'Ingestion pipeline']])}
''', kw=['RAG security', 'LLM08', 'vector database', 'access control', 'multi tenant', 'embedding inversion', 'PoisonedRAG', 'ingestion'])

K.lesson('misinfo', 'Misinformation: when the output is simply wrong', f'''
{talk('Not every bad output is an attack. Models can invent facts, citations or rules, which OWASP lists as LLM09 misinformation. In February 2024 a Canadian tribunal held Air Canada responsible after its chatbot told a grieving customer about a refund rule that did not exist. Defences: ground answers in retrieved, approved sources and show citations, let the model say it does not know, check that every claim in the answer is supported by a source, and keep a human in the loop where money, health or legal rights are involved.')}
{detect([
    ['Answer cites a source that was not retrieved', 'Citation checker', 'Block or regenerate'],
    ['Claim not supported by any source', 'Groundedness check', 'Show “I am not sure” and a link to a person'],
    ['Users flag a wrong answer', 'Feedback button', 'Review, fix the source, add to the eval set'],
    ['Policy question answered without retrieval', 'Trace logs', 'Force retrieval for policy topics']])}
{see('genai', 'ga-rageval', 'Evaluating RAG', 'The Generative AI subject shows how to measure faithfulness and citation accuracy.')}
''', kw=['misinformation', 'LLM09', 'hallucination', 'grounding', 'citations', 'Air Canada', 'groundedness'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows not to trust model output blindly. A student escapes output and validates it against schemas. A professional secures RAG with permission filters, tenant isolation and ingestion controls. An expert designs platforms where output can never reach a dangerous sink unchecked.')}
{ladder(
    '<p>Model answers can be wrong or tricked, so check them before using them.</p>',
    '<p>Escaping, parameterised queries, schema validation, link allow lists.</p>',
    '<p>Permission aware retrieval, tenant isolation, ingestion scanning, groundedness checks.</p>',
    '<p>Data flow labels from source to sink, platform policy engines, embedding privacy research.</p>')}
{grow('Distrust output.', 'Handle it safely.', 'Design safe output platforms.')}
{deep('source and sink thinking', '<p>Security engineers trace data from sources (where it enters, such as a user or a document) to sinks (where it can do harm, such as a database or a browser). Model output is a new source of untrusted data. Every path from it to a sink needs a check that fits that sink.</p>')}
''', kw=['beginner', 'expert', 'source and sink'])

K.lesson('recap', 'Chapter summary', f'''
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
