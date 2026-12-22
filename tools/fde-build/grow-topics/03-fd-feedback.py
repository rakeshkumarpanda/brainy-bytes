# Hand over and grow 6.3: the field to product feedback loop. Checked against The Pragmatic Engineer, "Forward
# deployed engineers" (Palantir's Foundry grew from repeated field work) and its OpenAI section (the call centre voice
# customer whose eval data went back to research), the Salesforce FDE blog post (a reservation platform agent and
# Agentforce Observability), and the market seat's count of feedback to product in 8 of 12 FDE job posts.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-feedback')
K = Kit()

K.code('cluster', r'''
# Cluster field issues from several customers by shared words, score reach x pain, and write a field report
STOP = set("a an the to of in on for and or is are it at by with from when not no can".split())

issues = [  # customer, pain 1 to 5, what happened
    ("Bank", 4, "export to csv fails on large reports"),
    ("Hospital", 3, "sso login loops after password change"),
    ("Retailer", 5, "export to csv times out for big reports"),
    ("Insurer", 2, "wants a purple theme"),
    ("Bank", 3, "sso login loop after reset"),
    ("Logistics", 4, "csv export fails on reports over 10k rows"),
]

def words(text):
    return {w for w in text.lower().split() if w not in STOP}

def jaccard(a, b):
    return len(a & b) / len(a | b)

groups = []
for cust, pain, text in issues:
    w = words(text)
    best = max(groups, key=lambda g: jaccard(w, g["words"]), default=None)
    if best and jaccard(w, best["words"]) >= 0.25:
        best["items"].append((cust, pain, text))
        best["words"] |= w
    else:
        groups.append({"words": set(w), "items": [(cust, pain, text)]})

for g in groups:
    custs = {c for c, _, _ in g["items"]}
    g["reach"] = len(custs)
    g["pain"] = sum(p for _, p, _ in g["items"]) / len(g["items"])
    g["score"] = round(g["reach"] * g["pain"], 1)
groups.sort(key=lambda g: g["score"], reverse=True)

top = groups[0]
print(f"## Field note: {top['items'][0][2]}")
print(f"Reach: {top['reach']} customers. Average pain {top['pain']:.1f} of 5. Score {top['score']}.")
for cust, pain, text in top["items"]:
    print(f"- {cust} (pain {pain}): {text}")
print("Other groups:", ", ".join(f"{g['items'][0][2]} ({g['score']})" for g in groups[1:]))
''')

K.code('atstake', r'''
# Revenue at stake: which open feature requests block or put at risk how much ARR (made up accounts)
accounts = {"Bank": 600_000, "Hospital": 250_000, "Retailer": 400_000, "Insurer": 150_000, "Logistics": 100_000}

requests = {
    # request: {account: "blocked" (cannot expand or go live) or "risk" (raised at renewal)}
    "Large report export": {"Bank": "blocked", "Retailer": "risk", "Logistics": "risk"},
    "SSO loop after password reset": {"Hospital": "risk", "Bank": "risk"},
    "Purple theme": {"Insurer": "risk"},
}

WEIGHT = {"blocked": 1.0, "risk": 0.5}  # our own rough weighting, written down so others can challenge it

rows = []
for name, hits in requests.items():
    at_stake = sum(accounts[a] * WEIGHT[k] for a, k in hits.items())
    rows.append((at_stake, name, len(hits)))
for at_stake, name, n in sorted(rows, reverse=True):
    print(f"{name:32s} {n} accounts  weighted ARR at stake {at_stake:>10,.0f}")
''')

K.code('privacy', r'''
# Privacy safe aggregation of field notes across customers before they leave the field team
import re
from collections import defaultdict

K_MIN = 3   # only report a theme when at least 3 different customers have it

notes = [
    ("Bank", "export", "Ana (ana@bank.example) cannot export report 4411"),
    ("Retailer", "export", "Export of 12000 rows times out for user 0098"),
    ("Logistics", "export", "csv export fails, phone 555 0100 for callbacks"),
    ("Hospital", "sso", "SSO loop for nurse after reset"),
    ("Bank", "sso", "SSO loop after password change"),
    ("Insurer", "theme", "Wants a purple theme"),
]

def scrub(text):
    text = re.sub(r"^[A-Z][a-z]+ \(\S+@\S+\)", "[person]", text)   # a name followed by an email
    text = re.sub(r"\S+@\S+", "[email]", text)
    return re.sub(r"\d[\d ]{2,}\d", "[number]", text)

themes = defaultdict(lambda: {"customers": set(), "examples": []})
for cust, theme, text in notes:
    themes[theme]["customers"].add(cust)
    themes[theme]["examples"].append(scrub(text))

for theme, t in themes.items():
    n = len(t["customers"])
    if n < K_MIN:
        print(f"{theme:7s} held back: only {n} customer(s), too easy to tell who it is")
        continue
    print(f"{theme:7s} {n} customers")
    for e in t["examples"]:
        print("   ", e)
''')

CLUSTER_TS = '''// Group field issues by shared words (Jaccard similarity) and count distinct customers per group
type Issue = { customer: string; text: string };

const STOP = new Set(["a", "the", "to", "on", "for", "after", "of"]);
const words = (s: string) => new Set(s.toLowerCase().split(" ").filter((w) => !STOP.has(w)));

function jaccard(a: Set<string>, b: Set<string>): number {
  let both = 0;
  a.forEach((w) => { if (b.has(w)) both++; });
  return both / (a.size + b.size - both);
}

function cluster(issues: Issue[], threshold: number) {
  const groups: { words: Set<string>; customers: Set<string>; first: string }[] = [];
  for (const it of issues) {
    const w = words(it.text);
    const scores = groups.map((g) => jaccard(w, g.words));
    const best = Math.max(-1, ...scores);
    if (best >= threshold) {
      const g = groups[scores.indexOf(best)];
      w.forEach((x) => g.words.add(x));
      g.customers.add(it.customer);
    } else {
      groups.push({ words: w, customers: new Set([it.customer]), first: it.text });
    }
  }
  return groups.sort((a, b) => b.customers.size - a.customers.size);
}

const groups = cluster([
  { customer: "Bank", text: "export to csv fails on large reports" },
  { customer: "Retailer", text: "export to csv times out for big reports" },
  { customer: "Insurer", text: "wants a purple theme" },
  { customer: "Logistics", text: "csv export fails on reports over 10k rows" },
], 0.25);
groups.forEach((g) => console.log(`${g.customers.size} customers: ${g.first}`));'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('loop', 'Why the feedback loop is half the job', f'''
{talk('A doctor who visits patients at home learns things no lab can teach: which medicine people forget to take, which instructions confuse them, which stairs they cannot climb. A good doctor tells the hospital, so the next patient gets better care. An FDE is in the same spot. You see the product break in real places every day. The product team in the head office does not. If you fix things only for your customer, the next FDE fixes the same thing again next month. Carrying what you learn back to the product, with evidence, is what turns a services job into a better product for everyone.')}
{wwh('The field to product loop is the steady habit of turning what you see at customers into evidence the product and research teams can act on, and then telling the customer what happened.',
     'Feedback to product is named in 8 of the 12 FDE job posts the course studied, more than any other non-technical skill. Without it, every engagement is custom work that never gets cheaper.',
     'Write short field notes with evidence, find patterns across customers, turn the strong ones into feature requests and RFCs, send model failures to research with a minimal repro, and close the loop with the customer without promising dates.')}
{steps('The loop, from field to product and back', [
    '<b>Observe</b>: a break, a workaround or a repeated ask at a customer.',
    '<b>Note</b>: a short field note with evidence, written the same day.',
    '<b>Pattern</b>: group notes across customers and score reach times pain.',
    '<b>Request</b>: a feature request or RFC that states the need, the evidence and the money at stake.',
    '<b>Decide</b>: product says yes, later or no, and says why.',
    '<b>Close</b>: tell the customer what happened, and update the field playbook.'])}
{story('A product built from field work', '2010s', '<p>The Pragmatic Engineer describes how Palantir\u2019s Foundry platform grew out of repeated field work: patterns that FDEs, called Deltas, built again and again at customers were pulled back into the core product by the product engineers, called Devs.</p>', 'https://newsletter.pragmaticengineer.com/p/forward-deployed-engineers')}
{story('From one customer\u2019s data issues to a product', '2025', '<p>Salesforce writes that its first agent for a reservation platform customer struggled with data issues. The FDE pod fixed them in about a week and the customer launched a second agent. The pod\u2019s feedback about what was hard to see inside agents fed into a new product, Agentforce Observability.</p>', 'https://www.salesforce.com/blog/forward-deployed-engineer/')}
{see('genai', 'ga-cases', 'Generative AI case studies', 'Real deployments and what each one taught the vendor.')}
''', kw=['feedback loop', 'field to product', 'Delta', 'Dev', 'product feedback', 'Foundry'])

K.lesson('notes', 'Field notes with evidence', f'''
{talk('A detective writes notes at the scene, not a week later from memory, and writes down what they saw, not what they guess. A field note works the same. On the day you see something break or a user find a workaround, spend ten minutes writing what happened, how often, what it costs, and the proof: a trace id, a screenshot, a number of minutes lost. One good note is small. A hundred good notes from twenty FDEs are how a product team learns what to build next.')}
{tmpl('Field note (10 minutes, same day)', """
Field note 2026-03-04, made up insurer, claims assistant          Author: <FDE>
Title (the need, not a fix):  Handlers cannot get reports over 10k rows into their own tools

What happened   Export to CSV timed out 3 times today for reports of 12k to 40k rows.
Who and how often  The 6 analysts on the reporting team, about 4 reports each a week.
Cost today      Workaround: they split the report by month by hand, about 25 minutes each time.
Evidence        Traces t-2214, t-2219, t-2230. Timeout at 30 s in the export service log.
Already seen at  Made up bank (field note 2026-02-11). Possibly the made up retailer.
What I did      Raised the timeout for this customer only (config, expires 2026-04-30).
Ask             Product: a way to export large reports. Not asking for a specific design.
""")}
{table(['A weak note', 'A strong note', 'Why it matters'], [
    ['"Export is broken"', '"Export times out over 30 seconds for reports over 10k rows"', 'A product engineer can reproduce it'],
    ['"Users hate it"', '"6 analysts lose about 25 minutes, 4 times a week each"', 'Cost turns a complaint into a priority'],
    ['"Add a big export button"', '"They need large reports in their own tools"', 'The need leaves room for a better fix'],
    ['No proof', 'Trace ids, log lines, an eval slice', 'Others can check it without you'],
    ['Written at the end of the engagement', 'Written the same day', 'Details fade within days']])}
{field('field notes', [
    ['You fixed it for this customer with a config change', 'Write the note anyway, mark the local fix with an expiry date, and link the two'],
    ['A user asks for a feature in a meeting', 'Ask what they are trying to do and what it costs today. Write that down, not the feature'],
    ['You see the same issue a second time at another customer', 'Link the new note to the old one. Two linked notes are the start of a pattern'],
    ['Notes contain names, emails or customer data', 'Remove them before notes leave the field team, keep the raw copy in the customer\u2019s space']])}
{see('agents', 'ag-observe', 'Agent observability', 'Traces and trace ids, the best evidence a field note can carry.')}
''', kw=['field note', 'evidence', 'trace id', 'workaround cost', 'need not solution'])

K.lesson('pattern', 'One-off or pattern: reach times pain', f'''
{talk('One child in a class with a cough is a cold. Ten children with the same cough in a week is something the school nurse must report. Field issues are the same. One customer asking for a purple theme is a one-off. Three customers whose exports fail on big reports, each describing it in different words, is a pattern. Finding patterns means putting notes from many customers side by side, grouping the ones that describe the same problem, and scoring each group by how many customers it reaches and how much it hurts.')}
{viz('fdfeedcluster')}
{run('cluster')}
{table(['Signal', 'One-off', 'Pattern'], [
    ['Customers', 'One, however loud', 'Three or more, a common rule of thumb'],
    ['Cause', 'Their own setup, a rare legacy system', 'Something in the product or in how most customers work'],
    ['Right fix', 'Config, a field template, or a polite no', 'A product change'],
    ['Where it goes', 'The account README and the field playbook', 'A feature request or RFC to product']])}
{deep('Scoring without fooling yourself', '<p>Reach times pain is a simple score, and simple is the point: everyone can see how it was made and argue with it. Count distinct customers, not tickets, so one noisy account does not look like a trend. Weight pain by cost (minutes lost, money, risk) when you have it, and by a 1 to 5 scale when you do not. Read the groups by hand before you trust them, because word overlap joins issues that share words but not causes, and misses issues that use different words for the same thing. The program is a first sort, the judgement is yours.</p>')}
{ts('cluster_issues.ts', CLUSTER_TS, {4: 'Common small words are dropped so they do not count as shared meaning.', 10: 'Jaccard similarity: shared words divided by all distinct words.', 19: 'Join the closest group when it is similar enough.', 24: 'Otherwise the issue starts its own group.', 27: 'Groups with the most distinct customers come first.'})}
''', kw=['pattern', 'one-off', 'clustering', 'Jaccard similarity', 'reach', 'pain', 'prioritisation'])

K.lesson('request', 'Feature requests with evidence and money at stake', f'''
{talk('When you ask your parents for a new bike, "I want a red bike" gets a shrug. "My bike is too small, my knees hit the handlebars, and I cannot ride to school with my friends" gets a real conversation, and maybe a better answer than the one you asked for. Product managers work the same way. A request that names a feature is easy to say no to. A request that names a need, shows evidence, says how many customers have it and how much revenue depends on it, is hard to ignore. Never promise the customer a date for it. Only product can make that promise.')}
{viz('fdfeedreport')}
{table(['Part of a request', 'What to write', 'Example (made up)'], [
    ['The need', 'What the user is trying to do and cannot', 'Analysts need reports over 10k rows in their own tools'],
    ['Evidence', 'Traces, logs, minutes lost, a failing eval slice', 'Traces t-2214 to t-2230, timeouts at 30 seconds'],
    ['Reach', 'Distinct customers and users', '3 customers, about 40 analysts'],
    ['Money at stake', 'ARR blocked or at risk, roughly weighted', 'One expansion blocked, two renewals raising it'],
    ['Workaround cost', 'What living with it costs today', 'About 25 minutes per report, 4 times a week per analyst'],
    ['What was said to the customer', 'Exactly what was promised, if anything', '"We have raised it with product." No date given']])}
{run('atstake')}
{script('A customer pushes for a date', [
    ['Customer', 'Can you promise the big export will be in the product by June?'],
    ['FDE', 'I cannot promise a date, because the product team sets the roadmap. What I can do is send them the evidence today, with your traces and the time your analysts lose.'],
    ['Customer', 'And until then?'],
    ['FDE', 'I have raised the timeout for your account until the end of April, and I will tell you what product decides as soon as I hear.']])}
{field('the roadmap and the customer', [
    ['The biggest customer wants a feature that helps nobody else', 'Separate their need from the feature. Often a config, a template or a partner tool meets the need'],
    ['Sales already promised a date', 'Tell your account team first, then reset it with the customer together, in writing'],
    ['Product says no', 'Ask why and write it down. Tell the customer honestly, with the workaround that stays'],
    ['Product says later', 'Do not pass on a guessed date. Say it is planned, and that you will update them when it ships']])}
''', kw=['feature request', 'revenue at stake', 'ARR', 'evidence', 'roadmap', 'no promises'])

K.lesson('rfc', 'Writing an RFC product can accept', f'''
{talk('Some requests are too big for a ticket. When the fix changes how the product works, product teams often ask for an RFC, short for request for comments. It is a short document that says what the problem is, who has it, what options exist, which one you suggest and what it would cost. Then people comment on it before anyone builds. Writing a good RFC from the field is how an FDE gets a seat at the product table: you bring what no one at head office has, which is the view from inside real customers.')}
{tmpl('Field RFC (two pages at most)', """
RFC: Large report export                         Author: <FDE>   Reviewers: export PM, export tech lead
Status: draft for comment                         Date: 2026-03-12

1. Problem
   Analysts at 3 customers cannot get reports over 10k rows into their own tools. Export times
   out at 30 seconds. Field notes 2026-02-11, 2026-03-04, 2026-03-09.

2. Who and how much
   About 40 analysts. About 25 minutes lost per large report, 4 reports a week each.
   One expansion blocked, two renewals raising it (account team has the figures).

3. What customers do today
   Split reports by month by hand. One customer has a temporary timeout raise that expires 2026-04-30.

4. Options
   a. Raise the timeout for everyone           cheap, moves the limit, does not fix 100k rows
   b. Background export with an email link     medium, fixes size, adds a step for users
   c. Direct connector to the customer's warehouse   large, best fit for analysts, needs security review

5. Suggestion
   b now, c as a follow up for warehouse customers. Measure: share of exports over 10k rows that finish.

6. Open questions
   File retention for exported reports. Whether option b needs a new permission.

7. Not asking for
   A date for customers. A custom build for one account.
""")}
{table(['What reviewers look for', 'Weak RFC', 'Strong RFC'], [
    ['Problem', 'Starts with the solution', 'Starts with the need and the evidence'],
    ['Options', 'One option, the one the customer asked for', 'Two or three, including the cheapest one'],
    ['Cost', 'Not mentioned', 'A rough size for each option'],
    ['Measure', 'None', 'A number that shows the fix worked'],
    ['Scope', 'Solves one customer\u2019s edge case', 'Solves the pattern, with one customer\u2019s edge case left out']])}
{note('Keep customer names and figures in the internal copy only, and check your company\u2019s rules on what field data may be shared in product documents.', 'tip')}
{see('fde', 'fd-writing', 'Writing for customers and your own team', 'Design docs, ADRs and BLUF writing. An RFC uses the same skills.')}
''', kw=['RFC', 'request for comments', 'options', 'product review', 'design doc'])

K.lesson('research', 'Sending model failures to research', f'''
{talk('When a car keeps making a strange noise, the mechanic needs to hear it. "It makes a noise sometimes" is useless. "It squeals when I brake going downhill in the rain, here is a recording" gets fixed. Model failures are the same. When the model keeps failing on a kind of input at a customer, the research team can only help if you give them a minimal repro: the smallest set of real cases that shows the failure, the expected answer for each, and the numbers from your eval. And you may only share customer data if the agreement with the customer allows it.')}
{story('Field evals that improved the model for everyone', '2025', '<p>The Pragmatic Engineer describes an OpenAI customer with a call centre that wanted to use a voice model. The FDEs\u2019 evals showed the model was not yet good enough for the task. The team took the eval data back to research, the model improved, the customer became one of the first to deploy, and the improvement also reached the Realtime API for every customer.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
{tmpl('Model failure report to research', """
Model failure: dates in mixed English and Arabic claim letters        Author: <FDE>
Model and version: <pinned model id>      Prompt version: answer v7      Date: 2026-04-02

Failure          The model swaps day and month when the letter mixes Arabic and English dates.
Eval slice       40 cases (of 400 in the suite). Pass rate 55 percent on the slice, 94 percent overall.
Minimal repro    6 cases attached, each with input, expected output and actual output.
What we tried    Two prompt changes (+5 points), a date parser before the model (+20 points, now 75).
Impact           Wrong dates mean wrong payment deadlines. Kept behind human review today.
Data             Cases are synthetic rewrites of real letters. The customer approved sharing on 2026-03-30.
Ask              Is this a known weakness? Is a model update planned that we should test?
""")}
{steps('Before anything leaves the customer', [
    'Check the contract and data agreement say what you may share with your own company, and for what purpose.',
    'Prefer synthetic or rewritten cases that keep the pattern but drop the real people.',
    'Remove names, emails, account numbers and free text you do not need.',
    'Get written approval from the customer for any real data, and record it in the report.',
    'Share through your company\u2019s approved channel, never a personal chat or email.'])}
{run('privacy')}
{deep('Privacy safe aggregation across customers', '<p>Field notes from many customers are valuable to the product team, and also risky. A theme that only one customer has can identify that customer even with the name removed. A common safeguard is a minimum group size: report a theme only when at least a set number of different customers have it, and hold back smaller groups. Scrub direct identifiers such as emails, phone numbers and ids before notes leave the field team. These steps reduce risk but do not replace the contract terms and your company\u2019s privacy rules.</p>')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'Eval slices and failing cases are built there. This lesson only covers sending them to research.')}
''', kw=['model failure', 'minimal repro', 'eval slice', 'research', 'data sharing', 'privacy', 'k anonymity'])

K.lesson('close', 'Closing the loop and building playbooks', f'''
{talk('If you post a letter to a shop and never hear back, you stop writing to them. Customers and FDEs are the same. When a customer reports a problem, they need to hear what happened to it, even when the answer is no. Inside your own company, the same goes the other way: when you solve something twice, write it into a playbook so the next FDE solves it in an hour. And when your field work turns into product, say so. It shows the product team the loop works, and it makes your own impact visible when you are far from head office.')}
{table(['Product decision', 'What you tell the customer', 'What you update'], [
    ['Shipped', 'What changed, when, how to use it, and thanks for the evidence', 'Remove the local workaround and its expiry entry'],
    ['Planned, no date', 'It is planned. You will update them when it ships', 'Keep the workaround, extend its expiry if needed'],
    ['Declined', 'Honest reason, the workaround that stays, any partner option', 'Mark it in the account README and the playbook'],
    ['Need more evidence', 'Ask for help collecting it, with a clear ask', 'A short plan to gather the evidence']])}
{steps('A field playbook entry, written after the second time', [
    '<b>Symptom</b>: what the customer sees.',
    '<b>Cause</b>: what was really wrong, in one paragraph.',
    '<b>Fix</b>: the steps, the config, the script, with versions.',
    '<b>Check</b>: how you know it worked.',
    '<b>Product status</b>: the request or RFC it fed, and the decision.'])}
{field('staying visible from the field', [
    ['Your work is invisible to promotion committees at head office', 'Send a monthly field report: notes written, patterns found, requests accepted, fixes upstreamed'],
    ['You fixed a product bug at a customer', 'Send the fix upstream as a pull request through the product team\u2019s review'],
    ['The product team never replies', 'Ask your manager for a regular slot with product, and bring the top three patterns each time'],
    ['A request you raised shipped', 'Tell the customer, tell the FDE channel, and add it to your outcome list']])}
{see('fde', 'fd-reuse', 'Build vs custom', 'Deciding which field fixes become product, templates or throwaway scripts.')}
''', kw=['closing the loop', 'playbook', 'field report', 'upstream pull request', 'visibility'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The loop</b>: observe, note, find the pattern, request, decide, close. It is named in 8 of 12 FDE posts.',
    '<b>Field notes</b>: same day, the need not a fix, how often, what it costs, and proof such as trace ids.',
    '<b>Patterns</b>: group notes across customers, count distinct customers, score reach times pain, read the groups by hand.',
    '<b>Requests</b>: need, evidence, reach, money at stake, workaround cost, and no promised date.',
    '<b>RFCs</b>: problem, who and how much, options with costs, a suggestion and a measure.',
    '<b>Research</b>: a minimal repro, an eval slice and only data the agreement allows.',
    '<b>Close</b>: tell the customer every decision, write playbooks after the second time, keep your impact visible.'],
    'Hand over and grow 6.4: build vs custom, and what to productise.')}
{ladder(
    '<p>When something breaks at a customer, tell the product team clearly, with proof.</p>',
    '<p>Write same day field notes with evidence and spot the same problem at other customers.</p>',
    '<p>Turn patterns into feature requests and RFCs with money at stake, and send model failures to research safely.</p>',
    '<p>Run the loop for a whole field team, shape the roadmap with evidence and grow the playbook.</p>')}
{grow('Explain the loop with the home visiting doctor.', 'Write a field note and a feature request with evidence.', 'Lead the field to product loop across many customers.')}
{lab('Turn three complaints into a request', 'Collect three complaints about one app from three friends. Write each as a field note with the need, how often and what it costs. Group them, score reach times pain, and write a one page RFC with two options. Ask one friend whether your problem statement matches what they meant.')}
{files('Two tasks: Jaccard similarity of two issues, and revenue at stake for a request.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why does an FDE send field lessons to the product team?', ['To complain', 'So the product improves and the next customer does not need the same custom fix', 'It is required by law', 'To avoid writing code'], 1, 'Next customer.', 'The loop turns custom work into product.')
K.quiz('e', 'A good field note names', ['A feature to build', 'The user\u2019s need, how often it happens, what it costs and the proof', 'Only the customer\u2019s name', 'Nothing, notes are optional'], 1, 'Need, cost, proof.', 'A note product can check without you.')
K.quiz('e', 'When should you write a field note?', ['At the end of the engagement', 'The same day', 'Only if asked', 'Never'], 1, 'Memory fades.', 'Details are gone within days.')
K.quiz('m', 'One customer files 20 tickets for a purple theme. Is that a pattern?', ['Yes, 20 tickets', 'No, it is one customer. Count distinct customers, not tickets', 'Yes, if they are big', 'Only on Fridays'], 1, 'Distinct customers.', 'One loud account is still a one-off.')
K.quiz('m', 'What does Jaccard similarity measure between two issue texts?', ['Their length', 'Shared words divided by all distinct words', 'The time between them', 'Spelling errors'], 1, 'Overlap over union.', 'It is a first sort, read the groups by hand.')
K.quiz('m', 'A customer asks you to promise a feature date. You', ['Promise June', 'Explain that product sets the roadmap, send the evidence, offer a workaround and promise to update them', 'Refuse to talk about it', 'Build it yourself in a fork'], 1, 'No dates.', 'Only product can promise a date.')
K.quiz('m', 'Which evidence is strongest in a feature request?', ['A user quote', 'A failing eval slice with traces', 'Your opinion', 'A screenshot of the sales deck'], 1, 'Checkable.', 'Product can rerun it themselves.')
K.quiz('h', 'What did the OpenAI voice story show?', ['Field evals are private forever', 'Eval data from the field went to research, the model improved, and the fix reached every API customer', 'Voice is not possible', 'FDEs train models alone'], 1, 'Field to research.', 'Evals were the evidence that moved the model.')
K.quiz('h', 'Why hold back a theme that only one or two customers have, in a cross customer report?', ['It is not important', 'A small group can identify the customer even without the name', 'To save space', 'Product does not read small groups'], 1, 'Re-identification.', 'A minimum group size is a common privacy safeguard.')
K.quiz('h', 'Before sharing real customer cases with research, you must', ['Nothing, it is your company', 'Check the agreement, prefer synthetic cases, scrub identifiers and get written approval', 'Post them in a public channel', 'Delete the eval'], 1, 'Agreement first.', 'Data shared outside the agreed purpose can break the contract and the law.')
K.quiz('h', 'A strong RFC from the field', ['Starts with the customer\u2019s preferred solution', 'Starts with the need and evidence, offers options with costs, a suggestion and a measure', 'Is ten pages long', 'Asks for a date'], 1, 'Problem first.', 'Options let product pick the best fix.')
K.quiz('m', 'Product declined your request. What do you tell the customer?', ['Nothing', 'The honest reason and the workaround that stays', 'That it is coming soon', 'Blame the product team'], 1, 'Close the loop.', 'Silence stops customers from reporting.')
K.quiz('x', 'Interview: your biggest customer wants a feature no other customer needs. What do you do?', ['Build it in a customer fork', 'Find the need behind the ask, check other customers for the same need, meet it with config or a template if possible, and bring evidence to product without promising a date', 'Refuse', 'Promise it for next quarter'], 1, 'Need, evidence, no promise.', 'A strong answer separates need from feature and protects the roadmap.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Issue A has the words {csv, export, fails, large, reports}. Issue B has {csv, export, times, out, big, reports}. How many words do they share?', '3', 'Count the overlap.', ['A: csv, export, fails, large, reports.', 'B: csv, export, times, out, big, reports.', eq('shared: csv, export, reports = 3')], check=3)
K.calc('m', 'For the same two issues, the union has 8 distinct words. What is the Jaccard similarity?', '0.375', 'Shared over union.', ['Shared words: 3.', 'Distinct words in either: 8.', eq('3 / 8 = 0.375')], check=0.375)
K.calc('e', 'A group has issues from 3 customers with an average pain of 4. What is its reach times pain score?', '12', 'Multiply.', ['Reach: 3 customers.', 'Pain: 4.', eq('3 &times; 4 = 12')], check=12)
K.calc('m', 'A request blocks one account of 600,000 ARR and puts two accounts of 400,000 and 100,000 at risk, weighted at 0.5. What is the weighted ARR at stake?', '850000', 'Blocked at 1.0, risk at 0.5.', ['Blocked: 600,000 &times; 1.0 = 600,000.', 'Risk: (400,000 + 100,000) &times; 0.5 = 250,000.', eq('600,000 + 250,000 = 850,000')], check=850000)
K.calc('h', '6 analysts lose 25 minutes, 4 times a week each, on a workaround. How many hours a week is that?', '10', 'Analysts times minutes times times, over 60.', ['6 &times; 25 = 150 minutes per round.', '150 &times; 4 = 600 minutes a week.', eq('600 / 60 = 10 hours a week')], check=10)
K.calc('h', 'An eval slice has 40 cases and 22 pass. What is the pass rate in percent?', '55', 'Pass over total.', ['22 / 40 = 0.55.', '0.55 &times; 100.', eq('55 percent')], check=55)
K.calc('m', 'A report holds back any theme with fewer than 3 customers. Themes have 3, 2, 1 and 5 customers. How many themes are reported?', '2', 'Keep 3 or more.', ['3: kept. 2: held back.', '1: held back. 5: kept.', eq('2 themes reported')], check=2)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('jacc', 'e', 'Jaccard similarity of two issues',
         '<p>Write <code>jaccard(a, b)</code> for two issue texts. Lower case both, split on spaces into sets of words, and return the number of shared words divided by the number of distinct words in either, rounded to 2 decimal places. Return 0.0 when both are empty.</p>',
         '''
def jaccard(a, b):
    # your code here
    pass
''', [('jaccard("csv export fails", "csv export times out")', 0.4), ('jaccard("Login loop", "login LOOP")', 1.0), ('jaccard("purple theme", "csv export")', 0.0), ('jaccard("", "")', 0.0)],
         '''
def jaccard(a, b):
    x, y = set(a.lower().split()), set(b.lower().split())
    if not x | y:
        return 0.0
    return round(len(x & y) / len(x | y), 2)
''', 'Use set intersection and union.', '<p>A simple, explainable score is the right first sort for field notes.</p>')
K.assign('stake', 'm', 'Revenue at stake',
         '<p>Write <code>at_stake(arr, hits)</code>. <code>arr</code> maps an account name to its ARR. <code>hits</code> maps an account name to <code>"blocked"</code> or <code>"risk"</code>. Blocked counts its full ARR, risk counts half. Ignore accounts that are not in <code>arr</code>. Return the total as an integer.</p>',
         '''
def at_stake(arr, hits):
    # your code here
    pass
''', [('at_stake({"Bank": 600000, "Retail": 400000}, {"Bank": "blocked", "Retail": "risk"})', 800000), ('at_stake({"A": 100}, {"A": "risk"})', 50), ('at_stake({"A": 100}, {"B": "blocked"})', 0), ('at_stake({}, {})', 0)],
         '''
def at_stake(arr, hits):
    weight = {"blocked": 1.0, "risk": 0.5}
    return int(sum(arr[a] * weight[k] for a, k in hits.items() if a in arr))
''', 'A small weight dictionary and a sum.', '<p>A rough, visible number makes product weigh a request against the rest of the roadmap.</p>')

K.must('The loop', 'Observe, note, find the pattern, request, decide, close. Feedback to product is named in 8 of 12 FDE posts.')
K.must('Field notes', 'Same day, the need not a fix, frequency, cost and proof such as trace ids.')
K.must('Patterns', 'Count distinct customers, not tickets. Score reach times pain and read the groups by hand.')
K.must('Requests', 'Need, evidence, reach, money at stake and workaround cost. Never promise the customer a date.')
K.must('Research and privacy', 'Send a minimal repro and an eval slice, share only what the agreement allows, scrub identifiers and hold back small groups.')

T = K.topic(
    slug='fd-feedback', topic='fd-feedback', step=(1, 'Hand over and feed back', 'fd-g1', 'Leave the customer in good hands and turn field lessons into product.', 'Advanced'),
    title='The field to product feedback loop', short='Feedback loop', badge='6.3', minutes=55,
    lead='Turn what breaks at customers into product change: same day field notes with evidence, patterns across customers, feature requests with money at stake, RFCs product can accept, model failures sent to research safely, and closing the loop.',
    desc='field to product feedback, field notes, feature requests, evidence, reach and pain, Jaccard clustering, revenue at stake, RFC, model failure repro, eval slice, privacy safe aggregation, roadmap, playbooks',
    summary='Write field notes with evidence, cluster them across customers, send strong requests and RFCs to product and research, and tell the customer what happened.',
    keywords=['feedback loop', 'field notes', 'feature request', 'RFC', 'eval slice'],
    recap='<p>Note it the same day, prove it, find the pattern, ask without promising, close the loop.</p>',
    added='2026-12-19')
