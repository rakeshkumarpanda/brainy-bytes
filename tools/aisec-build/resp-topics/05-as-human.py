# Responsible AI 2.2: human oversight and automation bias. Checked against Parasuraman and Manzey (2010, review of
# complacency and automation bias), Skitka, Mosier and Burdick (1999, automation bias errors), the Dutch childcare
# benefits scandal (government resigned January 2021, Dutch Data Protection Authority fine of 2.75 million euros in
# December 2021), Australia's Robodebt Royal Commission report (July 2023), the UK exam grading algorithm (August 2020,
# about 39 percent of teacher grades lowered, then withdrawn), the NTSB report on the Uber test vehicle crash in Tempe
# (March 2018 crash, automation complacency), EU AI Act Article 14 (human oversight), Article 26 (deployer duties) and
# Article 4 (AI literacy from 2 February 2025), and GDPR Article 22.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-human')
K = Kit()

K.code('route', r'''
# Route cases by the model's confidence: sure cases go ahead, unsure ones go to a person with time to check
cases = [("loan 1", 0.97), ("loan 2", 0.55), ("loan 3", 0.91), ("loan 4", 0.62), ("loan 5", 0.99)]
THRESHOLD = 0.9

for name, conf in cases:
    where = "automatic, with sampling" if conf >= THRESHOLD else "human review"
    print(name, conf, "->", where)
''')

K.code('override', r'''
# Is the human really checking? Track how often reviewers disagree with the model
log = [("approve", "approve")] * 197 + [("decline", "approve")] * 1 + [("approve", "approve")] * 2

changed = sum(1 for ai, final in log if ai != final)
rate = changed / len(log)
print("override rate:", rate)
if rate < 0.01:
    print("Warning: reviewers almost never disagree. Check for rubber stamping, workload and training.")
''')

K.code('seeded', r'''
# Keep reviewers alert: mix in known test cases where the model is deliberately wrong, and score who catches them
reviews = {"Asha": [True, True, False, True], "Ben": [False, False, False, True]}   # caught each seeded error?

for name, caught in reviews.items():
    share = sum(caught) / len(caught)
    print(name, "caught", f"{share:.0%}", "of seeded errors", "" if share >= 0.75 else "-> refresher training")
''')

K.lesson('what', 'What human oversight means', f'''
<h3>The swimming instructor with forty children</h3>
<p>At the edge of the pool stands an instructor. She is trained, she is attentive, she has a whistle. There are forty children in the water. On paper everything is in order: &ldquo;Supervision present.&rdquo; In truth she cannot see them all at once. If something happens, one will say that she did not pay attention.</p>
<p>&ldquo;A human being checks it&rdquo; is a sentence that calms everybody down. The question is always how many children are in the pool.</p>
{wwh('Human oversight is real, informed human control over an AI system: understanding it, watching it, and being able to override or stop it.',
     'AI makes mistakes, and people affected need someone accountable who can catch errors, consider the full situation and fix harm.',
     'Design the work so people can check properly: the right cases, enough time, clear explanations, training, the power to override, and monitoring of the reviewers too.')}
<h3>What happens without real supervision</h3>
<p>In the Netherlands a system marked families who received childcare benefits as suspicious. Officials looked at the cases. But they saw only that somebody was suspicious and not why. So they believed the system. Thousands of families had to pay back everything, often because of a missing signature. In January 2021 the government resigned.</p>
<p>In Australia a program compared the yearly income of people on social security with single fortnights and calculated debts that often did not exist. Hundreds of thousands of people received letters. It became known as Robodebt, and a royal commission called it a crude and cruel mechanism, neither fair nor legal.</p>
<p>In both cases there were human beings somewhere in the process. What was missing was a person who had time, information and the right to say: &ldquo;Stop, something is wrong here.&rdquo;</p>
{risk('A “human in the loop” who is overloaded, untrained or afraid to disagree gives the look of safety without the substance. Errors still flow through, and now they carry a human signature.')}
<h3>Three things, or it does not count</h3>
<p>Real supervision needs three things. Being able to: the person understands what the system does and where it is weak. Having time: they have minutes for a case and not seconds. Being allowed to: they can say no without having to justify themselves for it. If one of them is missing, you have not a supervisor but a signature.</p>
''', kw=['human oversight', 'human in the loop', 'Dutch childcare benefits scandal', 'Robodebt', 'accountability', 'meaningful human control'])

K.lesson('bias', 'Automation bias and complacency', f'''
<h3>The navigation system and the river</h3>
<p>There are news reports about people who drove into a river because the navigation system said so. One laughs about it. But anybody who has ever followed a navigation system into a cul-de-sac although the road sign said otherwise knows the feeling: it is probably right, it has always been right so far.</p>
<p>This is automation bias. We trust a machine more than our own eyes, and most of all if it has been right a hundred times before. The odd thing about it: the better the system is, the worse we watch. If it is wrong every second time, you check everything. If it is wrong once in a thousand times, by then you have been asleep for a long time.</p>
<p>Researchers who evaluated decades of studies in 2010 found this with beginners and with experts, with pilots and with doctors. Knowing about it is not enough to protect you from it.</p>
{viz('ashuman')}
<p>In the animation a model decides 20 cases and gets 4 wrong. Then a reviewer comes who sees all 20 and has a few seconds for each. How many of the 4 mistakes do they find? None. And yet all 20 cases now bear a signature. Then choose the second way: only the uncertain cases go to a person, and they have time. Fewer cases are looked at, and more mistakes are found. This is the most important picture in this chapter. Looking at less can mean seeing more.</p>
<p>The death in Tempe in March 2018 was the hard version of it. A test car drove by itself, and a woman sat in it who was to intervene in an emergency. For hours there had been nothing to do. She was looking at her telephone when a pedestrian with a bicycle crossed the road. The investigators did not only blame her. They said that a company which puts a human being in such a position has to reckon with this happening.</p>
{versus('Three ways to place a human', ['Setup', 'What the human does', 'Main risk'], [
    ['Human in the loop', 'Approves each decision before it takes effect', 'Rubber stamping under heavy load'],
    ['Human on the loop', 'Watches a running system and can step in', 'Complacency, slow reactions'],
    ['Human in command', 'Decides whether and how to use the system at all', 'Too far from daily details']],
    'Choose the setup from the harm a wrong decision can do, then design the job so the human can really check.')}
<h3>Choosing the right place</h3>
<p>The three setups have nothing to do with better or worse. For a dose of medicine somebody belongs in the loop: nothing happens without a yes. For a spam filter with a million mails a day this is impossible, so somebody watches the figures and intervenes if they look strange. And the question whether one should use a system for assessing children at all belongs at the very top, before anything has been built. In most real cases you need two of them at once.</p>
<h3>An experiment for the office</h3>
<p>You can show your team how strong this effect is in ten minutes. Give everybody 20 short cases to assess, for instance whether an expense claim is in order. Divide the group into two. The first half gets the cases just like that. The second half sees beside each case: &ldquo;Suggestion of the system: in order&rdquo; or &ldquo;Suggestion of the system: check&rdquo;. What you do not tell them is that 4 of these suggestions are wrong.</p>
<p>Afterwards count how many of the 4 cases each half got right. In most such experiments the half with the suggestions does better on the 16 correct ones and worse on the 4 wrong ones. Then ask the second half how much they were influenced. Most will say, &ldquo;Hardly at all.&rdquo; This is the moment at which people understand it. Nobody feels it. It does not feel like trusting. It feels like agreeing.</p>
<p>Do not embarrass anybody with the result. It is not a test of who is clever. It happens to people because their brains are economical, and usually that is a good thing. So the remedy is not &ldquo;Pull yourselves together!&rdquo; but a different arrangement of the work, and this is what the next lesson is about.</p>
''', kw=['automation bias', 'complacency', 'Parasuraman', 'Uber Tempe crash', 'UK exam algorithm 2020', 'human on the loop', 'human in command'])

K.lesson('design', 'Designing oversight that works', f'''
<h3>A job that a human being can do</h3>
<p>If you want somebody to check well, then build the job so that it is possible. This begins with choosing which cases they get to see.</p>
{run('route')}
<p>The program divides five loans according to how sure the model is. Above a certain value they go through by themselves, with samples. 0.55 and 0.62 go to a human being. Of five cases the person sees two, and has time for them.</p>
<p>Let us calculate what that brings. A reviewer has 400 minutes a day. With 800 cases that is half a minute for each. If only the uncertain quarter comes to them, 200 cases, it is two minutes. In two minutes one can read a file. In half a minute one can press a button.</p>
<p>But be careful: a model can also be sure and wrong. This is why samples of the &ldquo;certain&rdquo; ones belong in it, for example one in fifty. Without samples you would never find out what is going wrong there.</p>
<h3>First think, then look</h3>
<p>A simple trick with a great effect: the person sees the case first without the suggestion of the machine and writes down what they think. Only then does the suggestion appear. If both agree, good. If not, they look again. If they see the suggestion first, it sticks, and they look for reasons why it is right. This costs a little time and is worth it for the important cases.</p>
{run('override')}
<p>How do you notice that somebody is no longer really checking? By how often they disagree. In the program it is 0.005, that is once in 200 cases. The model would have to be right in 99.5 per cent of the cases for this to be plausible, and most are not. So a warning appears. It is no accusation. Perhaps there are too many cases. Perhaps the last person who disagreed got into trouble.</p>
{run('seeded')}
<p>And here is a method that airports use. Every now and then a picture of a suitcase with a weapon appears on the screen that is not really there. Whoever recognises it gets a &ldquo;well done&rdquo;. Asha found 75 per cent of the hidden mistakes, Ben 25. For Ben there is training and not a punishment. If people are afraid of such tests, they will begin to suspect everything, and then nothing has been gained.</p>
{controls([
    ['Confidence routing', 'Humans see the cases that need them', 'Decision workflow'],
    ['Evidence and reasons on screen', 'Lets reviewers judge, not just accept', 'Review interface'],
    ['Seeded test cases', 'Checks reviewers stay alert', 'Quality assurance'],
    ['Override rate monitoring', 'Spots rubber stamping', 'Dashboards'],
    ['Stop button and fallback', 'Lets people halt the system safely', 'Operations'],
    ['Appeal to a human', 'Lets affected people challenge decisions', 'Customer process']])}
<h3>The way back for the person affected</h3>
<p>The best supervision in the building does not help if the person outside cannot reach it. In the Netherlands thousands of families had known for years that something was wrong. They called, they wrote letters, they stood at the counter. Nobody was responsible. Those affected often notice a mistake first. So the telephone number belongs in every letter, and at the other end must be somebody who is allowed to change the decision.</p>
<h3>What belongs on the screen</h3>
<p>You can recognise from a single screen whether somebody seriously wants supervision. Imagine two of them.</p>
<p>The first shows: &ldquo;Case 4,711. Recommendation: refuse. 92%.&rdquo; Below it a large green button, &ldquo;Confirm&rdquo;. In the corner in small grey letters, &ldquo;Other decision&rdquo;, and behind it a form with eleven fields that has to be filled in.</p>
<p>The second shows the case itself first, with the most important documents. Below it are the two reasons that weighed most, and one that speaks against it. Then: &ldquo;The system is unsure about people who are self-employed.&rdquo; And two buttons of the same size, &ldquo;Approve&rdquo; and &ldquo;Refuse&rdquo;, each with one line for the reason.</p>
<p>In the first screen the agreement costs one click and the objection five minutes. With 60 cases a day nobody needs to be told what to do. The screen has already decided. In the second both cost the same. And the 92 per cent is missing, since most people read it as &ldquo;almost certain&rdquo;, although it often only says that the model is confident of itself.</p>
<p>So look at your own screen and count the clicks to yes and the clicks to no. If they are different, make them equal. This is perhaps the cheapest improvement in this entire chapter.</p>
''', kw=['confidence routing', 'review design', 'seeded cases', 'override rate', 'appeals', 'stop button', 'workload'])

K.lesson('law', 'What the law asks for', f'''
<h3>What is in the law</h3>
<p>In Europe supervision by human beings is a duty with high risk systems. Article 14 of the AI Act says surprisingly practical things. The person must understand what the system can do and what it cannot. They must know about the danger of trusting too much. The law names automation bias in so many words. They must be able to not use it, to overrule it and to stop it. In some cases, for example when a person is recognised by their face, two people have to confirm it separately before anything follows from it.</p>
<p>Article 26 adds the other side: whoever uses such a system has to appoint people who have the training and the authority for it. So &ldquo;the trainee will look over it&rdquo; is not enough.</p>
<p>And the GDPR has said since 2018 that important decisions about people may not simply be made by a machine alone, with exceptions. In those exceptions you are entitled to have a human being look at it, to state your point of view, and to contest the decision.</p>
{law([
    ['2018', 'GDPR Article 22: limits on solely automated decisions, right to human involvement'],
    ['2 February 2025', 'EU AI Act Article 4: measures to support AI literacy for staff (softened in 2026)'],
    ['As high risk rules phase in', 'EU AI Act Article 14 human oversight by design, Article 26 deployer duties']])}
<p>The European Union postponed some deadlines and softened some wording in 2026. The direction has remained the same. If you build something today that will be running in three years, build the supervision in now. Adding it later costs many times as much, since then the information that a person would need is not on the screen, and there is no button for stopping either.</p>
{note('A human who only signs off without real power or information does not meet the spirit of these rules. Regulators look at what reviewers actually do.', 'warn')}
<h3>Four questions for your next project</h3>
<p>Who can stop the system at two in the morning on a Sunday, and do they know how? What do they see on their screen, only the result or also the reasons? How often did somebody disagree last month? And what happened to the person who did it? If you know the four answers, you know more about the real supervision than any policy would tell you.</p>
''', kw=['EU AI Act Article 14', 'Article 26', 'Article 4 AI literacy', 'GDPR Article 22', 'two person verification', 'right to contest'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Computers can be wrong. A person should check the important decisions.</p>',
    '<p>Automation bias, in the loop, on the loop, in command.</p>',
    '<p>Confidence routing, review design, override monitoring, appeals, Article 14 duties.</p>',
    '<p>Human AI teaming research, oversight policy, accountability frameworks.</p>')}
{grow('Question the machine.', 'Design real review.', 'Set oversight policy.')}
{deep('oversight of agents', '<p>AI agents take many small actions quickly, so a human cannot approve each one. Oversight shifts to limits and checkpoints: what tools the agent may use, spending caps, approval only for risky steps, full logs, and a way to pause every agent at once.</p>')}
{see('ai-security', 'as-agent', 'Agent and tool security: least privilege for AI that acts', 'Approval steps and limits for agents are covered in the LLM section.')}
<h3>A wrong belief</h3>
<p>&ldquo;With a human being at the end we are on the safe side.&rdquo; A tired human being who presses a button 800 times a day is not a safety device. They are the person who will be blamed later. If you put somebody there, give them time, information and the right to say no. Or else be honest and write: &ldquo;This is decided by a machine.&rdquo;</p>
''', kw=['beginner', 'expert', 'agent oversight'])

K.lesson('recap', 'Chapter summary', f'''
<p>Think of the instructor at the pool the next time somebody says, &ldquo;A human being looks over it again.&rdquo; Ask how many children are in the water. It is a friendly question, and it often changes the entire conversation.</p>
{recap([
    '<b>What</b>: real control: understand, watch, override, stop. Dutch benefits scandal (2021) and Robodebt (2023 report) show the cost of failure.',
    '<b>Automation bias</b>: people over trust machines, worse under load (Parasuraman and Manzey 2010). Uber Tempe 2018, UK grades 2020.',
    '<b>Roles</b>: in the loop, on the loop, in command.',
    '<b>Design</b>: confidence routing, evidence on screen, seeded cases, override rates, appeals, a stop button.',
    '<b>Law</b>: EU AI Act Articles 14, 26 and 4, GDPR Article 22.'],
    'Governance, risk and law 1.1: model risk management.')}
{files('Two tasks: route cases by confidence and compute an override rate.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Human oversight means', ['A human exists somewhere', 'A person can understand, watch, override and stop the system', 'Humans do all the work', 'No AI is used'], 1, 'Real control.', 'Not just a signature.')
K.quiz('e', 'Automation bias is', ['A bias in data', 'Trusting a machine’s suggestion too much', 'A slow computer', 'A type of chip'], 1, 'Over trust.', 'Worse under heavy load.')
K.quiz('e', 'Rubber stamping means', ['Careful review', 'Approving AI suggestions without really checking', 'Printing', 'Training a model'], 1, 'Look of safety only.', 'Watch override rates.')
K.quiz('m', 'Which scandal led the Dutch government to resign in January 2021?', ['A data breach', 'Childcare benefits fraud labelling', 'A bank failure', 'A power cut'], 1, 'Benefits.', 'Families wrongly labelled.')
K.quiz('m', 'A human on the loop', ['Approves each case', 'Watches a running system and can step in', 'Never sees the system', 'Writes the code'], 1, 'Supervises.', 'Risk is complacency.')
K.quiz('m', 'Confidence routing sends to humans', ['Every case', 'Low confidence or high impact cases', 'No cases', 'Only easy cases'], 1, 'Where judgement adds most.', 'Sample the rest.')
K.quiz('m', 'A very low override rate can mean', ['Perfect model', 'Rubber stamping, so check workload and training', 'Fast servers', 'Good weather'], 1, 'Maybe not checking.', 'Investigate.')
K.quiz('h', 'EU AI Act Article 14 requires overseers to be able to', ['Retrain the model', 'Understand limits, watch for automation bias, override and stop the system', 'Write the law', 'Delete logs'], 1, 'Oversight by design.', 'For high risk systems.')
K.quiz('h', 'Seeded test cases help by', ['Speeding up the model', 'Checking reviewers still catch known errors', 'Hiding bias', 'Reducing cost only'], 1, 'Alertness check.', 'Score and retrain reviewers.')
K.quiz('h', 'What did investigators name in the 2018 Uber Tempe crash?', ['Bad weather', 'Automation complacency of the safety driver', 'A hacked car', 'A broken road'], 1, 'Complacency.', 'The driver looked at a phone.')
K.quiz('x', 'Interview: a bank wants humans to “review” all 5,000 AI loan decisions a day with 3 staff. What do you say?', ['Fine as is', 'That is about 1,700 each, so review would be rubber stamping. Route low confidence and high impact cases to people with enough time, sample the rest, show reasons and evidence, seed test cases, watch override rates, and give applicants a human appeal', 'Remove the humans', 'Hire one more person'], 1, 'Real review needs time.', 'Design the work.')

K.calc('e', '5,000 cases a day and 3 reviewers. Roughly how many cases each? Round to the nearest whole number.', '1667', 'Divide.', ['5,000 / 3.', '= 1666.7.', eq('1667 cases each')], check=1667, tol=1)
K.calc('e', 'An 8 hour shift is 480 minutes. At 1,667 cases, how many minutes per case? Give 2 decimals.', '0.29', 'Divide.', ['480 / 1,667.', '= 0.288.', eq('0.29 minutes, about 17 seconds')], check=0.29, tol=0.005)
K.calc('m', 'If only 10 percent of 5,000 cases are routed to humans, how many cases is that?', '500', 'Multiply.', ['5,000 &times; 0.10.', '= 500.', eq('500')], check=500)
K.calc('m', 'Reviewers changed 3 of 500 AI decisions. What is the override rate in percent?', '0.6', '3 / 500 &times; 100.', ['3 / 500 = 0.006.', '&times; 100.', eq('0.6 percent, worth a check')], check=0.6, tol=0.001)
K.calc('h', 'The AI is wrong on 40 of 1,000 cases. A biased reviewer catches 30 percent of those. How many errors get through?', '28', 'Errors times miss rate.', ['40 &times; 0.7.', '= 28.', eq('28')], check=28)
K.calc('h', 'With routing, 32 of the 40 errors reach a careful reviewer who catches 85 percent. The other 8 pass. Errors through?', '12.8', 'Missed routed plus unrouted.', ['32 &times; 0.15 = 4.8.', '4.8 + 8.', eq('12.8, less than half of 28')], check=12.8, tol=0.01)

K.assign('rt', 'e', 'Route by confidence',
         '<p>Write <code>route(conf, threshold, high_impact)</code>. Return "human" if conf is below threshold or high_impact is True, otherwise "auto".</p>',
         '''
def route(conf, threshold, high_impact):
    # your code here
    pass
''', [('route(0.95, 0.9, False)', 'auto'), ('route(0.5, 0.9, False)', 'human'), ('route(0.99, 0.9, True)', 'human')],
         '''
def route(conf, threshold, high_impact):
    return "human" if conf < threshold or high_impact else "auto"
''', 'Two reasons to send to a human.', '<p>Also sample some automatic cases for quality checks.</p>')
K.assign('ov', 'm', 'Override rate',
         '<p>Write <code>override_rate(log)</code>. log is a list of (ai_decision, final_decision) pairs. Return the share where they differ, rounded to 3 decimals. Return 0.0 for an empty log.</p>',
         '''
def override_rate(log):
    # your code here
    pass
''', [('override_rate([("a", "a"), ("a", "b")])', 0.5), ('override_rate([])', 0.0), ('override_rate([("x", "x")] * 999 + [("x", "y")])', 0.001)],
         '''
def override_rate(log):
    if not log:
        return 0.0
    return round(sum(1 for a, f in log if a != f) / len(log), 3)
''', 'Count pairs that differ.', '<p>Near zero is a prompt to look closer, not proof of a problem.</p>')

K.must('What', 'Real control: understand, watch, override, stop. Dutch benefits scandal (government resigned January 2021), Robodebt (Royal Commission July 2023).')
K.must('Automation bias', 'Over trust in machines, worse under load (Parasuraman and Manzey 2010). Uber Tempe 2018, UK grading algorithm 2020.')
K.must('Roles', 'In the loop approves each case, on the loop supervises, in command decides use. Pick from the harm.')
K.must('Design', 'Confidence and impact routing, evidence on screen, seeded cases, override rate monitoring, appeals, stop button.')
K.must('Law', 'EU AI Act Article 14 oversight, Article 26 deployers, Article 4 AI literacy (2 February 2025), GDPR Article 22.')

T = K.topic(
    slug='as-human', topic='as-human', step=(2, 'Content and people', 'as-r2', 'Marking AI made content, and keeping people in charge of important decisions.', 'Responsible AI in practice'),
    title='Human oversight and automation bias', short='Human oversight', badge='2.2', minutes=40,
    lead='What real human control over AI looks like, why people over trust machines, real failures, how to design review that works, and what the EU AI Act and GDPR require.',
    desc='human oversight, human in the loop, human on the loop, automation bias, complacency, rubber stamping, Dutch childcare benefits scandal, Robodebt, UK exam algorithm, confidence routing, override rate, EU AI Act Article 14, Article 26, AI literacy, GDPR Article 22',
    summary='Keep people really in charge: route the right cases, give time and reasons, and watch for rubber stamping.',
    keywords=['human oversight', 'automation bias', 'Article 14', 'review design'],
    recap='<p>A human check only works if the person has time, information, training and the power to say no. Design for that and measure it.</p>',
    added='2026-12-03')
