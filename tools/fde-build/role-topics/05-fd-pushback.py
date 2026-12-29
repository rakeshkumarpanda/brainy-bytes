# Role and the field 1.5: saying no, negotiation and expectations. Checked against the OpenAI FDE post ("make
# trade-offs between scope, speed, and quality", December 2026), the DesignGurus FDE interview course page "Pushing
# back on scope and deadlines" (9 working days, about 7 for the forecast and about 6 for a new portal), the Exponent
# FDE behavioural lesson titles (customer pushing the scope of work, push back on a client), PostHog's FDE handbook
# ("a deliverable that doubles in scope is a new quote") and The Pragmatic Engineer, "Is the FDE role becoming less
# desirable" (March 2026). BATNA comes from Fisher and Ury, Getting to Yes.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, lab, story, field, tmpl, script

chapter('fd-pushback')
K = Kit()

K.code('trade', r'''
# Too much work for the days left: score four ways to answer, on delivery risk and on trust
days_left, committed, new_ask = 9, 7, 6     # the DesignGurus case: 13 days of work into 9

def option(name, work, window, base):
    risk = max(0, work - window) / window     # share of the window you would overrun
    trust = max(0, base - round(10 * risk))   # a broken promise costs trust later
    return name, work, window, risk, trust

options = [
    option("Yes to everything by the date", committed + new_ask, days_left, 9),
    option("Committed work now, new ask in phase 2", committed, days_left, 8),
    option("Everything, but move the date", committed + new_ask, committed + new_ask, 6),
    option("Everything by the date, skip tests and review", round((committed + new_ask) * 0.7), days_left, 3),
]
print(f"Demand {committed + new_ask} days, capacity {days_left} days, overload {committed + new_ask - days_left} days")
for name, work, window, risk, trust in options:
    print(f"{name:46s} work {work:2d} in {window:2d} days  risk {risk:4.0%}  trust {trust}/10")
best = max(options, key=lambda o: (o[4], -o[3]))
print("Offer first:", best[0])
''')

K.code('p90', r'''
# Dates with confidence: simulate a plan 2,000 times from low, likely and high estimates, read P50 and P90
import random

random.seed(7)   # fixed seed so the output is the same every run
TASKS = [  # (task, low, likely, high) in working days, made up
    ("Connect to the claims database", 2, 3, 6),
    ("Build the triage prompt and evals", 3, 4, 8),
    ("Security review fixes", 1, 2, 5),
    ("User testing and fixes", 2, 3, 4),
]

def one_run():
    return sum(random.triangular(low, high, likely) for _, low, likely, high in TASKS)

runs = sorted(one_run() for _ in range(2000))
p50 = runs[len(runs) // 2]
p90 = runs[int(len(runs) * 0.9)]
print(f"Sum of likely estimates: {sum(t[2] for t in TASKS)} days")
print(f"P50: {p50:.1f} days (half the runs finish by then)")
print(f"P90: {p90:.1f} days (9 runs in 10 finish by then)")
print(f"Say: most likely about {round(p50)} days, and we commit to {round(p90 + 0.5)} working days.")
''', long=True)

K.code('creq', r'''
# A change request log: each new ask gets days, a cost and what it pushes out, then the account owner decides
DAY_RATE = 1_000    # a made up planning rate in dollars per FDE day, not a real price
log = [  # (ask, days, helps other customers, in the signed scope)
    ("Add motor claims to triage", 6, True, False),
    ("Build a custom Excel export for one manager", 3, False, False),
    ("Fix the date bug in the triage screen", 1, True, True),
]

for ask, days, general, in_scope in log:
    if in_scope:
        verdict = "in scope, do it"
    elif general:
        verdict = f"change request: +{days} days, {days * DAY_RATE:,} dollars, or swap for equal work"
    else:
        verdict = "suggest their own team or a template, unless the account owner agrees a quote"
    print(f"{ask:45s} -> {verdict}")
''')

RESPOND_TS = '''// Triage a new request: yes, change request, no with an alternative, or escalate
type Ask = { text: string; inScope: boolean; days: number; general: boolean; theirs: boolean; policy: boolean };

function respond(a: Ask): string {
  if (a.policy) return "escalate: it touches policy, law or the contract";
  if (a.inScope && a.days <= 2) return "yes: it is part of the signed outcome";
  if (a.theirs) return "no, and here is what I can do: a guide their team can follow";
  if (a.general) return `change request: +${a.days} days, trade it for equal work or a new date`;
  return "no, and here is what I can do: log it for the account owner to quote";
}

const asks: Ask[] = [
  { text: "Fix the login bug", inScope: true, days: 1, general: true, theirs: false, policy: false },
  { text: "Reset passwords for the helpdesk every week", inScope: false, days: 2, general: false, theirs: true, policy: false },
  { text: "Add motor claims", inScope: false, days: 6, general: true, theirs: false, policy: false },
  { text: "Share another client's data model", inScope: false, days: 1, general: false, theirs: false, policy: true },
];
for (const a of asks) console.log(`${a.text}: ${respond(a)}`);'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why saying no is part of the job', f'''
<h3>The neighbour with the drill</h3>
<p>Somebody in the house owns a good drill and is helpful. First they put up a shelf for the family on the second floor. Then a lamp, then a curtain rail. After three months people ring on Sunday mornings, and their own kitchen, which they had promised to finish by Easter, still has no worktop. At home the mood is bad.</p>
<p>Nobody has done anything wrong here. Each single request was small and friendly. And the sum of all of them was the kitchen.</p>
<p>An FDE is the neighbour with the drill. You are sitting in the middle of the customer&rsquo;s office, you can do things nobody else there can do, and you are nice. This is exactly how one ends up doing twelve little things and failing at the one for which one came.</p>
{wwh('Pushback means turning a request you cannot or should not take on into a clear trade: what you will do, what it costs in time or scope, and who decides.',
     'Scope creep and quiet yeses are the main way engagements slip. Customers also start to treat the FDE as free extra staff, which stops the work that was signed and sold.',
     'Hear the need, check it against the signed outcome, size it, then offer options with a trade, and let the account owner or sponsor decide anything commercial.')}
{table(['What gets asked of an FDE', 'Why it is a problem', 'A good answer'], [
    ['One more feature for the same date', 'The date was set for the old scope', 'Trade it: something moves out, or the date moves'],
    ['Work the customer\u2019s own team should own', 'You become free staff and leave a gap when you go', 'Show them how, pair once, then hand it back'],
    ['A custom report for one manager', 'Helps one person, not the outcome', 'Log it for the account owner, offer a template'],
    ['A promise on the product roadmap', 'You do not own the roadmap', 'Pass the need to product with evidence, promise no dates'],
    ['A price or a discount in the meeting', 'FDEs do not own the commercial terms', 'Say a quote will come through the account owner within a day']])}
<h3>A yes is a withdrawal</h3>
<p>Imagine the promise you have made as an account. Each additional yes takes something off it. It does not hurt at once. It hurts on the day on which the first promise becomes due and there is nothing left.</p>
<p>That is why a no is not unfriendly. It protects a yes that you gave earlier, often to the same person. &ldquo;I can&rsquo;t do this now, because I promised you the forecast for the 14th, and I would like to keep that.&rdquo;</p>
{note('The Pragmatic Engineer reported in March 2026 that some FDE roles drift into staff augmentation, where the customer treats the engineer as extra headcount. PostHog\u2019s FDE handbook puts the line plainly: a deliverable that doubles in scope is a new quote, not an informal extension.', 'warn')}
<h3>When it is quietly turning into something else</h3>
<p>There is a slow kind of slide. In the first month you build the system. In the third you also look after the spreadsheet of a head of department. In the sixth you are on the holiday list. The customer is pleased, and your own company is getting an hourly wage for something that it wanted to sell as a product.</p>
<p>A simple check once a month: write down what you did in the last week, and make a mark beside what belongs to the agreed result. If it is less than two thirds, talk to your account owner before somebody else does.</p>
''', kw=['saying no', 'pushback', 'scope creep', 'free consulting', 'staff augmentation', 'change request'])

K.lesson('triangle', 'Scope, time and quality: trade, do not concede', f'''
<h3>The suitcase</h3>
<p>A suitcase has a certain size. If you want to put in another pair of boots, a jumper has to come out, or you take a second suitcase. Sitting on it and pulling at the zip works too. Then it bursts open at the airport.</p>
<p>With work the suitcase is the time until the date. What is to go in is the scope. And sitting on the lid is what happens to the quality.</p>
{story('Thirteen days of work into nine', 'FDE interview course', '<p>An FDE interview course from DesignGurus uses this case. There are 9 working days until a board meeting. The committed forecast needs about 7 more days. Then the customer asks to connect a supplier portal the engineer has never seen, about 6 days of work. Saying yes promises 13 days of work in 9. Saying a flat no leaves nothing new to show the board. The answer is a trade.</p>', 'https://www.designgurus.io/course-play/grokking-the-forward-deployed-engineer-interview/doc/pushing-back-on-scope-and-deadlines')}
{viz('fdpushtrade')}
<h3>Four answers to the same question</h3>
<p>Nine days are left. The promised work takes seven. Then comes the request for the portal, six more. 7 plus 6 is 13, and 13 does not go into 9. Four days too many.</p>
<p>The animation calculates four answers. Say yes to everything: 4 of 9 days over, 44 percent risk, and trust falls from 9 to 5, since the promise will be broken. First the promised thing and then the portal: no risk, trust 8. Move the date: no risk either, but trust 6, because the board meeting is on that day. And leave out the tests: it fits exactly, 9 days, and trust is only 3, because the mistakes will come later and hit the users.</p>
<p>Try the case &ldquo;a go live with room to spare&rdquo; under &ldquo;Example&rdquo;. 15 days, 10 and 4. Here a yes is the right answer. This is important. It is not about saying no as often as possible. It is about calculating first.</p>
{run('trade')}
{table(['Dial', 'Trade you can offer', 'Trade you must not offer'], [
    ['Scope', 'Move a feature to phase 2, ship a thinner slice first', 'Drop the part that makes it safe, such as human review'],
    ['Time', 'Move the date by the overload, with a new P90', 'A new date you do not believe'],
    ['Quality', 'Fewer nice to have polish items, a plainer screen', 'Skipping tests, evals or the security review'],
    ['People', 'The customer adds a person who knows the portal', 'Working every weekend as the plan']])}
<h3>Trade and do not give away</h3>
<p>If you simply fulfil a request, the other side learns that it costs nothing. If you trade, they learn that there is a suitcase. &ldquo;With pleasure. Then the export function comes out, or we move by four days. Which would you prefer?&rdquo;</p>
<p>It is astonishing how often the answer is: &ldquo;Oh, then leave it.&rdquo; The request was real, but it was not worth four days. You would never have found this out if you had said yes.</p>
<p>Two things are not up for trade: the tests and everything that concerns safety. They look like a reserve because nobody would notice at first. They are the lock on the suitcase.</p>
{note('The OpenAI FDE post asks candidates to make trade-offs between scope, speed and quality. Interviewers listen for a named trade, not for heroics.', 'tip')}
''', kw=['scope time quality', 'iron triangle', 'trade', 'concession', 'phase 2', 'overload'])

K.lesson('noand', 'No, and here is what I can do', f'''
<h3>The baker without rye bread</h3>
<p>You ask for rye bread, and there is none left. One baker says &ldquo;All gone&rdquo;. Another says: &ldquo;The rye is sold out. The spelt with seeds is just as dark, and tomorrow from seven there will be fresh rye. Shall I put one aside for you?&rdquo; In both cases you leave without rye bread. With one of them you will come back.</p>
{script('No, and here is what I can do', [
    ['Customer', 'Can you also connect the supplier portal before the board meeting? It would make the forecast look complete.'],
    ['FDE', 'I see why. The board wants to see supplier delays in the forecast. Doing both by the 14th would mean shipping the forecast without its tests, and I will not do that.'],
    ['FDE', 'Two options. One, the forecast ships on the 14th as planned, and I show a mock up of the portal link with real dates for phase 2. Two, we move the board demo a week and ship both, tested.'],
    ['Customer', 'The board date is fixed. Let us do option one.'],
    ['FDE', 'Great. I will send the recap today and log the portal as a change request for the account owner to plan.']])}
<h3>Three parts of a good no</h3>
<p>In the conversation you can see them one after another.</p>
<p>First: understood. &ldquo;The board wants to see the delays of the suppliers.&rdquo; This is not politeness. It shows that you have understood the reason, and it prevents the other person from explaining it a second time and more loudly.</p>
<p>Then the no, short, with one reason. &ldquo;Both by the 14th would only work without tests, and I won&rsquo;t do that.&rdquo; No &ldquo;unfortunately&rdquo;, no &ldquo;difficult&rdquo;, no three reasons. With three reasons the other person looks for the weakest and argues against it.</p>
<p>Then two options. Not one, because that would be an ultimatum. Not five, since then nobody decides. With two, the person has a choice, and people who have a choice are less angry.</p>
{viz('fdpushask')}
<h3>Four questions in a fixed order</h3>
<p>Can you reset the passwords for the helpdesk every week. The animation goes through four questions. Does it concern rules, law, price or contract? No. Is it part of what was agreed, and small? No. Should their own team do it? Yes. This decides it: &ldquo;No, and here are instructions.&rdquo;</p>
<p>Change the request. If you tick that it touches rules or the contract, it ends at the very first question, no matter what else is true. If it is useful for others and new work, it becomes a change request with a price in days. That the order is fixed has an advantage that is easily overlooked: if three FDEs work for the same customer, all three give the same answer. Otherwise people very quickly find out whom they have to ask.</p>
{table(['Instead of', 'Say'], [
    ['Sure, no problem', 'Yes, and that moves the forecast to Tuesday. Shall I go ahead'],
    ['That is impossible', 'Not by Friday. By Friday I can do this part'],
    ['That is not my job', 'Your platform team owns that. I can pair with them once so they can run it'],
    ['I will try', 'I will have an answer on effort by 3pm'],
    ['We will have it in the next release', 'I will pass this to our product team with your example. I cannot promise a date']])}
{run('creq')}
<h3>Writing it down makes it easier</h3>
<p>The program shows how requests are recorded. The motor claims: a change, 6 days, 6,000 dollars, or something of the same size comes out. The export for a single manager: a template or their own team. The wrong date in the screen belongs to the agreed work and is simply done.</p>
<p>A list like this takes the edge off things. The request has not been turned down. It is number 14, it has a size, and on Thursday the account owner looks at it with the customer. About half of them settle themselves by then.</p>
{ts('respond.ts', RESPOND_TS, {2: 'Each request carries the facts the triage needs.', 5: 'Policy, law or contract terms are never negotiated by the FDE alone.', 7: 'Work their own team should own gets a guide, not a quiet yes.', 8: 'Work that helps other customers becomes a change request with a trade.', 18: 'Prints one answer per request.'})}
''', kw=['no and', 'two options', 'wording', 'free consulting', 'change request log', 'account owner'])

K.lesson('interests', 'Interests, positions and your fallback', f'''
<h3>The window in the reading room</h3>
<p>Two people are sitting in a library. One wants the window open, the other shut. They argue about how wide: a crack, half, three quarters. The librarian asks one of them why. &ldquo;I need fresh air.&rdquo; And the other? &ldquo;There&rsquo;s a draught, and my papers are flying about.&rdquo; The librarian goes into the next room and opens a window there. Fresh air, no draught.</p>
<p>As long as one talked about the window, one of them had to lose.</p>
{table(['Idea', 'Plain meaning', 'At a customer'], [
    ['Position', 'What someone says they want', 'The portal by the 14th'],
    ['Interest', 'Why they want it', 'The board must see supplier delays'],
    ['Options', 'Different ways to meet the interest', 'A live portal, a mock up with real dates, a one page summary'],
    ['BATNA', 'Best alternative to a negotiated agreement: what you do if you do not agree', 'Ship the forecast alone on the 14th as signed'],
    ['Objective criteria', 'A fair standard both sides accept', 'The signed scope, the eval threshold, the change process']])}
<h3>Asking why without annoying anybody</h3>
<p>What somebody demands is the position. Why they want it is the interest. You only get to the second with a question, and &ldquo;Why?&rdquo; on its own quickly sounds like an accusation. Better: &ldquo;What will you be able to do once you have it?&rdquo; Or: &ldquo;Who asked you for it?&rdquo; Or: &ldquo;What happens if it isn&rsquo;t there on Friday?&rdquo;</p>
<p>With the last question you often find out that nothing at all happens on Friday. The date was there because a date had to be there.</p>
{field('interests behind common demands', [
    ['Make it fully automatic by next month', 'The manager has a headcount target. Show the hours saved at the advise rung and the plan to climb'],
    ['Use our own model, not yours', 'Legal worries about data leaving the company. Offer the data flow and the approved hosting options'],
    ['We need it in Arabic too', 'Half the users write in Arabic. Add Arabic cases to the evals first, then plan the work'],
    ['Put it in front of all 2,000 staff', 'The sponsor wants visible impact. Offer one team live with measured results first']])}
<p>Go through the examples in the box and cover up the right-hand side. &ldquo;Put it in front of all 2,000 employees.&rdquo; What could be behind it. Probably somebody who has to show in their own company that something is moving. For this 2,000 are not needed. One team with a measured result and a photo in the company newsletter does it better.</p>
{deep('Know your fallback before the meeting', '<p>BATNA comes from the book Getting to Yes by Roger Fisher and William Ury. If you know what happens when there is no agreement, you are calmer and you do not accept a bad deal out of fear. For an FDE the fallback is usually the signed scope and the change process. If the customer will not trade, you deliver what was signed and the new ask goes to the account owner as a change request. The customer has a fallback too, such as building it themselves. Knowing theirs helps you offer something better than it.</p>')}
<h3>The exit you know</h3>
<p>Before an important conversation answer one question for yourself: what happens if we do not agree? In most cases the answer is not bad at all. What was signed gets delivered, and the new thing is discussed separately.</p>
<p>Whoever knows this speaks more calmly. Whoever does not know it believes that everything depends on this conversation, and agrees to things at which they shake their head on the way home.</p>
''', kw=['interests', 'positions', 'BATNA', 'objective criteria', 'options', 'negotiation'])

K.lesson('dates', 'Dates with confidence: P50 and P90', f'''
<h3>How long to the airport</h3>
<p>A friend asks how long it takes to the airport. On average 40 minutes. You could say 40. But if they have a flight, this is a bad answer, since every second time it takes longer. So you say: &ldquo;Usually 40. Allow 65.&rdquo; Now they have two numbers, and each is good for something.</p>
<p>The first is called P50. In 50 of 100 cases it is done by then. The second is P90, in 90 of 100. You plan with the first and promise with the second.</p>
{run('p90')}
<h3>Why the sum comes out too small</h3>
<p>Each task has three estimates, low, likely and high. Add up the likely ones and you get 12 days. Then the program plays through the plan 2,000 times, with a bit of chance in each task. In half of the runs it is finished after 14.2 days, in nine out of ten after 16.5.</p>
<p>So even the middle is more than two days above the sum. This is not pessimism, and there is a simple reason for it. A task that usually takes three days may be finished in two if all goes well. If it goes badly, it takes eight. Upwards there is much more room than downwards. If you add up five such tasks, the bad surprises do not cancel out against the good ones.</p>
<p>This is the reason why nearly every plan is too short in which somebody has honestly added up the likely values.</p>
{note('Look at the output: the P50 is later than the sum of the likely estimates, because tasks can run late by more than they can run early. The estimates in the program are made up. Use low, likely and high numbers from the people doing the work, and update them each week as tasks finish.', 'tip')}
{versus('Under-promise or sandbag', ['', 'Committing on P90', 'Sandbagging'], [
    ['How the date is set', 'From real estimates and their spread', 'Doubled or tripled by gut feel'],
    ['Shared with the customer', 'Both numbers and the main risks', 'One padded date, no reasons'],
    ['When you finish early', 'Ship early, explain why', 'Hold it back to look busy'],
    ['Effect on trust', 'Grows, because dates are honest', 'Falls, once they notice the padding']],
    'Share the range and the risks. A P90 commitment is honest padding, sandbagging is not.')}
<h3>Padding and lying</h3>
<p>One could think that a P90 is just a polite word for exaggerating. The difference is whether you show it. &ldquo;Most likely the 19th. We promise the 23rd. The four days are for the data feed, which has been late twice before.&rdquo; The other person can work with this. They can even say: &ldquo;I&rsquo;ll take care of the data feed.&rdquo;</p>
<p>Whoever says &ldquo;end of June&rdquo; without a reason and is finished in May wins once. The next time their dates are cut in half as a matter of course.</p>
{see('fde', 'fd-scope', 'Scope, estimates and the statement of work', 'The Discovery and scoping part teaches estimation, P50 and P90 and the statement of work in full.')}
''', kw=['P50', 'P90', 'confidence', 'estimate', 'under-promise', 'sandbagging', 'Monte Carlo'])

K.lesson('slip', 'Resetting expectations after a slip', f'''
<h3>The cake for Saturday</h3>
<p>You ordered a cake for a birthday on Saturday. On Thursday the confectioner phones: the oven is broken. &ldquo;I can make you a cold cake for Saturday, or the one you ordered from my colleague in the next town, for which I would pay the difference. What do you prefer?&rdquo; This is annoying for five minutes.</p>
<p>If the call had come on Saturday at eleven, you would have told the story for years.</p>
<p>The oven was broken in both cases. What is different are the two days in which you could still do something.</p>
{steps('Resetting a date', [
    '<b>Same day</b>: tell the sponsor in person or by phone, then confirm in writing.',
    '<b>Facts</b>: what changed, in one or two sentences, with no blame.',
    '<b>New date</b>: a P50 and a P90, and the main risk to each.',
    '<b>Options</b>: hold the date with less scope, or hold the scope with a later date.',
    '<b>Protect it</b>: what you are doing so it does not slip again, and when the next update comes.'])}
<h3>On the same day</h3>
<p>Most people wait. First they want to see whether they can catch up. This is human, and it takes away the most valuable thing the customer has, namely time to react. So a simple rule: as soon as you yourself believe that it will no longer work, the other person knows it before the evening.</p>
<p>First by phone and then in writing. In writing alone looks as if you wanted to avoid it. By phone alone, and three weeks later each of you remembers a different new date.</p>
{tmpl('Expectation reset email', """Subject: Triage go live moves from 12 May, new date and options

What changed: the claims feed arrived 8 days late, so user testing starts on 6 May, not 28 April.
New date: most likely 19 May (P50), committed 23 May (P90).
Options:
  A. Keep 12 May for home claims only, motor on 23 May. (recommended)
  B. Launch everything on 23 May.
What we are doing: testing on the first 500 real claims now, daily check with your data team.
Decision needed: A or B by Thursday.
Next update: Thursday 4pm.""")}
<h3>Reading the email</h3>
<p>&ldquo;The claims feed arrived 8 days late&rdquo; is a fact. It does not say who is to blame. The customer knows it. If you write it in front of their boss, you have a true sentence and one enemy more.</p>
<p>After that come two dates with their probability, two options with a recommendation, what is being done, what is to be decided by when, and when the next message comes. It is twelve lines. Whoever reads them has no question left except A or B.</p>
{field('slips and resets', [
    ['The sales team promised June for everything', 'Agree the real plan with the account executive first, then reset it with the customer as one team'],
    ['The customer\u2019s delay caused the slip', 'State the dependency as a fact and the new date. Do not name the person who was late'],
    ['Second slip on the same project', 'Raise the confidence level you quote, and show what changed in the plan, not just the date'],
    ['The customer asks you to keep the date at any cost', 'Show what it would cost in quality or safety, and ask the sponsor to choose in writing']])}
<h3>The second time</h3>
<p>A date may slip once. If it slips a second time, it is no longer about the date but about whether you know what you are doing. Then a new number is not enough. Show what has changed in the way you plan: &ldquo;We had estimated the tests by feeling. Now we have measured how long 100 cases take, and calculated from that.&rdquo;</p>
<p>And take the higher number. A third time does not exist.</p>
{see('fde', 'fd-stakehold', 'Stakeholders, champions and hard conversations', 'How to correct an over-promise from your own side, and the escalation ladder.')}
''', kw=['reset expectations', 'slip', 'new date', 'over-promise', 'own sales team', 'responsibility'])

K.lesson('escalate', 'When to stop negotiating and escalate', f'''
<h3>The referee</h3>
<p>A referee can discuss a throw-in with the players. If somebody suggests playing with 13, there is nothing to discuss. The referee is not stubborn. It is simply not up to them.</p>
<p>You too will be asked about things that you do not decide. A discount, a change to the contract, leaving out a check. In such cases there is no trade. There is a friendly stop and the name of the person responsible.</p>
{table(['Situation', 'Negotiate or escalate', 'To whom'], [
    ['A new feature that fits the outcome', 'Negotiate: trade scope, time or people', 'You, then the sponsor'],
    ['Price, discount or contract terms', 'Escalate', 'Your account owner'],
    ['Skip a control, a test or the security review', 'Escalate, and say no meanwhile', 'Your manager and the customer\u2019s security lead'],
    ['A use outside the usage policy or the law', 'Escalate, and decline in writing', 'Your legal and trust team'],
    ['The same ask pushed after two clear answers', 'Escalate', 'Account owner and sponsor together'],
    ['A request to share another customer\u2019s work', 'Decline at once', 'Your manager, for the record']])}
{script('A polite stop', [
    ['Customer', 'If you can knock 20 percent off the next phase, we will sign today.'],
    ['FDE', 'I do not set prices, so I will not give a number in this room. I will ask our account owner to call you this afternoon.'],
    ['Customer', 'Can you at least tell me what is possible?'],
    ['FDE', 'I can tell you what the next phase includes and how long it takes. The account owner will talk you through the commercial side.']])}
<h3>Not a number, not even a small one</h3>
<p>In the conversation the customer tries it twice. &ldquo;Can you at least tell me what is possible?&rdquo; This is a clever question, because it sounds harmless. If you say &ldquo;Well, 10 percent has been known to happen&rdquo;, then 10 percent is the starting point from now on, and your colleague in sales will phone that afternoon and be amazed.</p>
<p>Say what you do know: what is included, how long it takes. And say who is calling and when. &ldquo;This afternoon&rdquo; is a better answer than any number.</p>
<h3>Twice clearly and then higher</h3>
<p>If someone asks the same thing for the third time, it is no longer about the thing. Perhaps they are under pressure that you do not see. Perhaps they have learned that a yes comes in the end if one only asks often enough. In both cases you are the wrong person for it.</p>
<p>Tell them that you are passing it on. &ldquo;We have talked about this twice, and I can&rsquo;t solve it at our level. I will bring it up with your boss and my colleague on Thursday.&rdquo; It is not a threat. It relieves both of you.</p>
{note('Escalating is not failing. It puts the decision with the person who owns it, and it keeps your relationship with the users about the work.', 'tip')}
{see('fde', 'fd-interview', 'FDE interviews and the decomposition round', 'Pushback and scope questions are among the most common behavioural questions in FDE interviews.')}
<h3>What the friendly yes costs</h3>
<p>Let us take six small requests a month, on average a day and a half each. This is 9 days, almost half of the working time. If a project was planned with 60 days for one person, it lasts almost twice as long. At a rate of 1,000 dollars a day these are 9,000 dollars a month that nobody ordered and nobody pays for.</p>
<p>Now with the list. Of the six, two belong to the agreed work. Two are settled with instructions, half a day together. One is no longer needed after a week. One becomes an order with a price. It is 3.5 days instead of 9. And the last of the six brings in money.</p>
<p>The no that is the most expensive is the one you did not say.</p>
<h3>A second example: the coffee cooperative in Huehuetenango</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Marisol Tzoc worked for a company that makes software for tracing goods. Her customer was a cooperative in Huehuetenango, in the highlands of Guatemala, with 640 small farmers. Buyers in Europe wanted to know from which plot each sack comes. The agreement said: 640 farmers recorded, a code on each sack, ready for the harvest on 10 January.</p>
<p>In October the head of the cooperative, Don Efraín, came with the first request. Could the app also show the coffee price of the day. It was half a day, and it helped everybody. Marisol did it.</p>
<p>In November there were four. The weather. A list of who still owes money for fertiliser. A page for the visitors from Italy. And printing the codes in colour, because the neighbouring cooperative did. Each time it was just &ldquo;a little thing&rdquo;. She was in her second week of working on them when she counted. Until 10 January there were 34 working days left. Recording the farmers alone would take 28, since many lived three hours away on foot. The little things came to 17.</p>
<p>She drew a suitcase on a sheet of paper. On the left what was already in it, 28. On the right four pairs of boots. She laid it in front of Don Efraín and asked which jumper should come out.</p>
<p>He looked at it for a while. Then he said that the weather was not important, everybody looked at the sky. And the colour was vanity. With the list of debts she had to stop him. This concerned money and people, and it was not in the contract. She said that she would not decide on it and would pass it on. Her account owner found out that the statutes of the cooperative did not permit it at all. That settled the matter.</p>
<p>What remained was the page for the Italians. &ldquo;Why do you need it?&rdquo; It turned out that the buyers were coming on 12 December and that he was afraid of standing there with empty hands. It was not a page he needed but something to show. Marisol suggested taking the buyers along to a farmer and scanning a sack in front of them. Preparing this took two hours.</p>
<p>On 12 December the network was down up there. She had printed the page out. The buyers said that they had never seen anything like it.</p>
<p>At the beginning of January it rained for four days, and 31 farmers could not be reached. She had known since the third day of rain that it would be tight, and phoned Don Efraín in the evening. Two options: begin on the 10th with 609 farmers and add the rest within a week, or everything on the 17th. He took the first. She had promised the 10th because it was her P90, and with this one change it held.</p>
<p>At the end he asked whether she would come back next year for the list of debts, &ldquo;in a proper way, with a contract&rdquo;. She said that she would pass it on.</p>
<h3>A wrong belief: whoever says no loses the customer</h3>
<p>Behind most of the wrong yeses there is fear. The customer could be annoyed, the contract could be lost.</p>
<p>Ask people who buy such projects what annoyed them in the past. Hardly anybody tells of a no. They tell of dates that were not kept, of silence, of the sentence &ldquo;That&rsquo;s as good as done&rdquo;. They lost trust because of a yes that was not one.</p>
<p>A clear no in October made it possible for the codes to be on the sacks in January. And that is what Don Efraín remembers.</p>
''', kw=['escalate', 'contract', 'discount', 'policy', 'repeated pressure', 'polite stop'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Calculate before you answer: what is in the suitcase and what is to go in. Trade, and never give anything away for nothing. A good no has understood, says it in one sentence and offers two ways. Ask what is behind a demand. Name two dates and promise the second. When something slips, the other person knows it on the same day. And what does not belong to you goes to the one it belongs to.</p>
<p>Something for today: count what you have said yes to in the last two weeks without checking the calendar. Then take the next request that comes and answer: &ldquo;Gladly. What should come out for it?&rdquo; Watch what happens.</p>
{recap([
    '<b>Saying no is part of the job</b>: scope creep and free consulting break the promise you already made.',
    '<b>Trade, do not concede</b>: scope, time and quality move together. Never trade away tests, evals or safety.',
    '<b>No, and</b>: show the need, say what you cannot do and why, offer two options with a cost each.',
    '<b>Interests</b>: ask why. Know your fallback, the signed scope and the change process.',
    '<b>Dates</b>: plan on P50, commit on P90, share the range. Padding with no reason is sandbagging.',
    '<b>Slips</b>: reset the day you know, with a new range and options. Fix your own side first.',
    '<b>Escalate</b>: price, contract, controls, policy and repeated pressure belong to their owners.'],
    'Role and the field 1.6: writing for customers and your own team.')}
{ladder(
    '<p>Say no kindly, with a reason and something you can do instead.</p>',
    '<p>Turn every new ask into a trade or a change request, and give dates as P50 and P90.</p>',
    '<p>Find the interest behind a position, know your fallback, and reset a slip with options the same day.</p>',
    '<p>Hold the line on quality and policy under executive pressure, and know when the decision belongs to someone else.</p>')}
{grow('Rewrite three of your own yeses as no, and.', 'Answer a scope push with two priced options.', 'Lead a reset after a slip with the sponsor and your account team.')}
{lab('Practise the 13 into 9 case', 'Set the trade animation to your own case: days left, committed work and a new ask. Write the two options you would offer, then say them out loud in under a minute. Run the P90 program with your own task estimates and quote both dates.')}
{files('Two tasks: work out the overload, and choose the response to a new request.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is scope creep?', ['A faster build', 'New asks added to the work without changing the date or the plan', 'A kind of bug', 'A security control'], 1, 'Work that grows quietly.', 'Each new ask needs a trade or a change request.')
K.quiz('e', 'What are the three parts of a good no?', ['No, sorry, bye', 'Show the need, say what you cannot do and why, offer two options', 'Blame, delay, refuse', 'A long email'], 1, 'Keep the door open.', 'Options let the other person choose.')
K.quiz('e', 'Which dials move together?', ['Colour, font and size', 'Scope, time and quality', 'Budget, salary and travel', 'Tests, logs and alerts'], 1, 'The triangle.', 'Turn one up and another must move.')
K.quiz('m', 'Which trade must an FDE never offer?', ['Move a feature to phase 2', 'Move the date', 'Skip the tests or evals to hit the date', 'Add a person who knows the system'], 2, 'Safety and proof stay.', 'Skipping tests hides the cost until it hurts users.')
K.quiz('m', 'A customer asks for a discount in a meeting. What does the FDE do?', ['Agree 10 percent', 'Say they do not set prices and ask the account owner to call', 'Ignore it', 'Promise a free feature'], 1, 'Not yours to negotiate.', 'Commercial terms belong to the account owner.')
K.quiz('m', 'What is the P90 date?', ['The date you hit 90 percent of the time', 'Ninety days from now', 'The date of the 90th task', 'The fastest possible date'], 0, 'Nine times in ten.', 'Commit on P90, plan your own work on P50.')
K.quiz('m', 'What is a BATNA?', ['A bank code', 'Your best alternative if no agreement is reached', 'A kind of contract', 'A testing method'], 1, 'Your fallback.', 'For an FDE it is usually the signed scope and the change process.')
K.quiz('h', 'A sponsor demands the portal by Friday. What do you ask first?', ['Nothing, just build it', 'Why they need it, to find the interest behind the position', 'For more money', 'For a new laptop'], 1, 'Interest behind position.', 'A mock up with real dates may meet the board\u2019s need.')
K.quiz('h', 'How does committing on P90 differ from sandbagging?', ['It does not', 'P90 comes from real estimates and is shared with its risks, sandbagging is padding with no reason', 'Sandbagging is more honest', 'P90 is always later than a padded date'], 1, 'Honest range.', 'Customers stop believing padded dates.')
K.quiz('h', 'You have said no twice and the same ask keeps coming. What now?', ['Give in', 'Escalate to the account owner and sponsor together', 'Stop replying', 'Build it secretly'], 1, 'It is a relationship question now.', 'The decision belongs to the people who own the account.')
K.quiz('x', 'Interview: the customer pushes a new feature into a fixed deadline. Walk us through your answer.', ['Agree and work weekends', 'Restate the need, size the new work, show the overload, offer two trades such as phase 2 or a later date, let the sponsor choose and write it down', 'Refuse and move on', 'Escalate to your CEO at once'], 1, 'Need, size, trade, decide, record.', 'Interview guides list this as a common FDE behavioural question.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '9 days are left. Committed work needs 7 days and a new ask needs 6. How many days over capacity is the plan?', '4', 'Demand minus capacity.', ['Demand: 7 + 6 = 13 days.', 'Capacity: 9 days.', eq('13 &minus; 9 = 4 days over')], check=4)
K.calc('e', 'A change request adds 6 days at a made up rate of 1,000 dollars a day. What is the cost?', '6000', 'Days times rate.', ['Days: 6.', 'Rate: 1,000 dollars.', eq('6 &times; 1,000 = 6,000 dollars')], check=6000)
K.calc('m', 'Overrun risk is the days over divided by the window. 13 days of work in a 9 day window. What is the risk in percent, to one decimal place?', '44.4', 'Over divided by window.', ['Over: 13 &minus; 9 = 4.', '4 / 9 = 0.444.', eq('44.4 percent')], check=44.4, tol=0.05)
K.calc('m', 'Trust starts at 9 and falls by 10 times the overrun risk, rounded. With a risk of 0.44, what is the trust score?', '5', 'Subtract the rounded penalty.', ['Penalty: 10 &times; 0.44 = 4.4, rounded to 4.', 'Base: 9.', eq('9 &minus; 4 = 5')], check=5)
K.calc('h', 'Skipping tests cuts 30 percent of 13 days of work. How many days of work remain, rounded to a whole day?', '9', 'Keep 70 percent.', ['Keep: 100 &minus; 30 = 70 percent.', '13 &times; 0.7 = 9.1.', eq('about 9 days, but the risk moves to the users')], check=9)
K.calc('h', 'Out of 2,000 simulated runs sorted by length, which position gives the P90 date, counting from 0?', '1800', 'Ninety percent of the runs.', ['Runs: 2,000.', '2,000 &times; 0.9 = 1,800.', eq('position 1,800')], check=1800)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('overload', 'e', 'How much over capacity',
         '<p>Write <code>overload(days_left, tasks)</code>. <code>tasks</code> is a list of <code>(name, days)</code> pairs. Return how many days the total work exceeds <code>days_left</code>, or <code>0</code> when it fits.</p>',
         '''
def overload(days_left, tasks):
    # your code here
    pass
''', [('overload(9, [("forecast", 7), ("portal", 6)])', 4), ('overload(10, [("forecast", 7)])', 0), ('overload(5, [])', 0), ('overload(3, [("a", 2), ("b", 2), ("c", 2)])', 3)],
         '''
def overload(days_left, tasks):
    total = sum(days for _, days in tasks)
    return max(0, total - days_left)
''', 'Add the days, subtract the capacity, never go below zero.', '<p>Naming the overload in days turns a feeling of too much into a number the sponsor can decide on.</p>')
K.assign('reply', 'm', 'Choose the response',
         '<p>Write <code>reply(in_scope, days, general, theirs, policy)</code>. Check in this order. If <code>policy</code> is True return <code>"escalate"</code>. If <code>in_scope</code> is True and days is 2 or less return <code>"yes"</code>. If <code>theirs</code> is True (their own team should own it) return <code>"no and guide"</code>. If <code>general</code> is True (it helps other customers) return <code>"change request"</code>. Otherwise return <code>"no and log"</code>.</p>',
         '''
def reply(in_scope, days, general, theirs, policy):
    # your code here
    pass
''', [('reply(True, 1, True, False, False)', 'yes'), ('reply(False, 2, False, True, False)', 'no and guide'), ('reply(False, 6, True, False, False)', 'change request'),
      ('reply(True, 1, False, False, True)', 'escalate'), ('reply(False, 3, False, False, False)', 'no and log'), ('reply(True, 5, True, False, False)', 'change request')],
         '''
def reply(in_scope, days, general, theirs, policy):
    if policy:
        return "escalate"
    if in_scope and days <= 2:
        return "yes"
    if theirs:
        return "no and guide"
    if general:
        return "change request"
    return "no and log"
''', 'The order of the checks is the policy. Policy first, then scope, then ownership.', '<p>Writing the triage down means every FDE on the account answers the same ask the same way.</p>')

K.must('Trade, do not concede', 'Scope, time and quality move together. Offer a trade for every new ask, and never trade away tests, evals or safety.')
K.must('No, and', 'Show the need, say what you cannot do and why, then offer two options with a cost each.')
K.must('Interests and fallback', 'Ask why to find the interest behind a position. Your fallback is the signed scope and the change process.')
K.must('P50 and P90', 'Plan on P50, commit on P90 and share the range with its risks. Padding with no reason is sandbagging.')
K.must('Escalate what is not yours', 'Price, contract terms, skipped controls, policy and repeated pressure go to the people who own them.')

T = K.topic(
    slug='fd-pushback', topic='fd-pushback', step=(2, 'People and words', 'fd-r2', 'The people around a deployment and the writing that keeps them together.', 'Beginner'),
    title='Saying no, negotiation and expectations', short='Saying no', badge='1.5', minutes=50,
    lead='How an FDE says no without closing the door: scope, time and quality as trades, no and here is what I can do, interests behind positions and your fallback, dates with P50 and P90, resetting expectations after a slip, and when to stop negotiating and escalate.',
    desc='saying no, pushback, negotiation, scope creep, free consulting, staff augmentation, scope time quality, trade not concede, BATNA, interests and positions, P50, P90, sandbagging, expectation reset, escalation',
    summary='Saying no with options, trading scope, time and quality, honest dates and resetting expectations after a slip.',
    keywords=['saying no', 'negotiation', 'scope creep', 'P90', 'expectations'],
    recap='<p>Hear the need, name the overload, offer a trade, commit on honest dates and hand decisions that are not yours to their owners.</p>',
    added='2026-12-19')
