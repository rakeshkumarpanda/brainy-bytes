# 1.4 Background jobs: BackgroundTasks, Celery and Django Tasks
# Example "dj_tasks_worker" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Django 6 Tasks: define a task, enqueue it, and run it in a real worker that reads a PostgreSQL table.
# Django 6.1 ships the API (django.tasks) and two backends for development and tests. The worker comes from
# django-tasks-db. Needs a running PostgreSQL. pip install "django==6.1.*" django-tasks-db "psycopg[binary]"
import os
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

PG = urlsplit(os.environ.get("PG_DSN", "postgresql://postgres:postgres@localhost:5432/bookshop"))
FILES = {
    "manage.py": "import sys\nfrom django.core.management import execute_from_command_line\nexecute_from_command_line(sys.argv)\n",
    "site_settings.py": f'''
SECRET_KEY = "demo-only"
INSTALLED_APPS = ["django.contrib.contenttypes", "django_tasks_db", "shop"]
DATABASES = {{"default": {{"ENGINE": "django.db.backends.postgresql", "NAME": "{PG.path[1:]}", "USER": "{PG.username}",
                         "PASSWORD": "{PG.password or ''}", "HOST": "{PG.hostname}", "PORT": "{PG.port}"}}}}
TASKS = {{"default": {{"BACKEND": "django_tasks_db.DatabaseBackend"}},              # a real queue in a table
         "test": {{"BACKEND": "django.tasks.backends.dummy.DummyBackend"}},        # stores, never runs
         "now": {{"BACKEND": "django.tasks.backends.immediate.ImmediateBackend"}}}}  # runs at once, in process
USE_TZ = True
''',
    "shop/__init__.py": "",
    "shop/tasks.py": '''
from django.tasks import TaskContext, task


@task(priority=10)
def send_receipt(order_id: int, email: str) -> str:
    return f"receipt for order {order_id} sent to {email}"


@task(takes_context=True)
def resize_cover(context: TaskContext, book_id: int) -> dict:
    return {"book": book_id, "attempt": context.attempt}


@task()
def always_fails(x: int) -> None:
    raise ValueError(f"bad input {x}")
''',
    "enqueue.py": '''
import django, os
os.environ["DJANGO_SETTINGS_MODULE"] = "site_settings"
django.setup()
from shop.tasks import always_fails, resize_cover, send_receipt

r1 = send_receipt.enqueue(42, "ann@example.com")         # a row in the task table, status READY
r2 = resize_cover.enqueue(book_id=7)
r3 = always_fails.enqueue(1)
print("enqueued:", r1.status, r2.status, r3.status)
open("ids.txt", "w").write(" ".join(str(r.id) for r in (r1, r2, r3)))

now = send_receipt.using(backend="now").enqueue(1, "bob@example.com")
print("ImmediateBackend ran it at once:", now.status, "->", now.return_value)

dummy = send_receipt.using(backend="test").enqueue(2, "cy@example.com")
print("DummyBackend only stored it:", dummy.status)

try:
    send_receipt.enqueue(3, object())                    # arguments must survive JSON
except TypeError as error:
    print("not JSON:", str(error)[:60])
''',
    "results.py": '''
import django, os
os.environ["DJANGO_SETTINGS_MODULE"] = "site_settings"
django.setup()
from django.tasks import default_task_backend

results = [default_task_backend.get_result(i) for i in open("ids.txt").read().split()]   # look up by id
for n, r in enumerate(sorted(results, key=lambda r: r.started_at), 1):                    # in the order they ran
    value = r.return_value if r.status == "SUCCESSFUL" else r.errors[0].exception_class.__name__
    print(f"  ran {n}: {r.task.name:13} priority={r.task.priority:<3} {r.status:10} -> {value}")
''',
}
folder = tempfile.mkdtemp()
for name, text in FILES.items():
    os.makedirs(os.path.dirname(os.path.join(folder, name)), exist_ok=True)
    with open(os.path.join(folder, name), "w") as f:
        f.write(text)
env = dict(os.environ, DJANGO_SETTINGS_MODULE="site_settings")


def run(*args):
    r = subprocess.run([sys.executable, *args], cwd=folder, env=env, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-1500:])
    return (r.stdout + r.stderr).strip("\n")


run("manage.py", "migrate", "-v", "0")                    # makes the django_tasks_db tables in PostgreSQL
print(run("enqueue.py"))
print(run("manage.py", "shell", "--no-imports", "-c", "from django_tasks_db.models import DBTaskResult as T; "
          "print('rows in the queue table:', T.objects.count(), sorted(T.objects.values_list('status', flat=True)))"))
print("the worker runs every ready task, highest priority first, then exits (--batch):")
worker = run("manage.py", "db_worker", "--batch", "--no-startup-delay", "-v", "1")
for line in worker.splitlines():
    print("  worker:", re.sub(r" ?(for )?worker_id=\S+", "", line))
print(run("results.py"))
