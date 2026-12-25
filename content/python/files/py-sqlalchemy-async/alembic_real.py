# 1.2 SQLAlchemy 2.1 and Alembic: a real database behind the API
# Example "alembic_real" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Alembic migrations on a real PostgreSQL: init, autogenerate, upgrade, change a model, downgrade.
# Needs a running PostgreSQL. pip install alembic "sqlalchemy[asyncio]" asyncpg
import io
import os
import sys
import tempfile
from contextlib import redirect_stdout

from alembic import command
from alembic.config import Config

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")
MODELS_V1 = '''
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class Author(Base):
    __tablename__ = "author"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))

class Book(Base):
    __tablename__ = "book"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"))
'''
# version 2: a new nullable column and an index, the safe kind of change on a live table
MODELS_V2 = MODELS_V1.replace('    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"))',
                              '    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"), index=True)\n'
                              '    isbn: Mapped[str | None] = mapped_column(String(13))')

project = tempfile.mkdtemp()
os.chdir(project)
sys.path.insert(0, project)
open("models.py", "w").write(MODELS_V1)


def run(fn, *args, **kw):
    """Run an Alembic command and return what it printed, without the path of the temp folder."""
    buf = io.StringIO()
    cfg.stdout = buf                                            # Alembic prints through config.stdout
    with redirect_stdout(buf):
        fn(cfg, *args, **kw)
    return buf.getvalue().replace(project + os.sep, "").strip()


cfg = Config("alembic.ini")
with redirect_stdout(io.StringIO()):
    command.init(cfg, "migrations", template="async")          # the async template: env.py uses an async engine
cfg = Config("alembic.ini")
cfg.set_main_option("sqlalchemy.url", DATABASE_URL)
env = open("migrations/env.py").read().replace("target_metadata = None",
                                               "from models import Base\ntarget_metadata = Base.metadata")
open("migrations/env.py", "w").write(env)
print("files:", sorted(os.listdir("migrations")))

# 1. Autogenerate compares the models with the empty database and writes a migration file
print(run(command.revision, message="create author and book", autogenerate=True, rev_id="0001").splitlines()[-1])
body = open([os.path.join("migrations/versions", f) for f in os.listdir("migrations/versions") if f.endswith(".py")][0]).read()
print("inside 0001, upgrade():")
up = body.split("def upgrade()")[1].split("def downgrade()")[0]
for line in up.splitlines()[1:]:
    if line.strip().startswith("op.") or "sa.Column" in line or "sa.ForeignKey" in line:
        print("   ", line.strip()[:84])
command.upgrade(cfg, "head")                                    # CREATE TABLE ... and the alembic_version row
print("current:", run(command.current))

# 2. Change the model, autogenerate again: only the difference
for mod in [m for m in sys.modules if m == "models"]:
    del sys.modules[mod]
open("models.py", "w").write(MODELS_V2)
print(run(command.revision, message="add isbn and index", autogenerate=True, rev_id="0002").splitlines()[-1])
second = open("migrations/versions/0002_add_isbn_and_index.py").read()
print("inside 0002, upgrade() and then downgrade():")
for line in second.splitlines():
    if line.strip().startswith("op."):
        print("   ", line.strip())

# 3. See the SQL without running it (offline mode), for a reviewer or a DBA
sql = run(command.upgrade, "0001:0002", sql=True)
print("the SQL of 0002, printed and not run:")
for line in sql.splitlines():
    if line.startswith(("ALTER", "CREATE INDEX", "UPDATE")):
        print("   ", line)

command.upgrade(cfg, "head")
print("history, newest first:")
print("    " + run(command.history).replace("\n", "\n    "))
command.downgrade(cfg, "-1")                                    # step back one migration
print("after downgrade -1:", run(command.current))
