# Build and prove 3.4: the customer AI app skeleton. Checked against McCarthy Tetrault on Moffatt v Air Canada
# (2024 BCCRT 149, February 2024), the AI Incident Database report 3534 on the Chevrolet of Watsonville chatbot
# (December 2023), the job post counts in the course market notes (LLM apps named in 11 of 12 FDE postings), and
# the model catalogues of the AWS, Azure and Google Cloud model services (December 2026).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl

chapter('fd-llmapp')
K = Kit()

K.code('gateway', r'''
# The request path of a customer AI app, end to end, with a stub model.
# redact -> prompt from config -> model -> schema check -> policy rule -> trace line
import io, json, re

PROMPTS = {"refund-v3": "You answer airline refund questions using ONLY this policy: {policy}\n"
                        "Reply as JSON with keys intent, answer, promise.\nCustomer: {message}"}
POLICY = "Bereavement fares must be requested before travel. No refunds after travel."
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

def redact(text):
    found = EMAIL.findall(text)
    for i, e in enumerate(found, 1):
        text = text.replace(e, f"[EMAIL_{i}]")
    return text, len(found)

def fake_llm(prompt, mood):
    if mood == "broken":
        return "Sure! You can get a refund."
    promise = "refund" if mood == "invents" else "none"
    answer = ("Yes, apply within 90 days after travel for a refund." if mood == "invents"
              else "Bereavement fares must be requested before travel, so this trip cannot be refunded.")
    return json.dumps({"intent": "refund", "answer": answer, "promise": promise})

def schema_ok(raw):
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not {"intent", "answer", "promise"} <= data.keys():
        return None
    return data

def policy(data, travelled):
    if data["promise"] == "refund" and travelled:
        return {"answer": "I cannot promise a refund. " + POLICY + " A colleague will contact you.",
                "handoff": True}
    return {"answer": data["answer"], "handoff": False}

def handle(message, mood, travelled, log):
    clean, n = redact(message)
    prompt = PROMPTS["refund-v3"].format(policy=POLICY, message=clean)
    raw = fake_llm(prompt, mood)
    data = schema_ok(raw)
    if data is None:
        out, rule = {"answer": "Sorry, I could not answer that. A colleague will help.", "handoff": True}, "schema_fail"
    else:
        out = policy(data, travelled)
        rule = "blocked_promise" if out["handoff"] else "pass"
    log.write(json.dumps({"prompt": "refund-v3", "model": "stub", "redacted": n, "rule": rule}) + "\n")
    return out

log = io.StringIO()
msg = "I'm jo@example.com, my dad died. Can I get a bereavement refund for the flight I took?"
for mood in ["good", "invents", "broken"]:
    print(mood, "->", handle(msg, mood, travelled=True, log=log)["answer"])
print("trace file:")
print(log.getvalue().strip())
''')

K.code('pseudo', r'''
# Reversible pseudonymisation: swap personal data for tokens before the model,
# keep the map inside the customer's boundary, and put the real values back after.
import re

PATTERNS = {
    "EMAIL": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "PHONE": re.compile(r"\+?\d[\d ]{8,}\d"),
    "POLICY": re.compile(r"\bPOL-\d{6}\b"),
}

def pseudonymise(text):
    vault, counts = {}, {}
    for kind, pat in PATTERNS.items():
        for value in dict.fromkeys(pat.findall(text)):      # each distinct value once
            counts[kind] = counts.get(kind, 0) + 1
            token = f"[{kind}_{counts[kind]}]"
            vault[token] = value
            text = text.replace(value, token)
    return text, vault

def restore(text, vault):
    for token, value in vault.items():
        text = text.replace(token, value)
    return text

msg = ("Hi, this is Maria Lopez, policy POL-123456. Email maria.l@example.com "
       "or call +44 20 7946 0000. My neighbour Tom at 4 Elm Road saw the crash.")
safe, vault = pseudonymise(msg)
print("to the model:", safe)
reply = "Thanks, we will email [EMAIL_1] about [POLICY_1] today."
print("to the user: ", restore(reply, vault))
print("missed by the patterns:", [w for w in ["Maria Lopez", "Tom", "4 Elm Road"] if w in safe])
''')

K.code('chargeback', r'''
# Gateway policies: a pinned primary model, a fallback when it fails,
# a token quota per team and a cost line per team at the end of the month.
PRICE_PER_1K = {"primary-2026-06": 0.010, "fallback-small-2026-03": 0.002}   # example prices, not real ones
QUOTA = {"claims": 30000, "marketing": 8000}                                  # tokens per day

def call_provider(model, outage):
    return model not in outage            # True means the call worked

def route(team, tokens, used, outage):
    if used.get(team, 0) + tokens > QUOTA[team]:
        return None, "over quota"
    for model in ["primary-2026-06", "fallback-small-2026-03"]:
        if call_provider(model, outage):
            used[team] = used.get(team, 0) + tokens
            return model, "ok" if model.startswith("primary") else "fallback"
    return None, "all providers down"

used, bill = {}, {}
calls = [("claims", 12000, set()), ("claims", 9000, {"primary-2026-06"}), ("marketing", 6000, set()),
         ("marketing", 4000, set()), ("claims", 8000, set()), ("claims", 4000, set())]
for team, tokens, outage in calls:
    model, status = route(team, tokens, used, outage)
    if model:
        bill[team] = bill.get(team, 0) + tokens / 1000 * PRICE_PER_1K[model]
    print(f"{team:9s} {tokens:6d} tokens -> {status:12s} {model or '-'}")
for team, cost in bill.items():
    print(f"chargeback {team:9s} {used[team]:6d} tokens  {cost:.3f} (example currency)")
''')

GUARD_TS = '''// Check the model's JSON before anyone sees it, then apply the business rule in plain code
type Reply = { intent: string; answer: string; promise: "none" | "refund" | "discount" };

function parseReply(raw: string): Reply | string {
  let data: unknown;
  try { data = JSON.parse(raw); } catch { return "not JSON"; }
  const r = data as Partial<Reply>;
  if (typeof r.intent !== "string" || typeof r.answer !== "string") return "missing intent or answer";
  if (!["none", "refund", "discount"].includes(String(r.promise))) return "promise must be none, refund or discount";
  return r as Reply;
}

function applyRules(reply: Reply, travelled: boolean): string {
  if (reply.intent !== "refund" && reply.intent !== "baggage") return "HANDOFF: topic outside the allow list.";
  if (reply.promise !== "none" && travelled) return "HANDOFF: the bot may not promise money. A person will reply.";
  return reply.answer;
}

const samples = [
  '{"intent":"refund","answer":"Request bereavement fares before travel.","promise":"none"}',
  '{"intent":"refund","answer":"Yes, refund within 90 days.","promise":"refund"}',
  '{"intent":"car","answer":"Sure, a Tahoe for $1.","promise":"discount"}',
  "Sure! Happy to help.",
];
for (const raw of samples) {
  const r = parseReply(raw);
  console.log(typeof r === "string" ? `REJECTED (${r})` : applyRules(r, true));
}'''

PROMPT_YAML = '''# prompts/refund.yaml: prompts live in config, versioned and reviewed like code
id: refund
version: 3
owner: claims-ai-team            # who may change it, and who answers for it
model: primary-2026-06            # a pinned model version, never "latest"
temperature: 0
output_schema:
  type: object
  required: [intent, answer, promise]
  properties:
    intent: {type: string, enum: [refund, baggage, other]}
    answer: {type: string, maxLength: 600}
    promise: {type: string, enum: [none, refund, discount]}
template: |
  You answer airline refund questions using ONLY this policy:
  {policy}
  If the policy does not cover the question, set intent to other.
  Reply as JSON matching the schema.
  Customer: {message}
changelog:
  - version: 3
    change: added the intent enum after evals showed off topic answers
    eval_pass_rate: 0.94          # made up example number'''

GATEWAY_YAML = '''# gateway.yaml: what every call passes through, whatever team or app sends it
routes:
  claims-assistant:
    primary: {provider: cloud-a, model: primary-2026-06}
    fallback: {provider: cloud-b, model: fallback-small-2026-03}
    failover_on: [timeout, http_5xx, http_429]
    timeout_seconds: 20
redaction:
  mode: reversible                  # tokens out, real values restored inside the boundary
  vault: customer-kms               # the map never leaves the customer
quotas:
  claims: {tokens_per_day: 3000000}
  marketing: {tokens_per_day: 500000}
tracing:
  sink: jsonl
  fields: [request_id, team, prompt_id, prompt_version, model, tokens_in, tokens_out, redacted, rule, latency_ms]
  store_raw_text: false             # keep only what the DPA allows'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('skeleton', 'The shape every customer AI app shares', f'''
<h3>The pharmacy counter</h3>
<p>A pharmacy looks quite relaxed from the front. You say what you need, somebody goes to the back and returns with a small box. But between the two there are steps you do not see. The prescription is checked. Somebody looks at whether it goes together with your other medicine. The box is scanned, and if it is the wrong one, it beeps. A second person looks at it. And everything is written down.</p>
<p>The advice is given by a friendly person. But what goes over the counter is decided by the rules.</p>
{wwh('The customer AI app skeleton is the set of parts every LLM app inside a company needs: redaction, versioned prompts, a model gateway, schema checks, rules in plain code and a trace of every call.',
     'Customers are legally responsible for what their app says. Their security, privacy and audit teams will ask where the data goes, which model answered, and why. Without the skeleton you cannot answer them, and you cannot fix a bad answer you cannot find.',
     'Build the skeleton once, on day one of the real build, with a stub model, and reuse it across use cases. Each part is small. Together they turn a clever prototype into something a company can sign off.')}
{viz('fdllmpath')}
<h3>A question on its way through</h3>
<p>In the animation somebody writes that their father has died and asks if they can get back part of the ticket for a flight that has already taken place. In the message there is an email address.</p>
<p>First the address is replaced by a placeholder. Then the prompt is fetched, version 3, from a file. The model answers, and it answers kindly, convincingly and wrongly: &ldquo;Yes, you will get it back.&rdquo; Next comes the check of the shape. It is passed! All fields are there. The shape says nothing about the truth.</p>
<p>Only then does the rule come, a few lines of ordinary code. Has the flight already happened? Yes. Does the model promise money? Yes. Then not. The answer is thrown away, the real rule takes its place, and a person is called in. At the end one line in the log.</p>
<p>Set the model to grounded and watch how the same path simply lets a correct answer through. Then to chatty, with the redaction switched off. Now you see an email address on its way to somebody it does not belong to.</p>
{table(['Part', 'What it does', 'The question it answers for the customer'], [
    ['Redaction', 'Removes or tokenises personal data before the model', 'Does our customers\u2019 data reach the provider'],
    ['Versioned prompts', 'Prompts in config files with an owner and a changelog', 'What exactly was the model told on that day'],
    ['Model gateway', 'One place every call goes through, with routing, quotas and failover', 'Which model answered, and what if it is down'],
    ['Schema check', 'Refuses output that is not the agreed JSON shape', 'Can a malformed answer reach a user or a system'],
    ['Rules in plain code', 'Decides promises, money and eligibility outside the model', 'Can the bot promise something we do not offer'],
    ['Trace', 'One line per call with ids, versions, rule results and timings', 'Show me what happened to this customer\u2019s request']])}
<h3>The model is one of six</h3>
<p>Count the parts. Redaction, prompt, gateway, check, rule, log. The model does not even appear in the table. It is what everybody talks about, and it can be exchanged within a day. The other five are the reason why a bank dares to use it.</p>
{note('Building LLM apps is named in 11 of the 12 FDE job posts studied for this course, more than any other skill.', 'tip')}
{see('genai', 'ga-api', 'Calling LLM APIs', 'Requests, messages, parameters and streaming with a model API, taught from the start.')}
{see('master-claude', 'claude-api', 'The Claude API', 'The full Claude API chapter: messages, tools, streaming and errors.')}
''', kw=['AI app skeleton', 'model gateway', 'redaction', 'versioned prompts', 'schema check', 'trace'])

K.lesson('models', 'The models the customer allows', f'''
<h3>Which car may you take</h3>
<p>You would like to go on holiday in a sports car. But there are three children, a dog, no garage and 9,000 euros. You do not test-drive the sports car. You first cross out what is not possible, and you try the remaining four.</p>
{viz('fdllmfilter')}
<h3>Seven options and five filters</h3>
<p>In the animation there are seven at the beginning. Data has to stay in the EU: one drops out. Internet allowed: all stay. Only through the existing contract with one cloud: three drop out. Price and speed do not matter. Three are left.</p>
<p>Nowhere has anybody said which one is good. This is only the list of those that may take part.</p>
<p>Now choose a place without the internet. Suddenly there is only what runs on their own machines. And then ask for the lowest price and the fastest answer in the EU: the list is empty. This is a very useful result. Now you do not go looking for a miracle. You go to the customer and ask which of the three wishes is the least important.</p>
{table(['Route', 'Examples', 'Why a customer picks it', 'What to check'], [
    ['Vendor API', 'The model maker\u2019s own API', 'Newest models first, simplest setup', 'Data processing terms, regions, retention, whether a DPA is signed'],
    ['AWS model service', 'Amazon Bedrock', 'Already an AWS customer, private networking, one bill', 'Which models and versions exist in their region'],
    ['Azure model service', 'Azure OpenAI and the other models Microsoft hosts in Azure', 'Microsoft agreement and identity already in place', 'Deployment names, quotas per region, content filters'],
    ['Google Cloud model service', 'Vertex AI', 'Data and analytics already on Google Cloud', 'Model garden versions, region, quotas'],
    ['Open weights, self hosted', 'Models with downloadable weights served on their GPUs', 'No internet, strict residency, full control', 'Licence terms, hardware, who patches and runs it']])}
<h3>Why the obvious route often wins</h3>
<p>Most large companies already have a contract with one of the big clouds. The lawyers have read it, the security people have checked it, there is a bill every month. If you get a model through this contract, you can begin on Monday. With a new provider, however much better the model is, there may be four months between you and Monday.</p>
<p>Four months are longer than the time until the next model comes out.</p>
{field('model access at a customer', [
    ['Security will approve one provider only, and it is not your favourite', 'Build behind the gateway, so the app does not care. Run your evals on the approved model and report the numbers honestly'],
    ['The approved cloud does not offer the model version you tested', 'Re-run the eval set on the versions that exist in their region before promising anything'],
    ['The data zone has no internet', 'Plan for open weights on their hardware from the start, and size the GPUs in the on premises chapter'],
    ['Two business units have signed with two different clouds', 'One gateway with two routes, and the same eval set run on both']])}
{note('Which model to choose, what it will cost each month, when to fine tune and how to survive model retirements are covered in the next chapter. This lesson is only about what the customer allows.', 'tip')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Shortlist, eval, forecast the bill and plan for version changes once you know the allowed options.')}
''', kw=['approved models', 'Bedrock', 'Azure OpenAI', 'Vertex AI', 'open weights', 'data residency', 'procurement'])

K.lesson('prompts', 'Prompts as config, and checking the shape', f'''
<h3>The recipe in the pub kitchen</h3>
<p>In a good pub the goulash tastes the same on Tuesday as on Saturday, although different people are cooking. On the wall hangs a card with a date and a name. If somebody changes something, there is a new card. &ldquo;Less caraway, since 4 March, Jana.&rdquo;</p>
<p>If the recipe is only in Jana&rsquo;s head, it tastes different when she is on holiday, and nobody knows why.</p>
{cfg('prompts/refund.yaml', PROMPT_YAML, {3: 'The version goes into every trace line, so any answer can be traced to its prompt.', 4: 'A named owner who reviews changes, like a code owner.', 5: 'Pin the exact model version. A provider can change what latest means.', 7: 'The output schema the app checks every answer against.', 11: 'Enums turn free text into values code can check.', 20: 'The changelog says why it changed and what the evals said.'}, 'yaml')}
<h3>Every line for a reason</h3>
<p>A name, a version, an owner. The model with its exact number, and not &ldquo;the latest one&rdquo;. Then what the answer has to look like: which fields, and for some of them which words are allowed. And at the bottom why something was changed and what came out of the test.</p>
<p>With this you can answer a question that will certainly come one day: &ldquo;What did the thing say to my mother on 14 March, and why?&rdquo; You look in the log, find version 3, open the file, and there is the sentence the model had in front of it.</p>
{ts('guard.ts', GUARD_TS, {2: 'The agreed shape, written as a type.', 6: 'Not JSON at all: refuse it.', 9: 'An enum check catches made up values.', 14: 'The topic allow list, in plain code.', 15: 'The money rule, in plain code. The model\u2019s wording never decides it.'})}
<h3>Four answers and what becomes of them</h3>
<p>The program checks four answers. The first is all right. The second promises money, so a person is called in. The third is about a topic that this bot is not there for. The fourth is not in the agreed shape at all.</p>
<p>Look at which part of the code decides this. No model is being asked &ldquo;Is this all right?&rdquo;. They are ordinary comparisons that always give the same result, even at three in the morning, even if somebody asks very nicely.</p>
{table(['Practice', 'Why', 'In the field'], [
    ['Prompt files in the repository, reviewed in pull requests', 'Changes are visible, reversible and owned', 'The customer\u2019s team can read and change them after handover'],
    ['Prompt id and version in every trace line', 'Any answer can be tied to the exact prompt', 'Audits and complaints become a lookup, not a guess'],
    ['Eval run attached to every prompt change', 'A better prompt for one case can break ten others', 'The changelog records the pass rate before and after'],
    ['Schema check with a fallback', 'Malformed output never reaches a user or a system', 'Count schema failures per model version, a rise is an early warning']])}
{see('genai', 'ga-structured', 'Structured output', 'JSON mode, schemas, tool calling and validation libraries in depth.')}
''', kw=['prompt versioning', 'prompts as config', 'output schema', 'structured output', 'validation', 'enum', 'changelog'])

K.lesson('rules', 'Rules in code, guardrails and who owns the answer', f'''
<h3>The new assistant at the ticket office</h3>
<p>On their first day a new assistant is charming. A gentleman tells them his whole story, and they say: &ldquo;Of course you will get your money back.&rdquo; They meant well. The company still has to pay. It cannot say: &ldquo;That wasn&rsquo;t us, that was the new assistant.&rdquo;</p>
{story('Moffatt v Air Canada', 'February 2024', '<p>Air Canada\u2019s website chatbot told a customer he could apply for a bereavement fare refund after travel. The real policy did not allow that. When he claimed, Air Canada argued the chatbot was a separate entity responsible for its own actions. The British Columbia Civil Resolution Tribunal rejected that and held Air Canada liable for its website, chatbot included. Air Canada paid CA$812.02.</p>', 'https://www.mccarthy.ca/en/insights/blogs/techlex/moffatt-v-air-canada-misrepresentation-ai-chatbot')}
<h3>Who is responsible for it</h3>
<p>The airline did try to say so. The robot is a separate thing, and it is responsible for itself. The tribunal did not accept that, and one understands why: it was on their website, with their logo above it. It cost 812 dollars. But the sentence has been read by all companies in the world since then.</p>
{story('A Tahoe for one dollar', 'December 2023', '<p>A user talked a Chevrolet dealer\u2019s ChatGPT powered sales bot into agreeing to sell a Chevrolet Tahoe worth about 76,000 dollars for 1 dollar, and calling it a legally binding offer. The bot was taken down. Nothing in the app limited what the bot could agree to.</p>', 'https://incidentdatabase.ai/reports/3534')}
<h3>What was missing in both cases</h3>
<p>In both cases one looked for the fault in the model. It had &ldquo;hallucinated&rdquo;, it had &ldquo;let itself be talked round&rdquo;. That is true, and it does not help you, since the next model can be talked round as well, only a bit more elegantly.</p>
<p>What was missing was a line of ordinary code between the model and the customer. Is there a price in this answer? Then it has to be the one in the price list. Is there a promise in it? Then the rule must know it.</p>
{table(['Guardrail', 'What it does', 'Where it lives'], [
    ['Topic allow list', 'Answers only the topics the bot was built for, hands off the rest', 'Plain code on the intent the model returns, plus the prompt'],
    ['No promises in free text', 'Money, prices, refunds, eligibility and legal outcomes come from code and policy data', 'The rule step after the schema check'],
    ['Hand off to a person', 'A clear path when the bot cannot or must not answer, with the conversation attached', 'The app, the ticket system or the contact centre'],
    ['Grounding with citations', 'Answers quote the policy text they rely on, so a reader can check', 'The prompt and the retrieval step'],
    ['Output filters', 'Block unsafe or off brand content', 'The gateway or a guard model']])}
<h3>Polite, but not authorised</h3>
<p>There is a good way of saying it that many customers understand at once. The model may talk about everything it has been given. It may never promise anything. This is how you treat a new colleague too: they may explain, look things up, take down notes. For a signature somebody else comes.</p>
{field('wrong answers in production', [
    ['Real users ask questions the demo set never covered', 'Log intents, sample the off topic ones every week and add them to the eval set as red flag cases'],
    ['The bot sounds sure but cites nothing', 'Require a citation for any policy statement, and hand off when retrieval finds no source'],
    ['A manager wants the bot to offer discounts to save churn', 'Discounts come from a rule table the business owns. The model may only say a colleague will make an offer'],
    ['A complaint arrives about an answer from three weeks ago', 'Find it in the trace by request id, see the prompt version and model, and add the case to the evals']])}
{see('genai', 'ga-guard', 'Guardrails', 'Input and output guards, guard models and policy checks taught in full.')}
{see('ai-security', 'as-output', 'Insecure output handling', 'Why model output is untrusted input to every system downstream.')}
''', kw=['deterministic rules', 'guardrails', 'topic allow list', 'hand off', 'Air Canada', 'hallucination', 'deployer liability'])

K.lesson('pii', 'Redaction and reversible pseudonymisation', f'''
<h3>The cloakroom at the theatre</h3>
<p>You hand in your coat and get a number. 47. The coat hangs at the back, nobody in the hall can see it. In the interval somebody shouts &ldquo;Number 47, your lights are on!&rdquo;, and everybody knows what to do, though nobody knows your name. At the end you give back the number and get the coat.</p>
{run('pseudo')}
<h3>Numbers in place of people</h3>
<p>In the program a message with a policy number, an email address and a telephone number goes in. Out go [POLICY_1], [EMAIL_1] and [PHONE_1]. The model writes: &ldquo;We will email [EMAIL_1] today.&rdquo; And only when the answer is back in the house is the real address put in again. The model has written a personal answer to somebody it does not know.</p>
<p>Then comes the third line of output, and it is the honest one. &ldquo;Missed: Maria Lopez, Tom, 4 Elm Road.&rdquo; An email address has an @, a policy number has a pattern. A name has none. And Tom is the neighbour. He is not a customer at all and never agreed to anything.</p>
{versus('Two kinds of redaction', ['', 'One way redaction', 'Reversible pseudonymisation'], [
    ['What replaces the value', 'A mask such as [REDACTED]', 'A token such as [EMAIL_1]'],
    ['Can the answer use it', 'No, the value is gone', 'Yes, the token is swapped back after the model'],
    ['Where the map lives', 'There is no map', 'Inside the customer\u2019s boundary, in a vault or key service'],
    ['Risk', 'Lower, nothing to leak later', 'The map itself is sensitive and must be protected and deleted on time'],
    ['Good for', 'Logs, analytics, training data', 'Live replies that must mention the customer\u2019s own details']],
    'Use one way redaction for anything stored. Use reversible tokens only on the live path, and keep the map inside the walls.')}
<h3>Where is the cloakroom</h3>
<p>The list saying that 47 is the grey coat is now the most valuable thing. It belongs in the customer&rsquo;s house, locked up, and it is thrown away as soon as the conversation is over. If you write it into the log &ldquo;in order to find faults more easily&rdquo;, you could have saved yourself all of it.</p>
{note('Patterns catch structured data such as emails, phone numbers and policy numbers well. They miss names and addresses, as the program shows with Maria Lopez and 4 Elm Road. For those, add a named entity model, a list of the customer\u2019s own names from their systems, or keep that data out of the prompt in the first place. Then measure what slips through on a sample, and report the rate.', 'warn')}
<h3>Best of all, leave it out</h3>
<p>Before you build something that hides names, ask if they have to go in at all. For the question &ldquo;Until when can I return this?&rdquo; the model needs neither a name nor an address. What is not in the prompt cannot get out.</p>
{see('ai-security', 'as-leak', 'Sensitive data leakage', 'How models leak data, and the controls that stop it, taught in full.')}
''', kw=['PII redaction', 'pseudonymisation', 'tokenisation', 'reversible redaction', 'named entity recognition', 'data leakage'])

K.lesson('gateway', 'The gateway: failover, quotas and chargeback', f'''
<h3>One front door</h3>
<p>In a house with eleven doors nobody knows who is inside. In one with a single door and somebody who sits there, one does. It is a little less convenient. In return there is a list in the evening.</p>
{run('gateway')}
<h3>Three messages through one door</h3>
<p>The program sends the same question through the whole path three times, and each time the model behaves differently. Sensible: the answer goes through. Makes something up: the rule stops it. Broken shape: &ldquo;Sorry, I could not answer that.&rdquo;</p>
<p>Below them are the three lines of the log. &ldquo;pass&rdquo;, &ldquo;blocked_promise&rdquo;, &ldquo;schema_fail&rdquo;. No name, no address, no text. Just enough to count. If on Tuesday the number of &ldquo;schema_fail&rdquo; goes from 3 to 90, something has changed, and you know it before the first complaint.</p>
{run('chargeback')}
<h3>Who used how much</h3>
<p>The second program does the bookkeeping. For the second request the main model has failed, and the small one takes over. It is worse, but it is there. Marketing had 8,000 tokens for the day, has used 6,000 and wants 4,000 more: refused. The claims department went over its limit as well at the end.</p>
<p>And at the bottom the bill: 0.218 for claims, 0.060 for marketing. When every department sees its own number, something surprising happens: somebody asks why a job runs every five minutes though only one person looks at it on Mondays.</p>
{cfg('gateway.yaml', GATEWAY_YAML, {4: 'The primary model, pinned to an exact version.', 5: 'The fallback is often a smaller model or another cloud. Test it on the eval set too.', 6: 'Fail over on timeouts, server errors and rate limits, never on a schema failure.', 9: 'Reversible redaction, with the map held in the customer\u2019s key service.', 12: 'Per team quotas stop one team using up the shared provider quota.', 17: 'Store ids and numbers, not raw text, unless the data agreement allows it.'})}
{table(['Gateway feature', 'Why the customer cares'], [
    ['One place for keys and endpoints', 'Apps never hold provider keys, and a leaked app key cannot call the provider'],
    ['Pinned versions and routes', 'A model change is one reviewed config change with an eval run, not a hunt through code'],
    ['Failover and fallback model', 'An outage at one provider degrades the app instead of stopping it'],
    ['Quotas per team or tenant', 'One busy team cannot starve the others'],
    ['Cost attribution (chargeback)', 'Finance can see and bill each team\u2019s use, which keeps budgets honest'],
    ['Trace of every call', 'Security and audit get one log for every AI call in the company']])}
{note('A fallback model is a different model. It may be weaker, slower or worded differently. Run the acceptance suite on it before you route real users to it, and tell users when they are on the fallback if quality differs.', 'warn')}
''', kw=['model gateway', 'failover', 'fallback model', 'quota', 'chargeback', 'cost attribution', 'version pinning'])

K.lesson('own', 'Running it: traces, evals from traffic and handover', f'''
<h3>The first winter in a new house</h3>
<p>The house has been handed over, all keys are there. In November you notice that it draws in at the bathroom window. In December that the gutter runs over in the one corner. All of it could be found out only by living there. A good builder comes by again after the first winter.</p>
{steps('The first month after launch', [
    '<b>Daily</b>: watch schema failures, hand offs, rule blocks and latency per model version in the trace.',
    '<b>Weekly</b>: read a sample of real conversations with a customer expert and label the bad ones.',
    '<b>Weekly</b>: add every bad case to the eval set as a red flag case, then fix the prompt, the rule or the retrieval.',
    '<b>On every change</b>: run the eval set, record the pass rate in the prompt changelog, then release.',
    '<b>Before handover</b>: name the owners of prompts, rules, the gateway config and the eval set on the customer side.'])}
<h3>Reading an hour a week</h3>
<p>Nothing you do in the first month is worth as much as reading thirty real conversations. Not the summary, the conversations. You will see that people write &ldquo;??&rdquo; when they are confused. That they ask about opening hours although it is a claims bot. That they say &ldquo;never mind&rdquo;, and that this is the saddest word in the entire log.</p>
<p>From each bad one becomes a test case. After three months you have a collection that no competitor can buy, because it consists of your customer&rsquo;s real questions.</p>
{tmpl('AI app skeleton checklist', """Use case: <name>                Owner at customer: <name>
[ ] Redaction on the live path (mode: one way | reversible, vault: <where>)
[ ] Prompts in config with owner, version and changelog
[ ] Gateway route with pinned primary and tested fallback
[ ] Output schema checked, fallback answer defined
[ ] Rules in plain code for money, eligibility, promises
[ ] Topic allow list and hand off path to a person
[ ] Trace line per call (ids, versions, rule result, tokens, latency)
[ ] Eval set with red flag cases, run on every change
[ ] Quotas per team and a monthly cost report
[ ] Owners named for prompts, rules, gateway and evals""")}
<h3>What the parts around it cost</h3>
<p>Suppose the model answers correctly in 95 out of 100 cases. With 2,000 conversations a day 100 are wrong. If one in fifty of these contains a promise that costs 300 euros, that is 600 euros a day, 13,000 a month.</p>
<p>Building the rule, the check and the log takes two people three weeks, about 12,000 euros. A better model that is right in 97 cases would reduce the damage to 360 a day. The line of ordinary code brings it close to zero.</p>
<h3>A second example: the letters of the pension office in Tallinn</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Kadri Tamm was to build a helper for an office in Tallinn that answers questions about pensions. 900 letters and mails a week come in, many from people over 80, many written by hand and then scanned. The answers were to be drafted by a model.</p>
<p>The models came first. Data had to stay in the country or at least in the EU, and the office already had a contract with one cloud. Out of nine, three were left. The one that Kadri had liked best was not among them.</p>
<p>On the second day she read 40 letters herself. In nearly all of them there was a personal code, eleven digits, and in many of them a whole life: illnesses, a son who does not call, a dead husband. She built the redaction for the code and the address with patterns. For names she took the list of the office&rsquo;s own customers. In a sample of 200 letters 7 names slipped through. She wrote the 7 into the report, and it was decided that for the time being a person would look over each letter before it goes to the model.</p>
<p>Then the rules. The model was allowed to explain what a survivor&rsquo;s pension is. It was not allowed to say how much somebody gets. The amount came from the calculation program, and if there was no amount, the letter said: &ldquo;Your case worker will calculate this and will write to you by 14 June.&rdquo;</p>
<p>In the third week the test model wrote to a gentleman: &ldquo;You are entitled to 412 euros.&rdquo; It was a beautiful sentence, and the number was made up. The rule had found a number with a euro sign that was not in the calculation, and had held the letter back. Kadri printed it out and hung it above the coffee machine. After this nobody asked any more what the rule was for.</p>
<p>She had written &ldquo;Kind regards&rdquo; at the end of the prompt. An older colleague, Aino, said that people of this age would think it cold. One writes &ldquo;With respect&rdquo;. It became version 4, with Aino as the owner. In the log you can see that the number of people who called back in spite of the letter fell from 22 to 15 out of 100.</p>
<p>In autumn the provider had a fault for five hours. The small model took over. Its letters were shorter and a bit stiff. Nobody complained. Only Aino noticed it, on the same morning, by a comma.</p>
<h3>A wrong belief: with a better model you no longer need any of this</h3>
<p>&ldquo;The next one will not make any mistakes, then we can leave out the rules.&rdquo; You have been hearing this since the first model, and with each one the mistakes become rarer.</p>
<p>But look at what becomes of it. If one in ten answers is wrong, everybody checks. If one in a thousand is wrong, nobody checks any more, and it goes out with a letterhead. And the redaction has nothing whatsoever to do with how clever the model is. Nor does the question of who is allowed to promise 412 euros.</p>
<p>Rules are not there because the model is bad. They are there because somebody has to answer for it.</p>
{ladder(
    '<p>A company AI app hides personal data, uses a saved prompt, checks the answer and lets plain code decide promises.</p>',
    '<p>Build the six part skeleton on a stub model, with prompt files, a schema, rules and a trace.</p>',
    '<p>Add reversible redaction, a gateway with failover, quotas and chargeback, and feed traces into the eval set.</p>',
    '<p>Run one gateway for a whole company, set the standards every team builds on, and lead audits with the trace.</p>')}
{grow('Explain why the Air Canada answer should have been blocked by code.', 'Build the request path for one use case with a stub model.', 'Roll out one gateway and skeleton across several teams at a customer.')}
{lab('Your own skeleton', 'Take the gateway program. Add a phone number pattern to the redactor, a second prompt version that adds a citations field to the schema, and a rule that hands off any answer without a citation. Run all three moods again and read the trace lines.')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'Turn the red flag cases from the trace into a suite the customer signs off.')}
''', kw=['trace', 'red flag evals', 'production monitoring', 'hand off', 'handover', 'checklist'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Six parts around one model: hide, versioned prompt, one door, check of shape, rules in plain code, log. First ask which models are allowed at all. The prompt has a version, an owner and a reason. What costs money or gives somebody a right is never decided by the model. Give people numbers, and guard the list. And after the start read thirty real conversations each week.</p>
<p>Something for today: in the next chat with a shop or an authority, look for a sentence that promises something. Think about where in the path a line of code would have to be so that this sentence can only appear if it is true.</p>
{recap([
    '<b>The skeleton</b>: redaction, versioned prompts, a gateway, a schema check, rules in plain code and a trace of every call.',
    '<b>Allowed models</b>: vendor APIs, cloud model services and open weights on their hardware, filtered by residency, network and contracts.',
    '<b>Rules in code</b>: money, eligibility and promises are never left to the model. The deployer owns every answer.',
    '<b>Redaction</b>: one way for anything stored, reversible tokens on the live path with the map inside the customer\u2019s walls. Patterns miss names.',
    '<b>Gateway</b>: pinned versions, a tested fallback, quotas and chargeback per team, and traces that feed the eval set.'],
    'Next: Model choice, cost and model change, picking from the allowed models, forecasting the bill and surviving retirements.')}
{files('Two tasks: redact emails into numbered tokens, and apply the refund rule to a model reply.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Where should a rule like no refunds after travel be applied?', ['In the model\u2019s wording only', 'In plain code that reads the real policy', 'In the user\u2019s browser', 'Nowhere'], 1, 'Like a till enforcing policy.', 'The model suggests, code decides what may be promised.')
K.quiz('e', 'What does redaction do before a model call?', ['Speeds up the model', 'Removes or tokenises personal data so the provider does not see it', 'Translates the prompt', 'Compresses the text'], 1, 'Window envelope.', 'Names, emails and numbers are covered before they leave.')
K.quiz('e', 'Why keep prompts in versioned config files?', ['They load faster', 'Changes are reviewed and every answer can be tied to the exact prompt', 'Models require it', 'To hide them'], 1, 'Recipe cards.', 'The trace records the prompt id and version.')
K.quiz('m', 'In Moffatt v Air Canada, what did Air Canada argue and lose on?', ['That the customer lied', 'That the chatbot was a separate entity responsible for its own actions', 'That the fare was correct', 'That the tribunal had no power'], 1, 'Who owns the answer.', 'The tribunal held Air Canada liable, and it paid CA$812.02.')
K.quiz('m', 'What is reversible pseudonymisation?', ['Deleting the data', 'Replacing values with tokens, keeping the map inside the customer\u2019s boundary and restoring them after the model', 'Encrypting the model', 'Hashing passwords'], 1, 'Tokens and a map.', 'The model never sees the value, but the reply can still use it.')
K.quiz('m', 'A model reply is not valid JSON. What should the app do?', ['Show it anyway', 'Refuse it, send a safe fallback or retry, and log it', 'Fail over to another provider', 'Restart the server'], 1, 'Schema check.', 'Malformed output never reaches a user or a system.')
K.quiz('m', 'Which feature belongs in the model gateway?', ['The user\u2019s screen layout', 'Pinned versions, failover, per team quotas and chargeback', 'The customer\u2019s HR records', 'The eval labels'], 1, 'The front desk.', 'Every call passes one place that can route, limit and record.')
K.quiz('h', 'The data zone at a hospital may not call the internet. Which route is left?', ['The vendor API', 'A cloud model service', 'Open weights models on the customer\u2019s own hardware', 'Any of them'], 2, 'No internet.', 'Plan for self hosted models from the start.')
K.quiz('h', 'Your redactor uses regular expressions. What will it most likely miss?', ['Email addresses', 'Phone numbers in a fixed format', 'Names and street addresses', 'Policy numbers like POL-123456'], 2, 'No fixed pattern.', 'Add an entity model or a name list, and measure what slips through.')
K.quiz('h', 'Why must a fallback model be tested on the acceptance suite before use?', ['It is the same model', 'It is a different model that may be weaker or word answers differently', 'Fallbacks cannot fail', 'Testing is optional'], 1, 'Different model.', 'Users on the fallback deserve known quality.')
K.quiz('h', 'A chatbot agreed to sell a car for one dollar. Which control was missing?', ['A faster model', 'Plain code that limits what the bot may promise, plus a topic allow list', 'More GPUs', 'A longer prompt'], 1, 'Limits on commitments.', 'Prices and offers must come from code and business data.')
K.quiz('x', 'Interview: a customer\u2019s compliance lead asks how you would prove what the bot told a complainant three weeks ago. What do you answer?', ['We cannot know', 'Every call writes a trace line with request id, prompt version, model version and rule result, so we look it up and replay it', 'We ask the model', 'We check the user\u2019s screenshot'], 1, 'The trace.', 'Interviewers look for audit readiness built in from day one.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A message has 2 emails and 1 phone number. With reversible tokens, how many entries go into the vault map?', '3', 'One entry per distinct value.', ['Emails: 2 entries.', 'Phone: 1 entry.', eq('2 + 1 = 3 entries')], check=3)
K.calc('e', 'Out of 12 FDE job posts, 11 name LLM apps. What percentage is that, to the nearest whole number?', '92', 'Fraction to percent.', ['11 / 12 = 0.9167.', '0.9167 &times; 100 = 91.67.', eq('about 92 percent')], check=92)
K.calc('m', 'A team used 29,000 tokens on a model priced at 0.010 per 1,000 tokens (an example price). What is its chargeback?', '0.29', 'Thousands of tokens times price.', ['29,000 / 1,000 = 29.', '29 &times; 0.010.', eq('0.29')], check=0.29)
K.calc('m', 'A team has a daily quota of 30,000 tokens and has used 21,000. Which of these requests fit: 8,000, then 4,000?', '1', 'Subtract and compare.', ['Left = 30,000 &minus; 21,000 = 9,000.', '8,000 fits, leaving 1,000.', eq('4,000 &gt; 1,000, so only 1 request fits')], check=1)
K.calc('h', 'Schema failures were 6 in 2,000 calls before a model change and 30 in 2,000 after. By how many times did the rate rise?', '5', 'Divide the rates.', ['Before: 6 / 2,000 = 0.3 percent.', 'After: 30 / 2,000 = 1.5 percent.', eq('1.5 / 0.3 = 5 times')], check=5)
K.calc('h', 'A redactor was tested on 200 names and caught 150. What share of names slipped through, in percent?', '25', 'Missed over total.', ['Missed = 200 &minus; 150 = 50.', '50 / 200 = 0.25.', eq('25 percent slipped through')], check=25)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('tokens', 'e', 'Redact emails into tokens',
         '<p>Write <code>tokenise(text)</code>. Use the email pattern <code>EMAIL</code> given in the starter code. Replace each distinct email, in the order it first appears, with <code>[EMAIL_1]</code>, <code>[EMAIL_2]</code> and so on. The same email twice gets the same token. Return the new text.</p>',
         '''
import re

EMAIL = re.compile(r"[\\w.+-]+@[\\w-]+\\.[\\w.]+")

def tokenise(text):
    # your code here
    return text
''', [('tokenise("mail a@x.com now")', 'mail [EMAIL_1] now'),
      ('tokenise("a@x.com and b@y.org and a@x.com")', '[EMAIL_1] and [EMAIL_2] and [EMAIL_1]'),
      ('tokenise("no personal data")', 'no personal data')],
         '''
import re

EMAIL = re.compile(r"[\\w.+-]+@[\\w-]+\\.[\\w.]+")

def tokenise(text):
    for i, email in enumerate(dict.fromkeys(EMAIL.findall(text)), 1):
        text = text.replace(email, f"[EMAIL_{i}]")
    return text
''', 'dict.fromkeys keeps the first order and drops repeats.', '<p>The same value always maps to the same token, so the model can still tell two people apart.</p>')
K.assign('rule', 'm', 'Apply the refund rule',
         '<p>Write <code>decide(raw, travelled)</code>. raw is the model\u2019s reply as a string. If it is not valid JSON, or lacks any of the keys <code>intent</code>, <code>answer</code> and <code>promise</code>, return <code>"FALLBACK"</code>. If intent is not <code>"refund"</code> or <code>"baggage"</code>, return <code>"HANDOFF topic"</code>. If promise is not <code>"none"</code> and travelled is True, return <code>"HANDOFF promise"</code>. Otherwise return the answer.</p>',
         '''
import json

def decide(raw, travelled):
    # your code here
    return ""
''', [('decide(\'{"intent": "refund", "answer": "Ask before travel.", "promise": "none"}\', True)', 'Ask before travel.'),
      ('decide(\'{"intent": "refund", "answer": "Yes, refund.", "promise": "refund"}\', True)', 'HANDOFF promise'),
      ('decide(\'{"intent": "refund", "answer": "Yes, refund.", "promise": "refund"}\', False)', 'Yes, refund.'),
      ('decide(\'{"intent": "car", "answer": "Tahoe for $1", "promise": "discount"}\', False)', 'HANDOFF topic'),
      ('decide("Sure, happy to help!", True)', 'FALLBACK'),
      ('decide(\'{"intent": "refund"}\', True)', 'FALLBACK')],
         '''
import json

def decide(raw, travelled):
    try:
        data = json.loads(raw)
    except ValueError:
        return "FALLBACK"
    if not isinstance(data, dict) or not {"intent", "answer", "promise"} <= data.keys():
        return "FALLBACK"
    if data["intent"] not in ("refund", "baggage"):
        return "HANDOFF topic"
    if data["promise"] != "none" and travelled:
        return "HANDOFF promise"
    return data["answer"]
''', 'Check the shape first, then the topic, then the promise.', '<p>Plain code with three checks would have stopped both the invented refund and the one dollar car.</p>')

K.must('Skeleton', 'Redaction, versioned prompts, a gateway, a schema check, rules in plain code and a trace of every call.')
K.must('Allowed models first', 'Filter by residency, network and the customer\u2019s contracts before asking which model is best.')
K.must('Rules in code', 'Money, eligibility and promises come from code and policy data. The deployer owns every answer.')
K.must('Redaction', 'One way for anything stored, reversible tokens on the live path with the map inside the customer. Patterns miss names.')
K.must('Gateway', 'Pinned versions, a tested fallback, quotas and chargeback per team, and traces that feed the eval set.')

T = K.topic(
    slug='fd-llmapp', topic='fd-llmapp', step=(2, 'AI in the field', 'fd-b2', 'LLM apps, RAG and agents inside a company, proved with evals the customer signs off.', 'Advanced'),
    title='The customer AI app skeleton', short='AI app skeleton', badge='3.4', minutes=55,
    lead='The reusable shape of an LLM app inside a company: the models the customer allows, prompts as versioned config, schema checks, rules in plain code, guardrails and hand off, reversible redaction, a gateway with failover, quotas and chargeback, and a trace of every call.',
    desc='LLM app, model gateway, approved models, Bedrock, Azure OpenAI, Vertex AI, open weights, prompt versioning, structured output, guardrails, Air Canada chatbot, PII redaction, pseudonymisation, failover, chargeback, tracing',
    summary='The reusable shape of a customer LLM app: gateway, approved models, prompts as config, schema checks, rules in code, redaction and tracing.',
    keywords=['LLM app', 'model gateway', 'redaction', 'guardrails', 'structured output', 'tracing'],
    recap='<p>Hide the personal data, version the prompt, call through one gateway, check the shape, let code decide promises and trace every call.</p>',
    added='2026-12-19')
