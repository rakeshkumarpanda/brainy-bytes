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
{talk('A multi agent system is a group of agents, each running its own loop with its own instructions, tools and context window, working together on one goal. Usually a lead agent splits the work and helper agents, often called subagents or workers, do the parts. It sounds like a better team always wins, but it does not. Teams cost many more tokens, and they only help when the work splits into parts that do not depend on each other. Play the animation with one agent and with a team, then make the parts depend on each other and watch the team stumble.')}
{wwh('Several agents, each with its own context, tools and instructions, cooperating on one task, usually with a lead agent and helpers.',
     'One context window can only hold so much. Separate parts can run at the same time, each with a clean, focused context.',
     'Only when the task is broad, splits into independent parts, and the result is worth several times the tokens.')}
{scene('the wedding planner', '<p>An Indian wedding has a hundred jobs: caterer, decorator, photographer, mehendi artist, band. One planner trying to do everything alone forgets things and works for months. A good planner hands each job to a specialist with a clear brief, then checks the pieces fit. But the planner never lets two people choose the colours separately, because colours must match everywhere. That is exactly when to split work and when to keep it together.</p>')}
{viz('agmulti')}
{see('genai', 'ga-multi', 'Generative AI: multi agent basics', 'The short overview. This section goes deeper into design, handoffs, protocols and frameworks.')}
''', kw=['multi agent', 'subagent', 'lead agent', 'worker', 'team of agents'])

K.lesson('why', 'Why a team can beat one agent', f'''
{talk('In June 2025 Anthropic described the research feature in Claude. A lead agent, Claude Opus 4, planned the research and started helper agents running Claude Sonnet 4, each searching one part in parallel. On Anthropic’s internal research evaluation this team beat a single Opus 4 agent by 90.2 percent. They also found that, on the BrowseComp browsing test, how many tokens were spent explained about 80 percent of the difference in scores. A team is partly a way to spend more tokens usefully: each helper gets a fresh context window for its own part.')}
{table(['Reason', 'What it means', 'Example'], [
    ['Separate contexts', 'Each helper sees only its part, so nothing crowds it out', 'One helper reads 20 pages on battery life without filling the lead’s window'],
    ['Parallel work', 'Helpers run at the same time', 'Five parts in one round instead of five rounds'],
    ['Compression', 'Helpers return short summaries, not everything they read', 'The lead gets 5 short reports, not 100 pages'],
    ['Focus', 'Each helper has a narrow brief and fewer tools', 'A price helper only has web search and a table format']])}
{run('teamcost')}
{note('Agents in Anthropic’s data used about 4 times the tokens of a chat, and the multi agent system about 15 times. A team only makes sense when the answer is worth that much.', 'warn')}
''', kw=['parallel', 'context window', 'tokens', 'BrowseComp', '90.2 percent', '15 times'])

K.lesson('whennot', 'When a team makes things worse', f'''
{talk('Cognition, the company behind the Devin coding agent, wrote a blog post in June 2025 called Don’t Build Multi-Agents. Their point was simple. Every action an agent takes carries hidden decisions, such as a naming style or an assumption about the data. If two helpers work on connected parts without seeing each other’s decisions, their results clash. Anthropic said the same: domains where all agents need the same context, or where parts depend on each other, are a poor fit. Most coding tasks fall here, because files depend on each other. The program groups parts by their dependencies. Research topics split cleanly. Code files mostly do not.')}
{run('split')}
{versus('Good fit for a team', 'Poor fit for a team',
    '<ul><li>Broad research with many separate questions</li><li>Checking many documents against the same rules</li><li>Comparing many products or options</li></ul>',
    '<ul><li>Editing code where files depend on each other</li><li>Writing one story or report with one voice</li><li>Anything needing quick back and forth between agents</li></ul>')}
''', kw=['shared context', 'dependencies', 'Cognition', 'implicit decisions', 'coding'])

K.lesson('budget', 'Context windows and the budget', f'''
{talk('The real limit is the context window. One agent doing five big parts may need far more tokens than its window holds, so old facts get dropped or summarised. A team spreads that load: each helper’s window holds one part, and the lead’s window only holds short summaries. The TypeScript program does this sum. With two parts, one agent is fine. With five, one agent goes over its window, while the team stays well under.')}
{tsrun('budget', TS_BUDGET, {2: 'Imagine a 200,000 token window.', 4: 'Each part brings about 45,000 tokens of pages and results.', 5: 'A helper returns only a short summary.', 8: 'One agent keeps every part in one window.', 12: 'The lead keeps only summaries.', 13: 'Each helper keeps only its own part.'})}
{steps('Questions to ask before building a team', [
    'Does the task split into parts that do not depend on each other?',
    'Would one agent’s context overflow, or is the task simply big?',
    'Is the answer valuable enough to pay several times the tokens?',
    'Can each helper be given a clear brief and a clear end point?',
    'If any answer is no, start with one agent and the patterns from Agent design.'])}
{see('agents', 'ag-patterns', 'Agent design: workflow patterns', 'Orchestrator and workers is one of the five patterns. Often a fixed workflow is enough.')}
''', kw=['context budget', 'window', 'summary', 'overflow'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a team is several agents with separate jobs. A student can say when a team helps and when it hurts. A professional measures the token cost against the gain and designs clear splits. An expert builds the evaluations that prove the team is worth it, and changes the design when the numbers say so.')}
{ladder(
    '<p>A team is a lead agent plus helpers with separate jobs.</p>',
    '<p>Teams help with broad, separable work and hurt with connected work.</p>',
    '<p>Weigh tokens against gains, keep contexts separate, return summaries.</p>',
    '<p>Prove it with evaluations, and fall back to one agent when the gain is small.</p>')}
{grow('Know what a team is.', 'Know when it fits.', 'Prove it is worth the cost.')}
{lab('Split or not', 'Pick three tasks from your own life: planning a family trip, writing a school project report, and comparing five phones. For each, list the parts, draw arrows between parts that depend on each other, and decide one agent or a team. Write one line of reasoning for each.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
