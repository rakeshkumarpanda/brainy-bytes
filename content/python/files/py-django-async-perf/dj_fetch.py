# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
# Example "dj_fetch" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Django 6.1 fetch modes: what happens when you touch a relation that nobody has loaded.
# pip install "django>=6.1" "psycopg[binary]"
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
from django.core.exceptions import FieldFetchBlocked
from django.db import connection, models
from django.test.utils import CaptureQueriesContext


class City(models.Model):
    name = models.CharField(max_length=80)


class Author(models.Model):
    name = models.CharField(max_length=80)
    city = models.ForeignKey(City, on_delete=models.CASCADE)


class Book(models.Model):
    title = models.CharField(max_length=80)
    blurb = models.TextField(default="a long text")
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="books")


with connection.schema_editor() as editor:
    for model in (City, Author, Book):
        editor.create_model(model)
cities = City.objects.bulk_create([City(name=n) for n in ("Oslo", "Lima", "Kyoto")])
authors = Author.objects.bulk_create([Author(name=f"Author {i}", city=cities[i % 3]) for i in range(10)])
Book.objects.bulk_create([Book(title=f"Book {i}", author=authors[i % 10]) for i in range(50)])


def count(title, work):
    with CaptureQueriesContext(connection) as q:
        try:
            work()
            end = ""
        except FieldFetchBlocked as error:
            end = f"  then FieldFetchBlocked: {error}"
    print(f"{title:44} {len(q):3} queries{end}")
    return q


def author_names(books):
    return lambda: [b.author.name for b in books]


def city_names(books):
    return lambda: [b.author.city.name for b in books]


books = Book.objects.order_by("id")
print("50 books, print the author of each")
count("  FETCH_ONE, the default", author_names(books.fetch_mode(models.FETCH_ONE)))
peers = count("  FETCH_PEERS", author_names(books.fetch_mode(models.FETCH_PEERS)))
count("  FETCH_RAISE", author_names(books.fetch_mode(models.FETCH_RAISE)))
count("  FETCH_RAISE with select_related", author_names(books.fetch_mode(models.FETCH_RAISE).select_related("author")))
print("the second query of FETCH_PEERS:", "... WHERE" + peers.captured_queries[1]["sql"].split("WHERE")[1][:42] + "...")

print("one step further, the city of the author")
count("  FETCH_ONE", city_names(books.fetch_mode(models.FETCH_ONE)))
count("  FETCH_PEERS", city_names(books.fetch_mode(models.FETCH_PEERS)))
count("  select_related('author__city')", city_names(books.select_related("author__city")))

print("a field left out with defer")
count("  FETCH_ONE", lambda: [b.blurb for b in books.defer("blurb")])
count("  FETCH_PEERS", lambda: [b.blurb for b in books.defer("blurb").fetch_mode(models.FETCH_PEERS)])

print("a list behind each row: author.books.all()")
rows = Author.objects.order_by("id")
count("  FETCH_PEERS does not help here", lambda: [len(a.books.all()) for a in rows.fetch_mode(models.FETCH_PEERS)])
count("  prefetch_related does", lambda: [len(a.books.all()) for a in rows.prefetch_related("books")])
print("only one book is used, the rest is thrown away")
count("  FETCH_PEERS", lambda: list(books.fetch_mode(models.FETCH_PEERS))[0].author.name)
