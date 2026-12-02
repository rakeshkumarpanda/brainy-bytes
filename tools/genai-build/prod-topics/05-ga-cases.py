# Production 2.2: case studies. Checked against Klarna's press release (February 2024: 2.3 million conversations in the
# first month, two thirds of customer service chats, the work of about 700 full time agents, errands resolved in under
# 2 minutes instead of 11) and later 2025 reports that Klarna was again hiring human agents for quality, OpenAI's case
# study of Morgan Stanley's GPT-4 assistant over about 100,000 documents with evals (2023), Peng et al. 2023 (GitHub
# Copilot experiment, 55.8% faster), Duolingo Max (March 2023), Be My Eyes Virtual Volunteer (2023), Jugalbandi by
# AI4Bharat and Microsoft (2023), Mata v. Avianca (June 2023, lawyers fined 5,000 dollars for invented cases), and the
# Moffatt v. Air Canada decision (February 2024).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-cases')
K = Kit()

K.code('roi', r'''
# A simple business case for a support assistant
tickets_per_month = 40_000
share_handled = 0.5                 # half the tickets solved without a person
minutes_saved = 8                   # agent minutes saved per handled ticket
agent_cost_per_hour = 6.0           # dollars, example value
llm_cost_per_ticket = 0.03          # dollars
build_cost = 30_000                 # one time, dollars

handled = tickets_per_month * share_handled
saving = handled * minutes_saved / 60 * agent_cost_per_hour
running = tickets_per_month * llm_cost_per_ticket
net = saving - running
print(f"monthly saving ${saving:,.0f}, running cost ${running:,.0f}, net ${net:,.0f}")
print(f"pays back the build in {build_cost / net:.1f} months")
''')

K.code('fit', r'''
# Score candidate use cases: value, risk and how ready the data is (1 to 5 each)
cases = {
    "Support answers from help articles": (5, 2, 5),
    "Medical diagnosis for patients":      (5, 5, 2),
    "Summaries of internal meetings":      (3, 2, 4),
    "Automatic loan approval":             (4, 5, 3),
    "Code review comments":                (4, 2, 4),
}
for name, (value, risk, data) in sorted(cases.items(), key=lambda kv: -(kv[1][0] + kv[1][2] - kv[1][1])):
    score = value + data - risk
    tag = "start here" if score >= 7 else "later, with humans in charge" if score >= 4 else "avoid for now"
    print(f"{score:3d}  {name:38s} {tag}")
''')

K.code('lessons', r'''
# Lessons from real failures, as checks you can run on a design
design = {"grounded_in_sources": True, "shows_citations": False, "human_handoff": True,
          "policy_answers_checked": False, "people_review_legal_text": True}
CHECKS = [
    ("grounded_in_sources", "Answers come from real documents (Air Canada, 2024)"),
    ("shows_citations", "Users can see the source of each claim"),
    ("policy_answers_checked", "Policy and price answers are tested against the real policy"),
    ("people_review_legal_text", "A person checks legal citations (Mata v. Avianca, 2023)"),
    ("human_handoff", "Hard or upset cases go to a person (Klarna, 2025)"),
]
for key, why in CHECKS:
    print("OK  " if design.get(key) else "FIX ", why)
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('support', 'Customer support at scale', f'''
{talk('Customer support was one of the first big uses of GenAI. In February 2024 the Swedish payments company Klarna said its AI assistant handled 2.3 million conversations in its first month, two thirds of all its customer service chats, the work of about 700 full time agents, and solved errands in under 2 minutes instead of 11. It worked because most questions were repeat questions with answers in Klarna’s own help content, and the assistant could check order and payment data through tools. In 2025 Klarna said it would again hire human agents, because customers still needed a person for some problems and quality mattered more than cost. The lesson is that the best designs let AI handle the routine work and hand people the hard and emotional cases.')}
{viz('gacase')}
{run('roi')}
{note('Numbers in company announcements are claims made by the company. Treat them as useful examples, and measure your own results.', 'tip')}
''', kw=['case study', 'customer support', 'Klarna', 'AI assistant', 'human handoff', 'return on investment'])

K.lesson('knowledge', 'Knowledge assistants and coding', f'''
{talk('Morgan Stanley built an assistant in 2023 that lets its financial advisors ask questions over about 100,000 internal research documents, using GPT-4 with retrieval. They described a strong evaluation process, with experts grading answers before rollout, as the key to trust. Coding assistants are another large success. In a 2023 study of GitHub Copilot, developers asked to write an HTTP server in JavaScript finished 55.8 percent faster with the assistant than without. Since then coding agents that edit many files, run tests and open pull requests have spread quickly. Both cases share a pattern: the AI drafts, a skilled person checks, and the work is grounded in real documents or real tests.')}
{table(['Case', 'What it does', 'Why it works'], [
    ['Morgan Stanley advisor assistant (2023)', 'Answers from about 100,000 research documents', 'RAG plus expert evals before launch'],
    ['GitHub Copilot study (2023)', 'Code suggestions in the editor', 'Fast feedback, tests and a developer checking'],
    ['Coding agents', 'Plan, edit files, run tests, open pull requests', 'Tests are a verifiable reward and a check'],
    ['Meeting and document summaries', 'Notes, actions and drafts', 'Low risk, saves time, a person reviews']])}
{see('genai', 'ga-rag', 'The RAG pipeline', 'RAG 1.2 shows how assistants like this find and cite documents.')}
''', kw=['knowledge assistant', 'Morgan Stanley', 'enterprise search', 'coding assistant', 'GitHub Copilot', 'coding agents', 'productivity study'])

K.lesson('people', 'Education, accessibility and India', f'''
{talk('Duolingo launched Duolingo Max in March 2023 with GPT-4 features that explain why an answer was wrong and let learners practise conversations by role play. Be My Eyes, an app that connects blind and low vision people with sighted volunteers, added a Virtual Volunteer in 2023 that describes photos using GPT-4’s vision. In India, Jugalbandi, built in 2023 by AI4Bharat with Microsoft, was a WhatsApp chatbot that let people ask about government schemes by voice or text in Indian languages, joining speech recognition, translation and a language model. Such projects show the biggest benefits often reach people who were badly served before, if the system works in their language and on the phones they already use.')}
{table(['Case', 'Who it helps', 'Key parts'], [
    ['Duolingo Max (2023)', 'Language learners', 'Explanations and role play conversations'],
    ['Be My Eyes Virtual Volunteer (2023)', 'Blind and low vision people', 'Vision model describes photos'],
    ['Jugalbandi (2023)', 'Citizens asking about government schemes', 'Speech, Indian language translation, RAG, WhatsApp'],
    ['Farmer and health helplines', 'Rural users', 'Voice first, local languages, trusted sources']])}
{lab('Plan a helpline', 'Pick one public service in your state, such as a scholarship or a crop insurance scheme. Use the animation’s “Farmer helpline” design as a guide. List the official documents you would use, the languages needed, how a user would reach it, what must never be answered by AI alone, and how you would test it with 20 real questions.')}
''', kw=['Duolingo Max', 'education', 'Be My Eyes', 'accessibility', 'Jugalbandi', 'AI4Bharat', 'Indian languages', 'WhatsApp bot', 'public services'])

K.lesson('fails', 'When things went wrong', f'''
{talk('Failures teach as much as successes. In June 2023, in the Mata v. Avianca case in New York, lawyers filed a brief with court cases that ChatGPT had invented, and were fined 5,000 dollars. In February 2024 a Canadian tribunal made Air Canada pay a passenger after its chatbot described a refund rule that did not exist, and rejected the idea that the chatbot was responsible for itself. In December 2023 a car dealer’s chatbot was talked into “agreeing” to sell a car for one dollar. The common causes were answers not grounded in real sources, no human check where it mattered, and bots allowed to say things the business never approved.')}
{run('lessons')}
{steps('Lessons from the failures', [
    'Ground answers in real documents and show sources.',
    'Test policy, price and legal answers against the real thing.',
    'Keep a person in charge of high stakes outputs.',
    'Limit what the bot may promise or do.',
    'Tell users it is AI and give an easy way to reach a person.'])}
''', kw=['AI failures', 'Mata v. Avianca', 'hallucinated citations', 'Air Canada', 'chatbot liability', 'lessons learned'])

K.lesson('choose', 'Choosing good use cases', f'''
{talk('A good first GenAI project has high value, low risk and data that is ready. Value means many people save real time or get a better result. Risk means what happens when the AI is wrong: a weak meeting summary is a small problem, a wrong medical or loan decision is a big one. Ready data means the documents, tickets or code already exist and are clean enough. Start where value and data are high and risk is low, measure results honestly against the old way, and only then move to harder cases, with people in charge of decisions.')}
{run('fit')}
{table(['Good first projects', 'Wait until you are ready'], [
    ['Support answers from help articles, with handoff', 'Automatic medical or legal advice'],
    ['Internal document search with citations', 'Automatic hiring, loan or exam decisions'],
    ['Drafting emails, notes and code for review', 'Agents that pay, delete or send without approval'],
    ['Classifying and routing tickets', 'Anything without a way to measure quality']])}
''', kw=['use case selection', 'value and risk', 'data readiness', 'pilot', 'business case'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can name real uses of GenAI and real failures. A student can explain why a case worked and sketch its design. A professional picks use cases by value, risk and data, builds a business case and measures results. An expert leads programs across a company, learns from incidents, and decides where AI should and should not be used.')}
{ladder(
    '<p>Real uses: support, knowledge, coding, education, accessibility. Real failures too.</p>',
    '<p>Explain each case’s design: RAG, tools, evals, handoff.</p>',
    '<p>Score use cases, build return on investment, design pilots with measurement.</p>',
    '<p>Portfolio of AI programs, incident learning, policy on where AI must not decide.</p>')}
{grow('Know the landmark cases.', 'Design from them.', 'Lead AI programs.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Support</b>: Klarna 2024, 2.3 million chats in a month, then more human agents in 2025 for quality. Route routine work to AI, hard cases to people.',
    '<b>Knowledge and code</b>: Morgan Stanley RAG with expert evals. Copilot study 55.8% faster. Coding agents checked by tests.',
    '<b>People</b>: Duolingo Max, Be My Eyes, Jugalbandi in Indian languages on WhatsApp.',
    '<b>Failures</b>: invented legal cases (Mata v. Avianca, 2023), invented refund rule (Air Canada, 2024), one dollar car.',
    '<b>Choosing</b>: high value, low risk, ready data. Measure against the old way.'],
    'Production 2.3: careers in GenAI and how to prepare.')}
{files('Two tasks: payback months and use case scoring.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which area was one of the first big uses of GenAI in companies?', ['Painting walls', 'Customer support', 'Road building', 'Cooking'], 1, 'Support.', 'Many repeat questions with known answers.')
K.quiz('e', 'In Mata v. Avianca (2023), what went wrong?', ['The court closed', 'Lawyers filed court cases invented by ChatGPT', 'A GPU broke', 'Nothing'], 1, 'Invented citations.', 'They were fined 5,000 dollars.')
K.quiz('e', 'Jugalbandi helped people', ['Play games', 'Ask about government schemes in Indian languages on WhatsApp', 'Buy cars', 'Write code'], 1, 'Public services.', 'AI4Bharat with Microsoft, 2023.')
K.quiz('m', 'What did Klarna report in February 2024?', ['No AI use', '2.3 million conversations in the first month, two thirds of service chats', 'Closing support', 'A new GPU'], 1, 'Big scale.', 'In 2025 it hired more humans again for quality.')
K.quiz('m', 'What made the Morgan Stanley assistant trustworthy?', ['A big logo', 'Retrieval over its documents and expert evaluation before rollout', 'No testing', 'Random answers'], 1, 'RAG plus evals.', 'About 100,000 documents.')
K.quiz('m', 'In the 2023 Copilot study, developers finished the task', ['Slower', 'About 55.8 percent faster', 'At the same speed', 'Never'], 1, 'Faster.', 'Writing an HTTP server in JavaScript.')
K.quiz('m', 'Be My Eyes used a vision model to', ['Edit videos', 'Describe photos for blind and low vision people', 'Play music', 'Sort files'], 1, 'Accessibility.', 'The Virtual Volunteer, 2023.')
K.quiz('h', 'A good first GenAI project has', ['High risk and no data', 'High value, low risk and ready data', 'No users', 'No way to measure'], 1, 'Value, risk, data.', 'Start safe, measure, then grow.')
K.quiz('h', 'The common cause in the Air Canada and Avianca failures was', ['Too many GPUs', 'Answers not grounded in real sources and no human check where it mattered', 'Short prompts', 'Slow internet'], 1, 'Ungrounded answers.', 'Ground, cite and review.')
K.quiz('h', 'Why treat company announcements carefully?', ['They are always false', 'They are claims by the company, so measure your own results', 'They are secret', 'They are too long'], 1, 'Claims.', 'Useful examples, not guarantees.')
K.quiz('x', 'Interview: your bank wants an AI that approves loans automatically. What do you advise?', ['Ship it fast', 'Start with lower risk help such as drafting summaries for loan officers, keep people deciding, check for bias and regulation, and measure', 'Never use AI anywhere', 'Let the model decide alone'], 1, 'People decide high stakes.', 'High risk use cases come later, with controls.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A bot handles 50 percent of 40,000 monthly tickets. How many tickets is that?', '20000', 'Half.', ['40,000 tickets.', '&times; 0.5.', eq('20,000')], check=20000)
K.calc('m', 'Each handled ticket saves 8 agent minutes. Agent time costs 6 dollars per hour. Monthly saving for 20,000 tickets in dollars?', '16000', 'Minutes to hours, then cost.', ['20,000 &times; 8 = 160,000 minutes.', '= 2,667 hours (160,000 / 60).', eq('160,000 / 60 &times; 6 = 16,000 dollars')], check=16000)
K.calc('e', 'The LLM costs 0.03 dollars per ticket for all 40,000 tickets. Monthly running cost in dollars?', '1200', 'Price times tickets.', ['0.03 per ticket.', '40,000 tickets.', eq('1,200 dollars')], check=1200)
K.calc('m', 'Net monthly saving is 16,000 minus 1,200. Building cost 30,000 dollars. Payback in months? Give 1 decimal.', '2', 'Build cost over net saving.', ['Net: 14,800.', '30,000 / 14,800 = 2.03.', eq('about 2.0 months')], check=2.0)
K.calc('h', 'Errands took 11 minutes before and 2 minutes after. Percent time saved? Round to a whole number.', '82', 'Saved over before.', ['Saved: 9 minutes.', '9 / 11 = 0.818.', eq('82 percent')], check=82)
K.calc('h', 'A task took 160 minutes without an assistant and the assistant group was 55.8 percent faster. About how many minutes did the assistant group take? Round to a whole number.', '71', 'Remove the saved share.', ['Saved share 0.558.', '160 &times; (1 &minus; 0.558) = 160 &times; 0.442.', eq('70.7, about 71 minutes')], check=71)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('payback', 'e', 'Payback months',
         '<p>Write <code>payback(build_cost, monthly_saving, monthly_running)</code>. The net monthly gain is saving minus running. Return build_cost / net rounded to 1 decimal, or None if net is 0 or less.</p>',
         '''
def payback(build_cost, monthly_saving, monthly_running):
    # your code here
    pass
''', [('payback(30000, 16000, 1200)', 2.0), ('payback(10000, 500, 800)', None), ('payback(12000, 5000, 1000)', 3.0)],
         '''
def payback(build_cost, monthly_saving, monthly_running):
    net = monthly_saving - monthly_running
    if net <= 0:
        return None
    return round(build_cost / net, 1)
''', 'Check for a non positive net gain first.', '<p>A project that never pays back can still be worth it for quality, but say so clearly.</p>')
K.assign('rank', 'm', 'Rank use cases',
         '<p>Write <code>rank(cases)</code>. cases maps a name to [value, risk, data], each 1 to 5. Score = value + data &minus; risk. Return the names sorted by score from high to low, and by name A to Z on ties.</p>',
         '''
def rank(cases):
    # your code here
    pass
''', [('rank({"support": [5, 2, 5], "loans": [4, 5, 3], "notes": [3, 2, 4]})', ['support', 'notes', 'loans']), ('rank({"b": [3, 3, 3], "a": [3, 3, 3]})', ['a', 'b']), ('rank({})', [])],
         '''
def rank(cases):
    return sorted(cases, key=lambda n: (-(cases[n][0] + cases[n][2] - cases[n][1]), n))
''', 'Sort by a tuple: negative score, then name.', '<p>A real review also asks who is affected when the system is wrong.</p>')

K.must('Support', 'Klarna 2024: 2.3 million conversations in the first month, two thirds of chats, about 700 agents of work, under 2 minutes instead of 11. 2025: more human agents again for quality.')
K.must('Knowledge and code', 'Morgan Stanley 2023: RAG over about 100,000 documents with expert evals. Copilot study 2023: 55.8% faster. Coding agents with tests.')
K.must('People', 'Duolingo Max (2023), Be My Eyes Virtual Volunteer (2023), Jugalbandi (AI4Bharat and Microsoft, 2023) for schemes in Indian languages.')
K.must('Failures', 'Mata v. Avianca 2023 (invented cases, 5,000 dollar fine), Air Canada 2024 (invented refund rule, airline liable), one dollar car 2023.')
K.must('Choosing', 'High value, low risk, ready data. Measure against the old way. People decide high stakes outcomes.')

T = K.topic(
    slug='ga-cases', topic='ga-cases', step=(2, 'Shipping and growing', 'ga-q2', 'Serving models at scale, learning from real case studies, and building a career in GenAI.', 'Production LLM systems'),
    title='Case studies: GenAI in the real world', short='Case studies', badge='2.2', minutes=45,
    lead='How real companies and public projects use GenAI for support, knowledge, coding, education, accessibility and Indian language services, what went wrong in famous failures, and how to pick good use cases.',
    desc='case studies, Klarna, customer support, Morgan Stanley, knowledge assistant, GitHub Copilot, coding agents, Duolingo Max, Be My Eyes, Jugalbandi, AI4Bharat, Mata v. Avianca, Air Canada, use case selection, return on investment',
    summary='Real GenAI successes and failures, and how to choose good projects.',
    keywords=['case studies', 'Klarna', 'Copilot', 'Jugalbandi', 'AI failures'],
    recap='<p>The projects that work keep AI on routine, grounded tasks with people in charge of what matters, and the failures teach what happens when they do not.</p>',
    added='2026-12-02')
