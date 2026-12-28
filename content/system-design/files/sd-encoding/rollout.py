# 3.4 Encoding and schema evolution
# Program "rollout.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Renaming a column while an old and a new version of the program are running at the same time.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres"), autocommit=True)


def old_program(name):                                          # knows only the column name
    db.execute("INSERT INTO person (name) VALUES (%s)", (name,))
    return [r[0] for r in db.execute("SELECT name FROM person ORDER BY id")]


def new_program(name):                                          # knows only the column full_name
    db.execute("INSERT INTO person (full_name) VALUES (%s)", (name,))
    return [r[0] for r in db.execute("SELECT full_name FROM person ORDER BY id")]


def attempt(label, program, name):
    try:
        print(f"  {label}: {program(name)}")
    except psycopg.Error as e:
        print(f"  {label}: {str(e).splitlines()[0]}")


START = "DROP TABLE IF EXISTS person; CREATE TABLE person (id serial, name text); INSERT INTO person (name) VALUES ('Asha')"

print("rename in one step")
db.execute(START)
db.execute("ALTER TABLE person RENAME COLUMN name TO full_name")
attempt("old program", old_program, "Bilal")
attempt("new program", new_program, "Chen")

print("expand, copy, contract")
db.execute(START)
db.execute("ALTER TABLE person ADD COLUMN full_name text")      # expand: nobody is disturbed
db.execute("""
    CREATE FUNCTION keep_both() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        NEW.full_name := coalesce(NEW.full_name, NEW.name);
        NEW.name := coalesce(NEW.name, NEW.full_name);
        RETURN NEW;
    END $$;
    CREATE TRIGGER keep_both BEFORE INSERT ON person FOR EACH ROW EXECUTE FUNCTION keep_both();
""")
db.execute("UPDATE person SET full_name = name WHERE full_name IS NULL")         # copy the old rows
attempt("old program", old_program, "Bilal")
attempt("new program", new_program, "Chen")
attempt("old program", old_program, "Dina")
db.execute("DROP TRIGGER keep_both ON person; ALTER TABLE person DROP COLUMN name")      # contract: only when
attempt("new program", new_program, "Emil")                                     # no old program is left
