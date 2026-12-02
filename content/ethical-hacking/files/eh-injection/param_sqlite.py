# 2.1 Injection defence: parameterised queries, safe commands and detection (OWASP A05:2025)
# Example "param_sqlite" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Parameterised queries with Python's built in sqlite3 (an in memory database with made up rows)
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT)")
db.executemany("INSERT INTO customers (name, city) VALUES (?, ?)",
               [("Asha", "Pune"), ("O'Brien", "Dublin"), ("Ravi", "Chennai")])

def find_glued(name):                      # DO NOT do this: text glued into the query
    return db.execute("SELECT name, city FROM customers WHERE name = '" + name + "'").fetchall()

def find_safe(name):                       # placeholder, value sent separately
    return db.execute("SELECT name, city FROM customers WHERE name = ?", (name,)).fetchall()

for who in ["Asha", "O'Brien"]:
    try:
        print("glued", who, "->", find_glued(who))
    except sqlite3.Error as e:
        print("glued", who, "-> database error:", e)
    print("safe ", who, "->", find_safe(who))
