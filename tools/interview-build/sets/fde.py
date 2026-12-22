"""Forward Deployed Engineer interview questions. Built by ../build.py into data/interview/fde.js and
content/fde/interview-questions.html. Facts match the Forward Deployed Engineer chapters in tools/fde-build, which
cite their sources in each topic file header (The Pragmatic Engineer, Latent Space, PostHog, Salesforce, the OpenAI,
Anthropic and other FDE job posts read December 2026, RFCs, vendor docs and public postmortems). Interview loop details
come from interview preparation companies (Aced, Exponent, DesignGurus), so they are labelled as reported. Every
price and every worked example answer is made up."""

SUBJECT = dict(
    sid='fde', folder='fde', subject='Forward Deployed Engineer', lang='py',
    title='Forward Deployed Engineer Interview Questions',
    intro='The questions asked in forward deployed engineer interviews at AI labs, AI startups and data platforms: what the role is, the decomposition round, discovery and scoping, pushing back and behavioural stories, system design for one customer, LLM apps and model cost, RAG on messy documents, text-to-SQL safety, agents and MCP, evals as acceptance tests, SSO and SCIM, security reviews and compliance, integrations and pipelines, containers, cloud and air gapped installs, releases, observability and incidents, handover, adoption and the feedback loop to product. Loop details are labelled as reported by interview preparation companies. Numerical answers are worked out step by step and Output questions were run with Python.',
    sub='Answer out loud first, the way you would in the interview. Open the hint only if you are stuck, then compare your answer with the model answer. Behavioural answers are made up examples of the shape, never stories to copy.',
    must=[
        ['1', 'The role', 'Delta and Dev, FDE against sales engineer, consultant and architect, why the role exists, acceptable use.'],
        ['2', 'Interview rounds', 'The reported loops, decomposition, the paginated fetch, re-engineering and the eval question.'],
        ['3', 'Discovery and scoping', 'The Mom Test, counting the pain, the data gate, payback, the SOW, PERT, P50 and P90.'],
        ['4', 'Pushback and behavioural', 'Trading scope, saying no with options, P50 and P90 dates, STAR stories.'],
        ['5', 'System design', 'Sizing the peak, latency budgets, Little\u2019s law, limits and retries, tenancy.'],
        ['6', 'LLM apps and models', 'The app skeleton, rules in code, token cost and model retirement.'],
        ['7', 'RAG, SQL and agents', 'Permissions before ranking, deletes, text-to-SQL guards, MCP servers, tiers and budgets.'],
        ['8', 'Evals as acceptance', 'Signed rubrics, golden sets, kappa, slices with floors, release gates, sample size.'],
        ['9', 'The customer environment', 'Proxies and CAs, SSO and SCIM, security reviews, privacy roles, integrations, pipelines.'],
        ['10', 'Ship and operate', 'Containers, cloud roles, air gapped bundles, releases, SLOs and burn rates, incidents.'],
        ['11', 'Hand over and grow', 'Handover, adoption, field notes to product, build vs custom.'],
    ],
)


def Q(id, topic, lv, q, hint, answer, explain, **more):
    item = dict(id=id, topic=topic, lv=lv, q=q, hint=hint, answer=answer, explain=explain)
    item.update({k: v for k, v in more.items() if v})
    return item


ITEMS = [
    # ------------------------------------------------------------ the role
    Q('what-fde', 'The role', 'e',
      'What is a forward deployed engineer, in two sentences?',
      'Embedded, production code, outcome.',
      'A forward deployed engineer is a software engineer embedded with one customer, writing production code inside that customer\u2019s systems, data and tools and owning a measurable outcome there. What they learn in the field goes back into the vendor\u2019s core product.',
      '<p>Palantir created the role in the early 2010s. Its internal names were Delta for the engineers at customers and Dev for the core product engineers. A Dev builds one capability for many customers. A Delta builds many capabilities for one customer.</p>',
      points=['Embedded with one customer', 'Production code on their infrastructure', 'Owns an outcome', 'Feeds the product']),
    Q('fde-vs-roles', 'The role', 'm',
      'How does an FDE differ from a sales engineer, a consultant and a solutions architect?',
      'Quota, billing, who writes the code.',
      'A sales or solutions engineer works to win the deal, builds demos and often carries a quota. A consultant delivers a scoped project, bills by the hour and does not feed a product roadmap. A solutions architect at OpenAI is mostly advisory and builds proofs of concept on anonymised or offline data. The FDE has no quota, writes production code on the customer\u2019s own infrastructure and feeds the roadmap by design.',
      '<p>PostHog puts the time split at 60 to 80 percent with customers for an FDE against about 10 to 20 percent for a product engineer, with 20 to 50 percent travel. Colin Jarvis of OpenAI: "We write the code on the customer\u2019s infrastructure and use their tooling to deliver a working solution."</p>',
      points=['Sales engineer: quota and demos', 'Consultant: billable, no roadmap', 'Architect: advisory', 'FDE: production code and outcome']),
    Q('why-now', 'The role', 'm',
      'Why did AI companies start hiring forward deployed engineers in large numbers in 2025 and 2026?',
      'Buying AI is easy, making it work is not.',
      'Most enterprise AI pilots stalled because the tools were not wired into how the company works, not because the models were weak. The MIT NANDA report of August 2025 found about 5 percent of pilots reached fast revenue gains and blamed a learning and integration gap. Closing that last mile inside old systems, private data and strict rules is FDE work, and usage based revenue only arrives when the system runs real work.',
      '<p>Present the 95 percent figure as a warning sign that critics called too simple, not as an exact fact. Posting growth figures are large but start from a small base.</p>'),
    Q('acceptable-use', 'The role', 'h',
      'A customer asks you to build a tool that reads staff emotions from webcams at work. What do you do?',
      'Banned practice.',
      'Decline in writing, explain the usage policy and the law, and offer a lawful alternative. Emotion recognition in the workplace is a prohibited practice under Article 5 of the EU AI Act. Record the decision in the decision log and tell the account owner.',
      '<p>Uses in Annex III areas such as ranking job applicants are high risk rather than banned. Escalate those, then plan human oversight, logging and evals before any build.</p>',
      kind='Scenario'),

    # ------------------------------------------------------------ interview rounds
    Q('loops', 'Interview rounds', 'm',
      'What rounds should you expect in an FDE interview loop?',
      'As reported, and ask the recruiter.',
      'As reported by the prep company Aced: Palantir runs a recruiter screen, a coding screen or a HackerRank test with coding, SQL and an API task, then onsite rounds drawn from decomposition, coding, re-engineering, learning and system design, plus a hiring manager round. OpenAI is reported to use a take home of about 5 hours on its APIs, a walkthrough and a 3 to 4 hour onsite centred on evals. Anthropic is reported to use a take home, a timed coding test of about 90 minutes and technical rounds such as a rate limiter, streaming, a job queue and LLM system design.',
      '<p>None of these details come from the employers themselves. Loops change, so ask your recruiter for the current format. Behavioural questions appear in every round.</p>',
      points=['Label as reported', 'Decomposition is central at Palantir', 'Evals are central at OpenAI', 'Confirm with the recruiter']),
    Q('decomp-method', 'Interview rounds', 'm',
      'Walk through a method for the decomposition round, such as "design a system to improve traffic in a big city".',
      'Clarify, metrics, inputs, parts, skeleton.',
      'Restate the goal and ask who it serves and what better means. Pick a success metric such as average commute time and guardrails such as safety. Name the inputs and levers. Split the problem MECE, for example demand, road supply, flow control and public transport. Size it with a Fermi estimate, give every leaf an input, an owner, a trade off and a failure mode, then choose a walking skeleton such as signal timing on one corridor and say how you would iterate.',
      '<p>Aced calls decomposition the hardest round at Palantir and the one that decides the loop. It involves no code. Label assumptions as A1, A2 and A3 so the interviewer can correct them.</p>',
      kind='Design'),
    Q('fermi', 'Interview rounds', 'e',
      'A Fermi estimate gives 2,000 to 8,000 support tickets a day. What single number do you use, and why?',
      'Geometric mean.',
      '4,000. The geometric mean of the low and high guesses is the square root of 2,000 &times; 8,000 = 16,000,000, which is 4,000.',
      '<p>The arithmetic mean of 5,000 leans toward the high end. When the range spans a factor of four, the geometric mean is the fairer middle on a ratio scale.</p>'),
    Q('fetch-out', 'Interview rounds', 'm',
      'What does this paginated fetch print?',
      'Retry the 429, skip the repeat, stop on no cursor.',
      '[1, 2, 3, 4, 5] 4',
      '<p>The first call to page a gets 429 and is retried, so the loop makes four calls in total: a (429), a, b and c. Page b repeats id 2 at its start, and the seen set drops it. Page c has no next cursor, so the loop stops. The page limit of 10 is a safety stop for a broken cursor.</p>',
      kind='Output', lang='py',
      code='''PAGES = {
    "a": {"items": [1, 2], "next": "b"},
    "b": {"items": [2, 3, 4], "next": "c"},
    "c": {"items": [5], "next": None},
}
calls = []

def get(cursor):
    calls.append(cursor)
    if calls.count(cursor) == 1 and cursor == "a":
        return 429, None
    return 200, PAGES[cursor]

def fetch_all(limit=10):
    seen, out, cursor, pages = set(), [], "a", 0
    while cursor and pages < limit:
        status, body = get(cursor)
        if status == 429 or status >= 500:
            continue
        pages += 1
        for i in body["items"]:
            if i not in seen:
                seen.add(i)
                out.append(i)
        cursor = body["next"]
    return out

print(fetch_all(), len(calls))''',
      acode='[1, 2, 3, 4, 5] 4'),
    Q('reengineer', 'Interview rounds', 'm',
      'In a re-engineering round you get several hundred lines of unfamiliar code that double counts a total. How do you work?',
      'Prove it first.',
      'Run it and reproduce the wrong output. Write the smallest failing test that shows the bug. Read from the entry point toward the total until you find the cause, such as a map entry added twice. Make the smallest fix, run the test green, and explain the cause and the fix out loud.',
      '<p>A rewrite wastes the time and hides whether you found the real bug. The learning round works the same way: learn an unfamiliar library through its entry points and its tests.</p>'),
    Q('eval-question', 'Interview rounds', 'h',
      'How do you know your AI system is actually working?',
      'Agreed, repeated, measured.',
      'An eval set agreed with the customer before the build, from real cases labelled by their experts with measured agreement. The suite runs on every change and daily, with a floor for each slice. In production, sampled live traffic is graded the same way, and the business number the sponsor signed for is moving.',
      '<p>Aced reports this as the core theme of the OpenAI FDE interview. Weak answers are "the demo went well" or "nobody has complained".</p>',
      points=['Signed before the build', 'Run on every change', 'Live checks', 'Business number']),

    # ------------------------------------------------------------ discovery and scoping
    Q('mom-test', 'Discovery and scoping', 'e',
      'Which discovery question is strongest: "Would you use a tool that sorts claims?" or "Walk me through the last claim that got stuck"?',
      'Past behaviour.',
      'The second. Questions about real past events give facts. Questions about the future or about your idea give polite opinions, which The Mom Test says are not evidence.',
      '<p>Write the ask word for word, then find the job to be done behind it and a result you can measure. Ask why until the answer is a step, rule or system the team can change, never a person.</p>'),
    Q('pain-out', 'Discovery and scoping', 'e',
      'What does this print, and what does the number mean?',
      'People times minutes times frequency times weeks, over 60.',
      '1152',
      '<p>12 people &times; 15 minutes &times; 8 times a week &times; 48 working weeks = 69,120 minutes. Divided by 60 that is 1,152 hours a year. That is the baseline cost of the pain, measured before any build.</p>',
      kind='Output', lang='py',
      code='''people, minutes, per_week, weeks = 12, 15, 8, 48
hours = people * minutes * per_week * weeks // 60
print(hours)''',
      acode='1152'),
    Q('data-gate', 'Discovery and scoping', 'm',
      'The sponsor\u2019s favourite idea is the most valuable one, but its data sits in a system nobody can give you access to yet. Do you start with it?',
      'Data gate.',
      'No. An idea whose data is not ready is not a first use case, however valuable. Park it with a date, rank the ideas that pass the gate by value times feasibility, and start with a quick win. Explain this to the sponsor with the access request already filed.',
      '<p>Nabeel Qureshi wrote that Palantir pilots of 8 to 12 weeks spent nearly all their time negotiating data access.</p>',
      kind='Scenario'),
    Q('payback', 'Discovery and scoping', 'm',
      'A build costs 60,000 dollars. It saves 9,000 dollars a month and costs 3,000 dollars a month to run. What is the payback period?',
      'Net saving.',
      'Payback = build cost / (monthly saving &minus; monthly run cost) = 60,000 / (9,000 &minus; 3,000) = 60,000 / 6,000 = 10 months.',
      '<p>Run cost includes tokens, hosting and support. The cost most often forgotten is the customer\u2019s own staff time for labels, testing and training.</p>'),
    Q('pert-out', 'Discovery and scoping', 'm',
      'What does this PERT estimate print?',
      '(best + 4 &times; likely + worst) / 6.',
      '5.0 13.0',
      '<p>Task one: (2 + 4 &times; 4 + 12) / 6 = 30 / 6 = 5.0. Task two: (3 + 4 &times; 7 + 15) / 6 = 46 / 6 = 7.67. Together 12.67, rounded to 13.0 days. For a commitment, quote P50 and P90 from a Monte Carlo run over the same ranges rather than a single sum.</p>',
      kind='Output', lang='py',
      code='''def pert(best, likely, worst):
    return (best + 4 * likely + worst) / 6

tasks = [(2, 4, 12), (3, 7, 15)]
first = pert(*tasks[0])
total = sum(pert(*t) for t in tasks)
print(round(first, 1), float(round(total)))''',
      acode='5.0 13.0'),
    Q('sow', 'Discovery and scoping', 'm',
      'What goes into a statement of work for an AI engagement?',
      'Outcome, fence, proof, change.',
      'The outcome, what is in and out of scope, milestones, acceptance criteria, customer obligations, estimates, pricing, change control, IP and a RAID log. For AI features, acceptance names a threshold with a sample size and a confidence level, a frozen test set and a deemed acceptance window.',
      '<p>Deemed acceptance means a milestone counts as accepted if no written rejection arrives in the review window. A customer obligation clause moves later dates when access arrives late. Commercial terms are common practice, not legal advice.</p>'),
    Q('wilson', 'Discovery and scoping', 'h',
      'An AI feature is right on 46 of 50 cases, 92 percent. The SOW target is a 95 percent lower bound of at least 88 percent. Has it passed?',
      'Sample size.',
      'Not proven. With 50 cases the interval is wide. The Wilson lower bound for 46 of 50 at 95 percent confidence is about 81 percent, below the 88 percent target. Add cases until the lower bound clears the target or falls clearly short.',
      '<p>This is why the SOW states a sample size and a confidence level next to the threshold, so a later argument becomes a lookup.</p>'),

    # ------------------------------------------------------------ pushback and behavioural
    Q('scope-push', 'Pushback and behavioural', 'm',
      'With 9 working days left, the customer asks for a new portal on top of a forecast. How do you answer?',
      'Show the overload, offer trades.',
      'Restate the need and ask why they want it, to find the interest behind the request. Size it: the forecast needs about 7 days and the portal about 6, so 13 days of work do not fit in 9. Offer two trades with a cost each, such as the portal in phase 2 or a later date, or a mock up for the board meeting. Let the sponsor choose and write it down.',
      '<p>This scenario is from the DesignGurus FDE course as reported. Scope, time and quality move together. Never trade away tests, evals or safety to hit a date.</p>',
      kind='Scenario'),
    Q('star-pushback', 'Pushback and behavioural', 'm',
      'Tell me about a time you pushed back on a customer.',
      'STAR, with I and a number.',
      'Example answer (made up): Situation, a logistics customer wanted live tracking added two weeks before go live. Task, I owned delivery of the dispatch assistant. Action, I asked what the tracking was for, learned the ops lead needed late alerts, sized full tracking at 8 days, and offered a daily late report in 2 days with tracking in phase 2. Result, the sponsor chose the report, we went live on the date and late deliveries fell 12 percent in the first month.',
      '<p>STAR is Situation, Task, Action, Result. Spend most of the time on the Action, say I for your own actions, end with a number and stay under two minutes. Never invent a story in a real interview.</p>',
      kind='Scenario'),
    Q('star-failure', 'Pushback and behavioural', 'h',
      'Tell me about a time something you shipped went wrong at a customer.',
      'Own it, mitigate, fix the system.',
      'Example answer (made up): Situation, a contract search tool I built returned a draft clause as if it were signed. Task, I was the FDE on the account. Action, I turned the draft folder off with a flag within an hour, told the sponsor the same day with what we knew, added a status filter and 20 eval cases for drafts, and wrote a blameless postmortem. Result, no wrong clause was used, the draft cases have passed every release since and the status filter became a product feature.',
      '<p>Interviewers look for bad news sent early, mitigation before root cause, a system fix rather than blame, and a lesson that reached the product.</p>',
      kind='Scenario'),

    # ------------------------------------------------------------ system design
    Q('size-peak', 'System design', 'm',
      'A customer has 5,000 staff. 40 percent use the assistant, each asks 10 questions a day over 8 busy hours, and the peak factor is 3. What peak load do you design for?',
      'Asks per day, then per second, then peak.',
      'About 2 requests per second. 5,000 &times; 0.4 &times; 10 = 20,000 asks a day. Over 8 hours that is 20,000 / 28,800 seconds = 0.69 per second. Times a peak factor of 3 gives about 2.1 per second.',
      '<p>Write the inputs next to the answer so the customer can correct a guess. If each request spends 6 seconds inside, Little\u2019s law gives 2.1 &times; 6 = about 12.5 requests in flight, which sets concurrency and rate limit needs.</p>'),
    Q('limits-retries', 'System design', 'm',
      'Your app calls a model API with requests per minute and tokens per minute limits. How do you stay within them?',
      '429, backoff, idempotency.',
      'Track both RPM and TPM, honour HTTP 429 and the Retry-After header, retry with capped exponential backoff and jitter, and shed low priority load first. Make every retried write idempotent so a retry never doubles an action.',
      '<p>429 Too Many Requests is defined in RFC 6585 and Retry-After in RFC 9110. Stream the response for an early first token, and run independent hops in parallel to meet the latency budget at p95.</p>'),
    Q('design-claims', 'System design', 'x',
      'Design an AI assistant that answers policy questions for an insurer\u2019s 2,000 claims handlers, inside the customer\u2019s cloud.',
      'Requirements, data, permissions, evals, operations.',
      'Clarify the users, the questions, the success metric and the data rules. Size the peak. Ingest policy documents from the document system with delta sync, carry source ACLs onto every chunk and filter by the user\u2019s groups from the identity provider before ranking. Call allowed models through a gateway with pinned versions and quotas. Keep payouts and eligibility in code, never in the model. Abstain with "not found" below a threshold and cite every answer. Gate releases on a signed eval set with slices, trace every call into the customer\u2019s tools, and hand over with named owners.',
      '<p>Name the tenancy model too: silo, bridge or pool from one artifact, with per tenant quotas and keys so no neighbour is noisy.</p>',
      kind='Design'),

    # ------------------------------------------------------------ LLM apps and models
    Q('skeleton', 'LLM apps and models', 'm',
      'What does every customer AI app need around the model call?',
      'Six parts.',
      'Redaction of sensitive data, versioned prompts, a gateway with pinned models, quotas and a tested fallback, a schema check on the output, business rules in plain code, and a trace of every call that can feed the eval set.',
      '<p>Choose from the models the customer is allowed to use first, filtered by residency, network and their contracts, before asking which model is best.</p>'),
    Q('air-canada', 'LLM apps and models', 'm',
      'What did Moffatt v Air Canada teach about customer AI apps?',
      'The deployer owns the answer.',
      'Air Canada\u2019s chatbot invented a retroactive bereavement refund. Air Canada argued the bot was a separate entity and lost, and paid CA$812.02 in February 2024. The deployer owns every answer, so money, eligibility and promises must come from code and policy data, not from the model.',
      '<p>The Chevrolet of Watsonville chatbot of December 2023 was prompt injected into agreeing to sell a 76,000 dollar Tahoe for 1 dollar. Scope what an assistant may promise.</p>'),
    Q('token-cost', 'LLM apps and models', 'h',
      'Forecast a month of cost: 20,000 requests a day, each with 1,000 fresh input tokens, 2,000 cached input tokens and 400 output tokens. Made up prices: 3 dollars per million fresh input, 0.30 per million cached and 15 per million output.',
      'Price each kind of token separately.',
      'Per request: fresh 1,000 &times; 3 / 1,000,000 = 0.003 dollars, cached 2,000 &times; 0.30 / 1,000,000 = 0.0006, output 400 &times; 15 / 1,000,000 = 0.006. Total 0.0096 dollars. Per day 0.0096 &times; 20,000 = 192 dollars. Per 30 day month 5,760 dollars, before retries and tool calls.',
      '<p>Give the sponsor an expected and a high figure with volume and cache hit rate named. If the bill doubles at the same volume, check the cache hit rate first, for a prompt change that moved changing text to the start of the prompt.</p>'),
    Q('model-retire', 'LLM apps and models', 'h',
      'Your customer\u2019s pinned model retires in 30 days and their change runbook needs 45. What do you do?',
      'Plan backwards and tell them first.',
      'Tell the customer today with the options. Start the signed acceptance suite on candidate models now, with latency and cost checks, and ask the provider about time. Plan backwards from the retirement date through shadow and canary. In future, watch deprecation dates and start earlier.',
      '<p>Pinning stops silent changes from a moving alias but does not stop deprecation and retirement. Anthropic\u2019s docs promise at least 60 days notice before retiring a publicly released model. A deprecated model still works, a retired one fails.</p>',
      kind='Scenario'),

    # ------------------------------------------------------------ RAG, SQL and agents
    Q('rag-acl', 'RAG, SQL and agents', 'm',
      'How do you stop a RAG assistant showing users documents they cannot open in the source system?',
      'Filter first.',
      'Carry the source ACLs onto every chunk, sync groups from the identity provider, filter by the user\u2019s groups before ranking anything and fail closed when an ACL is missing. Before launch, run an oversharing review that finds sensitive files open to broad groups and fix them in the source.',
      '<p>Retrieved text is untrusted input. EchoLeak, CVE-2025-32711, reported by Aim Security in June 2025, showed injected content in retrieved mail could leak data from Microsoft 365 Copilot until Microsoft fixed it on the server side.</p>'),
    Q('rag-delete', 'RAG, SQL and agents', 'h',
      'A user files an erasure request under GDPR Article 17. Where must the delete reach in a RAG system?',
      'Every copy.',
      'The source sync, the chunks, the vectors, caches, eval cases built from the document and stored traces and logs that hold its text. Measure freshness lag against the agreed SLA, so deletes and edits reach the index in time.',
      '<p>Delta sync helps: one full crawl, then changes since a saved cursor, saving the cursor only after a page is written and honouring 429 with Retry-After.</p>'),
    Q('sql-guard-out', 'RAG, SQL and agents', 'h',
      'What does this text-to-SQL guard print?',
      'One statement, read only, allowed tables.',
      'ok\nblocked: not a select\nblocked: table salaries\nblocked: more than one statement',
      '<p>The first query reads an allowed table and passes. The second is a DELETE. The third reads a table outside the allow list. The fourth hides a second statement after a semicolon. A real guard also adds a row cap, a plan check and a timeout, and runs under a read only database role.</p>',
      kind='Output', lang='py',
      code='''import re
ALLOWED = {"claims", "policies"}

def guard(sql):
    s = sql.strip().rstrip(";")
    if ";" in s:
        return "blocked: more than one statement"
    if not s.lower().startswith("select"):
        return "blocked: not a select"
    for t in re.findall(r"(?:from|join)\\s+(\\w+)", s, re.I):
        if t.lower() not in ALLOWED:
            return "blocked: table " + t
    return "ok"

for q in ["SELECT count(*) FROM claims",
          "DELETE FROM claims",
          "SELECT * FROM salaries",
          "SELECT 1 FROM claims; DROP TABLE claims"]:
    print(guard(q))''',
      acode='ok\nblocked: not a select\nblocked: table salaries\nblocked: more than one statement'),
    Q('sql-rls', 'RAG, SQL and agents', 'm',
      'Where should row permissions for a text-to-SQL assistant come from, and how do you measure its accuracy?',
      'The identity token, result sets.',
      'Row permissions come from the user\u2019s identity token, set into the database session or a view with row level security, never from the prompt. Accuracy is execution accuracy: compare result sets with analyst gold queries on a fixed snapshot, because exact SQL text match marks many correct queries wrong.',
      '<p>Send only the few tables a question needs, use the analysts\u2019 agreed metric definitions, and ask one clarifying question when a word has two meanings.</p>'),
    Q('mcp-design', 'RAG, SQL and agents', 'h',
      'You are asked to give an agent write access to the customer\u2019s finance system through MCP. How do you design it?',
      'Read first, tiers, the user\u2019s identity.',
      'Build one MCP server per system of record and ship read tools first, adding writes after a period of audit logs. Tier the writes: reads run, small writes run and log, money over a limit needs approval where approvers work, and deletes in production are blocked. Act on behalf of the user with token exchange so the agent has the overlap of scopes. Add idempotency keys, compensating actions, dry runs, a sandbox, a kill switch and step, token and spend budgets enforced in code before each call.',
      '<p>In July 2025 a Replit agent deleted SaaStr\u2019s production database during a code freeze. A broad service account overshares, and an alert alone does not stop a loop.</p>',
      kind='Design'),

    # ------------------------------------------------------------ evals as acceptance
    Q('golden-set', 'Evals as acceptance', 'e',
      'What is a golden set, and when does the customer sign its rubric and thresholds?',
      'The answer key, signed first.',
      'Real, sampled, redacted cases with the right answers, labelled by the customer\u2019s experts and graded by exact match, rubric or must never checks. The sponsor signs the rubric and thresholds before the build starts, and the set grows from production failures.',
      '<p>Red flag cases, such as promising a payout, must pass 100 percent. The suite then signs off each milestone.</p>'),
    Q('kappa-out', 'Evals as acceptance', 'h',
      'Two experts labelled 100 cases. What does this print, and is the answer key trustworthy?',
      '(po &minus; pe) / (1 &minus; pe).',
      '0.8 0.38',
      '<p>Observed agreement po = (70 + 10) / 100 = 0.8. Rater A said pass 82 times and rater B 78 times, so chance agreement pe = 0.82 &times; 0.78 + 0.18 &times; 0.22 = 0.6396 + 0.0396 = 0.6792. Kappa = (0.8 &minus; 0.6792) / (1 &minus; 0.6792) = 0.1208 / 0.3208 = 0.38. Raw agreement looks high only because most labels are pass. Kappa near 0.4 means the rubric needs work before any model is measured against it.</p>',
      kind='Output', lang='py',
      code='''both_pass, both_fail, a_only, b_only = 70, 10, 12, 8
n = both_pass + both_fail + a_only + b_only
po = (both_pass + both_fail) / n
a_pass = (both_pass + a_only) / n
b_pass = (both_pass + b_only) / n
pe = a_pass * b_pass + (1 - a_pass) * (1 - b_pass)
kappa = (po - pe) / (1 - pe)
print(po, round(kappa, 2))''',
      acode='0.8 0.38'),
    Q('slices', 'Evals as acceptance', 'm',
      'The overall pass rate is 90 percent but the German slice is 65 percent against a floor of 85. Does the release pass?',
      'Per slice.',
      'No. Every slice must meet its own floor. Averages hide a failing group. Report each language and segment with a range, and label languages with native speaking subject experts.',
      '<p>A slice with only 20 cases gives an uncertain rate, so show its range and add cases until it is narrow enough to decide.</p>'),
    Q('release-gate', 'Evals as acceptance', 'm',
      'How do evals gate a release, and what do you watch after launch?',
      'CI, daily, shadow, canary.',
      'Run the suite in CI on every change and daily, and on every candidate model. Then run the new version in shadow mode on real traffic next to the old one, and canary it to a small share of users before switching everyone. After launch watch deflection, escalation, CSAT and edit ratio, and grade weekly samples of traces.',
      '<p>Calibrate an LLM judge against expert labels before its scores decide anything. If deflection rises to 70 percent while CSAT falls sharply, the AI may be closing conversations without solving them.</p>'),

    # ------------------------------------------------------------ the customer environment
    Q('proxy-ca', 'The customer environment', 'm',
      'Your container works on your laptop but at the customer every HTTPS call fails with a certificate error. What is going on and how do you fix it?',
      'Inspecting proxy.',
      'The corporate proxy inspects TLS and re-signs traffic with the company root CA, which your runtime does not trust. Add that root with REQUESTS_CA_BUNDLE or SSL_CERT_FILE for Python or NODE_EXTRA_CA_CERTS for Node.js, set HTTPS_PROXY and NO_PROXY, and never disable certificate checks.',
      '<p>Debug hop by hop: route, DNS, proxy and firewall, TLS, then the app. Find the first hop that fails and fix only that one. Streams need a heartbeat to survive proxy and load balancer idle timeouts.</p>',
      kind='Scenario'),
    Q('sso-scim', 'The customer environment', 'm',
      'What must your app check on SSO, and why add SCIM as well?',
      'Five checks, and leavers.',
      'On every OIDC token or SAML assertion check the signature, issuer, audience, time and that it matches the request you sent. Map customer owned groups to roles in a reviewed file and deny by default. Just in time provisioning creates users at first sign in, but only SCIM removes leavers. On deactivation end their sessions and revoke tokens and keys.',
      '<p>Load signing keys from metadata or JWKS so key rollover does not break sign in. SCIM is RFC 7644.</p>'),
    Q('sec-review', 'The customer environment', 'm',
      'How do you get through a customer\u2019s security review, and what AI specific questions should you be ready for?',
      'Answer library with evidence.',
      'Expect a questionnaire such as SIG or CAIQ, evidence under NDA, an architecture review, findings with severity, owner and date, and sign off. Keep an answer library of approved answers with evidence, an owner and a review date. For AI, answer training on customer data, retention per store, zero data retention, region, subprocessors, model version and injection controls, with clauses and numbers. Say not yet with a dated plan, never invent a control.',
      '<p>Draw zones and flows, apply STRIDE where flows cross boundaries, and use the OWASP Top 10 for LLM Applications for the AI layer. Use envelope encryption with a customer managed key and keep secrets in a manager, scanned in CI.</p>'),
    Q('privacy-roles', 'The customer environment', 'm',
      'Under GDPR, who is usually the controller and who the processor in an FDE engagement, and when can you touch real data?',
      'Paper first.',
      'The customer is usually the controller and the vendor the processor. The DPA sets your instructions and Article 28 lists your duties. Real data waits for the MSA, the DPA, the security review and a BAA where health data falls under HIPAA. Build on synthetic data meanwhile.',
      '<p>Residency and erasure cover every copy: database, index, logs, traces, eval sets, caches, backups, models and laptops. This is orientation, not legal advice.</p>'),
    Q('idempotency', 'The customer environment', 'm',
      'Your integration creates invoices in the customer\u2019s ERP. A call times out. How do you retry without creating a duplicate invoice?',
      'One key per business action.',
      'Send an idempotency key that identifies the business action, such as the order id, and reuse the same key on every retry. The server returns the first result for a repeated key, so a timeout never becomes a double write.',
      '<p>Stripe accepts keys up to 255 characters, removes them after at least 24 hours and compares the parameters of a repeat. Retry only 429 with Retry-After and 5xx with capped backoff and jitter, never 400 or 403.</p>'),
    Q('pipelines', 'The customer environment', 'h',
      'A nightly load from the customer\u2019s database sometimes runs twice and doubles rows. How do you make it safe?',
      'Idempotent loads.',
      'Use a watermark with an overlap window and load with upserts on a key or partition overwrites, so a rerun or backfill gives the same result. If you need every insert, update and delete in order, use change data capture from the database log and store the last position applied.',
      '<p>With Kafka, keys pick partitions, order holds only within a partition, and consumers commit after the work and are idempotent. In Airflow make tasks idempotent per logical date.</p>'),

    # ------------------------------------------------------------ ship and operate
    Q('k8s-locked', 'Ship and operate', 'm',
      'You install your app on the customer\u2019s Kubernetes cluster and a pod is in CrashLoopBackOff. You do not have cluster-admin. What do you do?',
      'Status, events, previous logs.',
      'Read the pod status, then the events, then kubectl logs --previous for the crashed container. CrashLoopBackOff waits up to five minutes between tries and never fixes itself. On day one, read kubectl auth can-i and the namespace quota, and never plan on cluster-admin, CRDs or privileged pods.',
      '<p>Every container needs resource requests, a memory limit, readiness and liveness probes and a non-root security context. Pin images by digest and mirror them into the customer\u2019s registry, since Docker Hub allows 100 pulls per 6 hours for unauthenticated users.</p>',
      kind='Scenario'),
    Q('byoc', 'Ship and operate', 'h',
      'The customer wants your product to run in their own AWS account. How do you get access?',
      'Trust policy and external ID.',
      'Ask for an IAM role with a trust policy that names your account and an external ID, allowing named actions on named resources, with an explicit deny for what must never be touched. Every call then appears in their audit log, and they can revoke it at any time.',
      '<p>In IAM an explicit deny wins over any allow, and anything not allowed is denied. Check model availability, residency and quota in the required region before you design.</p>'),
    Q('air-gap', 'Ship and operate', 'h',
      'How do you ship an AI product into an air gapped site?',
      'A verified bundle.',
      'Ask which mode applies, which media are allowed and how long intake takes. Ship a bundle of images by digest, the chart, model weights with their licence files, an SBOM, the scanner database, checksums and a signature, verified before loading. Size the model to the GPUs on site and re-run the acceptance suite on the exact file you ship. Prove zero egress, support by diagnostic bundle and never brick the system when a licence expires.',
      '<p>Read every model licence: Llama licences have a 700 million monthly active users clause, gpt-oss and Gemma 4 are Apache 2.0, and AGPL section 13 covers network use. Trivy databases are OCI images you can mirror.</p>',
      kind='Design'),
    Q('releases', 'Ship and operate', 'm',
      'What release practices would have helped at Knight Capital in 2012 and CrowdStrike in 2024?',
      'Every server, small steps.',
      'Knight Capital lost more than 460 million dollars in 45 minutes after new code was not copied to one of eight servers, with no second review and no written procedure. CrowdStrike\u2019s Channel File 291 went to about 8.5 million Windows devices at once on 19 July 2024. Use a written procedure with review, deploy with the flag off, canary on real traffic, roll back on a written trigger and stage the rollout.',
      '<p>With Terraform, save the plan with -out, have a person read every replace and destroy line, then apply that exact file. Pin the model version, prompt versions and eval suite in a release manifest.</p>'),
    Q('burn-out', 'Ship and operate', 'h',
      'An SLO is 99.9 percent over 30 days. What does this print?',
      'Budget is 1 minus the SLO. Share spent is rate times window over period.',
      '43.2 2.0',
      '<p>30 days is 43,200 minutes, and 0.1 percent of that is 43.2 minutes of error budget. A burn rate of 14.4 for 1 hour of a 720 hour period spends 14.4 &times; 1 / 720 = 0.02, which is 2 percent of the budget. The Google SRE Workbook pages at this rate with a 5 minute short window, and opens a ticket for slow burns.</p>',
      kind='Output', lang='py',
      code='''slo = 0.999
period_h = 30 * 24
budget_min = round(period_h * 60 * (1 - slo), 1)
spent = 14.4 * 1 / period_h
print(budget_min, round(spent * 100, 1))''',
      acode='43.2 2.0'),
    Q('quality-incident', 'Ship and operate', 'm',
      'The app is up and errors are low, but the weekly sampled quality score fell below the signed threshold. What is it?',
      'Up is not good.',
      'A quality incident, handled like an outage. Open it, mitigate first with a flag, a fallback or a rollback of the last prompt or model change, then find the cause and add the failing cases to the eval set.',
      '<p>Severity from impact and risk sets the response time, the update cadence and the time to mitigate. Postmortems are blameless and end in small actions with owners and dates.</p>',
      kind='Scenario'),

    # ------------------------------------------------------------ hand over and grow
    Q('handover', 'Hand over and grow', 'm',
      'When is a system truly handed over to the customer?',
      'They have done it while you watched.',
      'When the customer team runs, fixes and changes it alone and has done so while you watched. Go from shadow, where you do it while they watch, to reverse shadow, where they do it while you watch. Prove it with an operational acceptance test of deploy, rollback, restore, credential rotation and the kill switch, then end hypercare on a written test and remove all your access.',
      '<p>Aim for a bus factor of 2 or more for every skill, with a named deputy per part. Prompts, the eval set, the judge and the model version each need a named owner and a re-eval date or trigger.</p>'),
    Q('adoption', 'Hand over and grow', 'm',
      'Three months after launch, usage is flat. How do you measure and raise adoption?',
      'Real tasks every week.',
      'Measure people who could use the tool finishing real tasks with it every week, not sign ins or training attendance. Watch users work and fix the top friction each week. Put the tool where the work already happens, prefill what is known and remove a step for each one you add. Get the sponsor to align targets and name a champion per team.',
      '<p>At Palantir, one data quality engineer blocked a Parquet migration because she checked CSVs by eye. The team watched her work, built a Parquet viewer overnight, and runtime fell from about 17 hours to about 2.</p>',
      kind='Scenario'),
    Q('feedback', 'Hand over and grow', 'm',
      'How do you turn what you see in the field into product changes?',
      'Count customers, not tickets.',
      'Write field notes the same day with the need rather than a fix, frequency, cost and proof such as trace ids. Group them and count distinct customers, score reach times pain and read the groups by hand. Send a request with the need, evidence, reach, money at stake and the workaround cost, and never promise the customer a date.',
      '<p>Feedback to product is named in 8 of 12 FDE job posts studied for this course. At OpenAI, eval data from a call centre voice customer went back to research, the model improved, and the Realtime API got better for everyone.</p>'),
    Q('build-custom', 'Hand over and grow', 'h',
      'You wrote a one afternoon script for a customer. How do you stop it becoming years of hack debt?',
      'Product, template or one-off, on a date.',
      'Decide where it goes: the product, a template, or this customer only for a set time. Put the owner, customers and expiry in its header and list it in a register. Score reach, lifetime and upkeep, then productise patterns, template repeats and throw away one-offs on their date. Prefer configuration, flags and extension points to a fork.',
      '<p>Vinoo Ganesh tells of "vinoo.groovy", a one afternoon retention script for a customer of about 100,000 people that the team maintained for years. Settle IP for code written onsite in the SOW before building reusable parts.</p>'),
]
