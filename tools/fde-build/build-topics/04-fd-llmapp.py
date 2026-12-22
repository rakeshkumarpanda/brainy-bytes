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
{talk('Most houses look different, but nearly all have the same skeleton: foundations, walls, a roof, pipes and wires. Customer AI apps are the same. The screens and the questions change from a bank to a hospital, but underneath nearly every one has the same parts. Personal data is removed before anything leaves the building. The prompt comes from a versioned file, not from code someone edited last night. The model is called through one gateway, never directly from the screen. The answer is checked for shape. Business rules, such as what may be promised, are applied in plain code. And every call writes one line to a trace. This chapter teaches that skeleton from the field. How to call a model API, and structured output in depth, are taught in the chapters linked below.')}
{see('genai', 'ga-api', 'Calling LLM APIs', 'Requests, messages, parameters and streaming with a model API, taught from the start.')}
{see('master-claude', 'claude-api', 'The Claude API', 'The full Claude API chapter: messages, tools, streaming and errors.')}
{wwh('The customer AI app skeleton is the set of parts every LLM app inside a company needs: redaction, versioned prompts, a model gateway, schema checks, rules in plain code and a trace of every call.',
     'Customers are legally responsible for what their app says. Their security, privacy and audit teams will ask where the data goes, which model answered, and why. Without the skeleton you cannot answer them, and you cannot fix a bad answer you cannot find.',
     'Build the skeleton once, on day one of the real build, with a stub model, and reuse it across use cases. Each part is small. Together they turn a clever prototype into something a company can sign off.')}
{viz('fdllmpath')}
{table(['Part', 'What it does', 'The question it answers for the customer'], [
    ['Redaction', 'Removes or tokenises personal data before the model', 'Does our customers\u2019 data reach the provider'],
    ['Versioned prompts', 'Prompts in config files with an owner and a changelog', 'What exactly was the model told on that day'],
    ['Model gateway', 'One place every call goes through, with routing, quotas and failover', 'Which model answered, and what if it is down'],
    ['Schema check', 'Refuses output that is not the agreed JSON shape', 'Can a malformed answer reach a user or a system'],
    ['Rules in plain code', 'Decides promises, money and eligibility outside the model', 'Can the bot promise something we do not offer'],
    ['Trace', 'One line per call with ids, versions, rule results and timings', 'Show me what happened to this customer\u2019s request']])}
{note('Building LLM apps is named in 11 of the 12 FDE job posts studied for this course, more than any other skill.', 'tip')}
''', kw=['AI app skeleton', 'model gateway', 'redaction', 'versioned prompts', 'schema check', 'trace'])

K.lesson('models', 'The models the customer allows', f'''
{talk('A family that only shops at one supermarket will not drive to another one for a single item, even if it is a little cheaper there. Big companies are like that with model providers. Their lawyers have signed with some vendors and not others. Their data may have to stay in one region. Some sites may not call the internet at all. So the first question is never which model is best. It is which models are we allowed to use here. The answer usually comes from four routes: the model vendor\u2019s own API, the model services inside the big clouds the customer already pays for, and open weights models that run on the customer\u2019s own hardware.')}
{viz('fdllmfilter')}
{table(['Route', 'Examples', 'Why a customer picks it', 'What to check'], [
    ['Vendor API', 'The model maker\u2019s own API', 'Newest models first, simplest setup', 'Data processing terms, regions, retention, whether a DPA is signed'],
    ['AWS model service', 'Amazon Bedrock', 'Already an AWS customer, private networking, one bill', 'Which models and versions exist in their region'],
    ['Azure model service', 'Azure OpenAI and the other models Microsoft hosts in Azure', 'Microsoft agreement and identity already in place', 'Deployment names, quotas per region, content filters'],
    ['Google Cloud model service', 'Vertex AI', 'Data and analytics already on Google Cloud', 'Model garden versions, region, quotas'],
    ['Open weights, self hosted', 'Models with downloadable weights served on their GPUs', 'No internet, strict residency, full control', 'Licence terms, hardware, who patches and runs it']])}
{field('model access at a customer', [
    ['Security will approve one provider only, and it is not your favourite', 'Build behind the gateway, so the app does not care. Run your evals on the approved model and report the numbers honestly'],
    ['The approved cloud does not offer the model version you tested', 'Re-run the eval set on the versions that exist in their region before promising anything'],
    ['The data zone has no internet', 'Plan for open weights on their hardware from the start, and size the GPUs in the on premises chapter'],
    ['Two business units have signed with two different clouds', 'One gateway with two routes, and the same eval set run on both']])}
{note('Which model to choose, what it will cost each month, when to fine tune and how to survive model retirements are covered in the next chapter. This lesson is only about what the customer allows.', 'tip')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Shortlist, eval, forecast the bill and plan for version changes once you know the allowed options.')}
''', kw=['approved models', 'Bedrock', 'Azure OpenAI', 'Vertex AI', 'open weights', 'data residency', 'procurement'])

K.lesson('prompts', 'Prompts as config, and checking the shape', f'''
{talk('A recipe card in a restaurant kitchen has a name, a version and a chef who owns it. If the soup tastes different on Tuesday, the kitchen can check which card was used. Prompts deserve the same care, because a one word change to a prompt can change thousands of answers. So prompts live in versioned config files with an owner and a changelog, not as strings buried in code. And because a model may reply in the wrong shape, the app checks every answer against a schema, the agreed list of fields and allowed values, before anything uses it. An answer that fails is never shown. It gets a retry or a safe fallback, and it is logged.')}
{cfg('prompts/refund.yaml', PROMPT_YAML, {3: 'The version goes into every trace line, so any answer can be traced to its prompt.', 4: 'A named owner who reviews changes, like a code owner.', 5: 'Pin the exact model version. A provider can change what latest means.', 7: 'The output schema the app checks every answer against.', 11: 'Enums turn free text into values code can check.', 20: 'The changelog says why it changed and what the evals said.'}, 'yaml')}
{ts('guard.ts', GUARD_TS, {2: 'The agreed shape, written as a type.', 6: 'Not JSON at all: refuse it.', 9: 'An enum check catches made up values.', 14: 'The topic allow list, in plain code.', 15: 'The money rule, in plain code. The model\u2019s wording never decides it.'})}
{table(['Practice', 'Why', 'In the field'], [
    ['Prompt files in the repository, reviewed in pull requests', 'Changes are visible, reversible and owned', 'The customer\u2019s team can read and change them after handover'],
    ['Prompt id and version in every trace line', 'Any answer can be tied to the exact prompt', 'Audits and complaints become a lookup, not a guess'],
    ['Eval run attached to every prompt change', 'A better prompt for one case can break ten others', 'The changelog records the pass rate before and after'],
    ['Schema check with a fallback', 'Malformed output never reaches a user or a system', 'Count schema failures per model version, a rise is an early warning']])}
{see('genai', 'ga-structured', 'Structured output', 'JSON mode, schemas, tool calling and validation libraries in depth.')}
''', kw=['prompt versioning', 'prompts as config', 'output schema', 'structured output', 'validation', 'enum', 'changelog'])

K.lesson('rules', 'Rules in code, guardrails and who owns the answer', f'''
{talk('A new shop assistant may be friendly and helpful, but the shop does not let them invent the refund policy on the spot. The policy is written down, and the till enforces it. A language model is that friendly new assistant. It writes fluent answers, and sometimes it is confidently wrong. So anything that costs money, grants a right or makes a promise is decided by plain code that reads the real policy, never by the model\u2019s wording. Around that, guardrails keep the bot on its job: a list of topics it may answer, a clear way to hand the customer to a person, and a rule that it never promises prices, refunds or legal outcomes. In law, the company that deploys the bot owns what it says.')}
{story('Moffatt v Air Canada', 'February 2024', '<p>Air Canada\u2019s website chatbot told a customer he could apply for a bereavement fare refund after travel. The real policy did not allow that. When he claimed, Air Canada argued the chatbot was a separate entity responsible for its own actions. The British Columbia Civil Resolution Tribunal rejected that and held Air Canada liable for its website, chatbot included. Air Canada paid CA$812.02.</p>', 'https://www.mccarthy.ca/en/insights/blogs/techlex/moffatt-v-air-canada-misrepresentation-ai-chatbot')}
{story('A Tahoe for one dollar', 'December 2023', '<p>A user talked a Chevrolet dealer\u2019s ChatGPT powered sales bot into agreeing to sell a Chevrolet Tahoe worth about 76,000 dollars for 1 dollar, and calling it a legally binding offer. The bot was taken down. Nothing in the app limited what the bot could agree to.</p>', 'https://incidentdatabase.ai/reports/3534')}
{table(['Guardrail', 'What it does', 'Where it lives'], [
    ['Topic allow list', 'Answers only the topics the bot was built for, hands off the rest', 'Plain code on the intent the model returns, plus the prompt'],
    ['No promises in free text', 'Money, prices, refunds, eligibility and legal outcomes come from code and policy data', 'The rule step after the schema check'],
    ['Hand off to a person', 'A clear path when the bot cannot or must not answer, with the conversation attached', 'The app, the ticket system or the contact centre'],
    ['Grounding with citations', 'Answers quote the policy text they rely on, so a reader can check', 'The prompt and the retrieval step'],
    ['Output filters', 'Block unsafe or off brand content', 'The gateway or a guard model']])}
{field('wrong answers in production', [
    ['Real users ask questions the demo set never covered', 'Log intents, sample the off topic ones every week and add them to the eval set as red flag cases'],
    ['The bot sounds sure but cites nothing', 'Require a citation for any policy statement, and hand off when retrieval finds no source'],
    ['A manager wants the bot to offer discounts to save churn', 'Discounts come from a rule table the business owns. The model may only say a colleague will make an offer'],
    ['A complaint arrives about an answer from three weeks ago', 'Find it in the trace by request id, see the prompt version and model, and add the case to the evals']])}
{see('genai', 'ga-guard', 'Guardrails', 'Input and output guards, guard models and policy checks taught in full.')}
{see('ai-security', 'as-output', 'Insecure output handling', 'Why model output is untrusted input to every system downstream.')}
''', kw=['deterministic rules', 'guardrails', 'topic allow list', 'hand off', 'Air Canada', 'hallucination', 'deployer liability'])

K.lesson('pii', 'Redaction and reversible pseudonymisation', f'''
{talk('When you post a letter in a window envelope, only the address shows. Everything else stays private. Redaction does that for prompts: names, emails, phone numbers and account numbers are covered before the text leaves the customer\u2019s walls. There are two kinds. One way redaction replaces the value with a blank or a mask, and it is gone for good. Reversible pseudonymisation replaces each value with a token such as EMAIL_1, keeps a private map from token to value inside the customer\u2019s boundary, and puts the real value back into the answer afterwards. The second kind lets the model write a useful reply that mentions the right email without ever seeing it.')}
{run('pseudo')}
{versus('Two kinds of redaction', ['', 'One way redaction', 'Reversible pseudonymisation'], [
    ['What replaces the value', 'A mask such as [REDACTED]', 'A token such as [EMAIL_1]'],
    ['Can the answer use it', 'No, the value is gone', 'Yes, the token is swapped back after the model'],
    ['Where the map lives', 'There is no map', 'Inside the customer\u2019s boundary, in a vault or key service'],
    ['Risk', 'Lower, nothing to leak later', 'The map itself is sensitive and must be protected and deleted on time'],
    ['Good for', 'Logs, analytics, training data', 'Live replies that must mention the customer\u2019s own details']],
    'Use one way redaction for anything stored. Use reversible tokens only on the live path, and keep the map inside the walls.')}
{note('Patterns catch structured data such as emails, phone numbers and policy numbers well. They miss names and addresses, as the program shows with Maria Lopez and 4 Elm Road. For those, add a named entity model, a list of the customer\u2019s own names from their systems, or keep that data out of the prompt in the first place. Then measure what slips through on a sample, and report the rate.', 'warn')}
{see('ai-security', 'as-leak', 'Sensitive data leakage', 'How models leak data, and the controls that stop it, taught in full.')}
''', kw=['PII redaction', 'pseudonymisation', 'tokenisation', 'reversible redaction', 'named entity recognition', 'data leakage'])

K.lesson('gateway', 'The gateway: failover, quotas and chargeback', f'''
{talk('A big office building has one front desk. Every visitor signs in there, gets a badge for the right floor, and the desk knows who is in the building. A model gateway is the front desk for every AI call a company makes. Every app calls the gateway, never the provider directly. That one place can pin model versions, switch to a fallback model when the main one is down or slow, stop one team from using the whole quota, and record who used how many tokens, so each team\u2019s share of the bill can be charged back to it. When the provider retires a model, there is one place to change.')}
{run('gateway')}
{run('chargeback')}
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
{talk('Once the app is live, the trace becomes the most useful thing you built. Every complaint, every odd answer and every audit question starts there. Good FDEs read a sample of real traces every week at first, find the questions the app handles badly, and turn them into new eval cases, so the same mistake is caught automatically next time. They also make sure there is always a way out for the user: a person to hand off to, with the conversation attached. And they write all of this down, because the customer\u2019s team will run it after the FDE leaves.')}
{steps('The first month after launch', [
    '<b>Daily</b>: watch schema failures, hand offs, rule blocks and latency per model version in the trace.',
    '<b>Weekly</b>: read a sample of real conversations with a customer expert and label the bad ones.',
    '<b>Weekly</b>: add every bad case to the eval set as a red flag case, then fix the prompt, the rule or the retrieval.',
    '<b>On every change</b>: run the eval set, record the pass rate in the prompt changelog, then release.',
    '<b>Before handover</b>: name the owners of prompts, rules, the gateway config and the eval set on the customer side.'])}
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
