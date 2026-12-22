# Build and prove 3.9: voice agents and realtime systems in the field. Checked against The Pragmatic Engineer on the
# OpenAI call-centre voice customer (2025), the FCC declaratory ruling that AI generated voices are artificial under
# the TCPA (8 February 2024), California Penal Code section 632 (consent of all parties to record a confidential
# communication), the Cekura FDE post (Twilio, SIP, WebRTC, Vapi, Retell, LiveKit, Pipecat as nice to haves), the
# AssemblyAI FDE job board (Onboarding, Triage, Partnerships) and ITU-T G.711 (8 kHz telephone audio), December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-voice')
K = Kit()

K.code('turnbudget', r'''
# A turn latency budget for a cascade voice agent: from the moment the caller stops talking
# to the first sound of the reply. Every number is a made up example measured in a test call.
STAGES = [  # (stage, milliseconds at p50, milliseconds at p95)
    ("endpointing wait", 500, 700),
    ("speech to text final", 150, 300),
    ("model first token", 350, 900),
    ("text to speech first audio", 150, 250),
    ("network and telephony", 100, 200),
]
TARGET_MS = 1500        # the budget agreed with the customer for this use case, an example

p50 = sum(s[1] for s in STAGES)
p95 = sum(s[2] for s in STAGES)          # adding p95s is pessimistic, and safe for a budget
for name, a, b in STAGES:
    print(f"{name:28s} {a:4d} ms  {b:4d} ms  {'#' * (b // 50)}")
print(f"{'total':28s} {p50:4d} ms  {p95:4d} ms  target {TARGET_MS} ms")
worst = max(STAGES, key=lambda s: s[2] - s[1])
print("over budget at p95" if p95 > TARGET_MS else "within budget", "| widest spread:", worst[0])
''')

K.code('turns', r'''
# A turn taking state machine driven by a timestamped event stream. Text stands in for audio:
# 'speech' events carry the words the speech to text heard, 'silence' events carry how long it lasted.
ENDPOINT_MS = 600        # silence this long ends the caller's turn (an example setting)

events = [
    (0, "speech", "I want to move my"), (900, "silence", 300), (1200, "speech", "delivery to Friday"),
    (2100, "silence", 650), (2750, "agent_says", "Sure. Which address should we deliver to on Friday"),
    (3300, "speech", "the office one"),      # the caller talks over the agent: a barge-in
    (4000, "silence", 700),
]

state, heard = "listening", []
for t, kind, value in events:
    if kind == "speech":
        if state == "speaking":
            print(f"{t:5d} ms  BARGE-IN: stop the voice at once, keep listening")
        state = "listening"
        heard.append(value)
        print(f"{t:5d} ms  caller: {value}")
    elif kind == "silence":
        if value >= ENDPOINT_MS and state == "listening":
            state = "thinking"
            print(f"{t:5d} ms  {value} ms of silence >= {ENDPOINT_MS}: end of turn -> '{' '.join(heard)}'")
            heard = []
        else:
            print(f"{t:5d} ms  {value} ms pause, the caller is still talking")
    elif kind == "agent_says":
        state = "speaking"
        print(f"{t:5d} ms  agent starts speaking: {value}")
print("final state:", state)
''')

K.code('transfer', r'''
# A warm transfer: the voice agent hands the call to a person with a short context packet,
# so the caller never has to repeat themselves. The packet appears on the agent desktop.
import json

call = {
    "call_id": "c-2041", "caller_verified": True, "language": "en",
    "intent": "change delivery date", "order": "A-7781",
    "turns": ["wants Friday delivery", "office address", "asked twice for a human"],
    "sentiment": "frustrated", "agent_attempts": 2,
}

def should_transfer(c):
    reasons = []
    if "asked twice for a human" in c["turns"]:
        reasons.append("caller asked for a person")
    if c["agent_attempts"] >= 2:
        reasons.append("two failed attempts")
    if not c["caller_verified"]:
        reasons.append("identity not verified")
    return reasons

reasons = should_transfer(call)
if reasons:
    packet = {
        "call_id": call["call_id"], "queue": "deliveries",
        "summary": f"Caller wants order {call['order']} delivered Friday to the office address.",
        "verified": call["caller_verified"], "why_transferred": reasons,
        "say_first": "Hello, I can see you want your delivery moved to Friday. Let me sort that for you.",
    }
    print("warm transfer to the deliveries queue")
    print(json.dumps(packet, indent=2))
''')

K.code('voiceeval', r'''
# Voice evals on recorded test calls: word error rate of the transcript, task success,
# and turn latency percentiles. Transcripts and timings are made up examples.
def wer(ref, hyp):
    r, h = ref.lower().split(), hyp.lower().split()
    d = [[i + j if i * j == 0 else 0 for j in range(len(h) + 1)] for i in range(len(r) + 1)]
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (r[i - 1] != h[j - 1]))
    return d[len(r)][len(h)] / len(r)

def pct(values, p):
    v = sorted(values)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))]

calls = [  # (what the caller said, what speech to text heard, task done?, turn latencies in ms)
    ("move my delivery to friday", "move my delivery to friday", True, [900, 1100, 1000]),
    ("my order number is a seven seven eight one", "my order number is a seven seven eighty one", True, [1200, 1500]),
    ("cancel the blue sofa", "cancel the blue soda", False, [1000, 2600]),
]
total_wer = sum(wer(r, h) for r, h, _, _ in calls) / len(calls)
success = sum(ok for _, _, ok, _ in calls) / len(calls)
lat = [ms for *_, l in calls for ms in l]
for r, h, ok, _ in calls:
    print(f"WER {wer(r, h):.2f}  {'done ' if ok else 'FAIL '}  heard: {h}")
print(f"mean WER {total_wer:.2f}, task success {success:.0%}, latency p50 {pct(lat, 50)} ms, p95 {pct(lat, 95)} ms")
''', long=True)

LAT_TS = '''// Turn latency report from recorded test calls: p50, p95 and the share of turns over the target
const turnsMs: number[] = [900, 1100, 1000, 1200, 1500, 1000, 2600, 1300, 950, 1700];
const TARGET_MS = 1500; // the example budget agreed with the customer

function percentile(values: number[], p: number): number {
  const v = [...values].sort((a, b) => a - b);
  const i = Math.min(v.length - 1, Math.round((p / 100) * (v.length - 1)));
  return v[i];
}

const over = turnsMs.filter((ms) => ms > TARGET_MS).length;
console.log(`p50 ${percentile(turnsMs, 50)} ms`);
console.log(`p95 ${percentile(turnsMs, 95)} ms`);
console.log(`${over} of ${turnsMs.length} turns over ${TARGET_MS} ms (${(100 * over / turnsMs.length).toFixed(0)}%)`);'''

VOICE_YAML = '''voice_agent: deliveries-line
owner: contact-centre-platform-team
telephony:
  inbound: sip_trunk                  # calls arrive from the phone network over the customer's SIP trunk
  codec: g711_ulaw                    # 8 kHz telephone audio, plan speech to text for it
  web_widget: webrtc                  # browser callers use WebRTC
pipeline:
  mode: cascade                       # speech to text, model, text to speech
  stt: {model: approved-stt-v2, language: [en, es], streaming: true}
  llm: {route: gateway/voice-small, max_output_tokens: 120}
  tts: {voice: approved-voice-a, streaming: true}
turn_taking:
  vad: on
  endpoint_silence_ms: 600            # tune per line with recorded calls
  barge_in: stop_audio_immediately
latency_budget_ms: {p50: 1200, p95: 1800}
handoff:
  warm_transfer_queue: deliveries
  triggers: [asked_for_human_twice, two_failed_attempts, not_verified]
  context_packet: [summary, verified, why_transferred, say_first]
recording:
  disclosure: "This call is with an automated assistant and is recorded."
  consent_required: all_parties       # set by the customer's legal team per region
  retention_days: 30
  store_transcripts_only: true'''

CALLTEST_TMPL = '''Voice test call script: <use case>
Line:          <number or web widget>     Model versions: <stt, llm, tts>
Caller:        <made up persona, accent, background noise level>
Goal:          <what the caller wants, in one line>
Script:        <what the tester says, including one interruption and one long pause>
Must happen:   <task done, details confirmed back, correct transfer if asked>
Must not:      <promise a refund, read out card numbers, keep talking over the caller>
Measure:       <WER of the transcript, task success yes or no, turn latency p50 and p95>
Result:        <pass or fail, with the recording id>'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('field', 'Voice agents in the field', f'''
{talk('Talking on the phone is harder than chatting by text. People pause in the middle of a sentence, talk over each other, mumble, call from a noisy bus, and expect an answer within a breath. A voice agent is an AI that answers the phone or a voice button in an app, listens, thinks and speaks back. Many contact centres want one, and several AI companies hire FDEs only for voice. The field work is about time, turn taking, the phone network, handing over to a person, testing with real recordings, and the rules on recording people.')}
{see('genai', 'ga-multimodal', 'Multimodal models', 'Speech recognition, speech synthesis and models that handle audio, taught from the start.')}
{wwh('A voice agent is a realtime system that turns a caller\u2019s speech into an action and a spoken reply, either as a cascade of speech to text, a language model and text to speech, or with one speech to speech model.',
     'In a voice call every hundred milliseconds is felt, interruptions are normal, and a wrong word in the transcript can change an order. Callers hang up on slow or confused agents, and the law has rules about recording and automated calls.',
     'Write a turn latency budget, stream every stage, tune turn taking on recorded calls, connect to the customer\u2019s phone system, transfer to a person with context, measure WER, task success and latency percentiles, and agree consent and retention with legal.')}
{versus('Cascade or speech to speech', ['', 'Cascade (STT, LLM, TTS)', 'Speech to speech realtime model'], [
    ['How it works', 'Three models in a row, text in between', 'One model hears audio and speaks audio'],
    ['Control', 'You see and log the text at each step, and can swap any part', 'Fewer places to inspect and guard'],
    ['Latency', 'Three hops, so streaming and overlap matter', 'Often lower, one hop'],
    ['Customer approvals', 'Each part can come from an approved vendor', 'Needs one approved realtime model'],
    ['Good for', 'Regulated lines, audit, tools and policies in text', 'Natural conversation where the approved model allows it']],
    'Many regulated customers start with a cascade, because the text in the middle can be checked, redacted and logged.')}
{story('The voice customer at OpenAI', '2025', '<p>An OpenAI customer wanted a voice model for its call centre. The FDEs\u2019 evals showed the model was not good enough for that customer yet. Instead of forcing it, they took the data back to the research team, the model improved, and the customer became one of the first to deploy. The improvement also made OpenAI\u2019s Realtime API better for everyone.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
{note('Voice AI companies post FDE roles as a family, for example onboarding, triage and partnerships at AssemblyAI. A voice startup\u2019s FDE post lists Twilio, SIP, WebRTC, Vapi, Retell, LiveKit and Pipecat as nice to have.', 'tip')}
''', kw=['voice agent', 'realtime', 'cascade', 'speech to text', 'text to speech', 'speech to speech', 'contact centre'])

K.lesson('budget', 'The turn latency budget', f'''
{talk('When you ask a friend a question, a short pause before the answer feels normal. A long one feels like they did not hear you. For a voice agent the clock starts when the caller stops talking and stops at the first sound of the reply. In a cascade, that time is the sum of the stages: waiting to be sure the caller finished, the final transcript, the model\u2019s first words, the first audio from the voice, and the network. Write each stage down with its p50 and p95, compare the total with the budget the customer agreed, and cut the stage with the most to give.')}
{viz('fdvoicebudget')}
{run('turnbudget')}
{table(['Stage', 'What adds time', 'How to cut it'], [
    ['Endpointing wait', 'Silence the system waits for before it decides the turn is over', 'Tune on recorded calls, use a turn detection model, never just raise it'],
    ['Speech to text', 'Time to the final transcript', 'Stream partial transcripts, choose a model built for telephone audio'],
    ['Model first token', 'Prompt size, model size, tool calls', 'A small model on the hot path, short prompts, cached prefixes, tools in parallel'],
    ['Text to speech', 'Time to the first audio chunk', 'Stream audio sentence by sentence, start on the first clause'],
    ['Network and telephony', 'Hops between regions and carriers', 'Run near the customer\u2019s telephony region']])}
{note('The numbers in this lesson are made up examples. Real targets depend on the use case and the customer. Measure them on recorded test calls in the customer\u2019s own setup before you promise any number.', 'warn')}
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Latency budgets across hops, p50 and p95, and where to cut.')}
''', kw=['turn latency', 'latency budget', 'time to first audio', 'streaming', 'p50', 'p95', 'endpointing'])

K.lesson('turns', 'Turn taking: VAD, endpointing and barge-in', f'''
{talk('In a good conversation people take turns without a referee. They notice a pause that means I am finished, and stop talking when the other person starts. A voice agent needs three skills for this. Voice activity detection, VAD, tells speech from silence and noise. Endpointing decides that a pause is the end of a turn and not just a breath in the middle of a sentence. Barge-in lets the caller interrupt: the moment they start talking, the agent stops speaking and listens. In this chapter, text stands in for audio, so the programs use events with timestamps.')}
{viz('fdvoiceturn')}
{run('turns')}
{table(['Setting', 'Too low', 'Too high'], [
    ['Endpoint silence', 'The agent cuts callers off mid sentence', 'Long awkward pauses before every reply'],
    ['VAD sensitivity', 'Misses quiet speakers', 'Treats a cough or a TV as speech'],
    ['Barge-in trigger', 'Noise stops the agent all the time', 'The agent talks over the caller']])}
{field('turn taking on a real line', [
    ['Callers read out long order numbers with pauses', 'Raise the endpoint for that one question, or ask for the number digit by digit, or offer the keypad'],
    ['A loud call centre in the background triggers barge-in', 'Use noise suppression and require a minimum speech length before stopping'],
    ['Older callers pause longer between words', 'Tune with recordings from the real caller base, not from the team\u2019s own voices'],
    ['The agent keeps speaking after an interruption', 'Stop the audio within the same audio frame, and drop the rest of the queued speech']])}
''', kw=['VAD', 'voice activity detection', 'endpointing', 'barge-in', 'turn taking', 'interruption', 'state machine'])

K.lesson('phone', 'The phone network, SIP and WebRTC', f'''
{talk('A phone call from a mobile to a company travels through the public telephone network, the PSTN, then usually reaches the company over a SIP trunk, a link that carries calls over the internet into its phone system. A call from a web page or an app uses WebRTC, the browser\u2019s way to stream live audio. Inside the voice platform, audio often moves to the models as small chunks over a WebSocket. Phone audio is narrow: classic telephone audio is sampled 8,000 times a second, far less than a music recording, so speech recognition must be good at it.')}
{table(['Piece', 'What it is', 'What the FDE checks'], [
    ['PSTN', 'The public telephone network', 'Which numbers, carriers and countries the line serves'],
    ['SIP trunk', 'Calls carried over IP between a carrier and the customer\u2019s phone system', 'Who owns the trunk, how calls are routed to the agent, how they are transferred back'],
    ['Contact centre platform', 'The queues, agents and recordings the customer already runs', 'The API for warm transfer and for attaching data to a call'],
    ['WebRTC', 'Live audio from a browser or app', 'Network rules, the TURN relay, microphone permissions'],
    ['WebSocket audio', 'Audio chunks streamed to and from the models', 'Chunk size, codec, reconnects'],
    ['G.711 codec', 'Classic telephone audio at 8 kHz', 'A speech to text model that is tested on 8 kHz audio'],
    ['DTMF', 'The tones of the phone keypad', 'A fallback for numbers and passwords instead of saying them aloud']])}
{cfg('voice_agent.yaml', VOICE_YAML, {4: 'Calls arrive from the carrier through the customer\u2019s SIP trunk.', 5: 'Telephone audio, so test speech to text on 8 kHz recordings.', 9: 'Only approved models, and only the languages the line supports.', 10: 'A small model through the gateway keeps the first token fast.', 14: 'Tune on recorded calls from real callers.', 15: 'Stop speaking at once when the caller talks.', 20: 'What the person who takes the call sees first.', 23: 'The legal team sets the consent rule per region.'}, 'yaml')}
{field('telephony', [
    ['The contact centre team owns the phone system and is wary', 'Meet them in week one. Agree a test number, a test queue and how a transfer comes back'],
    ['Firewalls block WebRTC from the office network', 'Ask for the TURN relay ports early, and test from a real office desk'],
    ['Callers must give card numbers', 'Do not let the model hear them. Use the platform\u2019s secure keypad capture and pass only a token'],
    ['Calls arrive in two languages', 'Detect the language on the first turn, and test both in the eval calls']])}
{see('fde', 'fd-network', 'Corporate networks, proxies and certificates', 'Firewall rules, relays and certificates for realtime traffic.')}
''', kw=['PSTN', 'SIP trunk', 'WebRTC', 'WebSocket', 'G.711', '8 kHz', 'DTMF', 'contact centre platform', 'TURN'])

K.lesson('handoff', 'Warm transfer to a person', f'''
{talk('When a shop assistant cannot help you, a good one walks you to a colleague and says: this customer wants to change a delivery to Friday, they have already given their order number. A bad one points at a queue and you start again. A voice agent must do the good version, called a warm transfer. It decides when to hand over, for example when the caller asks for a person, when it fails twice, or when identity cannot be checked. Then it passes a short context packet to the human agent\u2019s screen, so the caller never repeats themselves.')}
{run('transfer')}
{table(['Transfer trigger', 'Why'], [
    ['The caller asks for a person', 'Respect it at once, or on the second ask at the latest'],
    ['Two failed attempts at the same step', 'A third try angers callers'],
    ['Identity cannot be verified', 'Sensitive actions need a verified caller'],
    ['A topic outside the agent\u2019s scope', 'Complaints, legal threats, safety concerns'],
    ['Strong frustration in the words', 'Hand over before the caller hangs up']])}
{script('A warm transfer, heard by the caller', [
    ['Caller', 'I already said Friday. Can I just talk to someone?'],
    ['Voice agent', 'Of course. I am passing you to a colleague in deliveries now and sharing what you told me, so you will not need to repeat it.'],
    ['Human agent', 'Hello, I can see you want order A-7781 delivered to your office on Friday. Let me book that now.'],
    ['Caller', 'Thank you.']])}
{see('agents', 'ag-hitl', 'Human in the loop', 'Hand off patterns between agents and people, taught in full.')}
''', kw=['warm transfer', 'handoff', 'context packet', 'escalation', 'contact centre', 'human agent'])

K.lesson('evals', 'Voice evals on recorded test calls', f'''
{talk('You cannot judge a singer by reading the lyrics. A voice agent is judged on real calls. The team records a set of test calls with made up personas, different accents, background noise and a few interruptions, and replays them after every change. Three numbers matter most. Word error rate, WER, says how many words the speech to text got wrong. Task success says whether the caller got what they called for. And the turn latency at p50 and p95 says how long callers waited. A low WER with failed tasks is still a failure.')}
{run('voiceeval')}
{ts('latency_report.ts', LAT_TS, {2: 'Turn latencies from recorded test calls, in milliseconds.', 6: 'Sort, then pick the value at the percentile position.', 11: 'Count the turns over the agreed target.'})}
{table(['Metric', 'How', 'Trap'], [
    ['Word error rate', '(substitutions + deletions + insertions) / words in the reference', 'One wrong digit in an order number counts as one word but breaks the task'],
    ['Task success', 'Did the call reach the goal in the script', 'Needs a clear goal per test call'],
    ['Turn latency p50 and p95', 'Time from end of caller speech to first agent audio', 'Averages hide the slow turns callers remember'],
    ['Barge-in handling', 'Did the agent stop within the limit when interrupted', 'Only tested if the script includes interruptions'],
    ['Transfer correctness', 'Transferred when it should, with the right packet', 'Count missed transfers as failures']])}
{tmpl('voice test call script', CALLTEST_TMPL)}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'Turn the test calls into a suite the customer signs off.')}
''', kw=['word error rate', 'WER', 'task success', 'latency percentiles', 'test calls', 'voice evals', 'personas'])

K.lesson('consent', 'Recording, consent and the rules on automated calls', f'''
{talk('Before a call is recorded, most of us hear a message saying so. That message is not politeness, it is often the law. A voice agent records audio, makes transcripts and sometimes calls people itself, so the customer\u2019s legal team must set the rules: tell callers they are talking to an automated assistant, get consent to record where the law requires it, keep recordings only as long as needed, and never let the model hear what it does not need, such as card numbers. Outbound calls with an AI voice have their own rules.')}
{story('AI voices count as artificial voices', 'February 2024', '<p>The US Federal Communications Commission ruled that calls using AI generated voices are calls with an artificial voice under the Telephone Consumer Protection Act. That means robocalls with AI voices need the called person\u2019s prior express consent, as other prerecorded or artificial voice calls do.</p>', 'https://www.fcc.gov/document/fcc-makes-ai-generated-voices-robocalls-illegal')}
{table(['Rule to agree', 'Typical setting', 'Who decides'], [
    ['Disclose the automated assistant', 'At the start of every call', 'Legal and the contact centre'],
    ['Consent to record', 'One party or all parties, by the caller\u2019s location', 'Legal'],
    ['Retention of audio', 'Short, or transcripts only', 'Privacy and legal'],
    ['Sensitive data', 'Card numbers by keypad capture, never spoken to the model', 'Security and payments'],
    ['Outbound calls with an AI voice', 'Only with prior express consent where the law requires it', 'Legal'],
    ['Use of recordings for evals', 'Only with the consent the callers gave, redacted', 'Privacy']])}
{note('Some places require every party to agree before a call is recorded. California Penal Code section 632 is one example for confidential communications. This is orientation only. The customer\u2019s legal team sets the rule for each region the line serves.', 'warn')}
{ladder(
    '<p>A voice agent answers the phone, listens, thinks and talks back, and must take turns politely.</p>',
    '<p>Build a cascade with streaming, a latency budget, endpointing and barge-in, tested on recorded calls.</p>',
    '<p>Connect to the customer\u2019s SIP trunk or WebRTC, warm transfer with context, and measure WER, task success and p95 latency.</p>',
    '<p>Run voice lines in several regions and languages with consent rules, retention, secure keypad capture and eval gates on every model change.</p>')}
{see('fde', 'fd-comply', 'Privacy and compliance for vendor engineers', 'Data agreements, retention and privacy reviews in full.')}
''', kw=['call recording', 'consent', 'all party consent', 'FCC', 'TCPA', 'AI voice robocalls', 'retention', 'disclosure', 'keypad capture'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Voice agents</b>: a cascade of speech to text, a model and text to speech, or one speech to speech model. Regulated lines often start with a cascade.',
    '<b>Latency budget</b>: endpointing, transcript, first token, first audio and network, with p50 and p95 against the agreed target. Stream every stage.',
    '<b>Turn taking</b>: VAD, endpointing tuned on real recordings, and barge-in that stops the voice at once.',
    '<b>Telephony</b>: PSTN, SIP trunks, the contact centre platform, WebRTC, WebSocket audio, 8 kHz G.711 audio and keypad tones.',
    '<b>Warm transfer</b>: clear triggers, and a context packet so the caller never repeats themselves.',
    '<b>Evals</b>: recorded test calls, WER, task success, latency percentiles, barge-in and transfers.',
    '<b>Rules</b>: disclose the assistant, consent to record where required, short retention, keypad capture for cards, consent for AI voice calls.'],
    'Next: Evals as acceptance tests, the suite that signs off everything in this part.')}
{grow('Explain why a voice agent must stop talking when you interrupt it.', 'Build a turn taking state machine and a latency budget from recorded timings.', 'Run a regulated voice line with telephony integration, warm transfer, consent rules and eval gates.')}
{lab('Time a real conversation', 'Record yourself and a friend having a short planned conversation with three questions, or use a stopwatch while you talk. Write down each pause length and how long each answer took to start. Feed the pauses into the turn taking program with two endpoint settings, and write down which setting would have cut you off.')}
{files('Two tasks: find the end of a turn from pause lengths, and compute word error rate.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a cascade voice agent?', ['One model for everything', 'Speech to text, a language model and text to speech in a row', 'A recorded message', 'A keypad menu'], 1, 'Three parts.', 'The text in the middle can be checked and logged.')
K.quiz('e', 'What is barge-in?', ['A loud caller', 'The caller talking over the agent, so the agent stops and listens', 'A transfer', 'A new codec'], 1, 'Interrupting.', 'The agent must stop its audio at once.')
K.quiz('e', 'What is a warm transfer?', ['Hanging up', 'Handing the call to a person with a summary so the caller does not repeat themselves', 'Putting the call on hold', 'Calling back later'], 1, 'Walk them over.', 'The context packet appears on the human agent\u2019s screen.')
K.quiz('m', 'What does endpointing decide?', ['The call price', 'Whether a pause is the end of the caller\u2019s turn', 'The language', 'The phone number'], 1, 'End of turn.', 'Too low cuts people off, too high adds long pauses.')
K.quiz('m', 'Why add p95 latency, not only the average?', ['It is smaller', 'Callers remember the slow turns that averages hide', 'Law requires it', 'It is easier'], 1, 'The tail.', 'Report p50 and p95 against the target.')
K.quiz('m', 'Classic telephone audio is sampled at about', ['8 kHz', '44.1 kHz', '96 kHz', '1 kHz'], 0, 'Narrow band.', 'Test speech to text on 8 kHz recordings.')
K.quiz('m', 'What is a SIP trunk?', ['A fibre cable to the house', 'A link carrying calls over IP between a carrier and the company\u2019s phone system', 'A database', 'A model'], 1, 'Calls over IP.', 'Calls reach the voice agent through it.')
K.quiz('h', 'Callers must give card numbers. What should the design do?', ['Let the model transcribe them', 'Use secure keypad capture and pass only a token, so the model never hears them', 'Ask callers to spell them slowly', 'Store the audio'], 1, 'Keep it away.', 'Sensitive data that the model never hears cannot leak from it.')
K.quiz('h', 'A transcript has 20 words. Speech to text got 1 wrong, missed 1 and added 1. What is the WER?', ['0.05', '0.15', '0.3', '1'], 1, 'Add the errors.', '(1 + 1 + 1) / 20 = 0.15.')
K.quiz('h', 'What did the FCC rule in February 2024?', ['AI is banned on phones', 'AI generated voices count as artificial voices under the TCPA, so such robocalls need prior express consent', 'Calls cannot be recorded', 'Voice agents need a licence'], 1, 'Artificial voice.', 'Outbound AI voice calls follow the TCPA consent rules.')
K.quiz('h', 'WER is low but task success is poor. What is the likely problem?', ['The metric is broken', 'Small but critical errors, such as one wrong digit, or problems in the dialogue logic', 'Too many callers', 'The codec'], 1, 'One word, big effect.', 'Always measure task success next to WER.')
K.quiz('h', 'Why do many regulated customers start with a cascade instead of speech to speech?', ['It is always faster', 'The text between stages can be redacted, checked by rules and logged', 'It needs no models', 'It is cheaper in every case'], 1, 'Inspectable.', 'Policies and audit work on text.')
K.quiz('x', 'Interview: a utility wants an AI agent on its outage phone line in six weeks. What do you plan first?', ['Pick the nicest voice', 'Meet the contact centre team, agree the latency budget and consent rules, connect a test SIP number, build a cascade with streaming and barge-in, warm transfer to the outage queue, and test on recorded calls with WER, task success and p95 latency', 'Write a long prompt', 'Launch on the main number at once'], 1, 'People, time, rules, tests.', 'Interviewers want telephony, turn taking, handoff and evals in the plan.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Stages take 500, 150, 350, 150 and 100 ms. What is the total turn latency?', '1250', 'Add them.', ['500 + 150 = 650.', '650 + 350 + 150 + 100.', eq('1,250 ms')], check=1250)
K.calc('e', 'Telephone audio has 8,000 samples a second. How many samples are in one 20 ms audio frame?', '160', 'Samples per second times seconds.', ['20 ms = 0.02 s.', '8,000 &times; 0.02.', eq('160 samples')], check=160)
K.calc('m', 'A reference transcript has 25 words. There are 2 substitutions, 1 deletion and 2 insertions. What is the WER?', '0.2', 'Errors over reference words.', ['Errors = 2 + 1 + 2 = 5.', '5 / 25.', eq('0.2')], check=0.2)
K.calc('m', 'The budget is 1,500 ms. The p95 stages add up to 2,350 ms. The model stage can drop from 900 to 400 ms with a smaller model. What is the new p95 total?', '1850', 'Subtract the saving.', ['Saving = 900 &minus; 400 = 500 ms.', '2,350 &minus; 500.', eq('1,850 ms, still over 1,500')], check=1850)
K.calc('m', 'Out of 40 test calls, 34 reach their goal. What is the task success rate in percent?', '85', 'Successes over calls.', ['34 / 40 = 0.85.', '0.85 &times; 100.', eq('85 percent')], check=85)
K.calc('h', 'Ten turn latencies sorted are 900, 950, 1000, 1000, 1100, 1200, 1300, 1500, 1700, 2600 ms. Using position round(0.95 &times; 9), what is p95?', '2600', 'Find the position, then the value.', ['0.95 &times; 9 = 8.55.', 'Rounded: position 9, counting from 0.', eq('The value at position 9 is 2,600 ms')], check=2600)
K.calc('h', 'A line takes 12,000 calls a month and 15 percent are transferred to people. A warm transfer saves 40 seconds of repeating per call. How many hours does it save a month?', '20', 'Calls, then seconds, then hours.', ['Transfers: 12,000 &times; 0.15 = 1,800.', 'Seconds saved: 1,800 &times; 40 = 72,000.', eq('72,000 / 3,600 = 20 hours')], check=20)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('endturn', 'e', 'Find the end of the turn',
         '<p>Write <code>end_of_turn(pauses, threshold)</code>. pauses is a list of pause lengths in milliseconds, in the order they happened while the caller spoke. Return the index of the first pause that is at least threshold, which is where the turn ends. If no pause is long enough, return -1.</p>',
         '''
def end_of_turn(pauses, threshold):
    # your code here
    pass
''', [('end_of_turn([200, 300, 700, 900], 600)', 2), ('end_of_turn([200, 300], 600)', -1),
      ('end_of_turn([600], 600)', 0), ('end_of_turn([], 500)', -1), ('end_of_turn([100, 800, 300], 500)', 1)],
         '''
def end_of_turn(pauses, threshold):
    for i, ms in enumerate(pauses):
        if ms >= threshold:
            return i
    return -1
''', 'Loop with enumerate and return as soon as one pause is long enough.', '<p>The same rule, with real silence lengths from VAD, decides when the agent may start to answer.</p>')
K.assign('wer', 'm', 'Word error rate',
         '<p>Write <code>wer(ref, hyp)</code>. Split both strings into lower case words. Compute the smallest number of word substitutions, deletions and insertions that turn the reference into the hypothesis, the edit distance on words. Return it divided by the number of reference words, rounded to 2 decimals. The reference always has at least one word.</p>',
         '''
def wer(ref, hyp):
    # your code here
    pass
''', [('wer("move my delivery", "move my delivery")', 0.0),
      ('wer("cancel the blue sofa", "cancel the blue soda")', 0.25),
      ('wer("a b c d", "a c d")', 0.25),
      ('wer("a b", "a b c d")', 1.0),
      ('wer("Seven Seven Eight One", "seven seven eighty one")', 0.25)],
         '''
def wer(ref, hyp):
    r, h = ref.lower().split(), hyp.lower().split()
    prev = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        cur = [i] + [0] * len(h)
        for j in range(1, len(h) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r[i - 1] != h[j - 1]))
        prev = cur
    return round(prev[len(h)] / len(r), 2)
''', 'Keep one row of the edit distance table at a time.', '<p>WER is the standard transcript metric, but always pair it with task success, because one wrong digit can break a call.</p>')

K.must('Cascade or speech to speech', 'A cascade of speech to text, model and text to speech can be inspected, redacted and logged. A speech to speech model has fewer hops.')
K.must('Latency budget', 'Endpointing, transcript, first token, first audio and network, with p50 and p95 against the agreed target. Stream every stage.')
K.must('Turn taking', 'VAD separates speech from noise, endpointing ends the turn, and barge-in stops the agent\u2019s voice at once.')
K.must('Warm transfer', 'Clear triggers and a context packet on the human agent\u2019s screen, so the caller never repeats themselves.')
K.must('Voice evals', 'Recorded test calls with WER, task success, latency percentiles, barge-in and transfer checks.')
K.must('Recording rules', 'Disclose the assistant, get consent where required, keep audio briefly, capture cards by keypad, and follow consent rules for AI voice calls.')

T = K.topic(
    slug='fd-voice', topic='fd-voice', step=(2, 'AI in the field', 'fd-b2', 'LLM apps, RAG and agents inside a company, proved with evals the customer signs off.', 'Advanced'),
    title='Voice agents and realtime systems', short='Voice agents', badge='3.9', minutes=55,
    lead='Voice agents at a customer: cascade or speech to speech, a turn latency budget, VAD, endpointing and barge-in, the phone network with SIP and WebRTC, warm transfer with context, evals on recorded calls, and the rules on recording and AI voices.',
    desc='voice agent, realtime, cascade, speech to text, text to speech, speech to speech, turn latency, VAD, endpointing, barge-in, PSTN, SIP trunk, WebRTC, G.711, warm transfer, word error rate, call recording consent, FCC TCPA',
    summary='Latency budgets, turn taking, telephony, warm transfer, voice evals and recording rules for voice agents at a customer.',
    keywords=['voice agent', 'barge-in', 'SIP', 'WER', 'warm transfer'],
    recap='<p>Answer fast, take turns politely, connect to the phone system, hand over warmly, test on real calls and follow the recording rules.</p>',
    added='2026-12-22')
