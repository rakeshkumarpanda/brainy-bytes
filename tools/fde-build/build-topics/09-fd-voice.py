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
<h3>The telephone game with grandma</h3>
<p>A grandchild writes grandma a message: &ldquo;Coming at 4, bring cake?&rdquo; If grandma answers after ten minutes, everything is fine. On the phone it is different. &ldquo;Hello Grandma, should I bring cake?&rdquo; Silence. One second. Two. &ldquo;Grandma? Are you there?&rdquo; In writing ten minutes are quick, and on the phone two seconds are an eternity.</p>
<p>And on the phone people do not say &ldquo;Coming at 4, bring cake?&rdquo;. They say: &ldquo;Hello, it&rsquo;s me, listen, because of Sunday, well, I&rsquo;d be there at, wait a moment, no, at four, and I was wondering.&rdquo;</p>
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
<h3>Three people in a row or one</h3>
<p>In the first way of building there are three helpers in a row. One listens and writes down what they hear. The second reads it, thinks and writes an answer. The third reads it aloud. Between them there are slips of paper with text on them, and you can read them all.</p>
<p>In the second way it is one that listens and speaks. It sounds more natural, it notices if somebody is annoyed, and it is faster. But there are no slips of paper. If on Friday a customer says &ldquo;Your machine promised me 200 euros&rdquo;, with the first way you look at the slip. With the second you have a recording, and somebody has to listen to it.</p>
<p>This is why a bank often begins with the three in a row, although the other sounds nicer.</p>
{story('The voice customer at OpenAI', '2025', '<p>An OpenAI customer wanted a voice model for its call centre. The FDEs\u2019 evals showed the model was not good enough for that customer yet. Instead of forcing it, they took the data back to the research team, the model improved, and the customer became one of the first to deploy. The improvement also made OpenAI\u2019s Realtime API better for everyone.</p>', 'https://newsletter.pragmaticengineer.com/i/170794709/3-the-fde-role-at-openai')}
<h3>Not good enough yet</h3>
<p>Once more the story from the demo chapter, and it is worth reading it with different eyes. On the phone everything is measured by the customer&rsquo;s own calls. With clear voices in a quiet room almost any system understands almost anything. In the call centre somebody is standing at a bus stop, a child is crying, and the customer number has twelve digits. So nobody can tell you from a test in the office if it will work. You need forty real calls.</p>
{note('Voice AI companies post FDE roles as a family, for example onboarding, triage and partnerships at AssemblyAI. A voice startup\u2019s FDE post lists Twilio, SIP, WebRTC, Vapi, Retell, LiveKit and Pipecat as nice to have.', 'tip')}
{see('genai', 'ga-multimodal', 'Multimodal models', 'Speech recognition, speech synthesis and models that handle audio, taught from the start.')}
''', kw=['voice agent', 'realtime', 'cascade', 'speech to text', 'text to speech', 'speech to speech', 'contact centre'])

K.lesson('budget', 'The turn latency budget', f'''
<h3>The pause that says something</h3>
<p>&ldquo;Do you still love me?&rdquo; If the answer comes after half a second, everything is all right. After three seconds it no longer matters what the answer is.</p>
<p>People read something into pauses. On the phone they have nothing else. They see no face and no turning wheel. They only hear nothing.</p>
{viz('fdvoicebudget')}
<h3>Where a second and a quarter goes</h3>
<p>In the animation the clock starts when the caller stops talking. First the system waits to see whether anything else is coming, 500 milliseconds. Then the last words are written down, 150. The model finds its first word, 350. The voice makes its first sound, 150. The way through the network, 100. Together 1,250.</p>
<p>The largest item is the waiting at the beginning, during which nobody does anything at all! It is there so that nobody gets interrupted. If you cut it to 200, the machine talks into every breath.</p>
<p>Now choose the big model for the third stage. It alone needs 1,400, and the entire budget is gone, although the other four are as good as before. A larger model gives the better answer, two seconds too late.</p>
{run('turnbudget')}
<h3>The slow days count</h3>
<p>The program puts two columns side by side. On an ordinary turn 1,250, below the target of 1,500. In the slow ones 2,350, well above it. And it says which stage varies the most: the model, 350 usually, 900 when it is slow.</p>
<p>A call has perhaps twelve turns. If one in twenty is slow, there is one in more than every second call. The caller will not say later: &ldquo;Mostly it was quick.&rdquo; They will say: &ldquo;Every now and then it was gone.&rdquo;</p>
{table(['Stage', 'What adds time', 'How to cut it'], [
    ['Endpointing wait', 'Silence the system waits for before it decides the turn is over', 'Tune on recorded calls, use a turn detection model, never just raise it'],
    ['Speech to text', 'Time to the final transcript', 'Stream partial transcripts, choose a model built for telephone audio'],
    ['Model first token', 'Prompt size, model size, tool calls', 'A small model on the hot path, short prompts, cached prefixes, tools in parallel'],
    ['Text to speech', 'Time to the first audio chunk', 'Stream audio sentence by sentence, start on the first clause'],
    ['Network and telephony', 'Hops between regions and carriers', 'Run near the customer\u2019s telephony region']])}
<h3>Saying something while you think</h3>
<p>A person at the desk says &ldquo;One moment, I&rsquo;ll have a look&rdquo; and starts typing. A machine can do this too. If it has to look something up and it takes two seconds, let it say half a sentence first. The answer does not come any sooner. But nobody asks &ldquo;Hello?&rdquo; in between, and this &ldquo;Hello?&rdquo; is what costs the most time, because then everything begins again from the start.</p>
{note('The numbers in this lesson are made up examples. Real targets depend on the use case and the customer. Measure them on recorded test calls in the customer\u2019s own setup before you promise any number.', 'warn')}
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Latency budgets across hops, p50 and p95, and where to cut.')}
''', kw=['turn latency', 'latency budget', 'time to first audio', 'streaming', 'p50', 'p95', 'endpointing'])

K.lesson('turns', 'Turn taking: VAD, endpointing and barge-in', f'''
<h3>Two people at a narrow door</h3>
<p>&ldquo;After you.&rdquo; &ldquo;No, after you.&rdquo; Both go, both stop, both laugh. In a conversation this happens a hundred times an hour, and one hardly notices, because everybody knows the signs. The voice drops at the end. Somebody breathes in. Somebody says &ldquo;Well&rdquo; and wants to go on.</p>
<p>A machine knows none of this. It has a stopwatch.</p>
{viz('fdvoiceturn')}
<h3>350 and 800</h3>
<p>In the animation somebody says &ldquo;I want to move my&rdquo;, stops for 350 milliseconds and goes on &ldquo;delivery to Friday&rdquo;. The limit is 600. 350 is less, so keep listening. Then there are 800 of silence. That is more, so now it is the machine&rsquo;s turn.</p>
<p>Then it answers, and in the middle of it the caller says &ldquo;the office one&rdquo;. It stops at once. This is the most important thing of all. Someone who goes on talking when they are interrupted is rude, and a machine that does it is unbearable.</p>
<p>Set the &ldquo;Endpoint silence&rdquo; to 300. Now it jumps in after &ldquo;I want to move my&rdquo; and says something about moving house. Then to 1,200. Now it is polite and silent, and the caller asks whether anybody is there.</p>
{run('turns')}
<h3>The log of a conversation</h3>
<p>In the program you can read along with times. At 900 a pause of 300: goes on. At 2,100 a silence of 650: end. At 2,750 it begins to speak. At 3,300 the caller interrupts, and in the same millisecond the voice stops. At 4,000 the next end.</p>
<p>When people complain about a voice agent, this is the first page you should look at. Not what it said. When it said it.</p>
{table(['Setting', 'Too low', 'Too high'], [
    ['Endpoint silence', 'The agent cuts callers off mid sentence', 'Long awkward pauses before every reply'],
    ['VAD sensitivity', 'Misses quiet speakers', 'Treats a cough or a TV as speech'],
    ['Barge-in trigger', 'Noise stops the agent all the time', 'The agent talks over the caller']])}
<h3>A single number is not enough</h3>
<p>With &ldquo;What is your date of birth?&rdquo; people answer in one go. With &ldquo;Please read out your order number&rdquo; they stop after every third digit, turn over the page and look for their glasses. If the same limit applies to both, one of them is always wrong. So allow longer pauses for certain questions, or for a number let them use the keys.</p>
{field('turn taking on a real line', [
    ['Callers read out long order numbers with pauses', 'Raise the endpoint for that one question, or ask for the number digit by digit, or offer the keypad'],
    ['A loud call centre in the background triggers barge-in', 'Use noise suppression and require a minimum speech length before stopping'],
    ['Older callers pause longer between words', 'Tune with recordings from the real caller base, not from the team\u2019s own voices'],
    ['The agent keeps speaking after an interruption', 'Stop the audio within the same audio frame, and drop the rest of the queued speech']])}
''', kw=['VAD', 'voice activity detection', 'endpointing', 'barge-in', 'turn taking', 'interruption', 'state machine'])

K.lesson('phone', 'The phone network, SIP and WebRTC', f'''
<h3>The old line and the new one</h3>
<p>A phone call travels like a letter that changes hands several times. From the mobile phone to the mast, from the mast through the old telephone network, there it is handed over to a line in the company, and at the company there is a system that has been distributing calls to people for twelve years. And only then do you come in.</p>
{table(['Piece', 'What it is', 'What the FDE checks'], [
    ['PSTN', 'The public telephone network', 'Which numbers, carriers and countries the line serves'],
    ['SIP trunk', 'Calls carried over IP between a carrier and the customer\u2019s phone system', 'Who owns the trunk, how calls are routed to the agent, how they are transferred back'],
    ['Contact centre platform', 'The queues, agents and recordings the customer already runs', 'The API for warm transfer and for attaching data to a call'],
    ['WebRTC', 'Live audio from a browser or app', 'Network rules, the TURN relay, microphone permissions'],
    ['WebSocket audio', 'Audio chunks streamed to and from the models', 'Chunk size, codec, reconnects'],
    ['G.711 codec', 'Classic telephone audio at 8 kHz', 'A speech to text model that is tested on 8 kHz audio'],
    ['DTMF', 'The tones of the phone keypad', 'A fallback for numbers and passwords instead of saying them aloud']])}
<h3>Why &ldquo;s&rdquo; and &ldquo;f&rdquo; sound the same</h3>
<p>On the phone only a part of the sound is transmitted. 8,000 samples a second, with music it is more than five times as many. The high sounds are missing. &ldquo;S as in Susan or F as in Freddy?&rdquo; is a question you know from the phone and from nowhere else.</p>
<p>A program that writes down speech and was trained with podcasts does not know this. In the test in the office it is right nearly always, and on the real line suddenly every tenth word is wrong. So test with recordings that really came through a phone.</p>
{cfg('voice_agent.yaml', VOICE_YAML, {4: 'Calls arrive from the carrier through the customer\u2019s SIP trunk.', 5: 'Telephone audio, so test speech to text on 8 kHz recordings.', 9: 'Only approved models, and only the languages the line supports.', 10: 'A small model through the gateway keeps the first token fast.', 14: 'Tune on recorded calls from real callers.', 15: 'Stop speaking at once when the caller talks.', 20: 'What the person who takes the call sees first.', 23: 'The legal team sets the consent rule per region.'}, 'yaml')}
<h3>What must not be said aloud</h3>
<p>Look at the settings for a card number. The caller types it in on the keys. The tones go to a place that is meant for them, and what comes back is only a stand-in. The model never hears the number, it is in no recording and on no slip of paper. This protects the caller, and it saves you a whole chapter of rules for card data.</p>
{field('telephony', [
    ['The contact centre team owns the phone system and is wary', 'Meet them in week one. Agree a test number, a test queue and how a transfer comes back'],
    ['Firewalls block WebRTC from the office network', 'Ask for the TURN relay ports early, and test from a real office desk'],
    ['Callers must give card numbers', 'Do not let the model hear them. Use the platform\u2019s secure keypad capture and pass only a token'],
    ['Calls arrive in two languages', 'Detect the language on the first turn, and test both in the eval calls']])}
<h3>The people in the call centre</h3>
<p>One line in this table is about people. The team that looks after the phone system has kept it running for years, and now somebody comes along with a robot. Go to them in the first week. Ask for a test number and a test queue. And above all ask what usually breaks. They know, and it is not in any document.</p>
{see('fde', 'fd-network', 'Corporate networks, proxies and certificates', 'Firewall rules, relays and certificates for realtime traffic.')}
''', kw=['PSTN', 'SIP trunk', 'WebRTC', 'WebSocket', 'G.711', '8 kHz', 'DTMF', 'contact centre platform', 'TURN'])

K.lesson('handoff', 'Warm transfer to a person', f'''
<h3>&ldquo;I&rsquo;ll put you through&rdquo;</h3>
<p>&ldquo;I&rsquo;ll put you through.&rdquo; Music. &ldquo;Hello, what can I do for you?&rdquo; And you tell everything from the beginning, for the third time, only a bit louder now. Everybody knows this. It is probably what people hate most about telephone lines, more than waiting.</p>
<p>And everybody knows the other thing too, though it is rarer: &ldquo;Mr Okafor, my colleague has already told me that it is about the delivery to your office on Friday.&rdquo;</p>
{run('transfer')}
<h3>A slip of paper for the colleague</h3>
<p>In the program there is a small package next to the call. One sentence for what it is about. Whether the person has already proved who they are. Why they are being put through. And a suggestion for the first sentence.</p>
<p>One sentence, not the whole conversation. The colleague has two seconds until they have to speak. Nobody reads a page in that time.</p>
{table(['Transfer trigger', 'Why'], [
    ['The caller asks for a person', 'Respect it at once, or on the second ask at the latest'],
    ['Two failed attempts at the same step', 'A third try angers callers'],
    ['Identity cannot be verified', 'Sensitive actions need a verified caller'],
    ['A topic outside the agent\u2019s scope', 'Complaints, legal threats, safety concerns'],
    ['Strong frustration in the words', 'Hand over before the caller hangs up']])}
<h3>When to let go</h3>
<p>The first line of this table causes arguments. The company would like the machine to handle as many calls as possible. Then somebody has the idea of letting it ask three times: &ldquo;I can certainly help you with that!&rdquo; The number of calls handled goes up, and so does the number of people who hang up and write a letter.</p>
<p>If somebody asks for a person, they get one. If you want fewer to ask, make the machine better and not the door smaller.</p>
{script('A warm transfer, heard by the caller', [
    ['Caller', 'I already said Friday. Can I just talk to someone?'],
    ['Voice agent', 'Of course. I am passing you to a colleague in deliveries now and sharing what you told me, so you will not need to repeat it.'],
    ['Human agent', 'Hello, I can see you want order A-7781 delivered to your office on Friday. Let me book that now.'],
    ['Caller', 'Thank you.']])}
{see('agents', 'ag-hitl', 'Human in the loop', 'Hand off patterns between agents and people, taught in full.')}
''', kw=['warm transfer', 'handoff', 'context packet', 'escalation', 'contact centre', 'human agent'])

K.lesson('evals', 'Voice evals on recorded test calls', f'''
<h3>The rehearsal with a full hall</h3>
<p>A theatre group rehearses in an empty room, and every word can be understood. On the opening night there are 300 people in coats sitting there, and somebody is coughing. Experienced directors therefore have a rehearsal in which somebody rustles sweet papers on purpose.</p>
{run('voiceeval')}
<h3>Three calls</h3>
<p>The program checks three recorded calls. In the first every word was understood and the matter was settled. In the second one word in nine was wrong, &ldquo;eighty one&rdquo; in place of &ldquo;eight one&rdquo;, but it worked all the same. In the third there were two mistakes: &ldquo;cancel the blue soda&rdquo;. The caller had wanted to cancel a sofa. Not done.</p>
<p>On average 12 percent of the words are wrong. This sounds bearable. But look at which words. If &ldquo;the&rdquo; is missing, nobody minds. If &ldquo;sofa&rdquo; turns into &ldquo;soda&rdquo;, everything is gone. So never look only at the share of words, but always at whether people got what they were calling for.</p>
{ts('latency_report.ts', LAT_TS, {2: 'Turn latencies from recorded test calls, in milliseconds.', 6: 'Sort, then pick the value at the percentile position.', 11: 'Count the turns over the agreed target.'})}
{table(['Metric', 'How', 'Trap'], [
    ['Word error rate', '(substitutions + deletions + insertions) / words in the reference', 'One wrong digit in an order number counts as one word but breaks the task'],
    ['Task success', 'Did the call reach the goal in the script', 'Needs a clear goal per test call'],
    ['Turn latency p50 and p95', 'Time from end of caller speech to first agent audio', 'Averages hide the slow turns callers remember'],
    ['Barge-in handling', 'Did the agent stop within the limit when interrupted', 'Only tested if the script includes interruptions'],
    ['Transfer correctness', 'Transferred when it should, with the right packet', 'Count missed transfers as failures']])}
<h3>Two out of ten</h3>
<p>The second program looks only at the times. Of ten turns two took longer than 1.5 seconds. Half were done within 1.2. The slowest one took 2.6. If you only told the customer the average, they would be satisfied, and they would be surprised at the complaints.</p>
{tmpl('voice test call script', CALLTEST_TMPL)}
<h3>Voices that do not belong to the team</h3>
<p>The most frequent mistake in testing is a friendly one. The team records the calls itself. Five people between 25 and 40, with good headsets, who know how to speak with a machine. Then on the first day a 78-year-old gentleman calls who puts the phone on loudspeaker and tells his wife what the machine is saying.</p>
<p>Ask the call centre for the thirty most difficult calls of last month. If callers agreed to it, these are worth gold.</p>
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'Turn the test calls into a suite the customer signs off.')}
''', kw=['word error rate', 'WER', 'task success', 'latency percentiles', 'test calls', 'voice evals', 'personas'])

K.lesson('consent', 'Recording, consent and the rules on automated calls', f'''
<h3>&ldquo;This call may be recorded&rdquo;</h3>
<p>You know the sentence so well that you no longer hear it. It is there because in many countries it is forbidden to record somebody secretly. The machine records everything, otherwise it could not work at all. So the sentence belongs at the start of each conversation, and so does a second one: that you are talking to a machine.</p>
<p>Some customers would like to leave out the second one. &ldquo;It sounds so natural, why should we spoil it?&rdquo; Because people who find out later feel deceived. And in more and more places the law requires it.</p>
{story('AI voices count as artificial voices', 'February 2024', '<p>The US Federal Communications Commission ruled that calls using AI generated voices are calls with an artificial voice under the Telephone Consumer Protection Act. That means robocalls with AI voices need the called person\u2019s prior express consent, as other prerecorded or artificial voice calls do.</p>', 'https://www.fcc.gov/document/fcc-makes-ai-generated-voices-robocalls-illegal')}
<h3>If the machine calls by itself</h3>
<p>Until now somebody was calling you. If it is the other way round, and a machine calls people, the rules are much stricter. In the USA a voice made by a computer counts as an artificial voice, and for that one needs consent beforehand. Do not switch on a list of numbers because somebody from sales asks you to. This is a question for the lawyers, and you ask it before you build anything.</p>
{table(['Rule to agree', 'Typical setting', 'Who decides'], [
    ['Disclose the automated assistant', 'At the start of every call', 'Legal and the contact centre'],
    ['Consent to record', 'One party or all parties, by the caller\u2019s location', 'Legal'],
    ['Retention of audio', 'Short, or transcripts only', 'Privacy and legal'],
    ['Sensitive data', 'Card numbers by keypad capture, never spoken to the model', 'Security and payments'],
    ['Outbound calls with an AI voice', 'Only with prior express consent where the law requires it', 'Legal'],
    ['Use of recordings for evals', 'Only with the consent the callers gave, redacted', 'Privacy']])}
{note('Some places require every party to agree before a call is recorded. California Penal Code section 632 is one example for confidential communications. This is orientation only. The customer\u2019s legal team sets the rule for each region the line serves.', 'warn')}
<h3>What a minute costs</h3>
<p>Suppose a call centre gets 1,800 calls a day of 6 minutes each. That is 180 hours, at 28 euros 5,040 a day. If the machine handles 35 percent of them entirely, 1,760 a day are free.</p>
<p>On the other side are the costs per minute, for listening, thinking, speaking and the line, let us say 0.09 euros. 630 calls of 4 minutes each are 2,520 minutes, so 227 euros.</p>
<p>And one more sum. If 5 out of 100 callers hang up in anger because of long pauses, that is 90 a day. If one in ten of them changes to another company and was worth 200 euros a year, 1,800 are lost. The same amount as had been saved. That is why this chapter speaks so much of milliseconds.</p>
{ladder(
    '<p>A voice agent answers the phone, listens, thinks and talks back, and must take turns politely.</p>',
    '<p>Build a cascade with streaming, a latency budget, endpointing and barge-in, tested on recorded calls.</p>',
    '<p>Connect to the customer\u2019s SIP trunk or WebRTC, warm transfer with context, and measure WER, task success and p95 latency.</p>',
    '<p>Run voice lines in several regions and languages with consent rules, retention, secure keypad capture and eval gates on every model change.</p>')}
{see('fde', 'fd-comply', 'Privacy and compliance for vendor engineers', 'Data agreements, retention and privacy reviews in full.')}
<h3>A second example: the mountain rescue number in Zakopane</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Near Zakopane in the Polish Tatras there are huts to which people call to reserve a bed. In summer it rings 400 times a day in the office of the association, and Halina Gąsienica and one student sat at it. Half of the calls never got through. Jakub Stachoń built a voice agent for it.</p>
<p>First he asked for recordings. There were 200, with consent. He listened to 60 himself, over two evenings. What he heard: wind. Everybody was calling from somewhere outside. Names of huts that sound similar. And people who said the date like this: &ldquo;From Saturday, no, wait, Magda, is that the 14th?&rdquo;</p>
<p>With three helpers in a row and a pause of 600 milliseconds it worked perfectly in the office. In the test with the recordings it cut off one in four. With the question about the date he now allowed 1,300. With yes or no it stayed at 500. After that it was one in twenty.</p>
<p>Two huts it kept mixing up. The words are only different in the middle, and precisely this is swallowed up by the wind. Halina said: &ldquo;I always ask: the one by the lake or the one in the woods?&rdquo; So the machine now asks this as well.</p>
<p>Then there was one more thing that nobody had thought of. In the first week somebody called and said: &ldquo;My friend has fallen.&rdquo; The machine asked for how many nights. After four seconds the caller hung up. Jakub heard it on the next morning and could not eat anything. The man had dialled the right number after that, and everything had turned out well.</p>
<p>From then on there was a list of words above everything else. Fallen, blood, unconscious, help, avalanche. If one of them came, the machine did not ask anything any more. It said the number of the mountain rescue service, slowly, twice, and put them through to it at the same time. They tested it with 40 sentences that Halina&rsquo;s colleagues from the rescue service had written down. 38 were recognised at first. They went on until it was 40.</p>
<p>In September 71 percent of the bookings were being made without anybody. Halina took the others. She got a slip of paper with one sentence on the screen. &ldquo;Wants three beds, the hut by the lake, not sure about the day.&rdquo; She picked up and said: &ldquo;Well, which day will it be?&rdquo;</p>
<h3>A wrong belief: the voice is what matters</h3>
<p>If you show people a voice agent for the first time, they say: &ldquo;Wow, it sounds real!&rdquo; And so many teams spend the first weeks choosing a voice. A little warmer, a little slower.</p>
<p>After three calls nobody talks about the voice any more. They talk about how it interrupted them. That it was silent. That it did not understand the number, and that afterwards they had to tell everything again.</p>
<p>A slightly tinny voice that waits at the right moment, stops at once and passes you on with a slip of paper is loved. The most beautiful voice in the world that talks over you is switched off.</p>
''', kw=['call recording', 'consent', 'all party consent', 'FCC', 'TCPA', 'AI voice robocalls', 'retention', 'disclosure', 'keypad capture'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>On the phone half a second counts. Write down for each stage how long it takes, and look at the slow ones. Set the limit for pauses with real recordings, and differently for different questions. If the caller speaks, stop at once. Test with sound from the telephone. Whoever wants a person gets one, together with a slip of paper with one sentence on it. Do not only count words, count whether it was settled. And say at the start that it is a machine and that it is recording.</p>
<p>Something for today: listen to the pauses in your next phone call. How long does it take until somebody answers, and at which point does it become uncomfortable?</p>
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
