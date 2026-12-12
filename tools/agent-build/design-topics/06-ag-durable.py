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
{talk('Real agent tasks can run for minutes or days: waiting for a person’s approval, calling slow services, retrying flaky ones. During that time machines restart, deployments happen and networks drop. If the agent keeps its progress only in memory, a crash means starting again, and starting again can repeat things that already happened in the world, such as charging a card. Durable execution means every finished step is recorded, so after a crash the work continues from where it stopped, and each real world action happens once. Play the animation with and without saved steps.')}
{wwh('Running long workflows so progress is saved after every step and survives crashes and restarts.',
     'Agents call real services. Redoing finished steps after a crash can double book, double charge or double email.',
     'Record each step’s result, replay the record after a crash, retry failures with backoff, make side effects idempotent, and undo with compensations when going forward is impossible.')}
{scene('the courier’s tracking slip', '<p>A courier parcel passes through many hubs. Each hub scans it, so if a truck breaks down, the next truck knows exactly where the parcel is and carries on. Nobody sends a second parcel because the first one’s truck broke. Durable execution gives every agent step that scan.</p>')}
{viz('agdurable')}
''', kw=['durable execution', 'crash', 'restart', 'long running', 'exactly once'])

K.lesson('replay', 'Recording and replaying steps', f'''
{talk('The core idea is simple. Before doing a step, check the record. If the step already finished, take its saved result and do nothing. If not, do it, then save the result. After a crash, run the whole workflow again from the top: finished steps are skipped in a blink, and work continues at the first unfinished one. The program crashes after the payment step and restarts. Count the real side effects at the end: each step happened once.')}
{run('replay')}
{note('Replay only works if the workflow code makes the same decisions each time. Keep randomness, the clock and network calls inside recorded steps, never in the workflow logic itself.', 'warn')}
''', kw=['event history', 'replay', 'record', 'deterministic', 'side effects'])

K.lesson('retry', 'Retries, backoff and idempotency', f'''
{talk('Many failures are temporary: a timeout, a busy server, a rate limit. Retry them, but wait longer each time, which is exponential backoff, and add a little randomness called jitter, so a thousand agents do not all retry in the same second. Cap the number of attempts. A retry is only safe if repeating the action does no harm. Reading is always safe. For actions like payments, send an idempotency key, a unique id for this one action. Payment services such as Stripe remember the key and return the first result instead of charging again.')}
{run('backoff')}
{table(['Failure', 'Retry?', 'How'], [
    ['Timeout or 503 busy', 'Yes', 'Backoff with jitter, capped attempts'],
    ['429 rate limited', 'Yes', 'Wait at least as long as the server says'],
    ['400 bad input', 'No', 'Fix the input. Retrying sends the same mistake.'],
    ['Payment or email', 'Only with an idempotency key', 'Same key on every attempt'],
    ['Failed for good after retries', 'No', 'Compensate or ask a person']])}
''', kw=['retry', 'exponential backoff', 'jitter', 'idempotency key', 'rate limit'])

K.lesson('saga', 'When going forward is impossible: sagas', f'''
{talk('Sometimes a step fails for good: the hotel is full, the item is out of stock. You cannot roll back the real world like a database, but you can run compensating steps: cancel the train, refund the card. A saga is a sequence of steps where each one has an undo, and on a permanent failure the undos run in reverse order. The idea comes from a 1987 database paper by Garcia-Molina and Salem, and it fits agents well, because agents touch many separate services.')}
{tsrun('saga', TS_SAGA, {2: 'Every step comes with its compensating step.', 6: 'Keep a list of steps that finished.', 9: 'A permanent failure.', 10: 'Undo finished steps in reverse order.', 19: 'The hotel is full, so the train is cancelled and nothing is half done.'})}
''', kw=['saga', 'compensation', 'undo', 'reverse order', 'permanent failure'])

K.lesson('tools', 'Durable execution engines', f'''
{talk('You do not have to build all this yourself. Durable execution engines record the history and replay it for you. Temporal is a widely used open source engine: you write a workflow as ordinary code and put every side effect in an activity, which Temporal retries with the policy you set. If the worker crashes, another worker replays the history and carries on. Agent frameworks also persist state: LangGraph saves a checkpoint after every step with a checkpointer, which is also what powers human approvals. Cloud services such as AWS Step Functions and Azure Durable Functions offer the same idea.')}
{setup('Temporal for Python', [
    ['Install the CLI', 'from docs.temporal.io, then run <code>temporal server start-dev</code> (a local server on port 7233 with a web UI).'],
    ['Install the SDK', '<code>pip install temporalio</code>.'],
    ['Run', 'save the code as <code>trip.py</code> and run <code>python trip.py</code>. Open the web UI to see the event history.'],
    ['Try a crash', 'stop the script during an activity and start it again. The workflow continues from its history.']])}
{local('trip.py', TEMPORAL, {8: 'An activity holds a side effect. Temporal retries it on failure.', 14: 'Pass an idempotency key to the real payment API.', 17: 'The workflow: ordinary, deterministic code. Its progress is recorded.', 21: 'Retry policy: up to 5 attempts, waiting 1 s, 2 s, 4 s and so on.', 22: 'Each finished activity is saved in the history and never rerun on replay.', 28: 'A worker runs workflows and activities from a task queue.'}, how='Needs a running Temporal server (temporal server start-dev). The code was checked against temporalio 1.37.0 when this page was written.')}
{versus('Where to keep agent progress', ['Option', 'Good for', 'Watch out'], [
    ['Nothing (memory only)', 'Short chats', 'Any crash loses everything'],
    ['Framework checkpoints (LangGraph)', 'Agent graphs, approvals', 'Use a real database saver in production'],
    ['Durable engine (Temporal and others)', 'Long, multi service workflows', 'Learn the determinism rules'],
    ['Cloud workflows (Step Functions, Durable Functions)', 'Teams already on that cloud', 'Tied to one provider']],
    'If a task outlives one process or touches money, save its progress.')}
''', kw=['Temporal', 'activity', 'workflow', 'RetryPolicy', 'LangGraph checkpointer', 'Step Functions', 'Durable Functions'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a crash should not make an agent pay twice. A student records steps and replays them, and retries with backoff. A professional uses idempotency keys, sagas and a durable engine or checkpointer for every long task. An expert designs whole agent platforms around durable workflows, with deterministic logic, versioned workflows and clear compensation for every side effect.')}
{ladder(
    '<p>A crash must not repeat real world actions.</p>',
    '<p>Record and replay steps, retry with backoff and jitter.</p>',
    '<p>Idempotency keys, sagas, a durable engine or checkpointer.</p>',
    '<p>Durable agent platforms, versioned deterministic workflows, full compensation.</p>')}
{grow('Know the danger.', 'Record and retry.', 'Run durable agents.')}
{lab('Crash it on purpose', 'Run the replay program above in the playground. Change <code>crash_after</code> to "hotel", run it, and count side effects. Then delete the line that checks the history, run it again and see what doubles. Write two sentences on which real actions in your life would be bad to double.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
