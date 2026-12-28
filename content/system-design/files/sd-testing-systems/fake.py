# 6.9 Testing distributed systems
# Example "fake" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The same small test against a stand-in that we wrote ourselves, and against a real database.
import sqlite3

class FakeStore:                                   # quick, polite, and only as clever as we were
    def __init__(self):
        self.rows = []
    def add(self, email):
        self.rows.append(email)
    def count(self):
        return len(self.rows)

class SqlStore:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("create table users (email text unique)")
    def add(self, email):
        self.db.execute("insert into users values (?)", (email,))
    def count(self):
        return self.db.execute("select count(*) from users").fetchone()[0]

def register(store, email):                        # the code that we want to test
    store.add(email.strip())
    return "welcome"

def check(make):
    store = make()
    results = []
    for email in ("rao@mail.example", " lee@mail.example ", "rao@mail.example"):
        try:
            results.append(register(store, email))
        except Exception as e:
            results.append(f"crashed: {e}")
    return results, store.count()

for make in (FakeStore, SqlStore):
    print(make.__name__, *check(make), sep="\n   ")
