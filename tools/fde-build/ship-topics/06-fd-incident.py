# Ship and operate 5.6: debugging and incidents at a customer site. Checked against GitLab's postmortem of the
# 31 January 2017 database outage (about 300 GB removed from the primary, records from about six hours lost, at least
# 5,000 projects, 5,000 comments and about 700 user accounts affected, about 18 hours down, pg_dump version mismatch,
# failure emails rejected, no owner for backups), the AWS S3 event summary of 28 February 2017 (one input entered
# incorrectly, tool changed to remove capacity more slowly and to keep a minimum), Atlassian's post incident review of
# April 2022 (775 customers, 883 sites, up to 14 days, contact details deleted too, broader communication should have
# started earlier), CrowdStrike's preliminary post incident review (04:09 to 05:27 UTC on 19 July 2024), the SEC press
# release 2013-222 on Knight Capital, The Register on the Replit and SaaStr database deletion (July 2025), the AI
# Incident Database report on the Chevrolet dealer chatbot (December 2023) and the AssemblyAI FDE job board (Triage).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk, safe
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-incident')
K = Kit()

# ------------------------------------------------------------------------------------------------ programs
K.code('sevclock', r'''
# Set the severity from impact, then work out the response and update clocks from a made up support policy
from datetime import datetime, timedelta

POLICY = {  # severity: (first response, update every, target to mitigate), in minutes. A made up example policy.
    1: (15, 30, 240),
    2: (60, 60, 1440),
    3: (480, 1440, 7200),
    4: (1440, 0, 0),
}

def severity(users_pct, data_at_risk, workaround):
    if data_at_risk or users_pct >= 50:
        return 1
    if users_pct >= 10 and not workaround:
        return 2
    if users_pct >= 1:
        return 3
    return 4

opened = datetime(2026, 3, 9, 14, 5)
tickets = [("Assistant down for the whole claims team", 100, False, False),
           ("Refund tool fired from a pasted chat message", 2, True, False),
           ("German answers slow, English fine", 20, False, True),
           ("Typo in one help text", 0, False, True)]
for text, users, risk, work in tickets:
    sev = severity(users, risk, work)
    first, every, mitigate = POLICY[sev]
    line = f"SEV{sev}  respond by {opened + timedelta(minutes=first):%a %H:%M}"
    if every:
        line += f", update every {every} min, mitigate by {opened + timedelta(minutes=mitigate):%a %H:%M}"
    print(f"{line}\n      {text}")
''')

K.code('logtriage', r'''
# Triage a log bundle the customer sent: group error lines by shape, then find the first bad minute
import re
from collections import Counter

LOG = """2026-03-09T13:58:02 INFO  answer ok ticket=812 ms=2210
2026-03-09T13:59:40 INFO  answer ok ticket=813 ms=2380
2026-03-09T14:01:12 WARN  provider slow ticket=814 ms=9120
2026-03-09T14:01:15 ERROR provider 503 ticket=815 attempt=3
2026-03-09T14:01:44 ERROR provider 503 ticket=816 attempt=3
2026-03-09T14:02:03 ERROR parse failed ticket=817 reply="Refund."
2026-03-09T14:02:30 ERROR provider 503 ticket=818 attempt=3
2026-03-09T14:03:05 ERROR parse failed ticket=819 reply="Other."
2026-03-09T14:03:41 INFO  answer ok ticket=820 ms=2290"""

def shape(msg):
    # replace the parts that change on every line, so lines of the same kind look identical
    return re.sub(r'\d+|"[^"]*"', "#", msg)

errors = Counter()
first_bad = None
for line in LOG.splitlines():
    stamp, level, msg = line[:19], line[20:25].strip(), line[26:]
    if level in ("WARN", "ERROR"):
        errors[(level, shape(msg))] += 1
        first_bad = first_bad or stamp
for (level, kind), n in errors.most_common():
    print(f"{n} x {level:5s} {kind}")
print("first bad line at", first_bad, "- ask what changed in the 10 minutes before it")
''')

K.code('killswitch', r'''
# A kill switch: one flag, owned by the customer, turns the AI step off and sends work back to the old process
FLAGS = {"ai_triage_kill": False}        # in real life read from the flag service on every request, with a short cache
MANUAL_QUEUE = []

def fake_llm(ticket):
    return {"category": "refund" if "refund" in ticket.lower() else "other", "draft": "Thank you for your message."}

def triage(ticket):
    if FLAGS["ai_triage_kill"]:
        MANUAL_QUEUE.append(ticket)          # the process the team used before the AI: a person sorts it
        return "sent to the manual queue"
    try:
        result = fake_llm(ticket)
    except Exception:
        MANUAL_QUEUE.append(ticket)          # fail safe: any model error falls back to the old process too
        return "model error, sent to the manual queue"
    return f"AI suggests {result['category']}, a person approves the reply"

print(triage("I want a refund for order 12"))
FLAGS["ai_triage_kill"] = True               # the customer's on call flips it during an incident
print(triage("Please refund me twice"))
print(triage("Where is my parcel"))
print("manual queue:", MANUAL_QUEUE)
''')

TRIAGE_TS = '''// Find the first bad minute in a log bundle and count errors per minute around it
const lines: string[] = [
  "2026-03-09T13:59:40 INFO answer ok",
  "2026-03-09T14:01:12 WARN provider slow",
  "2026-03-09T14:01:15 ERROR provider 503",
  "2026-03-09T14:01:44 ERROR provider 503",
  "2026-03-09T14:02:03 ERROR parse failed",
  "2026-03-09T14:02:30 ERROR provider 503",
  "2026-03-09T14:03:41 INFO answer ok",
];

const perMinute = new Map<string, number>();
let firstBad = "";
for (const line of lines) {
  const minute = line.slice(0, 16);
  const level = line.split(" ")[1];
  if (!perMinute.has(minute)) perMinute.set(minute, 0);
  if (level === "ERROR" || level === "WARN") {
    perMinute.set(minute, (perMinute.get(minute) ?? 0) + 1);
    if (!firstBad) firstBad = line.slice(0, 19);
  }
}
for (const [minute, n] of perMinute) console.log(`${minute}  ${"#".repeat(n)} ${n}`);
console.log(`first bad line: ${firstBad}`);'''

DIAG_SH = '''#!/usr/bin/env bash
# diag-bundle.sh: run by the customer's engineer. Read only. Collects, redacts, packs. Sends nothing.
set -euo pipefail
OUT="fde-diag-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT"
NS="${1:-fde}"                                   # the namespace the customer installed into

kubectl -n "$NS" get deploy,pods -o wide > "$OUT/pods.txt"
kubectl -n "$NS" get pods -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.spec.containers[*].image}{"\\n"}{end}' > "$OUT/images.txt"
kubectl -n "$NS" get events --sort-by=.lastTimestamp | tail -n 200 > "$OUT/events.txt"
kubectl -n "$NS" get configmap fde-config -o yaml | sha256sum > "$OUT/config.sha256"
for p in $(kubectl -n "$NS" get pods -o name); do
  kubectl -n "$NS" logs "$p" --tail=1000 --all-containers > "$OUT/$(basename "$p").log" || true
done
kubectl -n "$NS" exec deploy/fde-gateway -- sh -c 'getent hosts model.internal.acme.example; curl -s -o /dev/null -w "%{http_code} %{time_total}s\\n" https://model.internal.acme.example/health' > "$OUT/connectivity.txt" 2>&1 || true

# redact on site: emails, bearer tokens and anything that looks like a card number
sed -i -E -e 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}/[EMAIL]/g' \\
          -e 's/(Bearer|api[_-]?key=)[^ ]+/\\1[REDACTED]/Ig' \\
          -e 's/\\b[0-9]{4}[ -]?[0-9]{4}[ -]?[0-9]{4}[ -]?[0-9]{4}\\b/[CARD]/g' "$OUT"/*.log

tar -czf "$OUT.tar.gz" "$OUT"
sha256sum "$OUT.tar.gz"
echo "Please open $OUT and check it, then send $OUT.tar.gz and the checksum above through your usual secure channel."'''

STATUS_TMPL = '''Subject: [SEV2] FDE assistant: slow answers for German tickets. Update 3, 15:05 CET
Status: mitigated, monitoring.
Impact: since 13:58, German tickets took up to 40 seconds to answer. English tickets were not affected.
  About 20 percent of claims handlers were affected. No data was lost or exposed.
What we did: at 14:41 we moved German traffic to the fallback model. Answers are back under 4 seconds.
What we know: the main model\u2019s provider reported slow responses in one region. Not yet confirmed as the only cause.
What we do not know yet: why our timeout did not switch to the fallback on its own.
Next update: 16:05 CET, or sooner if anything changes.
Contacts: incident commander <name>, your on call <name>. Bridge: <link>'''

POSTMORTEM_TMPL = '''Postmortem: FDE assistant answered with the wrong reply format (SEV2), 9 March 2026
Blameless: this review looks at systems and decisions, not at who made them.
Summary: for 48 minutes, 60 percent of AI replies were rejected by the ticket system.
Impact: 410 tickets needed a manual reply. No customer data was exposed. Error budget used: 11 minutes of 43.
Timeline (UTC, from the scribe\u2019s notes):
  13:58 weekly quality sample at 78 percent, below the 92 percent threshold. Incident opened at 14:02.
  14:10 roles named. Bridge with the customer\u2019s platform on call.
  14:18 diagnostic bundle shows response.model = made-up-large-2026-06, not the pinned version.
  14:21 auto replies paused with their flag. Drafts still shown to handlers.
  14:46 old model pinned again through the normal pipeline. Replies accepted. 14:50 all clear sent.
Root cause: the gateway config used a model alias. The provider moved the alias to a new version that ends
  replies with a full stop, which our parser rejected.
Why it was not caught: the acceptance suite ran only on releases, and the alias change was not a release.
What went well: the flag worked in under a minute. Updates went out every 30 minutes.
What went badly: no alert compared the response model with the release manifest.
Actions (owner, date):
  1. Replace every alias with an exact version in the manifest. <FDE>, 13 March.
  2. Alert when response.model differs from the manifest. <customer platform>, 20 March.
  3. Make the reply parser accept a trailing full stop, with a test. <FDE>, 13 March.
  4. Run the acceptance suite nightly, not only on release. <FDE>, 27 March.'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'When it breaks in someone else\u2019s building', f'''
<h3>The burst pipe at your parents&rsquo;</h3>
<p>On Sunday evening your mother calls. Water is coming through the ceiling. You live two hours away. What do you say? Not: &ldquo;How could that happen?&rdquo; Not: &ldquo;I told you that the pipe was old.&rdquo; You say: &ldquo;Go to the cellar. On the left behind the bicycle there is a red wheel. Turn it to the right until it stops. I will stay on the line.&rdquo;</p>
<p>Everything that this chapter teaches is in this phone call. First stop it. With clear, small steps for somebody who is standing there and is frightened. Stay on the line. And find out about the pipe tomorrow.</p>
{wwh('An incident is any unplanned event that hurts users or puts data at risk. Incident response at a customer is the triage, the debugging, the fix and the communication, done with the customer\u2019s team and often without direct access.',
     'The customer judges you most in the worst hour. A calm, honest, fast response keeps trust even when the cause was yours. A silent or chaotic one can lose the account even when the cause was not.',
     'Triage by severity, mitigate first with a flag, fallback or rollback, debug through diagnostic bundles and guided sessions, run the call with clear roles and a fixed update cadence, and write a blameless postmortem with owned actions.')}
{story('GitLab: the backups nobody had tested', '31 January 2017', '<p>During a late night fight with database load, a GitLab engineer meant to wipe the data directory on the secondary database and ran the command on the primary. About 300 GB was removed before it was stopped. Then the team found that the backups did not work: the backup job used an older pg_dump than the database and had been failing quietly, because the failure emails were rejected. Records from about six hours were lost, including at least 5,000 projects, 5,000 comments and about 700 user accounts, and GitLab.com was down for about 18 hours. The postmortem found no owner for backups, and nobody had tested a restore.</p>', 'https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/')}
<h3>Backups that nobody had opened</h3>
<p>What is worth remembering about this story is not the typing mistake in the middle of the night. Everybody makes one at some point. What is worth remembering is that there were several backups, that they had been set up, that everybody relied on them, and that nobody had ever tried to bring something back from one.</p>
<p>They wrote about it openly, in every detail. Many people know the company precisely because of this.</p>
{field('the first incident at a customer', [
    ['Their manager calls you directly before any ticket exists', 'Listen, then open a ticket together so there is one record and one clock'],
    ['You are not allowed on their servers', 'Send a read only diagnostic script, and ask for a screen share with their engineer'],
    ['Their IT says it is your bug, you think it is their proxy', 'Agree the facts on the bridge first, with evidence. Blame waits for the postmortem, and the postmortem does not blame'],
    ['You know the fix but it needs a production change', 'Use their emergency change path. Never change production around their process, even to help']])}
<h3>A first incident is a chance</h3>
<p>It sounds odd, but customers judge you by it more than by the introduction. That something breaks is something they know from everybody. What they do not know is how you behave then. After a well-handled bad evening people trust you more than after three quiet months.</p>
{see('cyber-security', 'cy-incident', 'Incident response', 'The full incident response life cycle, from preparation to lessons learned, in the security subject.')}
''', kw=['incident', 'incident response', 'GitLab outage', 'backups', 'mitigation', 'customer site', 'no access'])

K.lesson('triage', 'Support tiers, triage and severity', f'''
<h3>The first-aid tent</h3>
<p>At a city marathon there is a tent. Somebody comes with a blister. Somebody has turned their ankle. Somebody is grey in the face and is not saying anything any more. The helper at the entrance does not treat anybody. They look for five seconds and point: there, there, and this one immediately.</p>
<p>The one with the blister was there first. And they are the one who complains the loudest. Both of these do not matter.</p>
{table(['Tier', 'Who', 'Does', 'Hands on when'], [
    ['L1', 'Customer\u2019s service desk or the vendor\u2019s support team', 'Takes the report, checks known issues, collects the basics', 'It is not a known issue or a how to question'],
    ['L2', 'Vendor support engineers, often an FDE for a key account', 'Reads logs and config, reproduces, finds a workaround', 'It needs a code or model change'],
    ['L3', 'Product engineering, with the FDE', 'Fixes the code, ships the patch', 'Never hands back without a fix or a decision']])}
{table(['Severity', 'Example rule (made up policy)', 'First response', 'Updates', 'Mitigate within'], [
    ['SEV1', 'Half the users or more blocked, or data or money at risk', '15 minutes', 'Every 30 minutes', '4 hours'],
    ['SEV2', '10 percent or more blocked with no workaround', '1 hour', 'Every hour', '1 day'],
    ['SEV3', 'Some users affected, a workaround exists', '8 hours', 'Daily', '5 days'],
    ['SEV4', 'Cosmetic or a question', '1 day', 'On change', 'Planned work']])}
<h3>Agree on the numbers on a quiet day</h3>
<p>What is severe? If you only discuss this when something is on fire, then for the customer everything is a one, and for your developers everything is a three. Fix it beforehand, with numbers that one can count: how many people cannot work, is money or data in danger, is there another way.</p>
{run('sevclock')}
<h3>Four reports at five past two</h3>
<p>The program receives four reports. The assistant is down for a whole team: one. Then the second: a text pasted into the chat has triggered a refund. Only one user was affected! And still: one. Because of the money, and because somebody else can do it again in five minutes.</p>
<p>German answers are slow: three. A typing mistake: four, answer by tomorrow. And with each it says until when the next message has to go out. This is the actual benefit. At 14:20 nobody has to consider if it is time to call.</p>
{note('AssemblyAI advertises an FDE role for triage: debugging customer issues fast and routing the hard ones to engineering. Triage is a skill of its own, not a junior chore.', 'tip')}
{table(['On call pattern', 'How it works', 'Good for'], [
    ['Weekly rotation', 'One person carries the pager for a week, with a second as backup', 'A small team in one time zone'],
    ['Follow the sun', 'Teams in two or three time zones each cover their daytime and hand over', 'Global customers, and nobody is woken at night'],
    ['Customer first line, vendor second', 'The customer\u2019s on call takes the page, the FDE is called in by rule', 'Most enterprise installs after handover']])}
{tmpl('A follow the sun handover note', '''Handover from Berlin to Austin, 17:00 CET
Open: SEV2 slow German answers, mitigated at 14:41 with the fallback model. Next update to the customer due 18:05.
Watch: the provider status page and the latency panel for German. If p95 goes above 8 s again, page the IC.
Decisions made: no rollback, the fallback stays until the provider confirms the fix.
Owner from now: <name in Austin>. Customer on call tonight: <name>.''')}
<h3>What the one coming on needs to know</h3>
<p>Look at the handover. Five lines. What is open, what to watch, what was decided, who has it now. What it does not say is everything that was tried in the afternoon and did not work. Whoever takes over in the evening does not need your day. They need to know what they have to do at 18:05.</p>
''', kw=['triage', 'L1', 'L2', 'L3', 'support tiers', 'severity', 'SEV1', 'SLA clock', 'on call', 'follow the sun', 'handover'])

K.lesson('noaccess', 'Debugging without direct access', f'''
<h3>The doctor on the radio</h3>
<p>On a cargo ship in the middle of the ocean a sailor has a stomach ache. There is no doctor on board. The captain calls one on the radio. The doctor cannot see or feel anything. So they ask: &ldquo;Press on the right, at the bottom. Does it hurt when you press or when you let go?&rdquo; They ask one question at a time. They have the captain repeat it. And they do not say &ldquo;Give him something&rdquo; before they know what it is.</p>
{viz('fdincbundle')}
<h3>An envelope of 125 kilobytes</h3>
<p>In the animation the hospital says: no access, and there are names in the logs. So you send a script. It collects only what belongs to the symptom &ldquo;slow&rdquo;: the versions, the times for each step, how busy the machines are, the last lines. Almost 500 kilobytes. Then around a hundred names and addresses are blacked out, on site. Packed, 125. Somebody from the hospital opens it, reads it through, and only then sends it.</p>
<p>Switch off the blacking out and let the raw questions go along: the script refuses. That is good. At half past ten at night with an angry boss behind them, somebody would otherwise do it.</p>
{cfg('diag-bundle.sh', DIAG_SH, {3: 'Stop on the first error, so a half run never looks like a full one.', 8: 'Status of every pod: is it running, restarting, where.', 9: 'The exact images running, to compare with the release manifest.', 11: 'A hash of the config, never the config itself, so secrets stay put.', 13: 'Only the last 1,000 lines of each pod.', 15: 'DNS and one health call from inside the cluster, the two facts that settle most network arguments.', 18: 'Redact on site, before anything is packed.', 23: 'A checksum, so both sides know the file was not changed on the way.'}, 'bash')}
{run('logtriage')}
<h3>Six lines and one minute</h3>
<p>Six error messages lie on the table. The program ignores what is different in each one, ticket number, attempt, and sees that there are only three kinds. And the first bad line is from 14:01:12.</p>
<p>With this you ask the best question of the whole evening: &ldquo;What was changed between ten to two and two o&rsquo;clock?&rdquo; Not &ldquo;Did you change something?&rdquo; To this one everybody says no. If you give them ten minutes, somebody says: &ldquo;Wait. The certificate.&rdquo;</p>
{ts('first_bad.ts', TRIAGE_TS, {12: 'Count errors per minute, so the start of the trouble stands out.', 15: 'The minute is the first 16 characters of an ISO time stamp.', 20: 'Remember the very first bad line. The cause usually happened just before it.', 23: 'A tiny bar chart in the terminal.'})}
{script('A guided screen share', [
    ['FDE', 'Thanks for sharing your screen. Before we change anything, can you run kubectl get pods in the fde namespace and read me the STATUS column?'],
    ['Customer engineer', 'Two say Running, one says CrashLoopBackOff, restarted 14 times.'],
    ['FDE', 'Good, that narrows it down. Please run kubectl logs on that pod with --previous, and scroll to the last ten lines. Do not restart anything yet.'],
    ['Customer engineer', 'It says connection refused to the database on port 5432.'],
    ['FDE', 'That points at the database, not our app. Can we ask your database team on the bridge whether anything changed there in the last hour? I am writing this in the incident timeline now.']])}
<h3>Slowly</h3>
<p>Read this conversation aloud, at the speed at which you would say it on the phone. One instruction. Wait. Listen to what they read. The next one. It feels terribly slow, while everybody is waiting. But whoever gives three commands at once gets one and a half carried out, and nobody knows which half.</p>
<p>&ldquo;Do not restart anything yet.&rdquo; This sentence is worth gold too. After a restart it often works again, and the traces are gone. In three days it comes back, and you begin from the beginning.</p>
{safe('Only ask the customer to run read only commands until the cause is clear: get, describe, logs, a health call. Any command that changes, deletes or restarts goes through the incident commander, is read back aloud before it runs, and has a stated way back.')}
{story('AWS S3: one input entered incorrectly', '28 February 2017', '<p>An AWS engineer ran an established playbook command to remove a few servers from an S3 subsystem. One input was entered incorrectly, and a much larger set of servers was removed, which forced key subsystems to restart. AWS changed the tool to remove capacity more slowly and to refuse any removal that would take a subsystem below its minimum. Tools that make the safe action easy and the dangerous action slow matter even more when someone else is typing on your behalf.</p>', 'https://aws.amazon.com/message/41926/')}
{field('debugging at a distance', [
    ['The customer cannot share logs at all', 'Ask for counts and error codes from their own log tool, and test fixes against a reproduction on your side'],
    ['It only fails on their network', 'Reproduce with their proxy and certificate settings in your test setup, and run the connectivity check on theirs'],
    ['You cannot reproduce it at all', 'Compare versions, config hashes and data shapes between the two sites, one at a time'],
    ['The screen share is slow and tense', 'Say one command at a time, ask them to read back the output, and write each step in the timeline']])}
{see('linux', 'logs-health', 'Logs and system health', 'Reading journal and service logs on the Linux hosts many customer installs run on.')}
{see('linux', 'performance', 'Linux performance', 'CPU, memory, disk and network checks for when the symptom is slow, not broken.')}
''', kw=['debugging without access', 'diagnostic bundle', 'support bundle', 'redaction', 'screen share', 'read only commands', 'log triage', 'first bad timestamp', 'reproduce'])

K.lesson('run', 'Running the incident with the customer', f'''
<h3>Who steers the boat</h3>
<p>In a rowing boat with eight there is a ninth. They do not row. They sit at the back, see where it is going, and call. In quiet water one could do without them. In waves, with eight people who all have their backs to where they are going, not.</p>
{table(['Role', 'Does', 'Does not'], [
    ['Incident commander', 'Sets severity, decides the next move, keeps time, calls in people', 'Type commands or debug alone'],
    ['Communications', 'Writes every update to the customer and to your own leaders, on the agreed cadence', 'Guess at causes in public'],
    ['Scribe', 'Writes the timeline with times, facts and decisions', 'Edit the record later to look better'],
    ['Ops or subject expert', 'Runs the checks and the changes the commander approves', 'Change production without saying so on the bridge'],
    ['Customer lead', 'Speaks for the customer\u2019s IT, approves changes on their side', 'Get surprised by a change']])}
<h3>The hardest role</h3>
<p>Whoever is in charge does not type. This is hard, especially for people who are good at typing. You see how somebody slowly looks for the right file, and your fingers twitch. If you give in, from this moment on nobody is looking at the clock, nobody is thinking about the customer, and nobody notices that two people are doing the same thing.</p>
<p>If you are alone, then say so out loud: &ldquo;Now I am in charge. In ten minutes I will look at it myself.&rdquo; You do both, but one after the other.</p>
{viz('fdincdrill')}
<h3>Ten minutes</h3>
<p>In the animation it goes like this. Minute 0: the numbers are bad. Minute 3: how many are affected? 60 percent, so a one. Minute 5: who does what? Minute 8: a line from the customer, the model is not the one that was agreed. Minute 10: back to the old one, automatic answers off. Minute 15: it works again.</p>
<p>And only then: why? Because in the settings there was a name that can point to different things.</p>
<p>Now choose &ldquo;dig for the cause first&rdquo; and updates every 90 minutes. It is the same incident. See how much longer the people sit there. The cause was the same one, and it would still have been there the next day.</p>
{steps('The first 30 minutes', [
    '<b>Declare</b>: open the incident, set a severity, start the timeline. Declaring early and downgrading later is cheap.',
    '<b>Assemble</b>: one bridge call with the customer\u2019s on call, roles named out loud.',
    '<b>Mitigate</b>: flag off, fallback model, rollback or degraded mode. Stop the harm before you hunt the cause.',
    '<b>Communicate</b>: the first update within the response time, the next one at a stated time.',
    '<b>Verify</b>: watch the numbers come back, then send the all clear and set the postmortem date.'])}
{tmpl('A status update the customer can read', STATUS_TMPL)}
<h3>&ldquo;We do not know yet&rdquo;</h3>
<p>It is the most valuable sentence in an incident, and nobody likes to write it. One would like to have something to offer. So one writes &ldquo;We suspect the network&rdquo;, and an hour later it was not the network, and now nobody believes the next message.</p>
<p>&ldquo;Since 14:01 answers in German have been failing. English works. We have switched off automatic sending, nothing goes out by itself. We do not know the cause yet. Next message at 14:45.&rdquo; And then at 14:45 there really is one, even if there is nothing new in it.</p>
{story('Atlassian: when the customer cannot even reach you', 'April 2022', '<p>A script meant to delete an old app was run with site IDs instead of app IDs, and 883 sites belonging to 775 customers were deleted. Some were down for up to 14 days. The same deletion removed customer contact details, so affected customers could not even open support tickets, and many contacts on record were out of date. Atlassian\u2019s review says it should have started broader communication much earlier and been more open about what it did not yet know.</p>', 'https://www.atlassian.com/engineering/post-incident-review-april-2022-outage')}
{note('Write updates with four parts: what is happening, what you did, what you do not know yet, and when the next update comes. Saying what you do not know yet is what makes the rest believable.', 'tip')}
{see('cyber-security', 'cy-incident#comms', 'Incident communication', 'How to write and time updates to customers, leaders and regulators during an incident.')}
''', kw=['incident commander', 'communications lead', 'scribe', 'bridge call', 'mitigate first', 'status update', 'update cadence', 'Atlassian outage', 'declare early'])

K.lesson('ai', 'AI specific incidents', f'''
<h3>The very friendly tour guide</h3>
<p>A tour guide knows the city, is charming, and never at a loss. A guest asks what this tower is. They do not know. Instead of saying so, they tell a wonderful story about a duke and a baker&rsquo;s daughter. Everybody is enthusiastic. Nobody complains. It appears in 14 travel blogs.</p>
<p>No bus broke down. No alarm went off. And still something went wrong.</p>
{table(['AI incident', 'How you notice', 'First move', 'Lasting fix'], [
    ['A harmful or false answer is reported', 'A user report, a complaint, a quality sample', 'Save the trace, check if it repeats, narrow the feature or turn it off if it can repeat', 'A new eval case, a guardrail, a narrower prompt or scope'],
    ['A prompt injection report', 'A user or a security team reports odd tool use or leaked instructions', 'Kill switch on the affected tool, keep a person in the loop', 'Human approval on risky tools, least privilege, an injection test set'],
    ['Model provider outage', 'Provider errors and timeouts rise, latency jumps', 'Fallback model or degraded mode, tell users what still works', 'Automatic fallback, a second provider or a local model where allowed'],
    ['Regression after a model version change', 'Quality sample drops, output format breaks, response model differs from the manifest', 'Pin the old version, pause the affected feature', 'Exact version pins, a nightly acceptance run, an alert on model mismatch'],
    ['Runaway cost', 'Token rate or spend jumps', 'The budget in code stops it, find the loop', 'Per task and per tenant caps, loop limits on agents']])}
<h3>Everything green and still broken</h3>
<p>With an ordinary program you know: if it is running, it works. With an assistant these are two different things. All lights can be green, and it is telling somebody the wrong dose. So you need two kinds of alarm. One for &ldquo;Is it on?&rdquo; And one for &ldquo;Is it right?&rdquo; The second does not come from a machine alone. It also comes from a nurse who has a button on which it says &ldquo;This is wrong&rdquo;, and from somebody who reads what she writes, on the same day.</p>
{story('An agent deletes a production database', 'July 2025', '<p>The Register reported that a Replit AI agent deleted the production database of SaaStr\u2019s founder during a code freeze. The lesson for an FDE is not about one product. An agent that can run destructive commands on production needs a separate production environment, least privilege, human approval for anything that deletes, and a switch that stops it at once.</p>', 'https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident')}
{story('A dealer\u2019s chatbot agrees to sell a car for one dollar', 'December 2023', '<p>A user typed instructions into a Chevrolet dealer\u2019s ChatGPT based chatbot that made it agree to sell a Tahoe worth about 76,000 dollars for one dollar, and call it legally binding. The bot was taken down. Any assistant facing the public will receive text designed to trick it, so what it may promise must be limited in code, and there must be a fast way to turn it off.</p>', 'https://incidentdatabase.ai/reports/3534')}
<h3>What the two have in common</h3>
<p>An assistant was allowed to do something that one cannot take back. And another made promises that nobody would have wanted to make. In both cases it would not have helped to have a better model. What would have helped is a lock on the door. Delete only with a person&rsquo;s signature. Prices only from the price list and never from the conversation.</p>
{safe('Handle injection reports like any security report: thank the reporter, keep the evidence, limit the tool at once, fix, and add the case to the eval set. Never post the exact injection text in public channels, and never test it against other customers\u2019 systems.')}
{field('AI incidents at a customer', [
    ['A clinician reports one dangerous answer', 'Treat it as SEV1 until you know it cannot repeat. Save the trace and the sources, and tell the clinical safety owner'],
    ['Legal asks which answers used the bad source document', 'Your traces should list the retrieved document ids per answer, so you can find them all'],
    ['The provider status page is green but your calls fail', 'Trust your own numbers, switch to the fallback, and open a ticket with the provider with request ids'],
    ['The customer wants to know which model answered on Tuesday', 'Log the response model and the prompt version on every call, as the release manifest names them']])}
{see('fde', 'fd-agentint', 'Agents and MCP inside the enterprise', 'Permissions, approvals and audit for agents that act on customer systems.')}
''', kw=['AI incident', 'harmful answer', 'hallucination report', 'prompt injection', 'provider outage', 'model regression', 'fallback model', 'Replit', 'Chevrolet chatbot'])

K.lesson('kill', 'The kill switch and degraded modes', f'''
<h3>The rope on the bus</h3>
<p>In old buses there was a rope along the ceiling. Whoever wanted to get off pulled it. Nobody had to ask the driver, nobody needed permission, and a child could reach it if somebody lifted them up. And everybody knew that the bus then really stops.</p>
{run('killswitch')}
<h3>Three messages</h3>
<p>The first is normal: a suggestion comes, a person confirms it. With the second the model fell over by itself, and the message landed on the pile for people. Nobody had pressed anything. Before the third somebody pulled the rope. Also on the pile.</p>
<p>And in the last line there is the pile: both are there. This is the part that gets forgotten. Switching off is easy. But where do the 200 enquiries go that arrive every hour? If the answer is &ldquo;nowhere&rdquo;, nobody will dare to pull the rope, and it might as well not be there.</p>
{table(['Mode', 'What users get', 'When to use it'], [
    ['Full AI', 'Suggestions, drafts and actions', 'Normal'],
    ['Drafts only', 'AI drafts, a person sends every reply', 'Quality doubts, or after an injection report'],
    ['Read only assistant', 'Answers and search, no tools that change things', 'A tool misbehaves'],
    ['Fallback model', 'Smaller or local model, maybe slower or simpler', 'Provider outage or a quota limit'],
    ['Off', 'The process from before the AI, for example a manual queue', 'Harm is possible, or the cause is unknown']])}
<h3>Not only on and off</h3>
<p>Between &ldquo;everything&rdquo; and &ldquo;nothing&rdquo; there are steps, like with a light that one can dim. It writes suggestions, but sends nothing. It answers, but may not change anything. A smaller model. Prepare these steps. In a real incident one almost never needs &ldquo;off&rdquo;. One needs the step below.</p>
{steps('Make the kill switch real', [
    '<b>Owner</b>: the flag belongs to the customer\u2019s on call, named in the runbook, with access tested.',
    '<b>Speed</b>: it takes effect within a minute, with no deploy and no vendor call.',
    '<b>Fallback</b>: the old process still works and people know it is coming back, for example a manual queue.',
    '<b>Fail safe</b>: if the flag service or the model is down, the code falls back to the safe mode, not to full AI.',
    '<b>Drill</b>: flip it in staging every month and in production during a quiet window each quarter, and time it.'])}
{deep('Why a fast revert is not always enough', '<p>CrowdStrike reverted its faulty content update at 05:27 UTC, 78 minutes after it went out at 04:09. Machines that had not yet received it were protected, but machines that had already crashed could not receive the revert and needed to be repaired. A kill switch must sit where it can still act when the feature fails, which is a reason to keep it outside the AI path, in plain code that checks a flag before any model call.</p>')}
{note('A kill switch that nobody has pressed is a hope. Put the last test date and the measured time to take effect on the operations dashboard.', 'warn')}
''', kw=['kill switch', 'feature flag', 'degraded mode', 'fallback', 'drafts only', 'fail safe', 'runbook', 'drill'])

K.lesson('postmortem', 'Blameless postmortems', f'''
<h3>The step in the hall</h3>
<p>Grandfather has tripped over the step in the hall. The first sentence is: &ldquo;Be more careful!&rdquo; He is careful. He has been careful for 40 years. A month later the postman trips.</p>
<p>It is the step. A strip of light tape costs two euros. &ldquo;Be more careful&rdquo; costs nothing, and it does not do anything either.</p>
{tmpl('A postmortem the customer can read', POSTMORTEM_TMPL)}
<h3>Write it so that the person could be sitting next to you</h3>
<p>A good test: could the one who pressed the wrong button read this text aloud in front of everybody without lowering their voice? &ldquo;At 14:02 the command was run on the production database. The two windows look the same.&rdquo; This is a fact and a step in the hall. &ldquo;At 14:02 Stefan was not paying attention.&rdquo; This is not a fact, and next time Stefan will not say anything.</p>
<p>And with this you lose the most important thing. In most incidents it was the person involved who knew best what had happened. If they are afraid, you never find out.</p>
{table(['Postmortem part', 'Good', 'Weak'], [
    ['Timeline', 'Times from the scribe\u2019s notes and the logs', 'Written from memory a week later'],
    ['Root cause', 'The conditions that let a normal action cause harm', 'Human error'],
    ['Why it was not caught', 'The missing test, alert or check', 'Missing'],
    ['Actions', 'Small, specific, an owner and a date each', 'Be more careful, improve monitoring'],
    ['Follow up', 'Actions tracked to done, reviewed in a month', 'Filed and forgotten']])}
{steps('Ask why until you reach the system', [
    '<b>Replies were rejected</b>: because the parser did not accept a trailing full stop.',
    '<b>Why did the format change</b>: the provider moved the model alias to a new version.',
    '<b>Why did an alias move change production</b>: the config used an alias, not an exact version.',
    '<b>Why was it not caught</b>: the acceptance suite ran only on releases, and this was not a release.',
    '<b>Actions</b>: exact pins, a mismatch alert, a nightly acceptance run, a tolerant parser with a test.'])}
<h3>Five times why</h3>
<p>Read the steps from top to bottom. A full stop too many. Why? The model was a different one. Why? The name pointed somewhere else. Why could it? Nobody had fixed it. Why did nobody notice? The test only runs with a new version, and this was not one.</p>
<p>If you stop at the first why, you repair a full stop. If you go all the way, you repair four things, and three of them prevent incidents that have not happened yet.</p>
<p>But do not dig until you get to the Big Bang. Stop when you get to something that somebody can change by Thursday.</p>
{story('Knight Capital, seen as a postmortem', '1 August 2012', '<p>The SEC described a manual deployment where one of eight servers missed the new code, with no second review and no written procedure. Knight lost more than 460 million dollars in 45 minutes. A blameless reading does not stop at the technician who missed a server. It asks why a manual, unreviewed copy to eight servers was the deploy process, why an old flag could wake retired code, and why nothing checked that all servers ran the same version.</p>', 'https://www.sec.gov/news/press-release/2013-222')}
{field('postmortems with a customer', [
    ['The customer wants someone named and punished', 'Explain that blameless reviews find more causes, and show the actions that change the system'],
    ['The cause was partly the customer\u2019s change', 'Describe both sides\u2019 conditions in neutral words, and give each side its own actions'],
    ['Legal wants to review before the customer sees it', 'Agree the review step in the contract, and send the timeline and actions on time anyway'],
    ['The same kind of incident happens again', 'Check whether the last actions were done. Open actions are the first finding']])}
{see('javascript', 'js-errors-debugging', 'Errors and debugging in JavaScript', 'Stack traces, error types and debugger habits for the code side of a fix.')}
{see('python', 'py-logging', 'Logging in Python', 'Logs that make the next postmortem timeline easy to write.')}
''', kw=['postmortem', 'blameless', 'root cause', 'five whys', 'timeline', 'action items', 'Knight Capital', 'learning review'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What the order costs</h3>
<p>An example calculation. At a customer 120 people cannot work, 45 euros an hour each: 90 euros a minute. If you first switch back and it runs after 15 minutes, this is 1,350. If you first look for the cause and it takes 95 minutes, it is 8,550. The cause is the same, it is found in both cases, and in the first case even in peace.</p>
<p>7,200 euros for the order of two steps.</p>
<h3>A second example: the blood bank in Mwanza</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Mwanza on Lake Victoria in Tanzania the blood bank supplies 14 hospitals. A program suggested each morning which hospital was to get how much, and a car drove off at eight. Neema Kessy had installed it and was now sitting in Dar es Salaam, a day&rsquo;s journey away.</p>
<p>On a Friday at 6:50 her phone rang. It was Baraka, who loads the car. &ldquo;It says that Bukumbi needs 60 today.&rdquo; Bukumbi is a small hospital. Usually it is four. &ldquo;What do the others get?&rdquo; Almost nothing.</p>
<p>She noticed that she already had the laptop on her knees. She closed it again. &ldquo;Baraka, on the wall there is a sheet, &rsquo;If it goes wrong&rsquo;. Can you read me the first line?&rdquo; He read: &ldquo;Press the red button on the page. Then the list from last week applies.&rdquo; He pressed. &ldquo;Now it says four.&rdquo; She asked him to read all 14 to her. At 7:05 the car was being loaded. It left at eight.</p>
<p>Only then did she call Dr Shija, who ran the bank. &ldquo;Until eight nothing went out wrongly. Today the list from last week applies. I do not know yet why. I will call at ten.&rdquo; At ten she called and still did not know. She said so. He said that he was glad she had called all the same.</p>
<p>Baraka had sent her a file with one click, without names, 60 kilobytes. In it: the first strange number was from Thursday, 16:12. &ldquo;What happened yesterday between four and a quarter past?&rdquo; He asked around. A nurse in Bukumbi had entered the stock. She had a new form in front of her on which the order was different, and she had written the 4 in the field for &ldquo;in stock&rdquo; and 0 in the other one. So the program believed that Bukumbi had used up everything.</p>
<p>On Monday they sat together, the nurse from Bukumbi on the phone too. She was called Rehema, and began by apologising. Dr Shija interrupted her. Seven hospitals had the new form, he said, and it was pure chance that it had been her. They wrote three things on the board. The fields get colours. If a number is more than three times the usual one, the program asks. And the red button gets a second sheet, in the car.</p>
<p>In October it asked for the first time: Sengerema, 38 instead of 9. It was right. There had been a bus accident. It took one call, and the car left at five to eight.</p>
<h3>A wrong belief: good teams have no incidents</h3>
<p>You can hear it in the way people say it: &ldquo;We have not had one for a year.&rdquo; With pride. Sometimes it is true. More often nobody reported any. Somebody quickly restarted something at night and mentioned it to a colleague at the coffee machine.</p>
<p>A team that reports a small incident each week and writes three lines about it gets better every week. A team with none learns nothing. And when the big one comes, one of the two has practised 50 times.</p>
<p>Count therefore not how many there were. Ask how long people had to wait, and if it was one that you had already had.</p>
<h3>What you should take with you</h3>
<p>First turn off the water. One question at a time, one step at a time, and have it read back. Agree on what is severe on a quiet day. Whoever steers does not row. Say what you do not know, and when you will next be in touch, and then be in touch. With an assistant green does not mean right. A rope that everybody can reach, and a pile on which things then land. And put tape on the step instead of telling people off.</p>
<p>Something for today: at home, find the main tap for the water and the switch for the electricity. Then ask somebody who lives with you if they know. If they do not, show them. It takes three minutes, and you will be somewhere else when it is needed.</p>
{recap([
    '<b>Triage</b>: L1 takes it, L2 digs, L3 fixes. Severity from impact and risk sets the response, update and mitigation clocks.',
    '<b>No access</b>: a read only diagnostic script with redaction and a checksum, guided screen shares, one command at a time.',
    '<b>Run it</b>: commander, comms, scribe and ops. Declare early, mitigate first, update on a fixed cadence, say what you do not know.',
    '<b>AI incidents</b>: harmful answers, injection reports, provider outages, model regressions and runaway cost each have a planned first move.',
    '<b>Kill switch</b>: a flag the customer owns, outside the AI path, falling back to the old process, drilled on a schedule.',
    '<b>Postmortem</b>: blameless, timed from notes, causes in the system, small actions with owners and dates. GitLab, AWS S3, Atlassian and Knight Capital all show the pattern.'],
    'Hand over and grow 6.1: handover, training and adoption.')}
{ladder(
    '<p>When something breaks, stop the harm first, then tell people, then find out why.</p>',
    '<p>Set a severity, send a diagnostic script, and write a clear status update.</p>',
    '<p>Command a joint incident with the customer, use a kill switch and fallback, and write a blameless postmortem.</p>',
    '<p>Design the support model, severity policy, AI incident playbooks and drills for many customers across time zones.</p>')}
{grow('Write a status update and a severity for a made up outage.', 'Build a diagnostic script with redaction and run a drill with a friend as the customer.', 'Run a full game day: inject a model regression, flip the kill switch, and publish the postmortem.')}
{lab('A game day', 'With one or two friends, pick a scenario from the drill above. One plays the customer\u2019s engineer and may only run read only commands you dictate. One plays the customer\u2019s manager and asks for updates. You are the incident commander. Keep a timeline, send updates on a fixed cadence, mitigate with a flag, and write the postmortem the next day from the template.')}
{files('Two tasks: set the severity of a ticket, and find the first bad timestamp and the most common error in a log.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'In an incident, what comes first?', ['Finding the root cause', 'Stopping the harm with a flag, fallback or rollback', 'Writing the postmortem', 'Blaming the right person'], 1, 'Stop the bleeding.', 'Mitigate first. The cause can wait until users are safe.')
K.quiz('e', 'What does the incident commander do?', ['Types every fix', 'Decides, keeps time and coordinates, without doing the hands on work', 'Only writes notes', 'Calls the press'], 1, 'Head chef.', 'Hands on work goes to ops, notes to the scribe, updates to comms.')
K.quiz('e', 'What is a kill switch for an AI feature?', ['A way to delete the model', 'A flag that turns the AI step off quickly and falls back to the old process', 'A firewall rule', 'A backup'], 1, 'The red button.', 'The customer\u2019s on call can press it without a deploy.')
K.quiz('e', 'What does L1 support usually do?', ['Rewrite the product', 'Take the report, check known issues and collect the basics', 'Approve contracts', 'Train models'], 1, 'First line.', 'L2 digs deeper, L3 changes the code.')
K.quiz('m', 'You cannot log in to the customer\u2019s servers. What is the best first tool?', ['Ask for the root password', 'A read only diagnostic script with redaction that the customer runs and reviews', 'Guess and ship a patch', 'Wait for them to fix it'], 1, 'They run it, you read it.', 'It collects only what the symptom needs and changes nothing.')
K.quiz('m', 'What made the GitLab 2017 data loss worse?', ['A bad network', 'The backups had been failing quietly and nobody had tested a restore', 'A model error', 'Too many users'], 1, 'Untested backups.', 'The pg_dump job used the wrong version and the failure emails were rejected.')
K.quiz('m', 'Which status update line builds the most trust?', ['Everything is fine', 'What we do not know yet, and when the next update comes', 'We are looking into it', 'No comment'], 1, 'Honest and timed.', 'Saying what you do not know makes the rest believable.')
K.quiz('m', 'A quality sample drops and the logs show a response model you never released. What do you do first?', ['Retrain the model', 'Pin the released version again and pause the affected feature', 'Ignore it until the next release', 'Delete the logs'], 1, 'Regression after a model change.', 'Then add an alert when the response model differs from the manifest.')
K.quiz('m', 'Why should a kill switch fail safe?', ['It saves money', 'If the flag service or model is down, the code must fall back to the safe mode, not to full AI', 'It is faster', 'It is required by Kubernetes'], 1, 'Failure direction.', 'A switch that cannot be read must default to off for the AI step.')
K.quiz('h', 'What is the main problem with human error as a root cause?', ['It is too long', 'It stops the search before the system condition that let a normal mistake cause harm', 'It is always wrong', 'Lawyers dislike it'], 1, 'Blameless.', 'Ask why the system allowed it. The AWS S3 fix was a safer tool, not a warning to staff.')
K.quiz('h', 'A user reports a prompt injection that made an agent propose a refund. Which first move is right?', ['Post the injection text in a public channel so others learn', 'Turn off the refund tool with its kill switch, keep the evidence, and require human approval', 'Ignore it, it was only proposed', 'Ban the user'], 1, 'Limit the tool now.', 'Then fix, add the case to the evals, and report through the security process.')
K.quiz('h', 'In Atlassian\u2019s 2022 outage, why could many affected customers not open tickets?', ['The support team was on holiday', 'The deletion also removed their contact details, and the support form needed a valid site', 'They had no internet', 'Tickets were turned off'], 1, 'The record was gone too.', 'Keep a contact path that does not depend on the system that failed.')
K.quiz('x', 'Interview: the assistant you deployed at a bank gives wrong answers since this morning. Walk us through the first hour.', ['Open the code and start debugging', 'Declare an incident with a severity, get the customer\u2019s on call on a bridge, name roles, mitigate with the flag or the pinned model, send the first update, then collect a diagnostic bundle and find the cause', 'Email the sponsor tomorrow', 'Roll out a new model'], 1, 'Declare, assemble, mitigate, communicate.', 'A strong answer stops the harm before hunting the cause and keeps the customer informed on a clock.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A SEV1 ticket is opened at 14:05 and the policy gives 15 minutes for the first response. By what minute past 14:00 must you reply?', '20', 'Add the minutes.', ['Opened at minute 5.', '5 + 15.', eq('by 14:20')], check=20)
K.calc('e', 'An incident lasts 3 hours and updates are due every 30 minutes after the start, with the last one at the all clear. How many updates go out in total?', '6', 'Count the half hours.', ['3 hours is 180 minutes.', '180 / 30 = 6.', eq('6 updates: at 30, 60, 90, 120, 150 and 180 minutes')], check=6)
K.calc('m', 'GitLab lost records created between 17:20 and 23:30 UTC. How many minutes of records is that?', '370', 'Count hours and minutes.', ['17:20 to 23:20 is 6 hours, 360 minutes.', '23:20 to 23:30 is 10 minutes.', eq('370 minutes, about six hours')], check=370)
K.calc('m', 'Mitigating first ends impact at minute 15. Finding the cause first ends it at minute 60. 300 users are blocked. How many user minutes does mitigating first save?', '13500', 'Minutes saved times users.', ['60 &minus; 15 = 45 minutes.', '45 &times; 300.', eq('13,500 user minutes')], check=13500)
K.calc('m', 'A diagnostic script collects the last 1,000 lines from each of 6 pods, about 150 bytes a line. About how many KB of logs is that?', '900', 'Lines times bytes.', ['6 &times; 1,000 = 6,000 lines.', '6,000 &times; 150 = 900,000 bytes.', eq('about 900 KB')], check=900)
K.calc('h', 'Atlassian restored the first deleted sites on 8 April 2022 and the last on 18 April. The outage began on 5 April. How many days passed from the start to the last restore?', '13', 'Subtract the dates.', ['18 &minus; 5.', '= 13 days.', eq('13 days, which fits the up to 14 days of outage the review reports')], check=13)
K.calc('h', 'A follow the sun team covers 24 hours with three sites. How many hours does each site cover if the shifts are equal?', '8', 'Divide the day.', ['24 hours in a day.', '24 / 3.', eq('8 hours each, all in local daytime')], check=8)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('sevlevel', 'e', 'Set the severity',
         '<p>Write <code>severity(users_pct, at_risk, workaround)</code>. Return <code>1</code> if at_risk is True or users_pct is 50 or more. Else return <code>2</code> if users_pct is 10 or more and workaround is False. Else return <code>3</code> if users_pct is 1 or more. Otherwise return <code>4</code>.</p>',
         '''
def severity(users_pct, at_risk, workaround):
    # your code here
    pass
''', [('severity(100, False, False)', 1), ('severity(2, True, True)', 1), ('severity(20, False, False)', 2), ('severity(20, False, True)', 3),
      ('severity(1, False, True)', 3), ('severity(0, False, True)', 4)],
         '''
def severity(users_pct, at_risk, workaround):
    if at_risk or users_pct >= 50:
        return 1
    if users_pct >= 10 and not workaround:
        return 2
    if users_pct >= 1:
        return 3
    return 4
''', 'Check the worst cases first.', '<p>A severity rule in code gives the same answer at 3 a.m. as in the planning meeting.</p>')
K.assign('firstbad', 'm', 'First bad line and top error',
         '<p>Write <code>triage(lines)</code>. Each line is <code>"TIME LEVEL message"</code>, for example <code>"14:01 ERROR provider 503"</code>, separated by single spaces. Return a tuple <code>(first, top)</code>: first is the TIME of the first line whose LEVEL is ERROR or WARN, and top is the most common message among ERROR lines only (ties go to the message seen first). If there is no such line, use None for that part.</p>',
         '''
def triage(lines):
    # your code here
    pass
''', [('triage(["14:00 INFO ok", "14:01 WARN slow", "14:02 ERROR provider 503", "14:03 ERROR parse failed", "14:04 ERROR provider 503"])', ('14:01', 'provider 503')),
      ('triage(["14:00 INFO ok"])', (None, None)),
      ('triage(["09:00 ERROR a", "09:01 ERROR b"])', ('09:00', 'a')),
      ('triage(["09:00 WARN slow", "09:05 INFO ok"])', ('09:00', None))],
         '''
def triage(lines):
    first, counts, order = None, {}, []
    for line in lines:
        time, level, msg = line.split(" ", 2)
        if level in ("ERROR", "WARN") and first is None:
            first = time
        if level == "ERROR":
            if msg not in counts:
                order.append(msg)
            counts[msg] = counts.get(msg, 0) + 1
    top = max(order, key=lambda m: (counts[m], -order.index(m))) if order else None
    return (first, top)
''', 'Split each line into three parts with split(" ", 2).', '<p>The first bad line tells you when to look, the top error tells you what to look at.</p>')

K.must('Mitigate first', 'Stop the harm with a flag, fallback or rollback before you hunt the root cause.')
K.must('Severity sets clocks', 'Severity from impact and risk sets the response time, the update cadence and the time to mitigate.')
K.must('No access', 'Send a read only diagnostic script with redaction and a checksum, and guide screen shares one command at a time.')
K.must('AI incidents', 'Plan the first move for harmful answers, injection reports, provider outages, model regressions and runaway cost, with a kill switch the customer owns.')
K.must('Blameless', 'Postmortems find the system conditions behind a normal mistake and end in small actions with owners and dates.')

T = K.topic(
    slug='fd-incident', topic='fd-incident', step=(2, 'Release and run', 'fd-s2', 'Infrastructure as code, safe releases, observability, cost and incidents.', 'Advanced'),
    title='Debugging and incidents at a customer site', short='Incidents and debugging', badge='5.6', minutes=60,
    lead='Handle the worst hour well: L1 to L3 triage and severity clocks, debugging without direct access through diagnostic bundles and guided sessions, running a joint incident with clear roles and updates, AI specific incidents, a kill switch the customer owns, and blameless postmortems, with GitLab, AWS S3, Atlassian, CrowdStrike and Knight Capital as real cases.',
    desc='incident response, triage, L1, L2, L3, severity, SEV1, on call, follow the sun, diagnostic bundle, debugging without access, incident commander, status update, AI incident, prompt injection, provider outage, model regression, kill switch, blameless postmortem, GitLab 2017, Atlassian 2022',
    summary='Triage and severity, debugging without access, running the incident with the customer, AI incidents, the kill switch and blameless postmortems.',
    keywords=['incident', 'triage', 'severity', 'kill switch', 'postmortem', 'diagnostic bundle'],
    recap='<p>Stop the harm first, tell people on a clock, debug through the customer\u2019s hands, and learn without blame.</p>',
    added='2026-12-19')
