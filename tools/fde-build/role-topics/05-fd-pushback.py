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
{talk('Imagine a builder who agrees to every extra the family asks for: another window, a bigger kitchen, a new shed, all for the same price and the same finish date. The house ends up late, over budget and badly built, and the family is angrier than if the builder had said no on day one. An FDE is a skilled engineer sitting inside a customer, so every team brings its wish list. Saying yes to all of it feels kind, but it breaks the promise you already made. A good FDE says no often, but always with a reason and with something they can do instead.')}
{wwh('Pushback means turning a request you cannot or should not take on into a clear trade: what you will do, what it costs in time or scope, and who decides.',
     'Scope creep and quiet yeses are the main way engagements slip. Customers also start to treat the FDE as free extra staff, which stops the work that was signed and sold.',
     'Hear the need, check it against the signed outcome, size it, then offer options with a trade, and let the account owner or sponsor decide anything commercial.')}
{table(['What gets asked of an FDE', 'Why it is a problem', 'A good answer'], [
    ['One more feature for the same date', 'The date was set for the old scope', 'Trade it: something moves out, or the date moves'],
    ['Work the customer\u2019s own team should own', 'You become free staff and leave a gap when you go', 'Show them how, pair once, then hand it back'],
    ['A custom report for one manager', 'Helps one person, not the outcome', 'Log it for the account owner, offer a template'],
    ['A promise on the product roadmap', 'You do not own the roadmap', 'Pass the need to product with evidence, promise no dates'],
    ['A price or a discount in the meeting', 'FDEs do not own the commercial terms', 'Say a quote will come through the account owner within a day']])}
{note('The Pragmatic Engineer reported in March 2026 that some FDE roles drift into staff augmentation, where the customer treats the engineer as extra headcount. PostHog\u2019s FDE handbook puts the line plainly: a deliverable that doubles in scope is a new quote, not an informal extension.', 'warn')}
''', kw=['saying no', 'pushback', 'scope creep', 'free consulting', 'staff augmentation', 'change request'])

K.lesson('triangle', 'Scope, time and quality: trade, do not concede', f'''
{talk('Every piece of work has three dials: how much you build, when it is ready, and how good it is. If someone turns one dial up, another must move. More scope by the same date means lower quality, unless the date moves. The mistake is to give something away for nothing, which is called a concession. The skill is to trade: I can add the portal if the forecast slips a week, or I can keep the date if the portal moves to phase two. You never trade away safety or the tests that prove the system works, because that only hides the cost until later.')}
{story('Thirteen days of work into nine', 'FDE interview course', '<p>An FDE interview course from DesignGurus uses this case. There are 9 working days until a board meeting. The committed forecast needs about 7 more days. Then the customer asks to connect a supplier portal the engineer has never seen, about 6 days of work. Saying yes promises 13 days of work in 9. Saying a flat no leaves nothing new to show the board. The answer is a trade.</p>', 'https://www.designgurus.io/course-play/grokking-the-forward-deployed-engineer-interview/doc/pushing-back-on-scope-and-deadlines')}
{viz('fdpushtrade')}
{run('trade')}
{table(['Dial', 'Trade you can offer', 'Trade you must not offer'], [
    ['Scope', 'Move a feature to phase 2, ship a thinner slice first', 'Drop the part that makes it safe, such as human review'],
    ['Time', 'Move the date by the overload, with a new P90', 'A new date you do not believe'],
    ['Quality', 'Fewer nice to have polish items, a plainer screen', 'Skipping tests, evals or the security review'],
    ['People', 'The customer adds a person who knows the portal', 'Working every weekend as the plan']])}
{note('The OpenAI FDE post asks candidates to make trade-offs between scope, speed and quality. Interviewers listen for a named trade, not for heroics.', 'tip')}
''', kw=['scope time quality', 'iron triangle', 'trade', 'concession', 'phase 2', 'overload'])

K.lesson('noand', 'No, and here is what I can do', f'''
{talk('A plain no closes a door and leaves the other person stuck. A good no keeps the door open. It has three parts. First, show you understood the need behind the request, in their words. Second, say clearly what you cannot do and why, in one sentence. Third, offer two options you can do, and let them choose. This works with customers, with your own sales team and with your manager. It also protects your time from becoming free help for everything, because each option names a cost.')}
{script('No, and here is what I can do', [
    ['Customer', 'Can you also connect the supplier portal before the board meeting? It would make the forecast look complete.'],
    ['FDE', 'I see why. The board wants to see supplier delays in the forecast. Doing both by the 14th would mean shipping the forecast without its tests, and I will not do that.'],
    ['FDE', 'Two options. One, the forecast ships on the 14th as planned, and I show a mock up of the portal link with real dates for phase 2. Two, we move the board demo a week and ship both, tested.'],
    ['Customer', 'The board date is fixed. Let us do option one.'],
    ['FDE', 'Great. I will send the recap today and log the portal as a change request for the account owner to plan.']])}
{viz('fdpushask')}
{table(['Instead of', 'Say'], [
    ['Sure, no problem', 'Yes, and that moves the forecast to Tuesday. Shall I go ahead'],
    ['That is impossible', 'Not by Friday. By Friday I can do this part'],
    ['That is not my job', 'Your platform team owns that. I can pair with them once so they can run it'],
    ['I will try', 'I will have an answer on effort by 3pm'],
    ['We will have it in the next release', 'I will pass this to our product team with your example. I cannot promise a date']])}
{run('creq')}
{ts('respond.ts', RESPOND_TS, {2: 'Each request carries the facts the triage needs.', 5: 'Policy, law or contract terms are never negotiated by the FDE alone.', 7: 'Work their own team should own gets a guide, not a quiet yes.', 8: 'Work that helps other customers becomes a change request with a trade.', 18: 'Prints one answer per request.'})}
''', kw=['no and', 'two options', 'wording', 'free consulting', 'change request log', 'account owner'])

K.lesson('interests', 'Interests, positions and your fallback', f'''
{talk('Two children argue over one orange. Their mother cuts it in half. Later she finds one child ate the fruit and threw away the peel, and the other used the peel for a cake and threw away the fruit. They both wanted the orange, which was their position. But they needed different parts of it, which were their interests. Negotiation goes better when you ask why someone wants something. A sponsor who demands a feature by Friday may really need something to show the board. Knowing that, you can often meet the interest with much less work.')}
{table(['Idea', 'Plain meaning', 'At a customer'], [
    ['Position', 'What someone says they want', 'The portal by the 14th'],
    ['Interest', 'Why they want it', 'The board must see supplier delays'],
    ['Options', 'Different ways to meet the interest', 'A live portal, a mock up with real dates, a one page summary'],
    ['BATNA', 'Best alternative to a negotiated agreement: what you do if you do not agree', 'Ship the forecast alone on the 14th as signed'],
    ['Objective criteria', 'A fair standard both sides accept', 'The signed scope, the eval threshold, the change process']])}
{deep('Know your fallback before the meeting', '<p>BATNA comes from the book Getting to Yes by Roger Fisher and William Ury. If you know what happens when there is no agreement, you are calmer and you do not accept a bad deal out of fear. For an FDE the fallback is usually the signed scope and the change process. If the customer will not trade, you deliver what was signed and the new ask goes to the account owner as a change request. The customer has a fallback too, such as building it themselves. Knowing theirs helps you offer something better than it.</p>')}
{field('interests behind common demands', [
    ['Make it fully automatic by next month', 'The manager has a headcount target. Show the hours saved at the advise rung and the plan to climb'],
    ['Use our own model, not yours', 'Legal worries about data leaving the company. Offer the data flow and the approved hosting options'],
    ['We need it in Arabic too', 'Half the users write in Arabic. Add Arabic cases to the evals first, then plan the work'],
    ['Put it in front of all 2,000 staff', 'The sponsor wants visible impact. Offer one team live with measured results first']])}
''', kw=['interests', 'positions', 'BATNA', 'objective criteria', 'options', 'negotiation'])

K.lesson('dates', 'Dates with confidence: P50 and P90', f'''
{talk('When someone asks when will it be done, a single date is a guess dressed up as a promise. A better answer gives two numbers. The P50 date is the date you hit half the time. The P90 date is the date you hit nine times out of ten. You plan your own work around P50, and you commit to the customer on P90. Then you usually deliver early, which builds trust. This is different from sandbagging, which means padding an estimate far beyond any real risk so you always look good. Customers notice that quickly, and then they stop believing any of your dates.')}
{run('p90')}
{versus('Under-promise or sandbag', ['', 'Committing on P90', 'Sandbagging'], [
    ['How the date is set', 'From real estimates and their spread', 'Doubled or tripled by gut feel'],
    ['Shared with the customer', 'Both numbers and the main risks', 'One padded date, no reasons'],
    ['When you finish early', 'Ship early, explain why', 'Hold it back to look busy'],
    ['Effect on trust', 'Grows, because dates are honest', 'Falls, once they notice the padding']],
    'Share the range and the risks. A P90 commitment is honest padding, sandbagging is not.')}
{note('Look at the output: the P50 is later than the sum of the likely estimates, because tasks can run late by more than they can run early. The estimates in the program are made up. Use low, likely and high numbers from the people doing the work, and update them each week as tasks finish.', 'tip')}
{see('fde', 'fd-scope', 'Scope, estimates and the statement of work', 'The Discovery and scoping part teaches estimation, P50 and P90 and the statement of work in full.')}
''', kw=['P50', 'P90', 'confidence', 'estimate', 'under-promise', 'sandbagging', 'Monte Carlo'])

K.lesson('slip', 'Resetting expectations after a slip', f'''
{talk('Even good plans slip. A data feed arrives late, a test finds a real bug, or a key person is ill. When it happens, the worst thing is silence, and the second worst is a vague promise to catch up. Reset the expectation the day you know: what changed, the new date with a confidence level, what you are doing to protect it, and any decision the customer needs to make. Take responsibility for your part, without blaming the customer\u2019s team in front of their boss. If your own sales team promised too much, fix it with them first, then reset the plan with the customer together.')}
{steps('Resetting a date', [
    '<b>Same day</b>: tell the sponsor in person or by phone, then confirm in writing.',
    '<b>Facts</b>: what changed, in one or two sentences, with no blame.',
    '<b>New date</b>: a P50 and a P90, and the main risk to each.',
    '<b>Options</b>: hold the date with less scope, or hold the scope with a later date.',
    '<b>Protect it</b>: what you are doing so it does not slip again, and when the next update comes.'])}
{tmpl('Expectation reset email', """Subject: Triage go live moves from 12 May, new date and options

What changed: the claims feed arrived 8 days late, so user testing starts on 6 May, not 28 April.
New date: most likely 19 May (P50), committed 23 May (P90).
Options:
  A. Keep 12 May for home claims only, motor on 23 May. (recommended)
  B. Launch everything on 23 May.
What we are doing: testing on the first 500 real claims now, daily check with your data team.
Decision needed: A or B by Thursday.
Next update: Thursday 4pm.""")}
{field('slips and resets', [
    ['The sales team promised June for everything', 'Agree the real plan with the account executive first, then reset it with the customer as one team'],
    ['The customer\u2019s delay caused the slip', 'State the dependency as a fact and the new date. Do not name the person who was late'],
    ['Second slip on the same project', 'Raise the confidence level you quote, and show what changed in the plan, not just the date'],
    ['The customer asks you to keep the date at any cost', 'Show what it would cost in quality or safety, and ask the sponsor to choose in writing']])}
{see('fde', 'fd-stakehold', 'Stakeholders, champions and hard conversations', 'How to correct an over-promise from your own side, and the escalation ladder.')}
''', kw=['reset expectations', 'slip', 'new date', 'over-promise', 'own sales team', 'responsibility'])

K.lesson('escalate', 'When to stop negotiating and escalate', f'''
{talk('Some things are not yours to negotiate. If a customer asks you to change the contract, give a discount, skip a security control, use data in a way the agreement does not allow, or build something that breaks your company\u2019s usage policy, the answer is not a trade. It is a polite stop and a handover to the person who owns that decision. The same is true when you have said no twice and the pressure keeps coming. Then it is no longer a scope question. It is a relationship question for the account owner and the sponsor.')}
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
{note('Escalating is not failing. It puts the decision with the person who owns it, and it keeps your relationship with the users about the work.', 'tip')}
{see('fde', 'fd-interview', 'FDE interviews and the decomposition round', 'Pushback and scope questions are among the most common behavioural questions in FDE interviews.')}
''', kw=['escalate', 'contract', 'discount', 'policy', 'repeated pressure', 'polite stop'])

K.lesson('recap', 'Chapter summary', f'''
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
