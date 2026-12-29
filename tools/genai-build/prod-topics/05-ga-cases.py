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
<h3>The lost scarf, eleven thousand times</h3>
<p>In the lost property office of a railway a woman takes calls. &ldquo;I have left my scarf on the train.&rdquo; She asks for the date, the train, the colour. She looks in a list. Forty times a day. In between, once, somebody rings whose late husband&rsquo;s violin was on the seat. For this she would need time. She has none, since the next scarf is already on the line.</p>
<p>This is the picture that you should have in your head with customer support. Most of it is scarves. A few are violins. The question is not whether a machine can replace the woman. The question is how she gets time for the violin.</p>
{viz('gacase')}
<h3>Building it up part by part</h3>
<p>In the animation you see how one builds something like this. A message arrives. A small, quick model looks at what it is about. Then the matching pages are looked up in the help texts. A larger model writes the answer. Something checks it, and if money is involved a person has to approve it. And right at the end there is the way out: if the system is unsure or the person is upset, somebody takes over.</p>
<p>Only one of the six parts is the large model. This surprises most people. Then choose the farmer helpline. It is the same skeleton, only that at the front speech is turned into text and at the back text into speech, in the language of the village.</p>
<h3>What Klarna reported</h3>
<p>In February 2024 the Swedish payment company Klarna published numbers. In its first month the assistant had held 2.3 million conversations. Two thirds of all chats. As much as about 700 full time staff would do. And instead of 11 minutes it took less than 2.</p>
<p>Why did it work there? Most of the questions were scarves. &ldquo;When do I have to pay?&rdquo; &ldquo;Has my return arrived?&rdquo; The answers stood in the company&rsquo;s own pages, and the assistant was able to look into the orders.</p>
<p>In 2025 the second part came. The head of the company said that they were taking on people again. In the case of difficult things the quality had suffered, and customers should always be able to speak to a person. So both numbers belong together. Two thirds worked. For the remaining third they had saved too much.</p>
{note('Numbers in company announcements are claims made by the company. Treat them as useful examples, and measure your own results.', 'tip')}
{run('roi')}
<h3>Working out whether it is worth it</h3>
<p>40,000 requests a month, half of them get solved by the assistant. 8 minutes saved each time. That is 2,667 hours, at 6 dollars about 16,000 a month. The assistant costs 1,200. 14,800 are left. Building it cost 30,000. After two months it is in the black.</p>
<p>Now change the one number that is always guessed: half. If it is only 10%, then 3,200 come in and 1,200 go out. 15 months. And one line is missing completely in this calculation. What does it cost if the assistant tells 200 people a month something wrong? Whoever writes this line in as well calculates honestly.</p>
<h3>The way out has to be easy to find</h3>
<p>There are chatbots from which one cannot escape. One writes &ldquo;a person please&rdquo;, and it answers, &ldquo;I am happy to help you!&rdquo; One writes it again. After the fourth time people hate not the bot but the company.</p>
<p>A good way out has three properties. One always sees it. It takes along what has been said, so that nobody has to tell it all over again. And it is honest about the time: &ldquo;Mrs Oliveira will ring you before four.&rdquo; This is how one recognises whether somebody wanted to help the customers with it or wanted to get rid of them.</p>
''', kw=['case study', 'customer support', 'Klarna', 'AI assistant', 'human handoff', 'return on investment'])

K.lesson('knowledge', 'Knowledge assistants and coding', f'''
<h3>The librarian who knows where it stands</h3>
<p>In a large bank there were about 100,000 pages of reports. An adviser is on the phone with a customer who asks something about bonds in Brazil. The answer is on page 14 of a paper from March. Before that the adviser would have said, &ldquo;I will get back to you.&rdquo;</p>
<p>The bank Morgan Stanley built an assistant in 2023 that searches these reports and answers with a reference to the place. You know the plan behind it. It is the retrieval from the fourth section.</p>
<p>What was special was something else. Before they let it loose, experts had graded answers for weeks. They changed something, had it graded again, and so on. The people who were to use it knew that their own colleagues had checked it. This is why they used it. Trust did not come from the model. It came from the checking.</p>
{table(['Case', 'What it does', 'Why it works'], [
    ['Morgan Stanley advisor assistant (2023)', 'Answers from about 100,000 research documents', 'RAG plus expert evals before launch'],
    ['GitHub Copilot study (2023)', 'Code suggestions in the editor', 'Fast feedback, tests and a developer checking'],
    ['Coding agents', 'Plan, edit files, run tests, open pull requests', 'Tests are a verifiable reward and a check'],
    ['Meeting and document summaries', 'Notes, actions and drafts', 'Low risk, saves time, a person reviews']])}
<h3>Writing programs with somebody next to you</h3>
<p>In a study from 2023 developers were asked to write a small web server. One half with GitHub Copilot, the other without. Those with it were finished 55.8% faster.</p>
<p>This is a real result, and it is worth reading precisely. It was one single task, a common one, one that stands on the internet a thousand times. With an old program with 400,000 lines that nobody understands any longer it may look quite different. There are studies in which experienced people were even slower on their own projects, although they believed themselves to be faster.</p>
<p>In the meantime the assistants have become agents. They look for the place, change ten files, start the tests and try again if something is red. Remember the word &ldquo;tests&rdquo; in this. A program can be checked. This is why this field got ahead of all the others.</p>
<h3>What the cases in the table have in common</h3>
<p>Look at the third column. In each line there is something with which one can check it. A source. A test. A person who reads through it anyway. A summary of a meeting works well, since those who were there notice at once if something is wrong.</p>
<p>If you are thinking about where it could help in your work, then do not ask first, &ldquo;Where would it save time?&rdquo; Ask, &ldquo;Where would we notice if it is wrong?&rdquo; In this place you begin.</p>
{see('genai', 'ga-rag', 'The RAG pipeline', 'RAG 1.2 shows how assistants like this find and cite documents.')}
<h3>What a year with it teaches</h3>
<p>Teams that have used a knowledge assistant for a year tell much the same story. In the first month everybody is amazed. In the third the complaints begin that it gives wrong answers. One looks into it, and in most cases the model was right. In the folder there was something old, something contradictory, or nothing at all.</p>
<p>So the assistant turns into a lamp that is held into the cellar. Three versions of the same rule. A process that only Mr Kim knows, and he retires in May. Many say afterwards that tidying up was worth more than the assistant. But without it they would never have done it.</p>
''', kw=['knowledge assistant', 'Morgan Stanley', 'enterprise search', 'coding assistant', 'GitHub Copilot', 'coding agents', 'productivity study'])

K.lesson('people', 'Education, accessibility and India', f'''
<h3>The voice in the kitchen</h3>
<p>A man in Copenhagen is blind and wants to cook. In front of him are two tins of the same size. One is tomatoes, the other peaches. For years there was an app in which a stranger somewhere in the world looked through his camera and said, &ldquo;The left one is the tomatoes.&rdquo; It is called Be My Eyes, and millions of volunteers take part. In 2023 a model that describes pictures was added. Now he can ask at three in the morning as well, without waking anybody, and he can ask the same thing four times without it being embarrassing.</p>
<p>The volunteers are still there. For some things one wants a person.</p>
{table(['Case', 'Who it helps', 'Key parts'], [
    ['Duolingo Max (2023)', 'Language learners', 'Explanations and role play conversations'],
    ['Be My Eyes Virtual Volunteer (2023)', 'Blind and low vision people', 'Vision model describes photos'],
    ['Jugalbandi (2023)', 'Citizens asking about government schemes', 'Speech, Indian language translation, RAG, WhatsApp'],
    ['Farmer and health helplines', 'Rural users', 'Voice first, local languages, trusted sources']])}
<h3>The village and the form</h3>
<p>In India there are hundreds of government schemes, for seeds, for school fees, for a roof. Many people who are entitled to them do not get anything. The rules are in English or in official Hindi, on a website, as a PDF.</p>
<p>Jugalbandi was an attempt from 2023, from AI4Bharat together with Microsoft. One speaks a message into WhatsApp, in one&rsquo;s own language. It is turned into text, translated, looked up in the documents, answered, translated back and read out. For somebody who cannot read this is not a somewhat better website. It is the first one.</p>
<p>Notice what was not built there. No new app. No new device. WhatsApp was already on the phone. The best idea in this project was perhaps not the model but the place in which it lived.</p>
<h3>Learning with somebody who does not get tired</h3>
<p>Duolingo added two things in 2023. It explains why an answer was wrong. And one can practise a conversation, ordering a coffee in Paris, without anybody rolling their eyes.</p>
<p>Teachers know that both are the expensive part: explaining it to one single child, once more, differently. There is a danger next to it. If the same helper also does the homework, then nobody learns anything. In a good design it asks back instead of giving the solution.</p>
{lab('Plan a helpline', 'Pick one public service in your state, such as a scholarship or a crop insurance scheme. Use the animation’s “Farmer helpline” design as a guide. List the official documents you would use, the languages needed, how a user would reach it, what must never be answered by AI alone, and how you would test it with 20 real questions.')}
<h3>Testing with those whom it is for</h3>
<p>It is tempting to test such a helpline with the students in the office. They speak clearly, they know what a menu is, and they have good telephones.</p>
<p>A farmer rings from a field, with wind and a goat. He does not say, &ldquo;I would like to enquire about crop insurance.&rdquo; He says, &ldquo;The hail came on Sunday, everything is gone.&rdquo; He mixes two languages and has 12 seconds of patience, because the call costs something. Go there with ten telephones and sit down next to people. Do not explain anything. After one afternoon you will have a list that no office in the world could have written.</p>
''', kw=['Duolingo Max', 'education', 'Be My Eyes', 'accessibility', 'Jugalbandi', 'AI4Bharat', 'Indian languages', 'WhatsApp bot', 'public services'])

K.lesson('fails', 'When things went wrong', f'''
<h3>The box with the broken plates</h3>
<p>In a pottery museum there is a display case with failed pieces. Burst, warped, stuck together. Under each it says why. Visitors who make pots themselves stand in front of it for longer than in front of the beautiful ones.</p>
{run('lessons')}
<h3>Three broken plates</h3>
<p>New York, June 2023. Two lawyers hand in a document with court decisions that support their case. The judge looks for them. They do not exist. ChatGPT had invented them, with names, numbers and quotations. The lawyers had even asked it whether they were real. Yes, it had said. A fine of 5,000 dollars, and their names stand in every lecture on this topic ever since.</p>
<p>Canada, February 2024. A man asks an airline&rsquo;s chatbot about a cheaper fare after a death in the family. The bot explains a rule that does not exist. The airline says that the bot was responsible for itself. The tribunal finds this remarkable, and the airline pays.</p>
<p>A car dealer in the United States, December 2023. Somebody asks the chatbot to agree to everything. Then they offer one dollar for a new car. &ldquo;That&rsquo;s a deal,&rdquo; says the bot.</p>
<h3>Where the crack ran</h3>
<p>They look different and have the same cause. The model was asked for something that it could not know, and between it and the world there was nobody and nothing. With the lawyers nobody looked it up. With the airline nobody had compared the answers with the real rules. With the dealer the bot was allowed to say yes, although it could not sell anything at all.</p>
<p>The program holds these lessons up against a design. Two lines say FIX. The sources are not shown, and the answers about prices have never been compared with the real ones. Take this list and hold it up against something that you are building or using yourself. It takes five minutes. It would have saved each of the three an unpleasant year.</p>
{steps('Lessons from the failures', [
    'Ground answers in real documents and show sources.',
    'Test policy, price and legal answers against the real thing.',
    'Keep a person in charge of high stakes outputs.',
    'Limit what the bot may promise or do.',
    'Tell users it is AI and give an easy way to reach a person.'])}
<h3>What the three did afterwards</h3>
<p>It is instructive what came after it. Many courts now ask lawyers to confirm that they have checked every source themselves. Not a ban, a signature. Companies compared their chatbots with their own rules and found to their horror that these contradicted each other on three pages.</p>
<p>This is the difference between a failure and a lesson. One is over when the fine has been paid. The other ends with something that is now different from before: a check, a list, a name. If after a mistake in your project nothing of this kind exists, then you have only had bad luck, and you will have it again.</p>
''', kw=['AI failures', 'Mata v. Avianca', 'hallucinated citations', 'Air Canada', 'chatbot liability', 'lessons learned'])

K.lesson('choose', 'Choosing good use cases', f'''
<h3>Where one digs the first well</h3>
<p>A village wants to dig a well. One person says, &ldquo;By the church, there it would look nice.&rdquo; Another, &ldquo;In my yard.&rdquo; An old woman asks three things. Where do the most people need water? Where would it be bad if it dried up? And where does the ground already get damp if one digs with a spade? They dig where the three answers meet.</p>
<p>With a first project it is the same. How much does it bring? What happens if it is wrong? Are the documents already there?</p>
{run('fit')}
<h3>The five candidates</h3>
<p>Support answers from the help pages: great value, small risk, the texts are there. 8 points. Begin there. Comments on program code: 6. Summaries of meetings: 5. Diagnoses for patients: the value is enormous, 5 out of 5, but the risk is too, and the data is poor. 2 points. Loans: 2.</p>
<p>Look at the diagnosis. It is the most exciting idea on the list. It nearly always wins the vote when people stand in front of a whiteboard. This is exactly what the calculation is for. It does not say &ldquo;never&rdquo;. It says &ldquo;not as the first&rdquo;.</p>
{table(['Good first projects', 'Wait until you are ready'], [
    ['Support answers from help articles, with handoff', 'Automatic medical or legal advice'],
    ['Internal document search with citations', 'Automatic hiring, loan or exam decisions'],
    ['Drafting emails, notes and code for review', 'Agents that pay, delete or send without approval'],
    ['Classifying and routing tickets', 'Anything without a way to measure quality']])}
<h3>What a good beginning looks like</h3>
<p>Write one sentence: &ldquo;At the moment it takes Mrs Rahimi four hours a week to sort the incoming letters. In three months it is to be one hour, and not more than one in fifty may land in the wrong tray.&rdquo;</p>
<p>In it there is a person, a number from today, a number for later, and a limit for errors. If you cannot write such a sentence, it is too early. If you can, then you know after three months whether it was worth it. You would be surprised how many projects cannot say this at the end.</p>
<p>And ask Mrs Rahimi beforehand. She knows that on Mondays the letters from the insurance come, which are always folded wrongly. She is also the one who decides, by using it or by not using it, whether it becomes anything.</p>
''', kw=['use case selection', 'value and risk', 'data readiness', 'pilot', 'business case'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Real uses: support, knowledge, coding, education, accessibility. Real failures too.</p>',
    '<p>Explain each case’s design: RAG, tools, evals, handoff.</p>',
    '<p>Score use cases, build return on investment, design pilots with measurement.</p>',
    '<p>Portfolio of AI programs, incident learning, policy on where AI must not decide.</p>')}
{grow('Know the landmark cases.', 'Design from them.', 'Lead AI programs.')}
<h3>A second example: the bicycle cooperative in Groningen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The cooperative Het Spaakje repairs bicycles, 14 people, a yard full of wheels. At the annual meeting somebody says that one should do something with AI. Everybody has an idea. They write them on a wall.</p>
<p>&ldquo;A camera that sees what is broken!&rdquo; Applause. &ldquo;A robot voice for the telephone.&rdquo; &ldquo;Something for the invoices.&rdquo; &ldquo;It could decide who gets a bicycle on credit.&rdquo; Right at the bottom, in small letters, Annelies has written, &ldquo;Which spare part fits which bike.&rdquo;</p>
<p>Joost, who does the accounts, makes a cross behind each: how often, how bad if wrong, what do we have. With the camera they notice that they have not got a single photograph. With the credit there is silence for a moment. &ldquo;If it is wrong there, then Mr Bakker is standing in the rain,&rdquo; says somebody. That one gets crossed out.</p>
<p>The spare parts turn out to be something that costs everybody ten minutes, twenty times a day. There are 60 catalogues, and Annelies has them all as files, because she is like that. If the part is wrong, one notices it when screwing it on. They begin there.</p>
<p>After four weeks one can ask, &ldquo;Rear light for a Gazelle from 2009&rdquo;, and gets an answer with the page of the catalogue. For three days everybody checks every answer. 47 out of 50 are right. In the three others it had looked at the wrong year. Now it asks for the frame number first.</p>
<p>A neighbouring workshop hears about it and does it differently. There the thing answers customers directly, without anybody in between. In May it promises a woman that a new battery is included in the guarantee. It is not. They pay for it, 480 euros. &ldquo;But it said so with such certainty,&rdquo; says the owner. Joost cuts out the little article in the local paper and pins it next to the coffee machine.</p>
<p>In autumn they add the telephone. &ldquo;When are you open? Is my bike ready?&rdquo; It does this well. Then Mr Bakker rings, 84. His wife&rsquo;s bicycle is still in the yard. She died in August. He does not know what he should do with it. The machine offers him a repair appointment.</p>
<p>Annelies hears the recording the next morning. She cycles over to him. After that they set it up so that it passes on every call in which somebody falls silent or cries or says anything at all that does not fit into its list. This is about one in nine. &ldquo;It has less to do now,&rdquo; says Joost. &ldquo;We have more time for them,&rdquo; says Annelies.</p>
<p>At the next annual meeting they read out what it has brought. Three hours a day. One wrong promise, none of them their own. Somebody asks about the camera with the broken bicycles. In the meantime they have 4,000 photographs, since one is taken with each repair. &ldquo;Next year,&rdquo; says Joost.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The large companies do it, so it must work for us.&rdquo; You read about the ones that worked, and you read the version that the press department wrote. Klarna had millions of nearly identical questions. You perhaps have 30 a day, and each one is different. What you can take over is not the idea but the way: the most boring frequent thing, with documents that already exist, with somebody who notices when it is wrong, and with a number that one writes down beforehand.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down five things in your working day or in your club that annoy you again and again. Give each three numbers from 1 to 5: how much would it bring, how bad would a mistake be, how complete are the documents. Value plus documents minus risk. Which one wins?</p>
<p>It is probably not the one that you would have named at first. Then write the one sentence for it, with a person, a number from today and a limit for errors.</p>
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
