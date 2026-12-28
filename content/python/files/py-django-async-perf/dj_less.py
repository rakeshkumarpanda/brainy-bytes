# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
# Example "dj_less" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Let the database do the work: the same six jobs, written in a wasteful and in a careful way. 50,000 rows.
# pip install django "psycopg[binary]"
import os
import time
import tracemalloc
from urllib.parse import urlsplit

import django
from django.apps import AppConfig
from django.conf import settings

PG = urlsplit(os.environ.get("PG_DSN", "postgresql://postgres:postgres@localhost:5432/bookshop"))
DB = {"ENGINE": "django.db.backends.postgresql", "NAME": PG.path[1:], "USER": PG.username, "PASSWORD": PG.password or "",
      "HOST": PG.hostname, "PORT": PG.port}


class Shop(AppConfig):                                       # this file is the app "shop"
    name, label, path = __name__, "shop", "."


settings.configure(DATABASES={"default": DB}, INSTALLED_APPS=[__name__ + ".Shop"])
django.setup()
from django.db import connection, models
from django.db.models import F, Sum
from django.test.utils import CaptureQueriesContext


class Order(models.Model):
    customer = models.IntegerField()
    cents = models.IntegerField()
    paid = models.BooleanField(default=False)
    note = models.TextField()


with connection.schema_editor() as editor:
    editor.create_model(Order)
Order.objects.bulk_create([Order(customer=i % 5000, cents=100 + i % 900, note="x" * 400) for i in range(50_000)], batch_size=5000)
with connection.cursor() as c:
    c.execute("ANALYZE")


def measure(title, work):
    tracemalloc.start()
    with CaptureQueriesContext(connection) as q:
        result = work()
    peak = tracemalloc.get_traced_memory()[1] / 1e6
    tracemalloc.stop()
    memory = "under 1 MB" if peak < 1 else "more than 30 MB" if peak >= 30 else "1 to 10 MB"
    print(f"  {title:42} {len(q):4} queries   peak memory {memory}")
    return result


few = Order.objects.filter(customer__lt=100)
print("is there an unpaid order?")
measure("if len(orders) > 0", lambda: len(Order.objects.filter(paid=False)) > 0)
measure("orders.exists()", lambda: Order.objects.filter(paid=False).exists())
print("the sum of all orders")
a = measure("sum(o.cents for o in orders)", lambda: sum(o.cents for o in Order.objects.all()))
b = measure("aggregate(Sum('cents'))", lambda: Order.objects.aggregate(s=Sum("cents"))["s"])
print("  same answer:", a == b)
print("write a file with all amounts")
measure("for o in orders", lambda: sum(1 for o in Order.objects.all()))
measure("values_list('id', 'cents')", lambda: sum(1 for o in Order.objects.values_list("id", "cents")))
measure("the same with .iterator()", lambda: sum(1 for o in Order.objects.values_list("id", "cents").iterator(chunk_size=2000)))
print("give 1,000 orders a discount of 10 cents")


def loop():
    for o in few:
        o.cents -= 10
        o.save()


measure("a loop with save()", loop)
measure("bulk_update in groups of 500", lambda: Order.objects.bulk_update([setattr(o, "cents", o.cents - 10) or o for o in few], ["cents"], batch_size=500))
measure("update(cents=F('cents') - 10)", lambda: few.update(cents=F("cents") - 10))


def plan():
    text = Order.objects.filter(customer=77).explain(analyze=True)
    ms = float(text.split("Execution Time: ")[1].split()[0])
    return text.split("\n")[0].split(" on ")[0].split("  ")[0].strip(), ms


print("find the 10 orders of one customer")
before, slow = plan()
with connection.schema_editor() as editor:
    editor.add_index(Order, models.Index(fields=["customer"], name="order_customer"))
with connection.cursor() as c:
    c.execute("ANALYZE")
after, quick = plan()
print("  without an index:", before)
print("  with an index:   ", after, "  more than 10 times as fast:", slow / quick > 10)
