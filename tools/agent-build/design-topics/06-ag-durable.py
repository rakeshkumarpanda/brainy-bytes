# Agent design 2.3: durable execution. Checked against Temporal's documentation (workflows are deterministic code whose
# progress is recorded in an event history and replayed after a crash, activities hold the side effects and are
# retried by a RetryPolicy with initial_interval, backoff_coefficient and maximum_attempts, start_to_close_timeout, the
# local dev server temporal server start-dev on port 7233), the Python SDK temporalio 1.37.0 (the listing was imported
# and its workflow definition validated with the SDK while writing, the test server could not be downloaded in this
# sandbox), Stripe's Idempotency-Key header for safe payment retries, the saga pattern (Garcia-Molina and Salem, 1987),
# AWS guidance on exponential backoff with jitter, and LangGraph persistence with checkpointers.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, setup, lab

chapter('ag-durable')
K = Kit()

K.code('replay', r'''
# Durable execution by hand: record each finished step, and after a crash replay the record instead of redoing work.
history = {}                                   # survives crashes, for example a database table
side_effects = []                              # what really happened in the world

def step(name, fn):
    if name in history:
        return history[name]                   # replay: return the saved result, do nothing again
    result = fn()
    side_effects.append(name)
    history[name] = result
    return result

def trip(crash_after=None):
    done = []
    for name, fn in [("train", lambda: "PNR 4521"), ("hotel", lambda: "Room 12"), ("charge", lambda: "paid 18,500"), ("email", lambda: "sent")]:
        done.append(step(name, fn))
        if name == crash_after:
            raise RuntimeError("worker crashed after " + name)
    return done

try:
    trip(crash_after="charge")
except RuntimeError as e:
    print(e)
print("result after restart:", trip())
print("real side effects:", side_effects)
''')

K.code('backoff', r'''
# Retries with exponential backoff and jitter: wait longer after each failure, with a little randomness.
import random

random.seed(7)
def delays(base, factor, cap, attempts):
    out = []
    for n in range(attempts):
        d = min(cap, base * factor ** n)
        out.append(round(random.uniform(0, d), 2))   # "full jitter": spread retries so they do not all hit at once
    return out

print("no jitter: ", [min(30, 1 * 2 ** n) for n in range(6)])
print("with jitter:", delays(1, 2, 30, 6))
''')

TEMPORAL = '''import asyncio
from datetime import timedelta
from temporalio import activity, workflow
from temporalio.common import RetryPolicy
from temporalio.client import Client
from temporalio.worker import Worker

@activity.defn
async def book_train(order_id: str) -> str:
    return f"PNR-{order_id}"

@activity.defn
async def charge_card(order_id: str) -> str:
    # pass an idempotency key to the payment API so a retry never charges twice
    return f"charged with key charge-{order_id}"

@workflow.defn
class TripWorkflow:
    @workflow.run
    async def run(self, order_id: str) -> str:
        retry = RetryPolicy(maximum_attempts=5, initial_interval=timedelta(seconds=1), backoff_coefficient=2.0)
        pnr = await workflow.execute_activity(book_train, order_id, start_to_close_timeout=timedelta(seconds=30), retry_policy=retry)
        paid = await workflow.execute_activity(charge_card, order_id, start_to_close_timeout=timedelta(seconds=30), retry_policy=retry)
        return f"{pnr}, {paid}"

async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="trips", workflows=[TripWorkflow], activities=[book_train, charge_card]):
        print(await client.execute_workflow(TripWorkflow.run, "4521", id="trip-4521", task_queue="trips"))

if __name__ == "__main__":
    asyncio.run(main())'''

TS_SAGA = r'''
// A saga: run steps in order, and if one fails for good, run the compensating steps in reverse.
type Step = { name: string; run: () => boolean; undo: () => string };

function saga(steps: Step[]): string[] {
  const log: string[] = [];
  const done: Step[] = [];
  for (const s of steps) {
    if (s.run()) { log.push(`done ${s.name}`); done.push(s); continue; }
    log.push(`FAILED ${s.name}`);
    for (const d of done.reverse()) log.push(d.undo());
    return log;
  }
  return log;
}

const hotelFull = true;
console.log(saga([
  { name: "book train", run: () => true, undo: () => "undo: cancel train, refund 750" },
  { name: "book hotel", run: () => !hotelFull, undo: () => "undo: cancel hotel" },
  { name: "charge card", run: () => true, undo: () => "undo: refund card" },
]).join("\n"));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Agents that survive a crash', f'''
<h3>The parcel and the broken lorry</h3>
<p>A parcel is on its way from Pune to Oslo. It passes through eight halls. In each one somebody scans it. Between the fourth and the fifth the lorry breaks down.</p>
<p>What happens now? Another lorry comes, takes the parcels, and drives on to hall 5. Nobody drives back to Pune. Nobody calls the sender: &ldquo;We had a breakdown, please bring us the parcel again.&rdquo; And certainly nobody sends off a second one. The scan in hall 4 says how far it had got. That is all that is needed.</p>
<p>Imagine the same thing without scans. Somebody finds the parcel at the side of the road and does not know where it was, whether it has been paid for and whether perhaps it has already been delivered and is on its way back.</p>
<h3>Agents run for a long time</h3>
<p>A simple question is answered in two seconds. During this time hardly anything happens. But agents run for minutes, hours, sometimes days. They wait for an approval. They call slow services. And during this time everything happens that can happen to computers: a restart, a new version, a cable, a power cut. It is not a question of whether but of when.</p>
<p>If an agent has its progress only in its head, it is gone. It has to start again from the beginning. This is annoying. But it becomes really bad when some of the steps were done in the real world. The train has been booked. The card has been charged. If it begins again from the beginning, it books again.</p>
<p>The solution is the scan. Every finished step is written down, in a place that survives the crash. This is called durable execution.</p>
{wwh('Running long workflows so progress is saved after every step and survives crashes and restarts.',
     'Agents call real services. Redoing finished steps after a crash can double book, double charge or double email.',
     'Record each step’s result, replay the record after a crash, retry failures with backoff, make side effects idempotent, and undo with compensations when going forward is impossible.')}
{scene('the courier’s tracking slip', '<p>A courier parcel passes through many hubs. Each hub scans it, so if a truck breaks down, the next truck knows exactly where the parcel is and carries on. Nobody sends a second parcel because the first one’s truck broke. Durable execution gives every agent step that scan.</p>')}
{viz('agdurable')}
<h3>Let it crash</h3>
<p>In the animation an agent for travel does four things: train, hotel, card, tickets. After step 3 the computer crashes. This is the worst moment, because the money has already gone.</p>
<p>First play it with saved steps. A new computer takes over, reads the history, sees &ldquo;1, 2 and 3 are done&rdquo;, and sends the tickets. One charge.</p>
<p>Now take the second suggestion, nothing saved and no key. It begins at the front. A second train, a second hotel, a second charge. Nobody has made a mistake in the ordinary sense. Every single line of the program was right.</p>
<p>With the third nothing is saved, but the payment has a key. It does everything again, but the bank says, &ldquo;I know this one.&rdquo; So the key saves you from the worst without the history. With both together you are on the safe side.</p>
<p>Then drag the crash through all the positions, from 0 to 3, and each time ask yourself before you press Play: how many charges will there be?</p>
<h3>Why long runs nearly always break somewhere</h3>
<p>It is worth doing this sum once, since it surprises nearly everybody. Suppose that each step of an agent succeeds in 99 of 100 cases. This is good. With one step it is 99 per cent. And with 20 in a row?</p>
<p>0.99 × 0.99 × ... twenty times = 0.82</p>
<p>So in nearly every fifth run something fails somewhere, although each individual step is so reliable. With 100 steps it is 0.37. Then failing is the normal case.</p>
<p>Now give each step a second attempt. A step then only fails if both go wrong, 0.01 × 0.01 = 0.0001. It succeeds with 0.9999, and twenty in a row:</p>
<p>0.9999 × ... twenty times = 0.998</p>
<p>From 82 to 99.8 per cent, by one single rule: if it did not work, try it again once. But this only applies if the attempt can be repeated without harm, and if one remembers which steps have already succeeded. Without the scan every new attempt would begin in Pune again, and you would be back at 0.82.</p>
''', kw=['durable execution', 'crash', 'restart', 'long running', 'exactly once'])

K.lesson('replay', 'Recording and replaying steps', f'''
<h3>The checklist of the pilot</h3>
<p>Before take-off a pilot goes through a checklist. She is interrupted at point 9, the control tower is calling. Afterwards she does not ask herself, &ldquo;Where was I?&rdquo; She takes the list, goes through it from the top, sees tick, tick, tick, and at the first point without a tick she carries on.</p>
<p>This is exactly how replay works, and it is simpler than you would think. After a crash the entire program is started again from the beginning. But before each step it looks in the record: &ldquo;Is there already a tick here?&rdquo; If so, it takes the saved result and does nothing. If not, it does the step and then makes the tick.</p>
{run('replay')}
<h3>Counting the traces</h3>
<p>&ldquo;worker crashed after charge&rdquo;. Then the restart, and the result has all four parts: the number of the train, the room, &ldquo;paid 18,500&rdquo;, &ldquo;sent&rdquo;. The most important line is the last: &ldquo;real side effects: [&rsquo;train&rsquo;, &rsquo;hotel&rsquo;, &rsquo;charge&rsquo;, &rsquo;email&rsquo;]&rdquo;. Each occurs once. The program ran twice, the world noticed nothing of it.</p>
<p>You may wonder why one starts from the beginning and does not simply jump to line 40. Because the variables would be missing then. In line 40 the room number is needed, and it came about in line 12. By walking through it from the top, all the values are collected again, only that they come from the record and no longer from the world.</p>
<h3>Two rules that follow from this</h3>
<p>First: between the steps the program has to do the same thing each time. If it says there, &ldquo;If it is before noon, take the train, otherwise the bus,&rdquo; then at the second run it may turn off in a different direction, and the ticks no longer fit. The clock, chance, everything that comes from outside has to be a step of its own, whose result is recorded. This also applies to the model. It answers a little differently each time. So a call to the model is a step, and its answer is written down.</p>
<p>Second: there is a tiny gap. The step is done, and before the tick is made, the power goes off. The card has been charged, but there is no tick. No system in the world can close this gap completely. This is why the idempotency key is needed in addition. The two are like belt and braces.</p>
{note('Replay only works if the workflow code makes the same decisions each time. Keep randomness, the clock and network calls inside recorded steps, never in the workflow logic itself.', 'warn')}
<h3>Where the key comes from</h3>
<p>The idempotency key has to be the same with the second attempt, and different with a new wish. This is more difficult than it sounds. Look at three suggestions.</p>
<p>A random number that is made anew with each call. With the second attempt it is a different one. The bank says, &ldquo;I do not know this one,&rdquo; and charges again. Useless.</p>
<p>The number of the customer. With the second attempt it is the same, very good. But if the same customer books another journey tomorrow, the bank says, &ldquo;I have already done that,&rdquo; and does not charge. Too coarse.</p>
<p>The number of the run together with the name of the step: &ldquo;trip-7731-charge&rdquo;. With a restart it is the same, since it is still run 7731. With tomorrow&rsquo;s journey it is 7802. This one is right.</p>
<p>So the key describes the intention and not the attempt. &ldquo;The payment for this one journey.&rdquo; The bags of medicine from the example below work in the same way: there is one bag for step 3 of this night, for this man. Not one per attempt, and not one for all the nights.</p>
<p>And decide on it before you begin and write it down before the first attempt. If it is only made at the moment of paying and the computer crashes immediately after that, nobody knows any more what it was.</p>
''', kw=['event history', 'replay', 'record', 'deterministic', 'side effects'])

K.lesson('retry', 'Retries, backoff and idempotency', f'''
<h3>Ring, wait, ring</h3>
<p>You already know this subject from the chapter on the tool loop. Here it comes once more, since with long-running agents it gets a different weight. Somebody who is on the road for two seconds rarely has a flat tyre. Somebody who is on the road for a week has a tool kit with them.</p>
{run('backoff')}
<h3>Two rows of numbers</h3>
<p>The first row shows the waiting times without chance: 1, 2, 4, 8, 16, 30. They double, and at 30 there is a ceiling, otherwise after ten attempts you would be waiting for a quarter of an hour.</p>
<p>The second row is with chance: 0.32, 0.3, 2.6, 0.58, 8.57, 10.97. It looks untidy, and this is what it is meant to be. Add up both. Without chance it is 61 seconds, with it 23. That is not the point, though. The point is that a thousand agents that were all thrown out at the same moment do not come back at the same moment.</p>
{table(['Failure', 'Retry?', 'How'], [
    ['Timeout or 503 busy', 'Yes', 'Backoff with jitter, capped attempts'],
    ['429 rate limited', 'Yes', 'Wait at least as long as the server says'],
    ['400 bad input', 'No', 'Fix the input. Retrying sends the same mistake.'],
    ['Payment or email', 'Only with an idempotency key', 'Same key on every attempt'],
    ['Failed for good after retries', 'No', 'Compensate or ask a person']])}
<h3>The last row is new</h3>
<p>&ldquo;Failed for good after retries.&rdquo; With a short task you give up and tell the user. With a long one this is not enough. Three steps may already have been done. The train has been booked, the hotel is definitely full. You cannot carry on, and you cannot simply stop either. What you do then is in the next lesson.</p>
<p>But before that think about where the retries should take place. If three layers of a system each try three times, this makes 3 × 3 × 3 = 27 attempts, for one single wish. With a server that is already struggling this is the last thing that it needs. Decide on one layer that does the repeating. The others pass the error on.</p>
''', kw=['retry', 'exponential backoff', 'jitter', 'idempotency key', 'rate limit'])

K.lesson('saga', 'When going forward is impossible: sagas', f'''
<h3>The wedding that is called off</h3>
<p>The hall has been booked, the band has been hired, the cake has been ordered. Then the registry office says: this day is not possible, and no other this year either. You cannot turn back time. The band knows about it. The baker has written it in his calendar.</p>
<p>What do you do? You go through your list, backwards. Cancel the cake. Cancel the band. Cancel the hall. For everything that you have done there is something that makes up for it. It is not the same as if it had never happened. Perhaps the band keeps a deposit. But at the end nothing is left hanging in the air.</p>
<p>In databases there is a magic word for this: rollback. Everything back, as if it had never been. In the real world this word does not exist. So in 1987 Hector Garcia-Molina and Kenneth Salem described a different way in a paper, and called it a saga: a row of steps, and for each step another that compensates for it.</p>
{tsrun('saga', TS_SAGA, {2: 'Every step comes with its compensating step.', 6: 'Keep a list of steps that finished.', 9: 'A permanent failure.', 10: 'Undo finished steps in reverse order.', 19: 'The hotel is full, so the train is cancelled and nothing is half done.'})}
<h3>Why backwards</h3>
<p>In the program the train is booked, then the hotel is to be booked, and it is full, for good. Now the finished steps are undone in the reverse order. Here it is only one, the train. At the end nothing is half done.</p>
<p>Why in the reverse order? For the same reason for which you take off your shoes before your trousers. Later steps are often built on earlier ones. The transfer from the station depends on the train. If you cancel the train first, there is a taxi standing at the station that nobody knows about.</p>
<h3>Compensating is harder than it looks</h3>
<p>For each step ask, &ldquo;What is the opposite of it?&rdquo; For booking it is cancelling. For charging it is refunding. For an e-mail? You cannot fetch it back. The compensation is a second e-mail: &ldquo;Unfortunately this did not work.&rdquo; For a parcel that has been sent, it is a return, with postage.</p>
<p>And what if the compensation fails too? The railway&rsquo;s cancellation page is down. Then it has to be repeated until it works, and in the end a person has to know about it. A saga that breaks down halfway through tidying up is the worst state of all.</p>
<p>From this follows a good rule for the order of the steps. Put what is most likely to fail and what is hardest to undo in the right place. First check whether there are rooms at all, and reserve. Then the train. Then the money. The e-mail at the very end, since it is the only one that you can never take back.</p>
''', kw=['saga', 'compensation', 'undo', 'reverse order', 'permanent failure'])

K.lesson('tools', 'Durable execution engines', f'''
<h3>Do not build your own railway</h3>
<p>You could build all of this yourself: a table with ticks, retries, compensations, a program that notices when another has died. Many teams have started doing this. After half a year they had built a bad copy of something that already exists.</p>
{setup('Temporal for Python', [
    ['Install the CLI', 'from docs.temporal.io, then run <code>temporal server start-dev</code> (a local server on port 7233 with a web UI).'],
    ['Install the SDK', '<code>pip install temporalio</code>.'],
    ['Run', 'save the code as <code>trip.py</code> and run <code>python trip.py</code>. Open the web UI to see the event history.'],
    ['Try a crash', 'stop the script during an activity and start it again. The workflow continues from its history.']])}
<h3>What an engine takes over</h3>
<p>Temporal is such an engine, open source and widespread. You write two kinds of functions. Activities do something in the world: book, pay, send. The workflow is the script. It says in which order.</p>
{local('trip.py', TEMPORAL, {8: 'An activity holds a side effect. Temporal retries it on failure.', 14: 'Pass an idempotency key to the real payment API.', 17: 'The workflow: ordinary, deterministic code. Its progress is recorded.', 21: 'Retry policy: up to 5 attempts, waiting 1 s, 2 s, 4 s and so on.', 22: 'Each finished activity is saved in the history and never rerun on replay.', 28: 'A worker runs workflows and activities from a task queue.'}, how='Needs a running Temporal server (temporal server start-dev). The code was checked against temporalio 1.37.0 when this page was written.')}
<h3>Reading the listing</h3>
<p>The first activity is ordinary code. In it there is a comment that you should take seriously: pass the key to the real payment service.</p>
<p>The workflow looks like any program: first this, then that. That it survives a crash is not visible in it. This is the beauty of it. The engine records each finished activity. If the computer goes out in the middle, another one takes over, goes through the script, and gets the finished results from the history.</p>
<p>The retry policy says: at most five attempts, waiting 1, 2, 4 seconds and so on. You do not write a loop for it any more.</p>
<p>If you try it out at home, do this: start it, and while it is running pull the plug, that is, close the window hard. Then start it again and look at the page in the browser on which the history is shown. You see how it carries on at step 3. Most people do this twice, since the first time they do not believe it.</p>
{versus('Where to keep agent progress', ['Option', 'Good for', 'Watch out'], [
    ['Nothing (memory only)', 'Short chats', 'Any crash loses everything'],
    ['Framework checkpoints (LangGraph)', 'Agent graphs, approvals', 'Use a real database saver in production'],
    ['Durable engine (Temporal and others)', 'Long, multi service workflows', 'Learn the determinism rules'],
    ['Cloud workflows (Step Functions, Durable Functions)', 'Teams already on that cloud', 'Tied to one provider']],
    'If a task outlives one process or touches money, save its progress.')}
<h3>How do you choose</h3>
<p>Ask two questions. Does the task live longer than the program that carries it out? And does it touch money or something that cannot be undone? If both are &ldquo;no&rdquo;, you need nothing. A short chat may crash. The person types it again.</p>
<p>If you are using a framework for agents anyway, look at its checkpoints first. For approvals and conversations they are often sufficient. If it is about many services and days, an engine is worth it. It costs you a week to learn it, above all because of the rule that the script has to do the same thing each time.</p>
''', kw=['Temporal', 'activity', 'workflow', 'RetryPolicy', 'LangGraph checkpointer', 'Step Functions', 'Durable Functions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A crash must not repeat real world actions.</p>',
    '<p>Record and replay steps, retry with backoff and jitter.</p>',
    '<p>Idempotency keys, sagas, a durable engine or checkpointer.</p>',
    '<p>Durable agent platforms, versioned deterministic workflows, full compensation.</p>')}
{grow('Know the danger.', 'Record and retry.', 'Run durable agents.')}
<h3>A second example: the baton of the night nurses</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Nurse Amara takes over a ward at ten in the evening. At bed 7 lies a man who is to be given an infusion in five steps during the night. After each step she writes the time and her initials on the sheet at the bed. Not at the end of the shift. Straight after each step.</p>
<p>At half past one there is an emergency at bed 3. She runs over. It takes 50 minutes. A colleague, Joon, comes from another ward to help. He has never seen the man at bed 7. He takes the sheet. Step 1, 22:10, A. Step 2, 23:00, A. Step 3, 00:15, A. The fourth line is empty. He does the fourth, writes 01:55, J. The man is asleep. He does not notice that somebody else has taken over.</p>
<p>Then comes the hard question. Imagine that Amara had given the medicine of step 3, and at exactly this moment the alarm rang. She runs. No entry. Joon comes and sees that line 3 is empty. Has it been given or not? If he gives it again, it may be a double dose. If he does not, the man may not have had any.</p>
<p>The ward had such a night once. Since then there has been a second safeguard. Each dose comes in a small bag of its own with a number. When it is used, the bag is empty. Joon does not only look at the sheet. He looks at whether bag 3 is still there. It is empty. So it was given. He writes it in later: &ldquo;01:50, bag empty, entry added later, J.&rdquo; The sheet is the history. The bag is the idempotency key. With one alone something is missing.</p>
<p>And another scene. At four o&rsquo;clock the doctor decides on the telephone that the treatment has to be stopped. The man cannot tolerate it. Three doses are in him and cannot be taken out again. Nobody says, &ldquo;Then undo it.&rdquo; There is a sheet with the title &ldquo;If it has to be stopped&rdquo;: give this against the effect, measure the blood pressure every 15 minutes, inform the ward doctor. Compensating, and not undoing. This sheet was written in peace and quiet, and not at four in the morning.</p>
<p>In the morning Amara comes back from the emergency. She did not see bed 7 for five hours. She reads the sheet for 20 seconds and knows everything.</p>
<p>If you build agents that run for a long time, you are Amara. You will be called away in the middle. It is not a question of whether you are good. It is a question of whether what you have written down is enough for somebody who has never seen the patient.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Our servers hardly ever crash, so we do not need this.&rdquo; In the year in which you do not crash, you will put out a new version 100 times, and each time the old program is ended. For a task that has been waiting since yesterday for an approval this is exactly the same as a crash. It is not about accidents. It is about everyday life.</p>
{lab('Crash it on purpose', 'Run the replay program above in the playground. Change <code>crash_after</code> to "hotel", run it, and count side effects. Then delete the line that checks the history, run it again and see what doubles. Write two sentences on which real actions in your life would be bad to double.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a task with at least five steps that will take you a whole day, and pretend that at a random moment somebody else has to take over. Have a friend call you at some time without warning. At this second you may not write anything any more. Then give them your notes. Do they know what is done, what is half done and what must on no account be done twice?</p>
<p>After that find the combination of settings in the animation in which the card is charged twice, and then two different ways of preventing it. Which of the two would you leave out if you had to?</p>
{recap([
    '<b>Durable execution</b>: save every finished step so crashes and restarts do not lose or repeat work.',
    '<b>Replay</b>: rerun from the top, skip recorded steps. Keep workflow logic deterministic.',
    '<b>Retries</b>: exponential backoff with jitter and a cap. Never retry bad input.',
    '<b>Idempotency keys</b> make payments and emails safe to repeat. <b>Sagas</b> undo finished steps in reverse after a permanent failure.',
    '<b>Engines</b>: Temporal activities and workflows, LangGraph checkpointers, cloud workflow services.'],
    'Multi agent 1.1: when one agent is not enough.')}
{files('Two tasks: replay from a history, and run a saga.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Durable execution means', ['Faster models', 'Progress is saved after each step and survives crashes', 'Bigger servers', 'No retries'], 1, 'Saved progress.', 'Continue where it stopped.')
K.quiz('e', 'Why is restarting from scratch dangerous for agents?', ['It is slow only', 'It can repeat real actions such as charging a card', 'It deletes the model', 'It is never dangerous'], 1, 'Side effects.', 'Double charges, double emails.')
K.quiz('e', 'Waiting longer after each failed try is called', ['Jitter', 'Exponential backoff', 'Caching', 'Routing'], 1, 'Growing waits.', '1, 2, 4, 8 seconds.')
K.quiz('e', 'An idempotency key lets a payment service', ['Charge faster', 'Recognise a repeat and not charge again', 'Skip security', 'Change prices'], 1, 'Same key, same result.', 'Safe retries.')
K.quiz('m', 'Jitter adds randomness to retry waits so that', ['Logs look nice', 'Many clients do not all retry at the same moment', 'Retries fail', 'Keys change'], 1, 'Spread the load.', 'No thundering herd.')
K.quiz('m', 'Should you retry a 400 bad request?', ['Yes, forever', 'No, fix the input', 'Only at night', 'Only with jitter'], 1, 'Same mistake.', 'Retries help temporary failures.')
K.quiz('m', 'A saga handles a permanent failure by', ['Ignoring it', 'Running compensating steps in reverse order', 'Rolling back the database', 'Restarting forever'], 1, 'Undo.', 'Cancel what already happened.')
K.quiz('m', 'In Temporal, side effects belong in', ['Workflow code', 'Activities', 'Comments', 'The UI'], 1, 'Activities.', 'Retried by policy, recorded in history.')
K.quiz('h', 'Why must workflow logic be deterministic for replay?', ['For speed', 'Replay must make the same decisions to match the saved history', 'For style', 'It need not be'], 1, 'Same path.', 'Put clocks and randomness in activities.')
K.quiz('h', 'LangGraph checkpointers matter for durability because', ['They draw graphs', 'They save state after each step, so runs can resume and pause', 'They speed up models', 'They replace tools'], 1, 'Saved state.', 'Also power interrupts.')
K.quiz('x', 'Interview: an agent books travel through 4 services and sometimes double books after deploys. Fix it.', ['Deploy less', 'Move it onto a durable workflow (activities for each booking with retries and idempotency keys), add compensations for each booking, keep workflow logic deterministic, and alert on compensations', 'Add more servers', 'Turn off retries'], 1, 'Durable plus idempotent plus saga.', 'Deploys stop causing duplicates.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Backoff starts at 1 second and doubles. Wait before the 4th retry (n = 3)?', '8', 'Power of 2.', ['1 &times; 2<sup>3</sup>.', '= 8.', eq('8 s')], check=8)
K.calc('e', 'A 5 step workflow crashes after step 3 and is durable. How many steps run after the restart?', '2', 'The rest.', ['5 &minus; 3.', 'Replay skips 3.', eq('2')], check=2)
K.calc('m', 'Total wait for 5 retries with waits 1, 2, 4, 8, 16 seconds?', '31', 'Add.', ['1 + 2 + 4 + 8 + 16.', 'Geometric sum.', eq('31 s')], check=31)
K.calc('m', 'With a cap of 10 seconds per wait, total for those 5 retries?', '25', 'Cap each.', ['1 + 2 + 4 + 8 + 10.', 'Capped last one.', eq('25 s')], check=25)
K.calc('h', 'A call fails 20% of the time, independently. With 3 attempts, chance all fail? 3 decimals.', '0.008', 'Power.', ['0.2<sup>3</sup>.', '= 0.008.', eq('0.008')], check=0.008, tol=0.0005)
K.calc('h', 'Without durability, 2% of 5,000 daily bookings crash after payment and rerun with no key. Double charges per day?', '100', 'Multiply.', ['5,000 &times; 0.02.', 'Each reruns payment.', eq('100')], check=100)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('resume', 'e', 'Replay from a history',
         '<p>Write <code>resume(steps, history)</code>. steps is a list of step names. history is a dict of finished step names to results. Return a tuple: the list of steps that still need to run (in order), and how many were skipped.</p>',
         '''
def resume(steps, history):
    # your code here
    pass
''', [('resume(["train", "hotel", "pay", "email"], {"train": 1, "hotel": 2})', (['pay', 'email'], 2)),
      ('resume(["a"], {})', (['a'], 0)), ('resume(["a", "b"], {"a": 1, "b": 2})', ([], 2))],
         '''
def resume(steps, history):
    todo = [s for s in steps if s not in history]
    return (todo, len(steps) - len(todo))
''', 'A list comprehension keeps the order.', '<p>Durable engines do this for you on every restart.</p>')
K.assign('saga', 'm', 'Run a saga',
         '<p>Write <code>saga(steps, fails)</code>. steps is a list of step names, fails is the name of the step that fails for good (or None). Run steps in order, logging "done X". At the failing step log "failed X", then log "undo Y" for every done step in reverse order, and stop. Return the log.</p>',
         '''
def saga(steps, fails):
    # your code here
    pass
''', [('saga(["train", "hotel", "pay"], "hotel")', ['done train', 'failed hotel', 'undo train']),
      ('saga(["a", "b", "c"], "c")', ['done a', 'done b', 'failed c', 'undo b', 'undo a']),
      ('saga(["a", "b"], None)', ['done a', 'done b'])],
         '''
def saga(steps, fails):
    log, done = [], []
    for s in steps:
        if s == fails:
            log.append("failed " + s)
            for d in reversed(done):
                log.append("undo " + d)
            return log
        log.append("done " + s)
        done.append(s)
    return log
''', 'Keep the finished steps, then walk them backwards with reversed().', '<p>Every step that changes the world should have a planned undo.</p>')

K.must('Durable execution', 'Save every finished step. After a crash, replay the record and continue. Each real world action happens once.')
K.must('Determinism', 'Workflow logic must decide the same way on replay. Put clocks, randomness and network calls inside recorded steps (activities).')
K.must('Retries', 'Temporary failures only. Exponential backoff with jitter, capped attempts. Never retry 400 bad input.')
K.must('Idempotency and sagas', 'Idempotency keys make payments and emails safe to repeat. Sagas run compensations in reverse after a permanent failure.')
K.must('Engines', 'Temporal (workflows, activities, RetryPolicy), LangGraph checkpointers, AWS Step Functions, Azure Durable Functions.')

T = K.topic(
    slug='ag-durable', topic='ag-durable', step=(2, 'Patterns, people and reliability', 'ag-d2', 'Proven workflow shapes, people in the loop, and agents that survive crashes.', 'Agent design'),
    title='Durable agents: surviving crashes', short='Durable execution', badge='2.3', minutes=45,
    lead='Keep long running agents safe through crashes and restarts: record and replay steps, retry with backoff and jitter, make side effects idempotent, undo with sagas, and use durable engines such as Temporal and LangGraph checkpointers.',
    desc='durable execution, crash recovery, event history, replay, deterministic workflow, retries, exponential backoff, jitter, idempotency key, saga, compensation, Temporal, activity, RetryPolicy, LangGraph checkpointer, Step Functions, Durable Functions, TypeScript',
    summary='How to make long agent tasks survive crashes without repeating real actions.',
    keywords=['durable execution', 'idempotency', 'saga', 'Temporal'],
    recap='<p>Record every step, replay after crashes, retry only temporary failures with backoff, make side effects idempotent, and plan an undo for every action that changes the world.</p>',
    added='2026-12-08')
