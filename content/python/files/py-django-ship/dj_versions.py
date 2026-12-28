# 3.2 Django 6 in production: settings, static files, CSP, migrations
# Example "dj_versions" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# During a deploy the old and the new code use the same table. Which changes can the old code live with?
# pip install django "psycopg[binary]"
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
from django.db import connection, migrations, models, transaction
from django.db.migrations.state import ProjectState
from django.db.utils import DatabaseError


class Book(models.Model):                                    # the code of version 1, it stays the same in this whole program
    title = models.CharField(max_length=80)
    blurb = models.TextField(default="")


def fresh():
    """The table and the state of version 1."""
    with connection.cursor() as c:
        c.execute("DROP TABLE IF EXISTS shop_book")
    state = ProjectState()
    first = migrations.CreateModel("Book", [("id", models.BigAutoField(primary_key=True)), ("title", models.CharField(max_length=80)),
                                            ("blurb", models.TextField(default=""))])
    return run(first, state)


def run(operation, state):
    after = state.clone()
    operation.state_forwards("shop", after)
    with connection.schema_editor() as editor:
        operation.database_forwards("shop", editor, state, after)
    return after


def old_code():
    """What version 1 does all day: write a book, read all books."""
    result = []
    for name, work in (("writes", lambda: Book.objects.create(title="Dune")), ("reads", lambda: list(Book.objects.all()))):
        try:
            with transaction.atomic():
                work()
            result.append(f"{name}: ok")
        except DatabaseError as error:
            result.append(f"{name}: {type(error).__name__}, {str(error).splitlines()[0][:62]}")
    return "   ".join(result)


def case(title, *operations):
    state = fresh()
    Book.objects.create(title="old row")
    for operation in operations:
        state = run(operation, state)
    print(f"{title}\n    version 1 {old_code()}")


pages = models.IntegerField
case("1. a new column, may be empty", migrations.AddField("Book", "pages", pages(null=True)))
case("2. a new column with default=0", migrations.AddField("Book", "pages", pages(default=0)))
case("3. a new column with db_default=0", migrations.AddField("Book", "pages", pages(db_default=0)))
case("4. a column is removed", migrations.RemoveField("Book", "blurb"))
case("5. a column is renamed", migrations.RenameField("Book", "blurb", "summary"))
case("6. removed from the code, still in the table", migrations.SeparateDatabaseAndState(state_operations=[migrations.RemoveField("Book", "blurb")]))


class BookV2(models.Model):                                  # version 2 no longer knows blurb
    title = models.CharField(max_length=80)

    class Meta:
        db_table = "shop_book"


def new_code():
    try:
        with transaction.atomic():
            BookV2.objects.create(title="Solaris")
        return "ok"
    except DatabaseError as error:
        return f"{type(error).__name__}, {str(error).splitlines()[0][:70]}"


print("now version 2 writes into the table of step 6, which still has the column blurb")
print("    without a default in the database:", new_code())
state = fresh()
run(migrations.AlterField("Book", "blurb", models.TextField(db_default="")), state)
print("    after AlterField to db_default='':", new_code())
