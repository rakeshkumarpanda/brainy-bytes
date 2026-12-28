# 1.4 Background jobs: BackgroundTasks, Celery and Django Tasks
# Example "celery_real" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Celery 5.7 with a real redis-server as the broker and the result store: a worker process, retries with
# backoff, a task that is acknowledged late, and an idempotency key so a duplicate never charges twice.
# Needs a running Redis. pip install "celery[redis]"
import os
import signal
import subprocess
import sys
import tempfile
import time

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
TASKS = f'''
import random
import redis
from celery import Celery

app = Celery("shop", broker="{REDIS_URL}", backend="{REDIS_URL}")
app.conf.update(task_acks_late=True,                 # ack after the work, so a crash puts the job back
                task_reject_on_worker_lost=True,
                worker_prefetch_multiplier=1,        # take one job at a time
                broker_connection_retry_on_startup=True)
r = redis.Redis.from_url("{REDIS_URL}")


class FlakyBank(Exception):
    pass


@app.task(bind=True, autoretry_for=(FlakyBank,), retry_backoff=1, retry_backoff_max=8, retry_jitter=False,
          max_retries=4)
def charge(self, order_id, amount, key):
    # 1. the idempotency key: SET NX succeeds only for the first job with this key
    if not r.set(f"done:{{key}}", "started", nx=True, ex=86400):
        return f"order {{order_id}}: skipped, key {{key}} was already used"
    try:
        calls = r.incr(f"bank_calls:{{order_id}}")
        if order_id == 2 and calls < 3:              # the bank fails twice for order 2
            raise FlakyBank(f"bank timeout on try {{calls}}")
    except FlakyBank:
        r.delete(f"done:{{key}}")                    # free the key, so the retry may run
        raise
    r.rpush("ledger", f"order {{order_id}} charged {{amount}}")
    return f"order {{order_id}}: charged {{amount}} after {{calls}} call(s)"
'''

folder = tempfile.mkdtemp()
with open(os.path.join(folder, "tasks.py"), "w") as f:
    f.write(TASKS)
sys.path.insert(0, folder)
worker = subprocess.Popen([sys.executable, "-m", "celery", "-A", "tasks", "worker", "--concurrency", "2",
                           "--pool", "prefork", "--loglevel", "INFO", "--without-heartbeat", "--without-mingle",
                           "--without-gossip"], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
import tasks  # noqa: E402  (the same module the worker loaded)

print("worker ping:", end=" ")
for _ in range(100):
    if tasks.app.control.ping(timeout=0.5):
        print("ok")
        break

start = time.perf_counter()
jobs = [
    tasks.charge.delay(1, 20, key="order-1"),
    tasks.charge.delay(2, 35, key="order-2"),           # fails twice, retried after 1 s and 2 s
    tasks.charge.delay(1, 20, key="order-1"),           # the user pressed Pay twice: same key
]
print("sent 3 jobs, the web request could answer now. States:", [j.state for j in jobs])
for job in jobs:
    print(" ", job.get(timeout=30), f"(done at {time.perf_counter() - start:.0f} s)")
print("ledger:", [x.decode() for x in tasks.r.lrange("ledger", 0, -1)])
print("bank calls for order 2:", int(tasks.r.get("bank_calls:2")))

worker.send_signal(signal.SIGTERM)                       # warm shutdown: finish running jobs, then stop
out, _ = worker.communicate(timeout=30)
for line in out.splitlines():
    if "Retry in" in line or "succeeded in" in line:
        print("  worker log:", line.split("] ", 1)[-1].split(": ", 1)[-1][:86])
print("worker exit code:", worker.returncode)
