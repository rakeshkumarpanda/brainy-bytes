# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
# Example "dj_async_orm" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# The ORM inside async code: what is forbidden, what the a-methods do, and how to keep a transaction.
# pip install django "psycopg[binary]"
import asyncio
import os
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
from asgiref.sync import sync_to_async
from django.core.exceptions import SynchronousOnlyOperation
from django.db import connection, models, transaction
from django.db.models import F


class Account(models.Model):
    name = models.CharField(max_length=80)
    euros = models.IntegerField()

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(euros__gte=0), name="not_negative")]


with connection.schema_editor() as editor:
    editor.create_model(Account)
Account.objects.bulk_create([Account(name="Ann", euros=100), Account(name="Bob", euros=0)])


@sync_to_async
def move(src, dst, euros):
    """One transaction, written as a normal function. It runs in a thread, all of it or nothing."""
    with transaction.atomic():
        Account.objects.filter(name=dst).update(euros=F("euros") + euros)
        Account.objects.filter(name=src).update(euros=F("euros") - euros)


async def balances():
    return {a.name: a.euros async for a in Account.objects.order_by("name")}


async def main():
    try:
        Account.objects.get(name="Ann")
    except SynchronousOnlyOperation as error:
        print("a normal call: ", str(error)[:62] + "...")
    ann = await Account.objects.aget(name="Ann")
    print("await aget:    ", ann.name, ann.euros, "  count:", await Account.objects.acount())
    print("async for:     ", await balances())
    try:
        async with transaction.atomic():
            pass
    except TypeError as error:
        print("async with transaction.atomic():", str(error)[:62])
    await move("Ann", "Bob", 30)
    print("30 moved:      ", await balances())
    try:
        await move("Ann", "Bob", 500)
    except django.db.IntegrityError as error:
        print("500 refused:   ", str(error).split("\n")[0][:80])
    print("nothing is half done:", await balances())

    def who_am_i():
        with connection.cursor() as c:
            c.execute("SELECT pg_backend_pid(), pg_sleep(0.2)")
            return c.fetchone()[0]
    loop = asyncio.get_running_loop()
    begin = loop.time()
    pids = await asyncio.gather(*[sync_to_async(who_am_i)() for _ in range(5)])
    print("5 queries of 0.2 s in one gather:", round(loop.time() - begin, 1), "s on", len(set(pids)), "connection")


asyncio.run(main())
