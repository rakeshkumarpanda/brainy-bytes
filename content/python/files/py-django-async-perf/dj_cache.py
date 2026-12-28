# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
# Example "dj_cache" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# The cache framework of Django with Redis: what it saves, what goes wrong with None, stale data, and pages of other users.
# pip install django "psycopg[binary]" redis
import os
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


settings.configure(
    DATABASES={"default": DB}, INSTALLED_APPS=[__name__ + ".Shop"], ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"],
    CACHES={"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache",
                        "LOCATION": os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
                        "KEY_PREFIX": "bookshop", "TIMEOUT": 300}})
django.setup()
from django.core.cache import cache
from django.db import connection, models, transaction
from django.db.models.signals import post_save
from django.http import HttpResponse
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import path
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie


class Book(models.Model):
    title = models.CharField(max_length=80)
    cents = models.IntegerField()


with connection.schema_editor() as editor:
    editor.create_model(Book)
Book.objects.bulk_create([Book(title=f"Book {i}", cents=1000 + i) for i in range(1, 6)])


def queries(work):
    with CaptureQueriesContext(connection) as q:
        result = work()
    return result, sum("SELECT" in e["sql"] for e in q.captured_queries)


def price(book_id):
    return cache.get_or_set(f"price:{book_id}", lambda: Book.objects.values_list("cents", flat=True).get(id=book_id), timeout=60)


print("1. the first call asks the database, the next ones do not")
for _ in range(3):
    print("   price, queries:", queries(lambda: price(1)))
print("   the real key in Redis:", cache.make_key("price:1"))

print("2. a price changes")
Book.objects.filter(id=1).update(cents=1)
print("   update() sends no signal, the cache says:", price(1))


def forget(sender, instance, **kwargs):
    transaction.on_commit(lambda: cache.delete(f"price:{instance.id}"))       # after the commit, not before


post_save.connect(forget, sender=Book)
book = Book.objects.get(id=1)
book.cents = 1500
book.save()
print("   save() sends one, the cache says:", price(1))

print("3. a value that is None")


def discount(book_id, missing):
    value = cache.get(f"discount:{book_id}", missing)
    if value is missing:
        value = Book.objects.filter(id=book_id, title="on sale").values_list("cents", flat=True).first()      # None: no discount
        cache.set(f"discount:{book_id}", value, 60)
    return value


print("   missing=None:    ", [queries(lambda: discount(2, None))[1] for _ in range(3)], "queries in three calls")
MISSING = object()
cache.delete("discount:2")
print("   missing=object():", [queries(lambda: discount(2, MISSING))[1] for _ in range(3)], "queries in three calls")

print("4. many keys at once")
keys = [f"n:{i}" for i in range(300)]
cache.set_many({k: i for i, k in enumerate(keys)})
begin = time.perf_counter()
one_by_one = [cache.get(k) for k in keys]
middle = time.perf_counter()
together = cache.get_many(keys)
print("   the same 300 values:", one_by_one == list(together.values()),
      "  get_many is more than 5 times as fast as 300 single calls:", (middle - begin) / (time.perf_counter() - middle) > 5)


def greet(request):
    return HttpResponse("Hello " + request.COOKIES.get("name", "guest"))


urlpatterns = [path("bad/", cache_page(60)(greet)), path("good/", cache_page(60)(vary_on_cookie(greet)))]
print("5. a whole page in the cache")
for url in ("/bad/", "/good/"):
    ann, bob = Client(), Client()
    ann.cookies["name"], bob.cookies["name"] = "Ann", "Bob"
    first, second = ann.get(url), bob.get(url)
    print(f"   {url:7} Ann sees: {first.content.decode()}   Bob sees: {second.content.decode()}   Vary: {second.get('Vary')}")
