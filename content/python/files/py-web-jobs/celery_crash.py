# 1.4 Background jobs: BackgroundTasks, Celery and Django Tasks
# Example "celery_crash" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# A Celery worker process is killed in the middle of a task. Three settings, three results. The last part shows why
# a task that runs twice needs a key, and where a careless key loses the work.
# Needs a running Redis. pip install "celery[redis]"
import os
import signal
import subprocess
import sys
import tempfile
import time

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
TASKS = f'''
import os
import signal
import redis
from celery import Celery
from celery.signals import task_prerun

app = Celery("shop", broker="{REDIS_URL}", backend="{REDIS_URL}")
app.conf.worker_prefetch_multiplier = 1
r = redis.Redis.from_url("{REDIS_URL}", decode_responses=True)


@task_prerun.connect
def count(args=(), **rest):                             # Celery calls this each time a task begins
    r.incr(f"starts:{{args[0]}}")


def die_once(order):
    if r.set(f"died:{{order}}", 1, nx=True):
        os.kill(os.getpid(), signal.SIGKILL)            # as if the machine ran out of memory


@app.task
def early(order):                                       # the default: acknowledged before the work starts
    die_once(order)
    r.rpush("ledger", order)


@app.task(acks_late=True)
def late(order):                                        # acknowledged after the work, but not enough by itself
    die_once(order)
    r.rpush("ledger", order)


@app.task(acks_late=True, reject_on_worker_lost=True)
def late_reject(order):                                 # the message goes back into the queue
    die_once(order)
    r.rpush("ledger", order)


@app.task(acks_late=True, reject_on_worker_lost=True)
def charge_then_die(order):                             # dies after the charge: it is charged again
    r.rpush("ledger", order)
    die_once(order)


@app.task(acks_late=True, reject_on_worker_lost=True)
def key_first(order):                                   # marks the key, dies before the work: nobody does it
    if not r.set(f"key:{{order}}", "used", nx=True):
        return "skipped"
    die_once(order)
    r.rpush("ledger", order)


@app.task(acks_late=True, reject_on_worker_lost=True)
def key_with_work(order):                               # key and work are written in one step
    with r.pipeline() as p:                             # MULTI ... EXEC: both or none
        p.watch(f"key:{{order}}")
        if p.exists(f"key:{{order}}"):
            return "skipped"
        p.multi()
        p.set(f"key:{{order}}", "used")
        p.rpush("ledger", order)
        p.execute()
    die_once(order)
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "tasks.py"), "w") as f:
    f.write(TASKS)
sys.path.insert(0, folder)
worker = subprocess.Popen([sys.executable, "-m", "celery", "-A", "tasks", "worker", "--concurrency", "6",
                           "--loglevel", "ERROR", "--without-heartbeat", "--without-mingle", "--without-gossip"],
                          cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
import tasks  # noqa: E402  (the same module that the worker loaded)

for _ in range(100):
    if tasks.app.control.ping(timeout=0.5):
        break

names = ("early", "late", "late_reject", "charge_then_die", "key_first", "key_with_work")
for name in names:
    getattr(tasks, name).delay(name)
quiet, before = time.time(), None
while time.time() - quiet < 14:                         # Celery needs about 10 s to be sure that a child is dead
    now = [tasks.r.get(f"starts:{n}") for n in names] + [tasks.r.llen("ledger")]
    if now != before:
        quiet, before = time.time(), now
    time.sleep(0.25)

print(f"{'task':<17}{'started':>8}{'work done':>11}   result")
for name in names:
    starts, done = int(tasks.r.get(f"starts:{name}")), tasks.r.lrange("ledger", 0, -1).count(name)
    print(f"{name:<17}{starts:>8}{done:>11}   {'LOST' if done == 0 else 'done once' if done == 1 else 'DONE TWICE'}")

worker.send_signal(signal.SIGTERM)
worker.wait(timeout=30)
