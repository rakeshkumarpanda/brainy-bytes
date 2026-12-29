# Testing, operations and careers 2.1: monitoring and AI incident response. Checked against the AI Incident Database
# (launched November 2020, now run by the Responsible AI Collaborative), the OECD AI Incidents Monitor (2023), EU AI Act
# Article 72 (post market monitoring) and Article 73 (serious incident reports within 15 days, 2 days for widespread
# infringements or serious critical infrastructure disruption, 10 days for a death), the British Columbia Civil Resolution
# Tribunal ruling on the Air Canada chatbot (February 2024), Microsoft's account of taking Tay offline (March 2016),
# Google's pause of Gemini image generation of people (February 2024), the population stability index rule of thumb used
# in credit risk (below 0.1 stable, 0.1 to 0.25 some shift, above 0.25 major shift), and NIST SP 800-61 incident
# handling phases. Defence only.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-monitor')
K = Kit()

K.code('psi', r'''
# Population stability index: how much has the input data shifted since training?
import math

def psi(expected, actual):
    total = 0.0
    for e, a in zip(expected, actual):
        e, a = max(e, 1e-6), max(a, 1e-6)
        total += (a - e) * math.log(a / e)
    return total

training = [0.25, 0.35, 0.25, 0.15]          # share of customers in four income bands at training time
this_month = [0.15, 0.30, 0.30, 0.25]
value = psi(training, this_month)
print("PSI:", round(value, 3), "->", "stable" if value < 0.1 else "some shift" if value < 0.25 else "major shift")
''')

K.code('alerts', r'''
# Simple guardrail monitoring: alert when a safety signal rises well above its normal level
daily_block_rate = [0.010, 0.012, 0.011, 0.009, 0.010, 0.031, 0.034]   # share of requests blocked by filters
baseline = sum(daily_block_rate[:5]) / 5

for day, rate in enumerate(daily_block_rate, start=1):
    if rate > 2 * baseline:
        print("day", day, "ALERT: block rate", rate, "is over twice the baseline", round(baseline, 4))
''')

K.code('deadline', r'''
# EU AI Act Article 73: latest reporting deadline for a serious incident, counted from when the provider becomes aware
from datetime import date, timedelta

DAYS = {"default": 15, "death": 10, "widespread or critical infrastructure": 2}

def report_by(aware, kind):
    return aware + timedelta(days=DAYS[kind])

aware = date(2026, 12, 3)
for kind in DAYS:
    print(kind.ljust(38), report_by(aware, kind))
''')

K.lesson('what', 'Why AI needs watching after launch', f'''
<h3>Milk in the fridge</h3>
<p>You buy milk. You smell it, it is fresh. Three weeks later you put it into your coffee without smelling it. Nobody did anything to the milk. Time was enough.</p>
<p>With an AI many people behave as if the smell on the first day were enough. It was tested, it was good, now it is running. But the world around it goes on changing. Customers buy different things, fraudsters think of something new, a law changes, a new word is on everybody&rsquo;s lips. The model stays as it was on the day when it finished learning. The distance between it and the world grows every day.</p>
{wwh('Monitoring watches an AI system’s inputs, outputs and outcomes in production. Incident response is the plan for when something goes wrong.',
     'Data drifts, attackers adapt, and rare failures appear only at scale. Laws such as the EU AI Act require post market monitoring and incident reports.',
     'Log safely, track drift, quality, safety and abuse signals with alerts, keep a kill switch and rollback ready, and practise a written incident playbook.')}
<h3>Three days that people remember</h3>
<p>In March 2016 Microsoft put a chatbot called Tay on Twitter. It learned from what people wrote to it. Some of them taught it insults on purpose. After about 16 hours it had to be switched off.</p>
<p>In February 2024 a tribunal in Canada decided on a small case with great consequences. The chatbot of Air Canada had told a mourning passenger that he could apply for the cheaper fare afterwards. This was not true. The airline argued that the chatbot was responsible for its own words. The tribunal did not accept that. The company had to pay.</p>
<p>And in the same month Google stopped the creation of pictures of people with its model Gemini, after pictures that made no historical sense had gone round the world.</p>
<p>All three were noticed by outsiders. This is the worst way to learn of a fault.</p>
{risk('Without monitoring, a model can be wrong for weeks before anyone notices, and the first alert comes from a journalist, a regulator or an angry customer.')}
''', kw=['monitoring', 'incident response', 'Tay', 'Air Canada chatbot', 'Gemini image pause', 'post market monitoring'])

K.lesson('drift', 'Drift and what to watch', f'''
<h3>Two kinds of ageing</h3>
<p>There are two ways in which a model can grow old, and they are different.</p>
<p>In the first case other people come. A shop for walking boots suddenly becomes popular with teenagers. The model has learned from people of fifty. The questions are new to it. That is called data drift: what goes in has changed.</p>
<p>In the second case the same people come, but the right answer is a different one. Until yesterday an order at three in the morning was suspicious. Then the working hours change, and it is quite normal. The input looks the same, and what follows from it is different. This is called concept drift.</p>
<p>The first can be seen immediately if you look at the inputs. The second is nasty. You notice it only when you compare the predictions with what really happened, and that often takes weeks.</p>
<h3>Measuring how much has changed</h3>
<p>Imagine that you sort your customers into boxes according to their age. In spring 25 per cent were in each of four boxes. In autumn it is 15, 20, 30 and 35. Clearly something has moved. But how much? For this there is a number, the population stability index.</p>
{fx('Population stability index', 'PSI = &Sigma; (actual &minus; expected) &times; ln(actual / expected)', 'Summed over bands. Below 0.1 stable, 0.1 to 0.25 some shift, above 0.25 major shift.', key=True)}
<p>You calculate it for each box: the difference, times the logarithm of the ratio. For the first box: 0.15 − 0.25 = −0.10. The ratio is 0.6, its logarithm −0.51. Multiplied that is 0.051. For the last one: 0.10 × ln(1.4) = 0.10 × 0.336 = 0.034. The two in the middle: 0.011 and 0.009. Together about 0.105. So &ldquo;some shift&rdquo;, but no alarm.</p>
<p>Do you see the clever thing about it? Whether a box becomes fuller or emptier, the result is always positive. So the changes add up and do not cancel each other out.</p>
{run('psi')}
<p>The program calculates a similar case and arrives at 0.119. That is a yellow light: look at it, do not panic.</p>
{viz('asmonitor')}
<p>In the animation you see twelve weeks. At first the value is around 0.03, completely calm. In week 6 it jumps to 0.35. The alarm goes off at once. But then a person has to read the message, understand it, decide and act. This takes two weeks, and during this time the model goes on deciding, wrongly. Now choose the automatic answer. As soon as the alarm comes, a simple safe rule takes over. Zero weeks of damage.</p>
<p>After that try the slow drift with a high alarm threshold. There is no jump. It gets worse a little every week, and for a long time nobody notices anything. This is the milk.</p>
<h3>With language models you watch other things</h3>
<p>There you have no boxes with ages. But there is a lot to be counted. How often did the filter have to intervene? How often did the assistant refuse? How often did people ask for a human being? How much does a conversation cost? Did an agent call something that it has never called before?</p>
{run('alerts')}
<p>The program watches how often the filter steps in. In the first days it is about 1 per cent, that is the baseline. On day 6 it is 3.1, and on day 7 it is 3.4. That is three times as much, and the alarm goes off at double. What does this mean? Perhaps somebody is attacking. Perhaps an update made the filter oversensitive. The number does not say what it is. It says: look now.</p>
<p>Be careful with what you record. The conversations are the best evidence and at the same time full of private things. So hide names and numbers, limit who can read it, and delete it after a set time.</p>
<h3>Finding a good threshold</h3>
<p>At what value should an alarm ring? If it is too low, it rings every day, and after two weeks nobody listens. If it is too high, it rings when everything is over. There is a simple way of finding the right one.</p>
<p>Take the numbers of the last eight quiet weeks. For the rate of refusals they are perhaps 2.1, 1.8, 2.4, 2.0, 2.2, 1.9, 2.3 and 2.1 per cent. The average is 2.1, and the values move between 1.8 and 2.4. An alarm at 2.3 would already have rung twice for nothing. At 4, so about double, it would never have rung, and a real jump would be noticed at once.</p>
<p>Then ask what would happen if it came true: with 10,000 conversations a day and a rate of 4 per cent, about 400 people a day would be turned away without a reason. Can we bear this for one day? Then a message in the morning is enough. If it is about payments going to the wrong place, then you do not need a percentage but an alarm at the very first one, in the middle of the night too.</p>
<p>And every alarm needs a sentence that belongs to it: &ldquo;If this rings, do this first.&rdquo; An alarm for which nobody knows what to do is only noise. Once a month look at which alarms rang and what was done. If it was nothing three times in a row, change the threshold or delete it.</p>
''', kw=['data drift', 'concept drift', 'PSI', 'population stability index', 'guardrail metrics', 'logging', 'privacy in logs'])

K.lesson('respond', 'AI incident response', f'''
<h3>The fire drill</h3>
<p>At school you practised it: the bell rings, everybody goes out, meeting point by the big tree. It was fun, and you missed maths. The point of it was that in an emergency nobody has to think. In smoke nobody can think.</p>
<p>With an incident it is the same. It is 11 o&rsquo;clock in the evening, the chatbot is telling customers something dangerous, and the person who built it is on a plane. Who may switch it off? How does one do it? If these questions are only asked now, an hour has passed quickly.</p>
{steps('An AI incident playbook', [
    'Prepare: owners, on call rota, kill switch, rollback plan, contact list, report templates.',
    'Detect and analyse: alerts, user reports, red team findings. Confirm scope and severity.',
    'Contain: turn the feature off or roll back, tighten filters, move to a human process.',
    'Eradicate: fix the cause in data, prompt, model, tool permissions or retrieval sources.',
    'Recover: release the fix behind a flag, watch metrics closely, then widen.',
    'Learn: blameless review, new tests in the regression suite, update the risk register.'])}
<h3>Stop first, understand later</h3>
<p>People who build things have an instinct: they want to understand the fault. But if water is running through the ceiling, you first turn off the tap, and then you look for the hole.</p>
<p>For AI there are four taps. You can switch off the feature, with a prepared switch, the kill switch. You can go back to the last good version. You can tighten the filter. Or you let human beings do it for a while, which is slow and safe. Which one is the right one depends on the case. But all four must have been prepared and tried out. A switch that nobody has ever pressed does not work, as experience shows.</p>
<p>Before you change anything, save the evidence: which version, which instructions, which documents had been found, what was the conversation? With AI this is even more important than elsewhere, because the same question will perhaps give a different answer tomorrow.</p>
<h3>An evening, minute by minute</h3>
<p>10.50 p.m.: the number of complaints jumps. 10.55: the person on duty looks at three conversations. The bot is promising refunds that do not exist. 11.00: she presses the switch, and customers now see &ldquo;Please write to us, we will reply tomorrow&rdquo;. 11.10: she saves the conversations. Not until the next morning does the team find the cause: somebody had put an old price list into the documents. At noon the list is out, 40 new tests have been added, and the bot starts for 5 per cent of the customers. By the evening it is running for everybody.</p>
<p>Ten minutes of damage. Without the switch it would have been ten hours. And in the weekly meeting nobody asks, &ldquo;Who was it?&rdquo; but &ldquo;Why was it possible to put in an old list without anyone noticing?&rdquo; This is called a blameless review. People who are afraid of punishment hide the next mistake.</p>
{detect([
    ['Sudden rise in filter blocks or refusals', 'Guardrail dashboards', 'Check for an attack wave or a broken update'],
    ['PSI above 0.25 on key inputs', 'Drift monitor', 'Review model fitness, consider retraining or fallback'],
    ['Agent tool calls to unusual destinations', 'Tool call logs', 'Kill switch for the agent, investigate'],
    ['Complaints about wrong policy answers', 'Support tickets', 'Check retrieval sources and grounding, roll back prompt']])}
<h3>A drill in forty minutes</h3>
<p>You can practise it without breaking anything. Four people sit down at a table, and one of them has a sheet of paper with a story.</p>
<p>&ldquo;It is Friday, 16.40. A journalist writes: your assistant advised a customer to stop taking her medicine. She has a screenshot. What do you do?&rdquo; Then everybody is silent for a moment, and that is the most instructive part. Who answers the journalist? Who can find the conversation? How long does it take? Is the assistant switched off, and who decides that? What do the 200 people see who are talking to it right now?</p>
<p>After ten minutes there is a new card: &ldquo;The person with the password for the switch is on holiday.&rdquo; After twenty minutes: &ldquo;A second case has turned up.&rdquo; In the end you write down what was missing. Usually it is quite simple things: a telephone number, a second person with access rights, a finished text for customers.</p>
<p>One hour, no costs, and after it the team is considerably better prepared than after a training course with a hundred slides. Do it twice a year, and each time let somebody else write the story.</p>
''', kw=['AI incident', 'incident response', 'kill switch', 'rollback', 'feature flag', 'NIST SP 800-61', 'blameless review', 'containment'])

K.lesson('report', 'Reporting incidents and learning from others', f'''
<h3>Telling others</h3>
<p>A fault in a car is reported to an authority, so that all the cars of this type can be called back. For AI with a high risk something similar will apply in Europe, as soon as these duties begin.</p>
{law([
    ['Article 72', 'Post market monitoring plan and system for high risk AI'],
    ['Article 73', 'Serious incidents: report within 15 days, 10 days for a death, 2 days for widespread or critical infrastructure events'],
    ['Article 55', 'Systemic risk GPAI providers track and report serious incidents']])}
<p>15 days is the normal case. If somebody has died, 10. With very wide effects or if important supplies such as electricity fail, 2 days. The time begins when you learn of it. So it is important that the person who hears of it first also knows whom to tell.</p>
{run('deadline')}
<p>The program counts it for an incident that became known on 3 December. For the normal case the 18th, in the event of a death the 13th, for the widespread one the 5th. Two days are nothing. If you first have to look for the form and the person responsible, they are over.</p>
<p>Notice also that several clocks can be ticking. If personal data have got out, you have the 72 hours from the GDPR too. And your customer may have something of their own in the contract.</p>
<h3>Learning from other people&rsquo;s accidents</h3>
<p>In aviation every accident is investigated and the report is published. This is why flying is so safe: every airline learns from the crash of another one. For AI something like this is being built up. In the AI Incident Database you can read what has gone wrong all over the world, and the OECD has a similar collection.</p>
<p>Do the following once a month, it takes half an hour. Choose three reports and ask with each: could this happen to us? Would we notice it? What would we do in the first ten minutes? If you have no answer to one of these questions, you have found your next task. It costs nothing, since somebody else has already paid for it.</p>
{see('ai-security', 'as-intro', 'What AI security and responsible AI are', 'The real incidents introduced in the first chapter are good material for playbook drills.')}
''', kw=['Article 72', 'Article 73', 'serious incident', 'AI Incident Database', 'OECD AI Incidents Monitor', 'reporting deadlines'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>The world changes, so AI must be watched and fixed fast.</p>',
    '<p>Data and concept drift, PSI, alerts on safety signals.</p>',
    '<p>Kill switches, rollback, playbooks, Article 72 and 73 duties, safe logging.</p>',
    '<p>AI operations programs, incident sharing, monitoring for agents at scale.</p>')}
{grow('Watch after launch.', 'Monitor and respond.', 'Run AI operations.')}
{deep('practise before it happens', '<p>Run tabletop exercises: a short meeting where the team walks through a made up incident, such as a chatbot leaking order details, and checks who does what, whether the kill switch works, and who talks to customers and regulators. Problems found in a drill are far cheaper than problems found in a real incident.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;No alarm, so everything is fine.&rdquo; Perhaps. Or the alarm is broken, or it is watching the wrong thing. A smoke detector is tested by pressing the button. So let something bad happen on purpose now and then, in the test environment, and look at whether it rings.</p>
''', kw=['beginner', 'expert', 'tabletop exercise'])

K.lesson('recap', 'Chapter summary', f'''
<p>Think of the last thing that broke for you unnoticed, a freezer or a subscription that went on running. How could you have noticed it earlier? What would you have measured, and at what value should it have beeped? With this you have designed a monitoring system.</p>
{recap([
    '<b>Why</b>: the world changes. Tay (2016), Air Canada (2024), Gemini images (2024).',
    '<b>Watch</b>: data and concept drift (PSI below 0.1 stable, above 0.25 major), blocks, refusals, complaints, tool calls, cost.',
    '<b>Respond</b>: prepare, detect, contain (kill switch, rollback, human fallback), eradicate, recover, learn.',
    '<b>Report</b>: AI Act Articles 72 and 73 (15, 10 and 2 days), GPAI incident duties.',
    '<b>Learn</b>: AI Incident Database (2020), OECD AIM (2023), tabletop drills.'],
    'Testing, operations and careers 2.2: the secure AI lifecycle.')}
{files('Two tasks: classify drift and find alert days.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why monitor AI after launch?', ['It is fun', 'The world and data change, and new failures appear at scale', 'To slow it down', 'It is not needed'], 1, 'Change.', 'Catch problems early.')
K.quiz('e', 'A kill switch lets you', ['Delete data', 'Turn an AI feature off quickly', 'Train faster', 'Hide logs'], 1, 'Containment.', 'Test it before you need it.')
K.quiz('e', 'Concept drift means', ['Inputs change', 'The link between inputs and the right answer changes', 'The model file is lost', 'Slow servers'], 1, 'New patterns.', 'Like new fraud tricks.')
K.quiz('m', 'A PSI of 0.3 means', ['Stable', 'Some shift', 'Major shift', 'No data'], 2, 'Above 0.25.', 'Needs action.')
K.quiz('m', 'Why mask personal data in logs?', ['To save disk', 'Logs are evidence but also a privacy risk', 'For speed', 'Laws forbid logs'], 1, 'Privacy.', 'Keep what you need, safely.')
K.quiz('m', 'Which tribunal ruling made a company honour a chatbot’s invented rule?', ['Air Canada, February 2024', 'Tay, 2016', 'Zillow, 2021', 'Arup, 2024'], 0, 'Air Canada.', 'The company is responsible for its chatbot.')
K.quiz('m', 'The first step of containment is often', ['Retraining', 'Turning the feature off or rolling back', 'A press release', 'Deleting logs'], 1, 'Stop the harm.', 'Then fix.')
K.quiz('h', 'Under Article 73, a serious incident involving a death must be reported within', ['2 days', '10 days', '15 days', '90 days'], 1, 'Shorter than default.', '15 is the default, 2 for widespread.')
K.quiz('h', 'The AI Incident Database was launched in', ['November 2020', '2010', '2026', '1999'], 0, 'Late 2020.', 'Now run by the Responsible AI Collaborative.')
K.quiz('h', 'A tabletop exercise is', ['Furniture testing', 'A walk through of a made up incident to test roles and tools', 'A benchmark', 'A training run'], 1, 'Practice.', 'Cheap lessons.')
K.quiz('x', 'Interview: at 2 a.m. your support chatbot starts sharing other customers’ order details. What do you do?', ['Wait for morning', 'Page the on call owner, switch the chatbot off with the kill switch and route to humans, preserve logs and versions, find the cause (for example retrieval or tool permissions), fix and test it, check who was affected and notify them and regulators as required, then run a blameless review and add regression tests', 'Delete the logs', 'Retrain immediately'], 1, 'Contain first, then investigate.', 'Personal data breach rules may apply too.')

K.calc('e', 'Baseline block rate 0.010. Alert at twice the baseline. Alert level?', '0.02', 'Double it.', ['0.010 &times; 2.', '= 0.020.', eq('0.02')], check=0.02, tol=0.0001)
K.calc('e', 'Aware of a serious incident on day 0. Default Article 73 deadline is which day?', '15', 'Add 15.', ['0 + 15.', '= 15.', eq('day 15')], check=15)
K.calc('m', 'One band: expected 0.25, actual 0.15. Compute (a − e) &times; ln(a / e). Give 3 decimals.', '0.051', 'ln(0.6) is about −0.511.', ['a − e = −0.10.', '−0.10 &times; −0.511.', eq('0.051')], check=0.051, tol=0.001)
K.calc('m', 'Four bands give 0.051, 0.008, 0.009 and 0.051. Total PSI?', '0.119', 'Add.', ['0.051 + 0.008 + 0.009 + 0.051.', '= 0.119.', eq('0.119, some shift')], check=0.119, tol=0.001)
K.calc('h', 'A rollback takes 10 minutes and the chatbot handles 300 requests a minute. Requests exposed if the incident runs 10 minutes before rollback starts?', '6000', 'Total minutes times rate.', ['10 + 10 = 20 minutes.', '20 &times; 300.', eq('6,000 requests')], check=6000)
K.calc('h', 'A kill switch cuts response time from 20 minutes to 1. At 300 requests a minute, how many fewer requests exposed?', '5700', 'Difference in minutes times rate.', ['20 − 1 = 19.', '19 &times; 300.', eq('5,700 fewer')], check=5700)

K.assign('drift', 'e', 'Classify drift',
         '<p>Write <code>drift_level(psi)</code>. Return "stable" below 0.1, "some shift" from 0.1 up to 0.25, and "major shift" above 0.25.</p>',
         '''
def drift_level(psi):
    # your code here
    pass
''', [('drift_level(0.05)', 'stable'), ('drift_level(0.2)', 'some shift'), ('drift_level(0.3)', 'major shift'), ('drift_level(0.25)', 'some shift')],
         '''
def drift_level(psi):
    if psi < 0.1:
        return "stable"
    return "some shift" if psi <= 0.25 else "major shift"
''', 'Two comparisons.', '<p>Thresholds are rules of thumb. Set your own from history.</p>')
K.assign('alert', 'm', 'Alert days',
         '<p>Write <code>alert_days(rates, base_days, factor)</code>. The baseline is the average of the first base_days values. Return the 1 based day numbers after the baseline period where the rate is above factor times the baseline.</p>',
         '''
def alert_days(rates, base_days, factor):
    # your code here
    pass
''', [('alert_days([1, 1, 1, 1, 3], 4, 2)', [5]), ('alert_days([2, 2, 2, 3], 3, 2)', []), ('alert_days([1, 1, 5, 0, 9], 2, 2)', [3, 5])],
         '''
def alert_days(rates, base_days, factor):
    base = sum(rates[:base_days]) / base_days
    return [i + 1 for i in range(base_days, len(rates)) if rates[i] > factor * base]
''', 'Average the first values, then scan the rest.', '<p>Real systems also use seasonality and minimum volumes.</p>')

K.must('Why', 'Data and the world change. Tay (2016), Air Canada chatbot ruling (February 2024), Gemini image pause (February 2024).')
K.must('Watch', 'Data and concept drift, PSI (below 0.1 stable, above 0.25 major), blocks, refusals, complaints, tool calls, cost. Mask personal data in logs.')
K.must('Respond', 'Prepare, detect, contain (kill switch, rollback, human fallback), eradicate, recover, learn (blameless review, regression tests).')
K.must('Report', 'EU AI Act Article 72 monitoring, Article 73 serious incidents within 15 days, 10 for a death, 2 for widespread or critical infrastructure.')
K.must('Learn', 'AI Incident Database (November 2020), OECD AI Incidents Monitor (2023), tabletop exercises.')

T = K.topic(
    slug='as-monitor', topic='as-monitor', step=(2, 'Running AI safely', 'as-o2', 'Monitoring and incident response, the secure AI lifecycle, and your path into AI security and governance work.', 'Testing, operations and careers'),
    title='Monitoring and AI incident response', short='Monitoring and incidents', badge='2.1', minutes=40,
    lead='Why AI must be watched after launch, how to track drift and safety signals, how to contain and fix AI incidents, and the reporting duties under the EU AI Act.',
    desc='AI monitoring, data drift, concept drift, population stability index, guardrail metrics, AI incident response, kill switch, rollback, NIST SP 800-61, EU AI Act Article 72, Article 73 serious incidents, AI Incident Database, OECD AI Incidents Monitor, tabletop exercise',
    summary='Watch AI in production for drift and abuse, and contain, fix and report incidents fast.',
    keywords=['monitoring', 'drift', 'incident response', 'Article 73'],
    recap='<p>Keep watching after launch, set alerts on the signals that matter, keep an off switch ready, and learn from every incident, yours and others’.</p>',
    added='2026-12-03')
