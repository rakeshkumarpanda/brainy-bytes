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
{talk('An AI system that passed every test can still fail later, because the world changes. Customers change, fraudsters change tactics, language changes, and the data a model learned from grows old. Models also meet situations nobody tested. In 2016 Microsoft took its Tay chatbot offline within a day after users taught it offensive replies. In February 2024 a Canadian tribunal held Air Canada responsible for a refund rule its chatbot made up. In the same month Google paused its Gemini model’s generation of images of people after widely shared inaccurate results. Monitoring catches problems early. Incident response limits the harm when they happen.')}
{wwh('Monitoring watches an AI system’s inputs, outputs and outcomes in production. Incident response is the plan for when something goes wrong.',
     'Data drifts, attackers adapt, and rare failures appear only at scale. Laws such as the EU AI Act require post market monitoring and incident reports.',
     'Log safely, track drift, quality, safety and abuse signals with alerts, keep a kill switch and rollback ready, and practise a written incident playbook.')}
{risk('Without monitoring, a model can be wrong for weeks before anyone notices, and the first alert comes from a journalist, a regulator or an angry customer.')}
''', kw=['monitoring', 'incident response', 'Tay', 'Air Canada chatbot', 'Gemini image pause', 'post market monitoring'])

K.lesson('drift', 'Drift and what to watch', f'''
{talk('Data drift is when inputs change, such as a new group of customers. Concept drift is when the link between inputs and the right answer changes, such as new fraud tricks. A common measure of data drift is the population stability index (PSI). By a rule of thumb from credit risk, below 0.1 is stable, 0.1 to 0.25 is some shift, and above 0.25 is a major shift that needs action. For language model systems, also watch the rate of filter blocks, refusals, user complaints, groundedness on sampled answers, unusual tool calls, and cost per request, which can signal abuse. Log prompts and outputs carefully, masking personal data, because logs are both evidence and a privacy risk.')}
{fx('Population stability index', 'PSI = &Sigma; (actual &minus; expected) &times; ln(actual / expected)', 'Summed over bands. Below 0.1 stable, 0.1 to 0.25 some shift, above 0.25 major shift.', key=True)}
{viz('asmonitor')}
{run('psi')}
{run('alerts')}
''', kw=['data drift', 'concept drift', 'PSI', 'population stability index', 'guardrail metrics', 'logging', 'privacy in logs'])

K.lesson('respond', 'AI incident response', f'''
{talk('An AI incident is any event where an AI system causes or nearly causes harm, from a data leak through prompt injection to a wave of unfair decisions. Use the same phases as security incident handling, such as those in NIST SP 800-61: prepare, detect and analyse, contain, eradicate, recover, and learn. Containment for AI has special tools: a kill switch or feature flag to turn the AI feature off, rolling back to the last good model or prompt, tightening filters, and switching to a human process. Keep evidence: the model version, prompt, retrieved documents and logs at the time. Tell affected people and regulators when required, and do a blameless review afterwards.')}
{steps('An AI incident playbook', [
    'Prepare: owners, on call rota, kill switch, rollback plan, contact list, report templates.',
    'Detect and analyse: alerts, user reports, red team findings. Confirm scope and severity.',
    'Contain: turn the feature off or roll back, tighten filters, move to a human process.',
    'Eradicate: fix the cause in data, prompt, model, tool permissions or retrieval sources.',
    'Recover: release the fix behind a flag, watch metrics closely, then widen.',
    'Learn: blameless review, new tests in the regression suite, update the risk register.'])}
{detect([
    ['Sudden rise in filter blocks or refusals', 'Guardrail dashboards', 'Check for an attack wave or a broken update'],
    ['PSI above 0.25 on key inputs', 'Drift monitor', 'Review model fitness, consider retraining or fallback'],
    ['Agent tool calls to unusual destinations', 'Tool call logs', 'Kill switch for the agent, investigate'],
    ['Complaints about wrong policy answers', 'Support tickets', 'Check retrieval sources and grounding, roll back prompt']])}
''', kw=['AI incident', 'incident response', 'kill switch', 'rollback', 'feature flag', 'NIST SP 800-61', 'blameless review', 'containment'])

K.lesson('report', 'Reporting incidents and learning from others', f'''
{talk('Under the EU AI Act, providers of high risk systems must run post market monitoring (Article 72) and report serious incidents to authorities (Article 73), at the latest 15 days after becoming aware, 10 days if a person died, and 2 days for a widespread infringement or a serious disruption of critical infrastructure. General purpose models with systemic risk also have incident duties. You can also learn from other organisations’ incidents. The AI Incident Database, launched in November 2020, collects thousands of public reports of AI harms, and the OECD AI Incidents Monitor, launched in 2023, tracks incidents from news worldwide. Reading them is one of the cheapest ways to find risks you had not thought of.')}
{law([
    ['Article 72', 'Post market monitoring plan and system for high risk AI'],
    ['Article 73', 'Serious incidents: report within 15 days, 10 days for a death, 2 days for widespread or critical infrastructure events'],
    ['Article 55', 'Systemic risk GPAI providers track and report serious incidents']])}
{run('deadline')}
{see('ai-security', 'as-intro', 'What AI security and responsible AI are', 'The real incidents introduced in the first chapter are good material for playbook drills.')}
''', kw=['Article 72', 'Article 73', 'serious incident', 'AI Incident Database', 'OECD AI Incidents Monitor', 'reporting deadlines'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows AI must be watched after launch. A student computes drift and sets alerts. A professional runs monitoring, on call and incident playbooks, and meets reporting duties. An expert designs organisation wide AI operations and learns from incidents across the industry.')}
{ladder(
    '<p>The world changes, so AI must be watched and fixed fast.</p>',
    '<p>Data and concept drift, PSI, alerts on safety signals.</p>',
    '<p>Kill switches, rollback, playbooks, Article 72 and 73 duties, safe logging.</p>',
    '<p>AI operations programs, incident sharing, monitoring for agents at scale.</p>')}
{grow('Watch after launch.', 'Monitor and respond.', 'Run AI operations.')}
{deep('practise before it happens', '<p>Run tabletop exercises: a short meeting where the team walks through a made up incident, such as a chatbot leaking order details, and checks who does what, whether the kill switch works, and who talks to customers and regulators. Problems found in a drill are far cheaper than problems found in a real incident.</p>')}
''', kw=['beginner', 'expert', 'tabletop exercise'])

K.lesson('recap', 'Chapter summary', f'''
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
