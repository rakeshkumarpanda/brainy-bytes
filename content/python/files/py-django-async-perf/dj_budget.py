# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
# Example "dj_budget" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# A page with hidden queries: count them, put a budget on them, and see which line sends them.
# One file, no project folder. pip install django "psycopg[binary]"
import os
from collections import Counter
from urllib.parse import urlsplit

import django
from django.apps import AppConfig
from django.conf import settings

PG = urlsplit(os.environ.get("PG_DSN", "postgresql://postgres:postgres@localhost:5432/bookshop"))
DB = {"ENGINE": "django.db.backends.postgresql", "NAME": PG.path[1:], "USER": PG.username, "PASSWORD": PG.password or "",
      "HOST": PG.hostname, "PORT": PG.port}


class Shop(AppConfig):                                       # this file is the app "shop"
    name, label, path = __name__, "shop", "."


settings.configure(DATABASES={"default": DB}, INSTALLED_APPS=[__name__ + ".Shop"],
                   ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"], USE_TZ=True,
                   MIDDLEWARE=[__name__ + ".query_budget"], TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates"}])
django.setup()
from django.db import connection, models
from django.http import HttpResponse
from django.template import engines
from django.test import Client, TestCase
from django.urls import path


class Author(models.Model):
    name = models.CharField(max_length=80)


class Book(models.Model):
    title = models.CharField(max_length=80)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="books")

    def other_books(self):                                   # looks harmless in a template
        return self.author.books.count() - 1


BUDGET = 5


def query_budget(get_response):
    """Counts the queries of each request, writes the number into a header, and names the most repeated one."""
    def middleware(request):
        seen = Counter()

        def watch(execute, sql, params, many, context):
            seen[sql] += 1
            return execute(sql, params, many, context)
        with connection.execute_wrapper(watch):
            response = get_response(request)
        total = sum(seen.values())
        response["X-Queries"] = str(total)
        if total > BUDGET:
            sql, times = seen.most_common(1)[0]
            print(f"   over budget: {total} queries, {times} times the same: {sql[:44]}...")
        return response
    return middleware


PAGE = engines["django"].from_string(
    "{% for b in books %}<li>{{ b.title }}, {{ b.author.name }}, {{ b.other_books }} more</li>{% endfor %}")


def slow(request, n):
    return HttpResponse(PAGE.render({"books": Book.objects.order_by("id")[:n]}))


def quick(request, n):
    books = (Book.objects.select_related("author").order_by("id")
             .annotate(all_of_author=models.Count("author__books")))[:n]
    return HttpResponse("".join(f"<li>{b.title}, {b.author.name}, {b.all_of_author - 1} more</li>" for b in books))


urlpatterns = [path("slow/<int:n>/", slow), path("quick/<int:n>/", quick)]

with connection.schema_editor() as editor:
    editor.create_model(Author)
    editor.create_model(Book)
Author.objects.bulk_create([Author(name=f"Author {i}") for i in range(1, 21)])
authors = list(Author.objects.all())
Book.objects.bulk_create([Book(title=f"Book {i}", author=authors[i % 20]) for i in range(200)])

client = Client()
for url in ("/slow/10/", "/slow/100/", "/quick/10/", "/quick/100/"):
    r = client.get(url)
    print(f"{url:12} status {r.status_code}  rows {r.content.count(b'<li>'):3}  queries {r['X-Queries']}")
print("same html from both views:", client.get("/slow/10/").content == client.get("/quick/10/").content)


class Budget(TestCase):
    databases = {"default"}


try:
    with Budget().assertNumQueries(1):
        client.get("/slow/10/")
except AssertionError as error:
    print("in a test:", str(error).splitlines()[0])
