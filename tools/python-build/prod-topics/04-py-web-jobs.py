# Production web backends 1.4: work that continues after the answer. Checked against the FastAPI 0.168.4 docs
# (background tasks), the Celery 5.7.0 docs and source (acks_late, reject_on_worker_lost, Redis visibility timeout,
# billiard's lost worker timeout), the Django 6.1 docs (Tasks framework, on_commit), django-tasks-db 0.13.0, and
# real runs with PostgreSQL 16.16 and Redis. All programs run on the build machine, see tools/python-build/PROD.md.
import os

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import versus, recap, src
from pykit import chapter, server, run, lc, leet, files, leet_items, show, fill, lines, spread

chapter('py-web-jobs')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('bg_limits', 'pg_queue', 'celery_real', 'celery_crash', 'outbox', 'dj_tasks_worker', 'workers_needed'):
    K.code(key, SRC(key), long=True)

K.lesson('after', 'Work after the answer, and what BackgroundTasks forget', fill('''
[[src]]
<p>You hand in shoes at a repair shop. The shoemaker does not let you stand at the counter until the soles are dry. He gives you a ticket, you leave, and the work goes on in the back room. The ticket says that the shoes were accepted. It does not say that they are repaired.</p>
<p>Many web requests are like that. Somebody signs up, and a welcome e-mail should go out. Somebody asks for a yearly report that takes four minutes. The person needs an answer now, and the rest may happen a little later. In a web service, "accepted" has its own status code, 202, and the ticket is usually an address where the client can ask how far the work is.</p>
<p>One thing is different in the shop. If the shoemaker closes early, your shoes are still lying on the shelf tomorrow, with a paper on them. In a program the work may be nothing more than an entry in memory. When the process ends, no shelf is left. This difference decides everything in this chapter.</p>
<h3>Why not do it inside the request</h3>
<p>If the endpoint sends the e-mail before it answers, the user waits for the mail server. If that server is slow today, your signup is slow. If it is down, your signup fails, although the account was created without any trouble. A long request also keeps a connection open, and many load balancers cut a request after about a minute. The user then sees an error and tries again, while the first report is still being computed.</p>
<h3>The simplest tool</h3>
<p>FastAPI has a small helper for this. An endpoint takes a parameter of the type <code>BackgroundTasks</code> and calls <code>tasks.add_task(send_email, address)</code>. The answer is sent first, and then FastAPI calls the function, in the same process. A function written with <code>def</code> runs in a thread, so it may block. One written with <code>async def</code> runs on the event loop, and there a blocking call would stop all other requests, as always.</p>
<p>The next program starts a real uvicorn server and tests three cases: an e-mail that takes half a second, a task that fails, and a report of 20 pages that is interrupted by a deploy. The server may use one second after the stop signal to finish. Think about what the client is told in each case.</p>
[[prog]]
[[notes]]
<p>The first case is what the tool is made for. The answer came after a few hundredths of a second, and the log shows the e-mail half a second later. Nobody waited.</p>
<p>In the second case the client got a 200 as well, although the task raised an error. It could not be otherwise, since the answer was already on its way. The only trace is an entry in the server log. Nobody tries again, and there is no list of things that went wrong. If you do not read the log, you never know.</p>
<p>The third case is the serious one. One second after the start a deploy sent SIGTERM. The server waited one more second, then cancelled the task. The report had 5 of 20 pages. The other 15 are lost, and the client believes that a report is coming. Deploys are not rare events. A team that deploys five times a day does this to its users five times a day.</p>
<h3>Try the timing</h3>
<p>Whether a task survives depends on three numbers: how long it takes, when the deploy comes, and how patient the old process is. Set them in the animation. Then give the same work to a separate worker with a queue and watch what happens to the job at the moment of the cut.</p>
[[viz]]
<p>A task of one second was done before the deploy came. With six seconds and a patience of two it was cut and gone. More patience would have helped, but there is a limit: Kubernetes, for example, ends a process 30 seconds after the signal unless you configure more. In the queue the job was still written down, so a new worker did it from the start. It was late, and it was done.</p>
<h3>When BackgroundTasks are right</h3>
<p>Use them if all of this is true: the work takes a second or two, losing it now and then does no harm, and it needs no second try. Writing a line of statistics, warming a cache, sending a message that says someone looked at your profile. A receipt, a payment or a password mail does not belong there.</p>
<p>One trap comes from chapter 1.2. The session of the request is closed when the task runs. Pass the id and not the object, and open a new session inside the task.</p>
<p>Another trap is load. The tasks run on the same machine and in the same thread pool as the requests. If each signup resizes a large picture, a busy hour of signups makes the whole API slow, and adding more API servers is an expensive way to get more picture power.</p>
<p>You can notice misuse in the code review. Look at each <code>add_task</code> and finish the sentence "if this is lost, then". If the honest end is "a customer calls us", the task is in the wrong place.</p>
<h3>A wrong belief</h3>
<p>Many think that <code>asyncio.create_task</code> in the endpoint is a more modern form of the same. It is weaker. Nobody waits for such a task at the end, its error is reported late or never, and Python may even delete it in the middle of its work if you keep no reference to it.</p>
<p>In short: the answer and the work can be separated within one process, as long as you can afford to lose the work. For everything else it has to be written down first. How to write it down is the next lesson.</p>
''', src=src('FastAPI 0.168.4 documentation, Celery 5.7.0 documentation and source, Django 6.1 documentation, django-tasks-db 0.13.0, PostgreSQL 16.16. The general theory of queues is in the System Design subject, in the chapters about message queues and about idempotency. You can read them, but you do not need them here.'),
    prog=server('bg_limits', 'It starts uvicorn, sends three requests and then stops the server as a deploy would.', needs=('http',)),
    notes=lines(SRC('bg_limits'), [
        ('tasks.add_task(send_email, email)', 'Only noted here. It runs when the answer has been sent.'),
        ('raise RuntimeError("the PDF service is down")', 'The client has its 200 long before this line runs.'),
        ('"--timeout-graceful-shutdown", "1"', 'After the stop signal the server waits one second for running work.'),
        ('server.send_signal(signal.SIGTERM)', 'The same signal that a deploy sends.')]),
    viz=viz('pybgtask')),
    kw=['BackgroundTasks', '202', 'SIGTERM', 'graceful shutdown', 'deploy', 'asyncio.create_task', 'uvicorn', 'lost work'])

K.lesson('queue', 'A job queue in one table', fill('''
<p>In a restaurant kitchen the orders hang on a rail as paper slips. A waiter pins a new slip on the right. A free cook takes the leftmost slip, holds it while cooking, and throws it away when the plate leaves. If a cook feels ill and goes home, his slip is still there, and another cook takes it. Nobody shouts orders across the room and hopes that they are remembered.</p>
<p>The rail is a <b>queue</b>, the slips are <b>jobs</b>, and the cooks are <b>workers</b>, processes that do nothing but take jobs and do them. The part that writes the jobs, here the web app, is the producer. The kitchen has one advantage: everybody can see that a cook has left. A program cannot see that. It only notices that nothing has been heard for some time, and that is less certain than it sounds.</p>
<p>The System Design subject treats queues in general. Here we want to know how one works inside, and for that we build one from a single PostgreSQL table. It is not a toy. Many companies run queues like this, because the database is there anyway, and the job is saved in the same transaction as the data.</p>
<h3>Four problems, four columns</h3>
<p><b>Two workers must not take the same job.</b> A worker looks for a free row and marks it as running. Between looking and marking another worker could do the same, which is the race from chapter 1.2. PostgreSQL has a lock for precisely this. <code>FOR UPDATE SKIP LOCKED</code> locks the row that it finds and steps over rows that others have locked. So ten workers ask at the same time and get ten different jobs, without waiting for each other.</p>
<p><b>A worker can die.</b> Then its job would stay marked as running for all time. So the worker does not own the job, it borrows it. The column <code>lease_until</code> says until when. A <b>lease</b> is a loan with an end. When it is over and the job is not done, anybody may take it.</p>
<p><b>The work can fail.</b> A mail server is away for a minute. The job goes back with a time in <code>run_after</code>, before which nobody takes it. After each failure the wait is doubled. This is called <b>backoff</b>, and it gives the other side time to recover.</p>
<p><b>The same job can be sent twice.</b> A user double clicks, or a client repeats a request because the answer was lost. Each job has a <code>key</code> that must be unique in the table, for example <code>welcome:ann</code>. The second one is refused by the database. Such a key is called an <b>idempotency key</b>. Idempotent means that doing something twice has the same effect as doing it once.</p>
<h3>All four at work</h3>
<p>The program sends five jobs, one of them twice, and starts three workers. The worker w1 takes a job and dies without a word. The mail server fails twice for the address of cy. Try to predict how often each job is attempted.</p>
[[prog]]
[[notes]]
<p>The second <code>welcome:ann</code> was refused at once. Then w1 took the first one and crashed. The other two went on with their own jobs, since nothing was blocked. When the lease of one second was over, w2 found the job of ann and did it on attempt 2. The job of cy failed twice, waited 0.4 and then 0.8 seconds, and was done on attempt 3.</p>
<p>The line <code>jobs</code> shows the final state with the attempts 2, 1, 3 and 1. Four e-mails were sent for four jobs. Look at how the last step is written. The mark "done" and the row in <code>email_sent</code> are in the same transaction. If the worker died between them, both would be undone, and the next worker would start with a clean state.</p>
<p>With a real mail server this is not possible. The mail is out in the world, and no rollback brings it back. There is always a small gap between "sent" and "noted that it was sent". A worker that dies in the gap causes a second mail. For an e-mail that is acceptable. For money you use a key that the other side checks, as in the test of chapter 1.3 with its Idempotency-Key.</p>
<h3>Play with failures</h3>
<p>The animation has the same rules with other numbers. Write a failure or a crash for each job, and change the number of tries. Then take away the keys and look at the bank ledger. Job number 5 in it is a copy of job 1, made by a double click.</p>
[[viz]]
<p>With keys the copy was skipped. Without keys the same order was charged twice, and nothing in the queue looked wrong. With only one try allowed, a failed job went to the <b>dead letter list</b>. This is a place for jobs that have failed too often. They are kept, so that a person can look at them, repair the cause and send them again. A job that fails for ever and is tried for ever would keep a worker busy with nothing.</p>
<h3>How long a lease should be</h3>
<p>If the lease is shorter than the work, a second worker starts while the first is still busy, and the job is done twice at the same time. If it is very long, a job waits for hours after a crash. Take several times the usual duration. For long jobs let the worker extend its lease every few seconds while it is alive. This sign of life is called a heartbeat.</p>
<h3>Limits of a table as a queue</h3>
<p>Each job costs an INSERT, one or two UPDATEs and later a DELETE. PostgreSQL does thousands of those per second, and most services never need more. Workers must ask again and again whether there is work. Ours ask four times a second, and <code>LISTEN</code> and <code>NOTIFY</code> can wake them instead. Delete finished jobs regularly, or partition the table, because updated rows leave garbage that the vacuum has to clear. If you need tens of thousands of jobs per second, use a system that is made for it.</p>
<p>People often say that a queue delivers each job exactly once. Read the output again: ann&#39;s job was started twice. What a queue can promise is at least once. "Exactly once" is something that you build on top, with keys.</p>
<p>So a queue is a list that survives, plus a rule for borrowing. With a lock, a lease, a growing wait and a key you have understood what is inside Celery and its relatives.</p>
''', prog=server('pg_queue', 'It creates the job table and runs three workers as tasks in one process.', needs=('pg',)),
    notes=lines(SRC('pg_queue'), [
        ('key         text UNIQUE NOT NULL', 'The idempotency key. A second job with the same key is refused.'),
        ("lease_until = now() + interval '1 second'", 'Borrowed for one second. A real queue takes minutes.'),
        ("OR (state = 'running' AND lease_until < now())", 'The job of a dead worker is free again.'),
        ('FOR UPDATE SKIP LOCKED', 'Take a row that nobody else has locked, and do not wait for the others.'),
        ('return                                                   # no update', 'The crash. The row stays marked as running.'),
        ("2 ** job[\"attempts\"])", 'The wait doubles with each attempt.'),
        ('async with pool.acquire() as conn, conn.transaction()', 'The effect and the mark done become final together.')]),
    viz=viz('pyjobq')),
    kw=['queue', 'worker', 'SKIP LOCKED', 'lease', 'backoff', 'idempotency key', 'dead letter', 'at least once', 'heartbeat', 'LISTEN NOTIFY'])

K.lesson('celery', 'Celery: a ready made queue with Redis', fill('''
<p>You could build your own furniture, and after the last lesson you know how a drawer works. For a whole kitchen you would still go to a carpenter. He has built two hundred of them and knows about the pipe behind the sink. Celery is that carpenter for background work in Python. The project is old, widely used, and has met every strange situation. As with the carpenter, you should be able to read the plan, because some of his standard choices will not suit you.</p>
<p>Your own table has no schedules, no time limits, no limit for calls per minute, no tool to look inside, and no worker that uses several processor cores. Celery has all of these. The price is another system to run and a long list of settings.</p>
<h3>The parts</h3>
<p>A <b>task</b> is a Python function with the decorator <code>@app.task</code>. Calling <code>charge.delay(1, 20)</code> does not run it. It writes a message with the name of the task and the arguments. The message goes to the <b>broker</b>, the place where messages wait. We use Redis, a fast store in memory. In Redis the queue is a plain list: the producer pushes on one side and the worker pops from the other. A <b>worker</b> is a process that you start with the command <code>celery -A tasks worker</code>. It has a main process, which reads messages, and child processes, which do the work. The <b>result backend</b> stores what a task returned, here also in Redis.</p>
<p>Two of these parts are optional in your thinking. Many tasks have no result that anyone reads. Then set <code>ignore_result=True</code> and save the writes. And the producer does not import the code of the task in every case, since the name is enough for the message. Producer and worker must agree on names and arguments, and that will matter at a deploy.</p>
<h3>Retries as a setting</h3>
<p>In the table we wrote the backoff by hand. In Celery it is a list of options on the task. <code>autoretry_for=(FlakyBank,)</code> names the errors that are worth a second try. <code>retry_backoff=1</code> starts with one second and doubles. <code>max_retries=4</code> ends it. In production leave <code>retry_jitter</code> on, which is the default. It adds chance to the waits, so that a thousand failed jobs do not all come back in the same second. The program switches it off only so that its output is always the same.</p>
<p>Choose the errors with care. A timeout may be gone in a second. A wrong card number will be wrong for ever, and repeating it only wastes time.</p>
<p>The program starts a real Redis, a real worker with two child processes, and sends three jobs. The bank fails twice for order 2. Order 1 is sent twice with the same key.</p>
[[prog]]
[[notes]]
<p>After sending, all three jobs were PENDING. At this moment the web request could answer. PENDING is an unlucky word: Celery uses it for every id that it knows nothing about, so a wrong id is also PENDING for ever.</p>
<p>Order 1 was charged at once. Order 2 needed three calls, with waits of one and two seconds, so it was done after 3 seconds. The third job was skipped, since its key had been used. It is printed last only because the program waits for the jobs in the order of sending. The ledger shows two charges for two orders. The worker log shows both retries with their waits. At the end the worker got SIGTERM, finished what it had and stopped with exit code 0. This is named <b>warm shutdown</b>.</p>
<p>One line in this task deserves suspicion. The key is marked as used <em>before</em> the charge, and it is released again if the bank fails. What if the process dies between the two? Then nobody releases it. The next lesson tries exactly that.</p>
<h3>Calling it from FastAPI</h3>
[[call]]
<p><code>delay()</code> is an ordinary blocking function that talks to Redis. It takes a fraction of a millisecond when all is well, and much longer when Redis is away. In an <code>async def</code> endpoint call it through <code>run_in_threadpool</code>, or write the endpoint with <code>def</code>. Send ids and small values, never whole objects. The job may run ten minutes later, and then a copy of the order from ten minutes ago is old. The worker should read the current row.</p>
<p>The message is JSON. Celery can also use pickle, a format that can carry any Python object. Reading a pickle can run any code that somebody has put into it. So leave the setting at JSON, and let nobody but your own servers reach the broker.</p>
<h3>Settings to change on the first day</h3>
[[table]]
<p>The third row needs a word. A child takes four messages in advance by default, to save trips to the broker. With tasks of a millisecond this is good. With tasks of a minute, three jobs wait behind a slow one, while another child has nothing to do. With the value 1 and late acknowledgement a child holds one job at a time.</p>
<h3>What can surprise you</h3>
<p>A deploy changes code, and old messages are still in the queue. If you add a required argument to a task, the messages that are waiting do not have it and fail. Add it with a default value first. It is the same thinking as expand and contract for tables. For the same reason do not rename a task while messages with the old name are waiting.</p>
<p>Redis keeps its data in memory and, by default, writes it to disk only from time to time. After a power cut the last jobs may be missing. And if the memory is full and Redis may remove keys to make room, it can remove your queue. For a broker set <code>maxmemory-policy noeviction</code> and do not share it with your cache.</p>
<p>A common wrong belief is that Celery makes a program faster. The same work takes the same time, plus the trip through Redis. What gets faster is the answer to the user, and you can now add workers without adding web servers.</p>
<p>Celery gives you the rail, the cooks and the rules about second tries. You still decide what may be repeated, and the next lesson shows why this decision cannot be left to it.</p>
''', prog=server('celery_real', 'It starts a Celery worker with two child processes and a real Redis as broker.', needs=('redis',)),
    notes=lines(SRC('celery_real'), [
        ('app = Celery("shop"', 'The name of the app, the broker and the place for results.'),
        ('task_acks_late=True', 'Take the message off the list after the work and not before. The next lesson is about this.'),
        ('worker_prefetch_multiplier=1', 'Each child takes one message at a time.'),
        ('autoretry_for=(FlakyBank,)', 'Only this error leads to another try.'),
        ('nx=True, ex=86400', 'Set the key only if it does not exist, and forget it after a day.'),
        ('r.delete(f"done:{{key}}")', 'The bank failed, so free the key for the retry.'),
        ('job.get(timeout=30)', 'Waiting for a result. Fine in a demo. In a web request it would undo the whole idea.')]),
    call=show('app/api/orders.py', '''@router.post("/orders/{order_id}/pay", status_code=202)
async def pay(order_id: int, user: User):
    job = await run_in_threadpool(charge.delay, order_id, key=f"order-{order_id}")
    return {"job": job.id, "status": f"/api/v1/jobs/{job.id}"}''', {1: '202: accepted, not yet done.', 3: 'Sending blocks for a moment, so it runs in a thread. Only the id is sent, not the order.', 4: 'The ticket: an address where the client can ask.'}),
    table=table(['Setting', 'Default', 'Better for jobs that matter'], [
        ['task_acks_late', 'False', 'True, together with task_reject_on_worker_lost'],
        ['task_time_limit', 'none', 'a limit for every task, or a hanging call blocks a child for ever'],
        ['worker_prefetch_multiplier', '4', '1 for tasks that take longer than a moment'],
        ['task_ignore_result', 'False', 'True, except where someone reads the result'],
        ['accept_content', 'json', 'leave it']])),
    kw=['Celery', 'Redis', 'broker', 'result backend', 'delay', 'autoretry_for', 'retry_backoff', 'jitter', 'prefetch', 'warm shutdown', 'pickle', 'PENDING'])

K.lesson('crash', 'Killed in the middle: lost, twice, or exactly right', fill('''
<p>You have a list of things to do and tick each one off. Some people tick when they begin, some when they finish. On a normal day nobody can tell the difference. Now you are interrupted in the middle and somebody else takes over the list. If you ticked at the beginning, the half done thing is forgotten. If you tick at the end, your colleague does it again from the start, including the part you had finished. Neither is wrong. They fail in different ways, and you must choose which way you can live with.</p>
<p>A tick is an <b>acknowledgement</b>, short ack: the message to the broker that a job may be forgotten. The picture is good, except that a colleague can see traces of your work, and a program sees only what was written down somewhere.</p>
<h3>How a worker dies</h3>
<p>An exception is not the case we speak of. Celery catches it, and your retry settings apply. The dangerous case is a process that stops without a word. The system kills it because the memory is full. A machine loses power. A library in C crashes. No <code>except</code> and no <code>finally</code> runs. If you have a thousand jobs a day and one in ten thousand dies like this, it happens about three times a month.</p>
<p>The program tests six tasks. Each writes one line into a ledger, and each is killed once in the middle by <code>SIGKILL</code>, which no program can catch. They differ in the settings and in the way they protect themselves. The right result is one line in the ledger for each task.</p>
[[prog]]
[[notes]]
<h3>Reading the table</h3>
<p><b>early</b> has the default setting. The message was acknowledged before the work, so after the crash no job was left. Started once, done zero times. Celery chose this default because it cannot know whether your task may be repeated.</p>
<p><b>late</b> has <code>acks_late=True</code>, and it was lost too. This surprises almost everybody. The main process of the worker was still alive, it noticed that its child had died, and it acknowledged the message. The documentation explains why: a job that crashes its process, for example by using too much memory, would otherwise kill one child after another.</p>
<p><b>late_reject</b> also has <code>reject_on_worker_lost=True</code>. Now the message went back into the queue. The task started twice and did its work once. The program had to wait about ten seconds for it. So long does Celery wait after the death of a child, in case a result is still on its way.</p>
<p><b>charge_then_die</b> has the same two settings, but died <em>after</em> the work. The job came back, and the charge was made twice. This is the price of the second way to tick.</p>
<p><b>key_first</b> tries to avoid that. It marks a key as used, then charges. It died between the two. On the second run the key was there, the task said "skipped", and no charge was ever made. The protection against doing it twice made sure that it was not done at all. This was the doubtful line in the last lesson.</p>
<p><b>key_with_work</b> writes the key and the ledger line in one step, with MULTI and EXEC, which Redis performs completely or not at all. It started twice and charged once. Only the last one and late_reject have the right number, and late_reject only because it was killed at a lucky place.</p>
<h3>Go through it step by step</h3>
<p>In the animation you choose the setting, the place of the crash and the protection. There are 27 combinations. Look for those that are right for <em>each</em> place of the crash.</p>
[[viz]]
<p>Only one line survives everything: the setting with reject, and key and charge in one step. With the default setting you can never be charged twice, but the job is lost if the crash comes before the charge. That is a fair choice for a newsletter.</p>
<h3>When the work is not in your database</h3>
<p>"In one step" is only possible if key and work are in the same system. For work in PostgreSQL put both into one transaction, as in the queue of lesson 2. For a payment service you cannot. There the key has to travel with the request, and the service itself refuses to charge twice for the same key. Most payment services offer this. Send the same key on every try, and derive it from the order, never from the attempt.</p>
<p>If the other side offers nothing, ask before you act: "is there already a charge for order 7". It is not perfect, because two workers can ask at the same moment, but together with a lock per order it is usually good enough.</p>
<p>The best cure is a job that can simply be repeated. "Set the price to 12" can run ten times. "Raise the price by 1" cannot. Many jobs can be written in the first form if you think about it early.</p>
<h3>When the whole machine disappears</h3>
<p>If the main process dies too, nobody is left to put the job back. For this case Celery keeps a copy of each open message in Redis, and gives it to someone else after the <b>visibility timeout</b>. With Redis this is one hour by default. So after a power cut a job can wait an hour. You can shorten the time, but it must stay longer than your longest task and your longest planned delay. Otherwise a healthy job is given out again while it is still running or waiting, over and over. Since Celery 5.5 the setting <code>worker_soft_shutdown_timeout</code> lets a worker hand back open jobs in the last seconds before a planned stop, which helps at deploys.</p>
<h3>Finding out that it happened</h3>
<p>Lost jobs make no noise. The best alarm compares two numbers that should agree: paid orders and sent receipts, uploaded pictures and finished thumbnails. Run it every hour and report each difference that is older than ten minutes. In the worker log, search for <code>WorkerLostError</code>.</p>
<p>The common wrong belief is that <code>acks_late</code> alone makes jobs safe. You have seen it lose one. Safety needs three things together: tick late, put back after a crash, and a task that bears a second run.</p>
''', prog=server('celery_crash', 'It starts a real worker and kills its child processes. It takes about 20 seconds, because Celery waits for the dead ones.', needs=('redis',)),
    notes=lines(SRC('celery_crash'), [
        ('os.kill(os.getpid(), signal.SIGKILL)', 'The process kills itself, but only the first time.'),
        ('def late(order):', 'acks_late only. Acknowledge after the work. Not enough by itself.'),
        ('def late_reject(order):', 'With reject_on_worker_lost as well. If the child dies, the message goes back.'),
        ('with r.pipeline() as p:', 'Collects commands and sends them together.'),
        ('p.watch(f"key:{{order}}")', 'If somebody changes the key from now on, the step below fails.'),
        ('p.multi()', 'From here on: all of it or nothing.')]),
    viz=viz('pyacks')),
    kw=['acks_late', 'reject_on_worker_lost', 'SIGKILL', 'acknowledge', 'idempotent', 'visibility timeout', 'WorkerLostError', 'MULTI EXEC', 'soft shutdown', 'out of memory'])

K.lesson('outbox', 'Save the order and send the job, both or neither', fill('''
<p>You agree on a date with a friend by phone and want to write it into two calendars, the one on the wall and the one in your bag. After the first entry the doorbell rings. In the evening one calendar has the date and the other does not, and you no longer know which one is right. Had you written both on the same page, this could not have happened.</p>
<p>An endpoint that takes an order has two calendars. The order goes into PostgreSQL. The job that sends the receipt goes into Redis. A commit in one says nothing to the other. The phone and the doorbell are a crash, a deploy or a lost connection between two lines of code. The comparison is too harmless in one respect: you notice a missing date sooner or later, while thousands of orders can pass before anybody asks about a receipt.</p>
<h3>Two orders of doing it, both wrong</h3>
<p>Send the job first and commit afterwards, or commit first and send afterwards. Most code does one of these without thinking about it. The program tries both, with a normal run, with an error that rolls the order back, and with a crash right after the commit. Then it tries a third way.</p>
[[prog]]
[[notes]]
<p>In way 1 the numbers looked right in the normal case, but see the line above them. A worker that is quick looks for the order before the commit and does not find it. Your log then shows an occasional "order 17 does not exist", and a minute later order 17 is there. When the order was rolled back, a job stayed behind for an order that never existed. The customer gets a receipt for a refused payment.</p>
<p>Way 2 is better. The job is sent only when the order is certain, and a rollback leaves nothing behind. This is what the hook <code>on_commit</code> in Django does, and <code>delay_on_commit</code> in Celery for Django. But the crash after the commit left one order and zero jobs. No receipt, no error, no trace. How often this happens depends on how often processes die, and with many orders it does.</p>
<h3>The note on the same page</h3>
<p>Way 3 puts both on one page. In the same transaction as the order we insert a row into a table named <code>outbox</code>. It holds the text of the job. Now the commit decides about both, and a crash before it removes both. A small process, the <b>relay</b>, reads the outbox all the time, sends each job to Redis and deletes the row. In the output the crash after the commit did no harm: the relay moved 1 job, a moment later than usual.</p>
<p>This pattern is called the <b>transactional outbox</b>. Follow it in the animation. Kill the process after each step in turn, and pay special attention to step 3 of the outbox.</p>
[[viz]]
<p>The crash between sending and deleting made the relay send the same job twice, since it could not know that the first one had arrived. So the outbox never loses a job, and it may double one. That is at least once again, and the worker needs its key as before. Take the id of the outbox row or of the order as the key.</p>
<h3>Inside the relay</h3>
<p>It is a loop around one transaction: select up to 100 rows with <code>FOR UPDATE SKIP LOCKED</code>, send them, delete them, commit. If there was nothing, sleep for a short time. SKIP LOCKED lets you run two relays for safety. It costs you the strict order of the jobs, so with several relays job 8 may arrive before job 7. If order matters, run one.</p>
<p>The delay is the sleep time of the relay, about half a second on average with a pause of one second. If that is too long, let the endpoint also try to send the job directly after the commit, and use the relay only for what was left behind.</p>
<p>What belongs into the payload. The name of the job, the id of the order and a key are enough. Write it as JSON, and add the version of its form if you expect it to change, since a row may be written by today&#39;s code and read by tomorrow&#39;s. Do not store a whole customer with name and address there. The outbox is copied into the queue and often into logs, and personal data should be in as few places as possible.</p>
<p>Deleting the row is the simple form. Some teams set a column <code>sent_at</code> instead and delete old rows at night. Then you can see afterwards what was sent and when, which helps with the question "did this customer ever get a receipt". It costs an index on the rows that are not sent yet, so that the relay does not search through a million old ones.</p>
<h3>Or use no second system</h3>
<p>If the queue itself is a table in the same database, as in lesson 2, the problem disappears. The job is a row, it is inserted with the order, and no relay is needed. This is the strongest argument for a queue in PostgreSQL, and for the Django worker in the next lesson. Think of it before you add Redis to a project that has none.</p>
<h3>What it costs</h3>
<p>One more table, one more process, and one more thing to watch. If the relay stands still, no receipts go out while the shop looks healthy. So measure the age of the oldest row in the outbox and raise an alarm after a minute. For a job that may be lost, such as clearing a cache, way 2 is enough and much simpler.</p>
<h3>Two wrong ideas</h3>
<p>The first is to send the job inside a <code>try</code> and to delete the order if sending fails. The crash can also come between these two lines, and now you have a program that deletes orders. The second is to say that the time between commit and send is only a millisecond. With a million orders a month and a deploy that kills processes several times a day, a millisecond is hit sooner or later. The fault then costs a day of searching, since nothing was logged.</p>
<p>Two systems cannot commit together. Write to one of them, completely, and let something that can be repeated carry it to the other.</p>
''', prog=server('outbox', 'It uses PostgreSQL for orders and Redis for jobs, and interrupts the work at the worst moments.', needs=('pg', 'redis')),
    notes=lines(SRC('outbox'), [
        ('"INSERT INTO orders (book) VALUES (:b) RETURNING id"', 'The order gets its id, but the transaction is still open.'),
        ('raise Crash                                                        # the order is saved', 'The process ends after the commit and before the job is sent.'),
        ('INSERT INTO outbox (payload)', 'The job as a row, in the same transaction as the order.'),
        ('LIMIT 100 FOR UPDATE SKIP LOCKED', 'Two relays can work at the same time without taking the same row.'),
        ('DELETE FROM outbox', 'Sent, so the note can go. A crash before the commit brings the note back.')]),
    viz=viz('pyoutbox')),
    kw=['transactional outbox', 'relay', 'on_commit', 'delay_on_commit', 'dual write', 'at least once', 'SKIP LOCKED', 'consistency'])

K.lesson('django', 'Django Tasks: the same ideas, built into the framework', fill('''
<p>Electrical devices used to come with bare wires, and each house had other sockets. Then a standard plug appeared. It produces no electricity. It only says how a lamp and a wall fit together, and since then you can buy a lamp without asking who built the wall.</p>
<p>Django 6.0, released on 3 December 2025, brought such a plug for background work, the <b>Tasks</b> framework. It defines how to declare a task, how to put it into a queue and how to ask for its result. It does not run anything in production by itself. The comparison fits well here, down to the disappointment of those who bought a plug and expected light.</p>
<h3>Why a standard helps</h3>
<p>Before, each library for Django that wanted to send mail in the background had to choose a queue for you, or support three. Your own code called Celery directly, and a change to something simpler meant changing every call. Now a library writes <code>my_task.enqueue(...)</code>, and the project decides in its settings what stands behind it. That is called a <b>backend</b>, as with databases and caches in Django.</p>
<h3>What is in the box</h3>
<p>Django itself has two backends, and both are for development and tests only. <code>ImmediateBackend</code> is the default. It runs the task at once, inside the call, so the user waits. <code>DummyBackend</code> stores the task and never runs it, which is handy in a test that wants to check that something was enqueued. For production you install a backend from another package. We use <code>django-tasks-db</code> 0.13.0, which keeps the jobs in a table of your database and brings a worker command.</p>
<p>The next program builds a small Django project in a temporary folder, enqueues three tasks, and looks into the table. Then it starts the worker with <code>--batch</code>, which means: do everything that is ready, then exit. One of the tasks fails on purpose, and one has a higher priority.</p>
[[prog]]
[[notes]]
<p>After <code>enqueue</code> all three were READY, and the table held 3 rows. The call returned a result object with an id. The immediate backend had its value in the same moment, which is nice for a demo and dangerous in production if someone forgets the setting: everything works, only slowly. The dummy backend left its task on READY.</p>
<p>The line "not JSON" is important. The arguments are stored as JSON, so numbers, text, lists and dictionaries are allowed, and an <code>object()</code> is refused at once with a TypeError. A date is refused as well, so pass it as text. A tuple comes back as a list. As with Celery, pass the id of a row and not the row.</p>
<p>The worker took the task with <code>priority=10</code> first and the others afterwards. The failed one has the status FAILED and keeps the class of its error. A result can be fetched by its id at any time with <code>get_result</code>, also from another process. So an endpoint for the state of a job is a few lines.</p>
<h3>Commit first, then enqueue</h3>
[[commit]]
<p>The documentation recommends this form. With the database backend it looks unnecessary, because the job is a row in the same database: if you enqueue inside the transaction, the job is saved or rolled back together with the order. This is the outbox without a relay. But it only holds for this backend and only if both use the same database. If you switch to a backend with Redis later, the code is wrong without a warning. With <code>on_commit</code> it is right everywhere, with the small gap from the last lesson. Decide consciously and write a comment.</p>
<h3>Running the worker</h3>
<p>In production <code>python manage.py db_worker</code> runs as a process of its own next to the web server, started and restarted by the same system. It takes jobs with <code>SKIP LOCKED</code>, the lock you know, so you may start several. Results stay in the table. Plan <code>prune_db_task_results</code> once a day, or the table grows without end.</p>
<p>Tasks can also be sorted into queues by name, with <code>@task(queue_name="reports")</code>. The name must be listed in the settings of the backend, so a typing mistake is found at once. A worker started with <code>--queue-name reports</code> takes only those. The last lesson explains why you want slow work apart from quick work.</p>
<p>A task can be put off. <code>send_reminder.using(run_after=tomorrow).enqueue(order.id)</code> is stored now and not touched before that time. Not every backend can do this. A backend says what it is able to do, and if you ask for something else, you get an error when the task is prepared, and not a task that silently runs too early. The immediate backend, for example, refuses.</p>
<h3>Testing code that enqueues</h3>
<p>Set the dummy backend in your test settings. A test calls the view and then looks into <code>default_task_backend.results</code>, where each enqueued task is listed with its name and arguments. Call <code>clear()</code> between tests. The task itself is tested separately, as a plain function: <code>send_receipt.call(42, "ann@example.com")</code> runs it directly, without any queue. This separation keeps both tests short.</p>
<p>One detail costs people an hour. Django&#39;s <code>TestCase</code> wraps each test in a transaction that is never committed, just like our fixture in chapter 1.3. So functions given to <code>on_commit</code> do not run in it. Use <code>captureOnCommitCallbacks(execute=True)</code> around the call, and they do.</p>
<h3>What is missing</h3>
<p>There is no automatic second try. If you want one, catch the error in the task and enqueue it again with a later <code>run_after</code>, and count the attempts yourself. There is no schedule for every night and no limit per minute. When we looked at version 0.13.0, we found no automatic return of jobs whose worker had been killed either. So check for tasks that have been RUNNING for much longer than usual.</p>
<h3>When to choose what</h3>
[[table]]
<p>Read it from the top and stop at the first line that is enough. A project that already runs Celery well has no reason to leave it. A new Django project with some mails and reports should begin with the database worker, because it needs no additional server. The calls look the same later, if you change the backend.</p>
<p>A wrong belief that appeared right after the release was that Django has now replaced Celery. It has replaced the plug. The generator behind the wall is still your choice.</p>
''', prog=server('dj_tasks_worker', 'It creates a Django project in a temporary folder and runs the real worker command.', needs=('pg',)),
    notes=lines(SRC('dj_tasks_worker'), [
        ('"BACKEND": "django_tasks_db.DatabaseBackend"', 'The real queue: a table in PostgreSQL.'),
        ('@task(priority=10)', 'A higher number goes first. The range is minus 100 to 100.'),
        ('@task(takes_context=True)', 'The task gets an additional first argument with information about this run.'),
        ('send_receipt.enqueue(42', 'Writes the job and returns at once with a result object.'),
        ('.using(backend="now")', 'The same task on another backend, for this call only.'),
        ('"db_worker", "--batch"', 'Do what is ready and exit. Without --batch the worker keeps waiting for new jobs.')]),
    commit=show('shop/views.py', '''from functools import partial
from django.db import transaction

with transaction.atomic():
    order = Order.objects.create(book=book, email=email)
    transaction.on_commit(partial(send_receipt.enqueue, order.id, email))''', {4: 'Everything inside is one transaction.', 6: 'Called only after a successful commit. After a rollback it is forgotten.'}),
    table=table(['You need', 'Take'], [
        ['Something short that may be lost', 'BackgroundTasks in FastAPI'],
        ['Reliable jobs in a Django project, hundreds a minute', 'Django Tasks with a database worker'],
        ['Reliable jobs in FastAPI, and no new server', 'a queue in PostgreSQL, your own or a library'],
        ['Retries, schedules, rate limits, thousands a second', 'Celery with Redis or RabbitMQ'],
        ['Steps over hours or days, with people in between', 'a workflow engine such as Temporal']])),
    kw=['Django Tasks', 'django.tasks', 'enqueue', 'ImmediateBackend', 'DummyBackend', 'django-tasks-db', 'db_worker', 'on_commit', 'priority', 'JSON'])

K.lesson('operate', 'How many workers, and how to see that they keep up', fill('''
<p>A bakery sells sixty rolls an hour at one counter, and one sale takes a minute. On paper it fits exactly. In truth the queue reaches the street, because people do not arrive once a minute like a clock. Five come together, and then nobody comes for four minutes. The free minutes are lost, they cannot be saved for the next crowd.</p>
<p>Workers behave in the same way, and this is why a queue that is planned "just large enough" is always too small. The picture is wrong in one place: customers go away when the line is long, but jobs never do. They all wait, and the line grows as long as your memory allows.</p>
<h3>The number that must fit</h3>
<p>The formula from the connection pool helps again. Busy workers are the jobs per second times the seconds per job. Ten jobs a second, half a second each, make 5 busy workers. The <b>load</b> is the share of the workers that are busy. With 5 workers it would be 100 percent. The next program plays two hours of this with random arrivals and random durations, with different numbers of workers. Guess how long a job waits with 5 workers and with 6.</p>
[[prog]]
<p>With 4 workers the load is 125 percent. More comes in than goes out, and the average wait was 823 seconds. After the last job had arrived, the workers needed another 1,654 seconds to clear the rest, almost half an hour. With 5 workers a job waited 3.24 seconds on average, and one in twenty more than 7.7. That looks bearable, but it was a lucky afternoon. At 100 percent the line has no reason to become shorter again, and over a longer time it grows.</p>
<p>One more worker changed the picture. With 6 the average wait fell to 0.24 seconds, with 8 to 0.03. The step from 8 to 12 brought nearly nothing. So aim at a load of 60 to 80 percent. If your jobs come in waves, plan for the wave and not for the average of the day.</p>
<h3>Processes, threads, and separate queues</h3>
<p>In Celery <code>--concurrency</code> is the number of child processes. For work that keeps the processor busy, such as pictures or reports, take one per core. For work that mostly waits, such as calls to other services, take many more, and use threads with <code>--pool threads</code>, because a hundred processes would need a lot of memory.</p>
<p>Do not put quick and slow jobs into one queue. If fifty reports of four minutes each are waiting, a password mail waits behind them. Give the reports a queue of their own with <code>queue="reports"</code> and start separate workers with <code>-Q reports</code>. Then a flood of reports delays only reports.</p>
<p>More workers also need more of everything else. Each child opens its own connection to PostgreSQL, so twenty machines with eight children are 160 connections, and the limit from chapter 1.2 is reached before the queue is empty. Count the workers when you count connections. The same holds for a partner that allows 100 calls a minute: more workers only collect more refusals. Celery has <code>rate_limit</code> for a task, but it counts for each worker and not for all together.</p>
<h3>Work at fixed times</h3>
<p>A program called <b>beat</b> puts jobs into the queue by the clock.</p>
[[beat]]
<p>It must run exactly once. Two copies would start each job twice, and the documentation says so in clear words. This happens easily when beat is started inside every worker with the option <code>-B</code>, and then a second worker is added. Give the job a key with the date in it, such as <code>report-2026-12-24</code>, and a doubled start does no harm. Beat also does not catch up reliably on what it missed while it was stopped, so let a nightly job ask "what has not been done yet" and not "what is for today".</p>
<h3>What to watch</h3>
<p>Four numbers tell you nearly everything. The <b>age of the oldest waiting job</b> is the best one, since it is what users feel. The length of the queue comes second. In Redis <code>LLEN celery</code> shows it, and in a table it is a <code>count(*)</code>. The share of failed jobs shows when a partner is in trouble. And the time per job tells you early that something is becoming slower.</p>
<p>Put an alarm on the age, with a limit that fits the job. Two minutes for a password mail, an hour for a report. A length of 10,000 can be harmless if each job takes a millisecond. Look at jobs in the dead letter list every working day. A list that nobody reads is only a slow way of deleting.</p>
<h3>A bad morning, step by step</h3>
<p>The alarm says that the oldest job is 20 minutes old. First ask whether workers are running at all, with <code>celery -A tasks status</code>. Then see whether they are working or hanging: <code>celery -A tasks inspect active</code> lists what each one is doing and since when. If all of them have been in the same call for ten minutes, a partner is not answering, and you have found a missing time limit. If they are busy and quick, there is simply more work than usual, and more workers will help, as long as the database can bear them.</p>
<p>After the repair there is a mountain of old jobs. Do not simply let them run. A reminder for a meeting that was yesterday should not be sent. Give such jobs an end date with <code>expires</code>, and they are dropped when they are too old.</p>
<p>The most common wrong belief is that a queue solves overload. It moves overload to a place where users do not see it at once. If more comes in than goes out all day long, the queue only decides how late you hear about it. It is a buffer for waves, and it is very good at that.</p>
<p>Count the busy workers, add a third, separate the slow from the quick, and watch the age of the oldest job. With this the four chapters come together: a clear project, a database that keeps its promises, tests that prove it, and work that is not forgotten.</p>
''', prog=run('workers_needed'),
    beat=show('app/worker.py', '''from celery.schedules import crontab

app.conf.timezone = "UTC"
app.conf.beat_schedule = {
    "nightly-report": {
        "task": "app.tasks.nightly_report",
        "schedule": crontab(hour=3, minute=0),
        "options": {"expires": 3600},
    },
}
# one process, and only one:  celery -A app.worker beat''', {3: 'A clear time zone. In local time one hour a year does not exist and another happens twice.', 7: 'Every day at 3:00.', 8: 'If it could not start within an hour, drop it.'})),
    kw=['Little', 'load', 'utilisation', 'concurrency', 'celery beat', 'crontab', 'queue length', 'oldest job', 'dead letter', 'expires', 'monitoring', 'time limit'])

lc(2895, 'Minimum Processing Time', 'minimum-processing-time', 'm', 'Longest work to whoever is free first', 'Each processor has four cores. Give the four longest tasks to the processor that is free first, and so on. The last one to finish decides, as in a test run with several workers.', r'''
def minProcessingTime(processorTime, tasks):
    processorTime = sorted(processorTime)
    tasks = sorted(tasks, reverse=True)
    return max(free + tasks[4 * i] for i, free in enumerate(processorTime))
''', [('minProcessingTime([8, 10], [2, 2, 3, 1, 8, 7, 4, 5])', 16), ('minProcessingTime([10, 20], [2, 3, 1, 2, 5, 8, 4, 3])', 23)])
lc(1353, 'Maximum Number of Events That Can Be Attended', 'maximum-number-of-events-that-can-be-attended', 'm', 'A heap by the end date', 'One worker, one job a day, and each job expires. On each day take the open job that expires first. A heap keeps them in that order.', r'''
import heapq


def maxEvents(events):
    events = sorted(events)
    heap, i, day, done = [], 0, 0, 0
    while i < len(events) or heap:
        if not heap:
            day = max(day, events[i][0])
        while i < len(events) and events[i][0] <= day:
            heapq.heappush(heap, events[i][1])
            i += 1
        while heap and heap[0] < day:
            heapq.heappop(heap)
        if heap:
            heapq.heappop(heap)
            done += 1
            day += 1
    return done
''', [('maxEvents([[1, 2], [2, 3], [3, 4]])', 3), ('maxEvents([[1, 2], [2, 3], [3, 4], [1, 2]])', 4), ('maxEvents([[1, 1], [1, 1], [5, 5]])', 2)])

K.lesson('practice', 'Lab, project files and LeetCode', fill('''
<p>Redis was already in the list of chapter 1.1. Check that it answers with <code>redis-cli ping</code>. On Windows, Celery workers do not run properly with child processes. Work inside WSL, or start the worker with <code>--pool solo</code> while you learn.</p>
[[setup]]
<p>During development you have three terminals: the web app, the worker, and one for looking around. Remember that the worker does not reload itself when you change a task. Restart it.</p>
[[lab]]
[[leet]]
''', setup=setup('Celery, Redis and the Django worker', [
        ('Every system', 'uv add "celery[redis]" redis, and for the Django part: uv add django django-tasks-db "psycopg[binary]"'),
        ('Windows', 'wsl, then sudo apt install redis-server and sudo service redis-server start'),
        ('macOS', 'brew services start redis'),
        ('Linux', 'sudo systemctl start redis-server'),
        ('Start a worker', 'uv run celery -A app.worker worker --concurrency 2 --loglevel INFO')]),
    lab=lab('receipts for your bookshop', '<p>1. Send a receipt with BackgroundTasks, and write it into a file after five seconds. Stop the server with Ctrl+C in the middle and see what the file says. 2. Move it into a Celery task. Repeat the experiment by stopping the web server only. 3. Kill a child process with kill -9 while it works, first with the default settings, then with acks_late and reject_on_worker_lost. Wait at least ten seconds each time. 4. Make the task fail for one address and watch the retries in the log. 5. Add an outbox table and a relay. Stop the relay, place three orders, start it again. 6. Write a test that checks that a refused order leaves no row in the outbox. 7. Send 200 jobs of one second to two workers, and watch LLEN celery until it is 0.</p>'),
    leet=leet('<h3>LeetCode practice</h3><p>One problem about sharing work among processors, and one about jobs that expire.</p>')),
    kw=['setup', 'Celery', 'Redis', 'WSL', 'lab', 'LeetCode', 'heap'])

K.lesson('recap', 'Chapter summary', fill('''
[[recap]]
[[ladder]]
[[files]]
''', recap=recap([
    'BackgroundTasks run after the answer in the same process. A deploy or a crash ends them without a trace, so use them only for short work that may be lost.',
    'A queue writes the job down first. A lock keeps two workers apart, a lease brings back jobs of the dead, backoff spaces the tries, and a key stops doubles.',
    'Celery with Redis has all of this. Send ids and JSON, set a time limit, and lower the prefetch for long tasks.',
    'acks_late alone loses a job when a child is killed. Add reject_on_worker_lost, and write the key in the same step as the work.',
    'Database and queue cannot commit together. Put the job into an outbox table with the data, and let a relay send it.',
    'Django Tasks are a common interface. The worker comes from a separate package such as django-tasks-db.',
    'Workers needed: jobs per second times seconds per job, and then about a third more. Watch the age of the oldest job.'],
    'This completes step 1 of the part: a FastAPI service with a real database, tests and background work.'),
    ladder=ladder('<p>Send an e-mail after the answer with BackgroundTasks, and say when that is not enough.</p>',
        '<p>Write a Celery task with retries, a time limit and a key, and call it from an endpoint that answers 202.</p>',
        '<p>Choose the settings for a crash, build an outbox, and size the workers for the busiest hour with separate queues.</p>',
        '<p>Take over a queue that is hours behind and doubles some payments. Find where jobs get lost and where they run twice, repair both without stopping the shop, and prove it with a daily comparison of the numbers.</p>', title='What to be able to do at each level'),
    files=files('Three tasks: work out the waits of a backoff, build a queue with leases, and write a worker that survives a crash.')),
    kw=['summary', 'recap'])

K.quiz('e', 'An endpoint adds a background task and answers 200. Then the task raises an error. What does the client see?', ['200, because the answer was sent before the task ran', '500', '202', 'The connection is cut'], 0, 'What happens first?', 'The answer leaves, then the task runs. The error appears only in the server log.')
K.quiz('e', 'Which of these may run as a BackgroundTask without much worry?', ['Counting a page view', 'Charging a credit card', 'Creating the invoice of an order', 'Sending the only copy of a password mail'], 0, 'What if it is lost?', 'A lost page view harms nobody. The others must be done even if the process dies, so they belong in a queue.')
K.quiz('e', 'What does charge.delay(1, 20) do in Celery?', ['It writes a message to the broker and returns at once', 'It runs the function after a pause', 'It runs the function in a thread', 'It waits for the result'], 0, 'Who does the work?', 'Only the name and the arguments are sent. A worker, usually on another machine, picks the message up and runs the function.')
K.quiz('m', 'What does SKIP LOCKED do when ten workers ask for a job at the same time?', ['Each gets another row, and nobody waits', 'Nine workers get an error', 'They wait in line for the first row', 'All get the same row'], 0, 'It steps over something.', 'Rows that are locked by others are passed over, so each worker finds a free one at once.')
K.quiz('m', 'A job takes 5 minutes and its lease is 2 minutes. What happens?', ['A second worker starts the same job while the first is still working', 'The job is stopped after 2 minutes', 'Nothing, the lease is only a note', 'The job is deleted'], 0, 'What does everybody think when the lease is over?', 'After 2 minutes the job looks abandoned. Take a longer lease or let the worker extend it while it is alive.')
K.quiz('m', 'acks_late=True is set and a child process is killed by the system. What happens to the job by default?', ['It is acknowledged and lost', 'It goes back into the queue at once', 'It is tried 3 times', 'It runs in the main process'], 0, 'Look at the row late in the table.', 'The main process notices the dead child and acknowledges. Only with reject_on_worker_lost=True does the message go back.')
K.quiz('m', 'Why should a job carry the id of an order and not the whole order?', ['The order may have changed when the job runs', 'Redis cannot store objects larger than 1 KB', 'Ids are encrypted', 'The worker has no database'], 0, 'When will it be read?', 'A copy grows old while it waits. The worker reads the current row, and the message stays small.')
K.quiz('m', 'You set ImmediateBackend in production by mistake. What do users notice?', ['Requests are slow, because the tasks run inside them', 'No task ever runs', 'Errors about missing tables', 'Tasks run twice'], 0, 'When does this backend run a task?', 'It runs at once, in the call. Everything works, only not in the background.')
K.quiz('h', 'A task marks its key as used, then charges the card. It is killed between the two and started again. What is the result?', ['The card is never charged', 'The card is charged twice', 'The card is charged once', 'The key is released automatically'], 0, 'What does the second run find?', 'The key is there, so the second run skips the work. Mark and work must be written together, or the payment service must check the key.')
K.quiz('h', 'The order is committed, then the process dies before the job is sent. Which way avoids the missing job?', ['Write the job into an outbox table in the same transaction', 'Send the job before the commit', 'Use a faster broker', 'Catch the exception and send again'], 0, 'What survives the crash?', 'The row in the outbox is saved together with the order, and a relay sends it later. Sending before the commit has the opposite fault.')
K.quiz('h', 'An outbox relay is killed after it sent a job and before it deleted the row. What follows?', ['The job is sent a second time', 'The job is lost', 'The order is rolled back', 'The relay skips the row'], 0, 'What does the relay find after its restart?', 'The row is still there, so it is sent again. The outbox gives at least once, and the key in the job makes the double harmless.')
K.quiz('x', '20 jobs arrive per second and each takes 0.4 s. The team runs 8 workers and says that the numbers fit exactly. What is wrong?', ['The load is 100 percent, so random crowds build a line that does not shrink', '8 workers are too many', 'Nothing, 20 times 0.4 is 8', 'Celery allows only powers of two'], 0, 'Think of the bakery.', 'The average fits, but free moments cannot be saved. Plan for 60 to 80 percent, here 10 to 13 workers.')

K.calc('e', 'A task fails and is retried with backoff 1 s, doubling each time. How many seconds of waiting are there before the 4th try?', '7', 'Three waits.', ['Before try 2: 1 s.', 'Before try 3: 2 s, before try 4: 4 s.', '1 + 2 + 4.', eq('7 s')], check=7)
K.calc('e', '30 jobs arrive per second and each takes 0.2 s. How many workers are busy on average?', '6', 'Multiply.', ['30 jobs per second.', '0.2 s each: 30 &times; 0.2.', eq('6 workers')], check=30 * 0.2, tol=0.001)
K.calc('e', 'You run 8 workers for that load. What is the load in percent?', '75', 'Busy divided by all.', ['6 busy workers.', '6 / 8 = 0.75.', eq('75 percent')], check=75)
K.calc('m', 'You want a load of at most 70 percent with 14 busy workers on average. How many workers do you need?', '20', 'Divide by the share.', ['14 busy workers are 70 percent of all.', '14 / 0.7.', eq('20 workers')], check=14 / 0.7, tol=0.001)
K.calc('m', 'A sale brings 50 jobs per second for 10 minutes. The workers can do 30 per second. How many jobs wait at the end of the sale?', '12000', 'What is left over each second?', ['50 &minus; 30 = 20 too many per second.', '10 minutes = 600 s.', '20 &times; 600.', eq('12,000 jobs')], check=20 * 600)
K.calc('m', 'After the sale only 10 jobs per second arrive. How many minutes until the 12,000 are gone?', '10', 'How many does the queue lose per second?', ['30 &minus; 10 = 20 fewer per second.', '12,000 / 20 = 600 s.', eq('10 minutes')], check=12000 / 20 / 60)
K.calc('m', 'One job in 20,000 is lost to a killed process. You run 100,000 jobs a day. How many are lost in 30 days?', '150', 'First per day.', ['100,000 / 20,000 = 5 a day.', '5 &times; 30.', eq('150 jobs')], check=100000 / 20000 * 30)
K.calc('h', 'A worker has 4 child processes and a prefetch multiplier of 4. How many messages can it hold at most before the first is done?', '16', 'Per child.', ['4 children.', '4 messages for each.', eq('16')], check=16)
K.calc('h', 'A backoff starts at 2 s, doubles, and is capped at 60 s. How many seconds of waiting are in 7 retries?', '182', 'Write down the list, and cap it.', ['2, 4, 8, 16, 32: together 62.', 'The 6th would be 64 and the 7th 128, both capped at 60.', '62 + 60 + 60.', eq('182 s')], check=sum(min(60, 2 * 2 ** i) for i in range(7)))
K.calc('h', 'A relay looks into the outbox every 2 s. A job is written at a random moment. How many seconds does it wait on average?', '1', 'Between nothing and the whole pause.', ['At best 0 s, at worst 2 s.', 'All moments are equally likely, so take the middle.', eq('1 s')], check=1)

K.assign('backoff_waits', 'e', 'The waits of a backoff',
         'Write <code>waits(retries, base, cap)</code>. It returns the list of waits in seconds before each retry. The first is <code>base</code>, each next one is twice as long, and none is longer than <code>cap</code>.',
         '''def waits(retries, base, cap):
    return []
''',
         [('waits(4, 1, 60)', [1, 2, 4, 8]), ('waits(7, 2, 60)', [2, 4, 8, 16, 32, 60, 60]), ('waits(0, 5, 10)', []), ('waits(2, 30, 10)', [10, 10])],
         '''def waits(retries, base, cap):
    return [min(cap, base * 2 ** i) for i in range(retries)]
''',
         'The wait number i is base times 2 to the power of i, limited by cap.',
         'In production add chance to each wait. Celery takes a random value between 0 and the wait, which spreads the retries of many jobs.')
K.assign('lease_queue', 'm', 'A queue with leases',
         'Write the class <code>LeaseQueue</code>. <code>add(key)</code> returns False if the key was ever added before, otherwise True. <code>take(now)</code> returns the oldest key that is waiting, or whose lease has ended (lease end &lt;= now), and lends it for <code>lease</code> seconds. If there is none it returns None. <code>done(key)</code> finishes a job. <code>demo_lease()</code> must return <code>[True, True, False, "a", "b", None, "a", None]</code>.',
         '''class LeaseQueue:
    def __init__(self, lease):
        self.lease = lease

    def add(self, key):
        return True

    def take(self, now):
        return None

    def done(self, key):
        pass


def demo_lease():
    q = LeaseQueue(lease=10)
    out = [q.add("a"), q.add("b"), q.add("a")]
    out.append(q.take(now=0))        # a, lent until 10, and its worker dies
    out.append(q.take(now=1))        # b
    q.done("b")
    out.append(q.take(now=9))        # a is still lent
    out.append(q.take(now=10))       # a comes back
    q.done("a")
    out.append(q.take(now=99))
    return out
''',
         [('demo_lease()', [True, True, False, 'a', 'b', None, 'a', None])],
         '''class LeaseQueue:
    def __init__(self, lease):
        self.lease = lease
        self.until = {}              # key -> end of the lease, 0 = waiting, None = done

    def add(self, key):
        if key in self.until:
            return False
        self.until[key] = 0
        return True

    def take(self, now):
        for key, end in self.until.items():
            if end is not None and end <= now:
                self.until[key] = now + self.lease
                return key
        return None

    def done(self, key):
        self.until[key] = None


def demo_lease():
    q = LeaseQueue(lease=10)
    out = [q.add("a"), q.add("b"), q.add("a")]
    out.append(q.take(now=0))        # a, lent until 10, and its worker dies
    out.append(q.take(now=1))        # b
    q.done("b")
    out.append(q.take(now=9))        # a is still lent
    out.append(q.take(now=10))       # a comes back
    q.done("a")
    out.append(q.take(now=99))
    return out
''',
         'One dictionary is enough: for each key the time at which its lease ends. A dictionary keeps the order in which keys were added.',
         'A waiting job is a job whose lease has already ended. This one idea makes the code for a crash disappear, because nothing special has to happen.')
K.assign('crash_worker', 'h', 'A worker that survives a crash',
         'Each job is a pair (key, amount). Write <code>run_jobs(jobs, crash_before, crash_after)</code>. Take jobs from the front of the queue. The two sets hold keys whose <em>first</em> run dies: before the charge, or after it. A job whose run died goes to the end of the queue. Otherwise the job is done. A key may be charged only once, also if the job was sent twice. A run that finds its key already used stops before the crash. Return <code>[ledger, runs]</code>: the list of keys in the order in which they were charged, and the number of runs.',
         '''def run_jobs(jobs, crash_before, crash_after):
    ledger = []
    runs = 0
    for key, amount in jobs:
        runs += 1
        ledger.append(key)
    return [ledger, runs]
''',
         [('run_jobs([("a", 5), ("b", 7)], set(), set())', [['a', 'b'], 2]),
          ('run_jobs([("a", 5), ("b", 7)], {"a"}, set())', [['b', 'a'], 3]),
          ('run_jobs([("a", 5), ("b", 7)], set(), {"a"})', [['a', 'b'], 3]),
          ('run_jobs([("a", 5), ("a", 5), ("c", 1)], {"c"}, {"a"})', [['a', 'c'], 5])],
         '''from collections import deque


def run_jobs(jobs, crash_before, crash_after):
    queue = deque(jobs)
    ledger, died, runs = [], set(), 0
    while queue:
        key, amount = queue.popleft()
        runs += 1
        if key in ledger:                    # the key is used: this job is finished
            continue
        first = key not in died
        if first and key in crash_before:
            died.add(key)
            queue.append((key, amount))
            continue
        ledger.append(key)                   # charge and key in one step
        if first and key in crash_after:
            died.add(key)
            queue.append((key, amount))
    return [ledger, runs]
''',
         'The ledger itself can serve as the list of used keys. Then key and charge are one step by nature.',
         'If you kept a separate set of used keys and filled it before the charge, a crash between the two would lose the charge. That is the row key_first of the program.')

spread(K, 14)

K.must('BackgroundTasks', 'They run after the answer in the same process. Errors reach only the log, a deploy cuts them off, nothing is repeated. For short work that may be lost.')
K.must('Inside a queue', 'SKIP LOCKED hands out each job once at a time, a lease returns the jobs of dead workers, backoff spaces the tries, a dead letter list keeps hopeless ones, a unique key refuses doubles. The promise is at least once.')
K.must('Celery', 'delay sends name and JSON arguments to the broker. Set acks_late, reject_on_worker_lost, a time limit and a prefetch of 1 for jobs that matter. With Redis an open job of a dead machine returns after the visibility timeout, one hour by default.')
K.must('Second runs', 'Write the key in the same step as the work, or send the key to a service that checks it. A key that is marked first can lose the work.')
K.must('Outbox', 'Insert the job into a table in the same transaction as the data. A relay sends it and deletes the row. Jobs may be doubled and are never lost.')
K.must('Operating', 'Busy workers = jobs per second times seconds per job. Aim at a load of 60 to 80 percent, separate slow from quick, run one beat, and watch the age of the oldest job.')

T = K.topic(
    slug='py-web-jobs', topic='py-web-jobs',
    step=(1, 'A FastAPI service with a real database', 'py-p1', 'Turn FastAPI into a service that a team can run: a project layout with settings, lifespan, one error shape and a login wired once, then SQLAlchemy 2.1 and Alembic on PostgreSQL, tests on a real database, and background work.', 'Advanced'),
    title='Background jobs: BackgroundTasks, Celery and Django Tasks', short='Background jobs', badge='1.4', minutes=140,
    lead='Some work should go on after the answer. You learn what BackgroundTasks forget, how a queue works inside, how to run Celery with Redis, what happens when a worker is killed in the middle, how to save an order and its job together, what Django 6 Tasks give you, and how many workers you need.',
    desc='Background work for Python web services: FastAPI BackgroundTasks and their limits at a deploy, a job queue in PostgreSQL with SKIP LOCKED, leases, backoff and idempotency keys, Celery 5.7 with Redis, acks_late and reject_on_worker_lost tested by killing real workers, the transactional outbox, Django 6 Tasks with a database worker, celery beat, queue sizing with a simulation, and monitoring. Every program ran on real servers.',
    summary='BackgroundTasks and their limits, a queue in PostgreSQL, Celery and Redis, crashes and second runs, the outbox, Django 6 Tasks, sizing and watching workers.',
    keywords=['BackgroundTasks', 'Celery', 'Redis', 'job queue', 'SKIP LOCKED', 'idempotency', 'acks_late', 'outbox', 'Django Tasks', 'celery beat'],
    recap='<p>Write a job down before you answer, let workers borrow it, and make every job safe to run twice. Save the job together with the data, and watch how old the oldest one gets.</p>',
    added='2026-12-25', leet=leet_items())
