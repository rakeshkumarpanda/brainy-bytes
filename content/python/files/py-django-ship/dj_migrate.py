# 3.2 Django 6 in production: settings, static files, CSP, migrations
# Example "dj_migrate" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# What a Django migration really sends to PostgreSQL, and which of it stops the site. 400,000 rows.
# pip install django "psycopg[binary]"
import os
import threading
import time
from urllib.parse import urlsplit

import django
from django.apps import AppConfig
from django.conf import settings

PG = urlsplit(os.environ.get("PG_DSN", "postgresql://postgres:postgres@localhost:5432/bookshop"))
DB = {"ENGINE": "django.db.backends.postgresql", "NAME": PG.path[1:], "USER": PG.username, "PASSWORD": PG.password or "",
      "HOST": PG.hostname, "PORT": PG.port}


class Shop(AppConfig):                                       # this file is the app "shop"
    name, label, path = __name__, "shop", "."


settings.configure(DATABASES={"default": DB, "other": DB}, INSTALLED_APPS=[__name__ + ".Shop"])      # two connections
django.setup()
from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import OperationalError, connections, migrations, models, transaction
from django.db.migrations.state import ProjectState

FIRST = migrations.CreateModel("Order", [("id", models.BigAutoField(primary_key=True)), ("cents", models.IntegerField()),
                                         ("note", models.TextField(default=""))])
main, other = connections["default"], connections["other"]
state = ProjectState()
FIRST.state_forwards("shop", state)


def apply(operation, collect=False, atomic=True, base=None):
    """Does what migrate does for one operation. With collect=True it only returns the SQL, like sqlmigrate."""
    before = base or state
    after = before.clone()
    operation.state_forwards("shop", after)
    with main.schema_editor(collect_sql=collect, atomic=atomic) as editor:
        operation.database_forwards("shop", editor, before, after)
    return editor.collected_sql if collect else after


apply(FIRST, base=ProjectState())
with main.cursor() as c:
    c.execute("INSERT INTO shop_order (cents, note) SELECT g, 'x' FROM generate_series(1, 400000) g")

INDEX = models.Index(fields=["cents"], name="order_cents")
print("the SQL behind four operations")
for title, operation, atomic in (
        ("AddField, default='EUR'", migrations.AddField("Order", "currency", models.CharField(max_length=3, default="EUR")), True),
        ("AddField, db_default='EUR'", migrations.AddField("Order", "currency", models.CharField(max_length=3, db_default="EUR")), True),
        ("AddIndex", migrations.AddIndex("Order", INDEX), True),
        ("AddIndexConcurrently", AddIndexConcurrently("Order", INDEX), False)):
    print(" ", title)
    for line in apply(operation, collect=True, atomic=atomic):
        print("     ", line)


def writes_during(operation, atomic):
    """Somebody keeps ordering while the index is built. Returns how many orders got through in that time."""
    done, times, running = threading.Event(), [], threading.Event()

    def orders():
        with connections["other"].cursor() as c:
            while not done.is_set():
                c.execute("INSERT INTO shop_order (cents, note) VALUES (1, 'new')")
                times.append(time.perf_counter())
                running.set()
        connections["other"].close()
    t = threading.Thread(target=orders)
    t.start()
    running.wait()
    begin = time.perf_counter()
    apply(operation, atomic=atomic)
    end = time.perf_counter()
    done.set()
    t.join()
    return sum(begin + 0.02 < x < end - 0.02 for x in times)


print("orders that got through while the index was built")
print("   AddIndex:            ", "none" if (n := writes_during(migrations.AddIndex("Order", INDEX), True)) == 0 else n)
with main.cursor() as c:
    c.execute("DROP INDEX order_cents")
print("   AddIndexConcurrently:", "more than 50" if (n := writes_during(AddIndexConcurrently("Order", INDEX), False)) > 50 else n)

print("a report is reading the table for 2 s, and a migration wants to add a column")


def visitor():
    """A visitor who only wants to read one order. Returns how long that took."""
    begin = time.perf_counter()
    with connections["other"].cursor() as c:
        c.execute("SELECT cents FROM shop_order WHERE id = 1")
    connections["other"].close()
    return time.perf_counter() - begin


def report():
    with transaction.atomic(using="other"), connections["other"].cursor() as c:
        c.execute("SELECT count(*), pg_sleep(2) FROM shop_order")
    connections["other"].close()


def meeting(title, lock_timeout):
    waited = []
    reader = threading.Thread(target=report)
    guest = threading.Thread(target=lambda: (time.sleep(0.8), waited.append(visitor())))
    reader.start()
    guest.start()
    time.sleep(0.4)
    with main.cursor() as c:
        c.execute(f"SET lock_timeout = '{lock_timeout}'")
    try:
        apply(migrations.AddField("Order", "a" + str(lock_timeout), models.IntegerField(null=True)))
        end = "done"
    except OperationalError as error:
        end = "gave up: " + str(error).splitlines()[0]
    reader.join()
    guest.join()
    print(f"   {title:22} visitor waited {'more than 1 s' if waited[0] > 1 else 'under 0.1 s' if waited[0] < 0.1 else round(waited[0], 1)}, migration {end}")


meeting("no lock_timeout", 0)
meeting("lock_timeout of 0.2 s", 200)
