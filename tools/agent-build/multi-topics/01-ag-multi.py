# Multi agent 1.1: one agent or many. Checked against Anthropic's "How we built our multi-agent research system"
# (13 June 2025: Opus 4 lead with Sonnet 4 subagents beat single agent Opus 4 by 90.2% on an internal research eval,
# agents use about 4x the tokens of chat and multi agent systems about 15x, token usage explained 80% of BrowseComp
# variance, poor fit for shared context and most coding), Cognition's "Don't Build Multi-Agents" (June 2025: share
# context, actions carry implicit decisions), and Anthropic's "Building effective agents" (December 2024).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-multi')
K = Kit()

K.code('teamcost', r'''
# One agent or a team? A tiny cost model for a research task split into parts.
CHAT = 1.0                      # tokens of a plain chat, as the unit
def single(parts):
    minutes = 4 * parts                     # one part after another
    tokens = 4 * CHAT * (1 + parts / 4)     # agents use about 4x a chat, a bit more per part
    return minutes, round(tokens, 1)

def team(parts):
    minutes = 4 + 4                         # plan, then all helpers at once, then combine
    tokens = 15 * CHAT * (parts / 5)        # Anthropic saw about 15x a chat for its research system
    return minutes, round(tokens, 1)

for parts in [1, 3, 5, 8]:
    s, t = single(parts), team(parts)
    print(f"{parts} parts | single: {s[0]:>2} min, {s[1]:>4}x | team: {t[0]} min, {t[1]:>4}x")
''')

K.code('split', r'''
# Can this task be split? Group parts that depend on each other. Each group can go to its own helper.
def groups(parts, deps):
    owner = {p: p for p in parts}
    def find(p):
        while owner[p] != p:
            p = owner[p]
        return p
    for a, b in deps:                       # a depends on b: they must stay together
        owner[find(a)] = find(b)
    out = {}
    for p in parts:
        out.setdefault(find(p), []).append(p)
    return list(out.values())

research = ["prices", "safety", "battery", "reviews"]
print("research:", groups(research, []))

coding = ["api.py", "models.py", "tests.py", "docs.md"]
print("coding:  ", groups(coding, [("api.py", "models.py"), ("tests.py", "api.py")]))
''')

TS_BUDGET = r'''
// Context budget: how full does each agent's window get? One agent holds everything, a team splits it.
const WINDOW = 200_000;            // tokens one agent can see at once
const BASE = 8_000;                // instructions and the question
const PER_PART = 45_000;           // search results and pages for one part
const SUMMARY = 2_000;             // what a helper sends back

function single(parts: number): number[] {
  return [BASE + parts * PER_PART];
}

function team(parts: number): number[] {
  const lead = BASE + parts * SUMMARY;
  const helpers = Array.from({ length: parts }, () => BASE + PER_PART);
  return [lead, ...helpers];
}

for (const parts of [2, 5]) {
  for (const [name, use] of [["single", single(parts)], ["team", team(parts)]] as const) {
    const worst = Math.max(...use);
    const flag = worst > WINDOW ? "OVER the window" : `${Math.round((worst / WINDOW) * 100)}% at most`;
    console.log(`${parts} parts, ${name}: ${use.length} context(s), ${flag}`);
  }
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'One agent or a team of agents', f'''
<h3>One planner and a wedding with 400 guests</h3>
<p>Mrs Kapoor plans weddings. In her first year she did everything herself. She called the caterer, chose the flowers, negotiated with the band, looked for a photographer. With 80 guests this went well. Then came a wedding with 400. In the third week she had 90 open points in her head. She ordered the chairs twice and forgot the car for the grandmother.</p>
<p>In the following year she did it differently. One person looks after the food. One after the music. One after the travel. Each gets a sheet from her: what is wanted, how much it may cost, by when, and what somebody else is looking after. On Friday each of them comes back with half a page. She puts the half pages next to each other and sees whether they fit.</p>
<p>But there is one thing that she never gives away and never divides: the colours. Once the flowers were chosen by one person and the tablecloths by another. Both had taste. It looked terrible.</p>
<p>This is everything that one has to know about teams of agents. The rest of this chapter only makes it more precise.</p>
<h3>What a multi-agent system is</h3>
<p>Several agents work on one aim. Each has its own loop, its own instructions, its own tools and, most important of all, its own context, so its own desk. Usually one of them leads. It takes the task apart, hands out the parts and puts the results together. The others are called subagents, helpers or workers.</p>
<p>It sounds as if a team would always have to be better than one. It is not so. Teams cost several times as much, and they only help if the work can be divided into parts that have nothing to do with one another. Food and music can be divided. Colours cannot.</p>
{wwh('Several agents, each with its own context, tools and instructions, cooperating on one task, usually with a lead agent and helpers.',
     'One context window can only hold so much. Separate parts can run at the same time, each with a clean, focused context.',
     'Only when the task is broad, splits into independent parts, and the result is worth several times the tokens.')}
{scene('the wedding planner', '<p>An Indian wedding has a hundred jobs: caterer, decorator, photographer, mehendi artist, band. One planner trying to do everything alone forgets things and works for months. A good planner hands each job to a specialist with a clear brief, then checks the pieces fit. But the planner never lets two people choose the colours separately, because colours must match everywhere. That is exactly when to split work and when to keep it together.</p>')}
{viz('agmulti')}
<h3>Try to make the team fail</h3>
<p>In the animation there is a research task with five separate parts. At the start a team works on it. Look at two numbers. The time: 8 minutes and not 20. And the cost: about 15 times that of an ordinary chat. Watch the desk of the leader too. With each helper it only gets a little fuller, since each hands in only a short summary.</p>
<p>Then let one agent do the same thing. Its desk fills up with everything that it reads, and it takes 20 minutes. But it is cheaper.</p>
<p>Now tick the box that says that the parts depend on each other. This is the flowers and the tablecloths. See what the team does. Finally set the number of parts to 1. A leader with a single helper: this is like appointing a manager for one employee. It costs more and nothing becomes faster.</p>
{see('genai', 'ga-multi', 'Generative AI: multi agent basics', 'The short overview. This section goes deeper into design, handoffs, protocols and frameworks.')}
''', kw=['multi agent', 'subagent', 'lead agent', 'worker', 'team of agents'])

K.lesson('why', 'Why a team can beat one agent', f'''
<h3>Four reasons for a team</h3>
<p>In June 2025 Anthropic described how the research function in Claude is built. A large model leads, several smaller ones search at the same time. In an internal test with research questions this team was 90.2 per cent better than a single large agent. This is a big difference, and it is worth asking where it comes from.</p>
{table(['Reason', 'What it means', 'Example'], [
    ['Separate contexts', 'Each helper sees only its part, so nothing crowds it out', 'One helper reads 20 pages on battery life without filling the lead’s window'],
    ['Parallel work', 'Helpers run at the same time', 'Five parts in one round instead of five rounds'],
    ['Compression', 'Helpers return short summaries, not everything they read', 'The lead gets 5 short reports, not 100 pages'],
    ['Focus', 'Each helper has a narrow brief and fewer tools', 'A price helper only has web search and a table format']])}
<h3>Going through the four with one question</h3>
<p>The question is, &ldquo;Which electric scooter should we buy for our 30 delivery riders?&rdquo; It has parts: price, range, repairs, safety, experiences of others.</p>
<p>Separate contexts. The helper for the range reads 20 pages about batteries. Its desk is full of batteries, and that is good, since it is only thinking about batteries. The leader never sees these 20 pages.</p>
<p>At the same time. Five helpers read simultaneously. The waiting time is that of the slowest.</p>
<p>Compression. Each one brings back half a page. The leader has five half pages in front of it and not a hundred. It is the same thing that made Inspector Halvorsen&rsquo;s five sheets so powerful in the chapter on context.</p>
<p>Focus. Whoever only has to find prices needs a single tool and a clear idea of when they are finished. They cannot get lost.</p>
{run('teamcost')}
<h3>What the table really says</h3>
<p>Go down the rows. With one part the single agent takes 4 minutes, the team 8. The team is slower, since it first has to plan and at the end has to put things together. With three parts it is 12 against 8 and with eight 32 against 8. The team always takes about 8 minutes, no matter how many parts there are, because they run side by side.</p>
<p>Now the costs. The single agent goes from 5 to 12 times a chat. The team goes from 3 to 24. So the more parts there are, the more time you save and the more you pay.</p>
<p>There was another finding in the report that sobers one up. In a test in which facts that are hard to find had to be looked for on the internet, the number of tokens used explained about 80 per cent of the differences. To put it simply, whoever reads more finds more. A team is to a large extent a way of reading a lot sensibly at the same time. This is no magic. It is diligence that you pay for.</p>
{note('Agents in Anthropic’s data used about 4 times the tokens of a chat, and the multi agent system about 15 times. A team only makes sense when the answer is worth that much.', 'warn')}
<h3>The bill for the scooters</h3>
<p>Let us attach numbers to the question about the 30 scooters, so that the decision is no longer a matter of taste. An ordinary chat about it costs, let us say, 2 cents.</p>
<p>One agent with five parts: according to the table 4 minutes per part, so 20 minutes, and roughly nine times a chat. 9 × 2 = 18 cents.</p>
<p>A team with five helpers: about 8 minutes and roughly 15 times a chat. 15 × 2 = 30 cents.</p>
<p>So you buy 12 minutes for 12 cents. If somebody is sitting in front of the screen and is being paid, that is a bargain. If the same question runs every night for 2,000 shops and nobody is waiting, then it is 240 dollars per night for nothing.</p>
<p>And now the value of the answer. 30 scooters cost about as much as a small flat. Whether the research costs 18 or 30 cents does not matter at all. With a question such as, &ldquo;When does the shop open?&rdquo; it would be absurd. This is what is meant by the sentence that a task has to be worth a team. Not that the team is expensive, but that some questions are cheap.</p>
''', kw=['parallel', 'context window', 'tokens', 'BrowseComp', '90.2 percent', '15 times'])

K.lesson('whennot', 'When a team makes things worse', f'''
<h3>Two painters, one portrait</h3>
<p>Two painters are to paint a portrait together. To save time one takes the left half of the face, the other the right. They do not talk to each other. Both are excellent. In the evening they push the halves together. One eye looks to the left, the other straight ahead. The light comes from two sides.</p>
<p>Neither of them made a mistake. Each made dozens of small decisions that nobody mentioned: where is the light, how old does she look, how thick is the brush. In a single head these decisions fit together automatically. In two heads they do not.</p>
<p>In June 2025 the company Cognition, which builds the programming agent Devin, published an article with the title &ldquo;Don&rsquo;t Build Multi-Agents&rdquo;. This was precisely their point. In every action there are silent decisions, and if two agents work without knowing the other&rsquo;s, the results contradict each other. Anthropic wrote in its own report, which appeared at almost the same time, that tasks in which everybody needs the same knowledge or in which the parts depend on each other are not suitable for teams. Two companies, two apparently contrary titles, and the same opinion.</p>
{run('split')}
<h3>The program tries to divide the work</h3>
<p>It gets two tasks and a list of what depends on what. With the research, four groups come out, each with one element: prices, safety, battery, reviews. Nobody needs anybody else. Four helpers can start at once.</p>
<p>With the program code only two groups come out. api.py, models.py and tests.py hang together. If somebody changes the name of a field in one, then it has to be changed in the others as well. Only the documentation can be done separately. So for this task one agent for the code and perhaps a second for the documentation. More people would not make it any faster. They would have to talk to one another all the time.</p>
{versus('Good fit for a team', 'Poor fit for a team',
    '<ul><li>Broad research with many separate questions</li><li>Checking many documents against the same rules</li><li>Comparing many products or options</li></ul>',
    '<ul><li>Editing code where files depend on each other</li><li>Writing one story or report with one voice</li><li>Anything needing quick back and forth between agents</li></ul>')}
<h3>A test for your own task</h3>
<p>Imagine that you gave the parts to people who sit in different cities and may not telephone. Each only gets one sheet of paper. In the evening they send in their results. Would the parts fit? If you think, &ldquo;They would have to talk to each other briefly about...&rdquo;, then write down what about. If it is one thing, put it on every sheet: &ldquo;The light comes from the left.&rdquo; If it is ten things, let one person do it.</p>
<h3>The silent decisions, made visible</h3>
<p>You can make these silent decisions visible with a small game. Ask two people, separately, to describe a living room in five sentences. Then compare. In one there is a window on the left, in the other there is none. One has a cat. The one is from 1970, the other from today.</p>
<p>Neither of them did anything wrong. You had said, &ldquo;a living room&rdquo;, and everything that you had not said they decided on themselves, without noticing.</p>
<p>Now imagine that one person was to describe the room and the other the people who are sitting in it. The second one writes, &ldquo;She looks out of the window at the snow.&rdquo; In the first text it is summer.</p>
<p>This is what happens when one agent writes the database and another one the page that shows it. The one calls the field &ldquo;customer_name&rdquo;, the other &ldquo;fullName&rdquo;. Both are good names. The program does not run.</p>
<p>There are three remedies, and you should try them in this order. First: do not divide it. Second: decide on the common things beforehand and write them on every sheet, for example a list with the names of all the fields. Third: let them work one after another, so that the second one sees what the first one did. What does not help is to hope that they will notice.</p>
''', kw=['shared context', 'dependencies', 'Cognition', 'implicit decisions', 'coding'])

K.lesson('budget', 'Context windows and the budget', f'''
<h3>Suitcases</h3>
<p>You are going away for a month. If you want to put everything into one suitcase, at some point it no longer closes. You sit on it, you take something out, and it is the thing that you need on the third day. With five people each carries a suitcase of their own. Nobody has everything with them. But everybody can close theirs.</p>
<p>For agents the suitcase is the context window. In the end it is this that decides whether a team is needed.</p>
{tsrun('budget', TS_BUDGET, {2: 'Imagine a 200,000 token window.', 4: 'Each part brings about 45,000 tokens of pages and results.', 5: 'A helper returns only a short summary.', 8: 'One agent keeps every part in one window.', 12: 'The lead keeps only summaries.', 13: 'Each helper keeps only its own part.'})}
<h3>The sum with the suitcases</h3>
<p>The program assumes that the window holds 200,000 tokens and that each part of the task brings about 45,000 tokens of pages with it.</p>
<p>Two parts, one agent: 90,000. It fits, and there is no reason for a team.</p>
<p>Five parts, one agent: 225,000. It does not fit. It has to throw something away, and perhaps this is the page that matters at the end.</p>
<p>Five parts, a team: each helper has 45,000, the leader only the five short summaries. All the suitcases close easily.</p>
<p>Windows are becoming larger. Some models can take in a million tokens today. So do this sum with your own numbers. But remember the chapter on context: a suitcase that can just be closed is not a well-packed suitcase.</p>
{steps('Questions to ask before building a team', [
    'Does the task split into parts that do not depend on each other?',
    'Would one agent’s context overflow, or is the task simply big?',
    'Is the answer valuable enough to pay several times the tokens?',
    'Can each helper be given a clear brief and a clear end point?',
    'If any answer is no, start with one agent and the patterns from Agent design.'])}
<h3>If in doubt, one</h3>
<p>The last line of the list is the most important. If one of the answers is no, begin with a single agent. You can still turn it into a team later on. The other way round hardly anybody does it, since a team that has been built once wants to be used.</p>
<p>There is a pleasant way in between. A single agent does the work and has one additional tool: &ldquo;Send somebody ahead to look something up.&rdquo; Most of the time it does not use it. When it has to look through 40 files in order to find one line, it does. This is not a team in the sense of this chapter, but it takes the most useful part from it, the separate desk.</p>
{see('agents', 'ag-patterns', 'Agent design: workflow patterns', 'Orchestrator and workers is one of the five patterns. Often a fixed workflow is enough.')}
<h3>How a team is allowed to grow</h3>
<p>If you start with a team after all, let it grow slowly. Begin with a leader and one helper, although the animation shows you that this is not worth it. You are not doing it for the result. You want to see whether the order arrives, whether the report comes back in the agreed form, and what happens if the helper does not find anything. When this is running smoothly, go to three.</p>
<p>Most teams never need more than five. Think of Mrs Kapoor on her Friday. Five half pages can be compared with one another. With 20 she would need somebody to read them for her, and then somebody who reads what that person has read. With every additional level something is lost.</p>
<p>And measure it against the single agent, every time. Take 20 real questions, let both answer them, and have somebody judge the answers without knowing who wrote which. If the team is not clearly better or clearly faster, you know what to do. It is not a defeat. You have saved a lot of money.</p>
''', kw=['context budget', 'window', 'summary', 'overflow'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A team is a lead agent plus helpers with separate jobs.</p>',
    '<p>Teams help with broad, separable work and hurt with connected work.</p>',
    '<p>Weigh tokens against gains, keep contexts separate, return summaries.</p>',
    '<p>Prove it with evaluations, and fall back to one agent when the gain is small.</p>')}
{grow('Know what a team is.', 'Know when it fits.', 'Prove it is worth the cost.')}
<h3>A second example: a school newspaper gets bigger</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a school there is a newspaper with four pages. Leila makes it on her own. She writes, she takes photographs, she lays out the pages. It takes her two weeks, and it is a good newspaper. Everything in it sounds like Leila.</p>
<p>For the school&rsquo;s 100th birthday it is supposed to have 40 pages. She does the sum. Twenty weeks. So a team.</p>
<p>She takes the plan apart. A page with interviews with old pupils. One with old photographs from the archive. A history of the building. A quiz. The result of the 1974 football tournament. These have nothing to do with one another. Five people get five sheets. On each it says what is wanted, how long, by when, and what somebody else is already doing. After a week she has five half pages in front of her. 20 people were able to work at the same time. Nobody was in anybody else&rsquo;s way.</p>
<p>Then there is the leading article, two pages: &ldquo;What this school means to us.&rdquo; Somebody suggests, &ldquo;Five people, each writes one paragraph.&rdquo; She nearly agrees. Then she imagines it. Five beginnings. The word &ldquo;community&rdquo; four times. Two would tell the same story about the headmaster. She gives it to a single person, Tomek. He is allowed to ask anybody for anything. But he writes alone.</p>
<p>On the last evening the pages are laid out. Two people do it at the same time, one from the front, one from the back. When they meet in the middle, one of them has used a different font for the headings. An hour of work. &ldquo;I should have told them,&rdquo; Leila says. &ldquo;It would have been one sentence on the sheet.&rdquo;</p>
<p>In the end she adds it up. The newspaper has 40 pages and took four weeks. Altogether the people put in about three times as many hours as Leila would have needed on her own, for getting organised, for asking questions, for doing things twice. It was worth it. The birthday was in five weeks&rsquo; time and not in twenty.</p>
<p>And the next ordinary edition with four pages? She makes that on her own again.</p>
<h3>A wrong belief</h3>
<p>&ldquo;With several agents, one checks the other, so they make fewer mistakes.&rdquo; This can be, if you build it on purpose: one writes, a second one checks, with clear criteria. But it does not happen by itself. If three agents read the same wrong source, then three of them are wrong, and they agree with each other, and this looks particularly convincing. And each handover is a place at which something can be lost. A team does not make things right. It makes them broad.</p>
{lab('Split or not', 'Pick three tasks from your own life: planning a family trip, writing a school project report, and comparing five phones. For each, list the parts, draw arrows between parts that depend on each other, and decide one agent or a team. Write one line of reasoning for each.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a task that is coming up at home or at work and that several people could do. Write down the parts. Draw a line between two parts if the result of one changes the other. Now look at the picture. Groups that are connected by lines belong in one pair of hands. How many hands are needed? Compare it with how many you had first thought of.</p>
<p>Then find out in the animation from how many parts on a team is faster than a single agent, and what it costs at this point. Would you pay this if you were waiting in front of the screen? And if it ran overnight?</p>
{recap([
    '<b>Multi agent</b>: several agents, each with its own context and tools, usually a lead plus helpers.',
    '<b>Why</b>: separate contexts, parallel work, short summaries. Anthropic’s team beat one agent by 90.2% on its research eval.',
    '<b>Cost</b>: about 15 times the tokens of a chat, against about 4 times for one agent.',
    '<b>When not</b>: connected work, shared decisions, most coding (Cognition and Anthropic, June 2025).',
    '<b>Rule</b>: start with one agent. Add a team only for broad, separable, valuable work.'],
    'Multi agent 1.2: orchestrators and workers.')}
{files('Two tasks: decide when a team fits, and count the token cost.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A multi agent system is', ['One very large model', 'Several agents with their own contexts and tools working on one goal', 'A chat with many users', 'A model with many layers'], 1, 'Many loops.', 'Usually a lead plus helpers.')
K.quiz('e', 'A subagent is', ['A smaller GPU', 'A helper agent the lead starts for one part of the job', 'A database', 'A prompt template'], 1, 'Helper.', 'Its own context and brief.')
K.quiz('e', 'Which task suits a team best?', ['Fixing one typo', 'Comparing ten laptops on price, battery, reviews and service', 'Writing a two line email', 'Adding two numbers'], 1, 'Broad and separable.', 'Each part can run alone.')
K.quiz('e', 'Helpers should send the lead', ['Everything they read', 'A short summary with sources', 'Nothing', 'Their whole context'], 1, 'Compress.', 'Keeps the lead’s window clean.')
K.quiz('m', 'Anthropic’s research team of agents used about how many times the tokens of a chat?', ['2', '4', '15', '100'], 2, '15x.', 'Single agents used about 4x.')
K.quiz('m', 'Why do teams often struggle with coding tasks?', ['Code is too short', 'Files depend on each other, so separate helpers make clashing decisions', 'Models cannot write code', 'Compilers block them'], 1, 'Dependencies.', 'Shared context matters.')
K.quiz('m', 'Cognition’s warning was that every action carries', ['A price', 'Hidden decisions others need to see', 'A virus', 'A timestamp'], 1, 'Implicit decisions.', 'Share context, or do not split.')
K.quiz('m', 'On BrowseComp, which factor explained about 80% of the score differences?', ['Model name', 'Tokens spent', 'Number of tools', 'Prompt length'], 1, 'Tokens.', 'More useful thinking and searching.')
K.quiz('h', 'A team cuts time from 20 minutes to 8 but costs 4 times the tokens. When is that worth it?', ['Never', 'When faster or better answers are worth more than the extra cost', 'Always', 'Only at night'], 1, 'Value.', 'Measure it.')
K.quiz('h', 'Two helpers each write half of one essay. The likely problem is', ['Too fast', 'Different tone and repeated points, because neither saw the other’s choices', 'No problem', 'Too few tokens'], 1, 'One voice.', 'Writing needs shared context.')
K.quiz('x', 'Interview: when would you choose a multi agent design over a single agent?', ['Always, more is better', 'When the task is broad, splits into independent parts, would overflow one context, and the value justifies several times the token cost, and I would prove the gain with evaluations', 'Never', 'Only for chatbots'], 1, 'Fit, cost, proof.', 'Start simple.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A task has 6 parts at 4 minutes each. Minutes for one agent doing them in order?', '24', 'Multiply.', ['6 parts.', '4 minutes each.', eq('24')], check=24)
K.calc('e', 'With helpers in parallel, the same 6 parts take one round of 4 minutes plus 4 minutes of planning and combining. Total minutes?', '8', 'Add.', ['4 + 4.', 'Parts overlap.', eq('8')], check=8)
K.calc('m', 'A chat uses 3,000 tokens. A team uses 15 times that. Tokens?', '45000', 'Multiply.', ['3,000 &times; 15.', 'Team cost.', eq('45,000')], check=45000)
K.calc('m', 'A window holds 200,000 tokens. Instructions take 8,000 and each part 45,000. How many whole parts fit in one agent?', '4', 'Divide what is left.', ['192,000 left.', '/ 45,000 = 4.27.', eq('4 whole parts')], check=4)
K.calc('h', 'Tokens cost 3 dollars per million. A team run uses 1.2 million tokens. Dollars per run? One decimal.', '3.6', 'Multiply.', ['1.2 &times; 3.', 'Per run.', eq('3.6 dollars')], check=3.6, tol=0.05)
K.calc('h', 'One agent is right 60% of the time, a team 78%. Per 1,000 questions, how many more right answers does the team give?', '180', 'Difference.', ['780 against 600.', 'Subtract.', eq('180')], check=180)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('use_team', 'e', 'Team or single agent',
         '<p>Write <code>use_team(parts, dependent, worth_it)</code>. Return "team" only if parts is at least 3, dependent is False and worth_it is True. Otherwise return "single".</p>',
         '''
def use_team(parts, dependent, worth_it):
    # your code here
    pass
''', [('use_team(5, False, True)', 'team'), ('use_team(5, True, True)', 'single'), ('use_team(2, False, True)', 'single'), ('use_team(8, False, False)', 'single')],
         '''
def use_team(parts, dependent, worth_it):
    if parts >= 3 and not dependent and worth_it:
        return "team"
    return "single"
''', 'All three conditions must hold.', '<p>The default is one agent. A team must earn its place.</p>')
K.assign('team_tokens', 'm', 'Count the team’s tokens',
         '<p>Write <code>team_tokens(base, per_part, summary, parts)</code>. The lead uses base plus parts times summary. Each helper uses base plus per_part. Return the total for the lead and all helpers.</p>',
         '''
def team_tokens(base, per_part, summary, parts):
    # your code here
    pass
''', [('team_tokens(8000, 45000, 2000, 5)', 283000), ('team_tokens(1000, 10000, 500, 1)', 12500), ('team_tokens(0, 0, 0, 3)', 0)],
         '''
def team_tokens(base, per_part, summary, parts):
    lead = base + parts * summary
    helpers = parts * (base + per_part)
    return lead + helpers
''', 'Lead plus helpers.', '<p>Every helper pays the base cost again. That is part of why teams use more tokens.</p>')

K.must('Multi agent system', 'Several agents, each with its own context window, tools and instructions, cooperating on one goal. Usually a lead agent plus helper subagents.')
K.must('Why it helps', 'Separate clean contexts, parallel work, and short summaries back to the lead. Anthropic’s research team beat one agent by 90.2% on its internal eval (June 2025).')
K.must('The cost', 'About 15 times the tokens of a chat, against about 4 times for one agent. Only worth it for valuable answers.')
K.must('When not to', 'Connected work where agents need shared context, most coding, one voice writing. Cognition: actions carry implicit decisions.')
K.must('Rule of thumb', 'Start with one agent and simple patterns. Add a team for broad, separable work, and prove the gain with evaluations.')

T = K.topic(
    slug='ag-multi', topic='ag-multi', step=(1, 'Teams of agents', 'ag-x1', 'When many agents beat one, how a lead agent directs helpers, and how agents pass work to each other.', 'Multi agent systems'),
    title='One agent or many', short='One agent or many', badge='1.1', minutes=35,
    lead='Learn what a multi agent system is, why a lead agent with helpers can beat one agent on broad research, what it costs in tokens, and why connected work such as most coding is a poor fit.',
    desc='multi agent, subagent, lead agent, worker, parallel, context window, tokens, 15 times, 90.2 percent, BrowseComp, Anthropic research system, Cognition, implicit decisions, shared context, dependencies, coding, TypeScript',
    summary='When a team of agents beats one agent, and when it only costs more.',
    keywords=['multi agent', 'subagents', 'context window', 'token cost'],
    recap='<p>A team gives each part a fresh context and runs in parallel, at about 15 times the tokens of a chat. Use it for broad, separable work, and keep connected work in one agent.</p>',
    added='2026-12-08')
