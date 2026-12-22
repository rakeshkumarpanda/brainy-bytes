# 3.7 Text-to-SQL on the customer’s warehouse
# Example "execacc" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Execution accuracy: run the gold SQL and the model's SQL on the same database and compare the RESULTS.
# Two different SQL strings can be equally right, and one small missing filter can be wrong.
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INT, amount REAL, status TEXT);
INSERT INTO customers VALUES (1,'Acme','EU'),(2,'Bolt','US'),(3,'Cora','EU');
INSERT INTO orders VALUES (1,1,400,'paid'),(2,2,450,'paid'),(3,1,300,'paid'),(4,3,120,'refunded'),(5,3,200,'paid');
""")

def fake_llm(question):
    """A rule based stand in for the model, with one realistic mistake: it forgets refunds."""
    q = question.lower()
    if "how many customers" in q:
        return "select count(id) from customers"
    if "by region" in q:
        return ("SELECT region, SUM(amount) FROM orders JOIN customers ON customers.id = orders.customer_id "
                "WHERE status = 'paid' GROUP BY region ORDER BY region DESC")
    if "average" in q:
        return "SELECT ROUND(AVG(amount), 2) FROM orders"
    return "SELECT 1"

GOLD = [  # (question, gold SQL written by the customer's analyst, does row order matter?)
    ("How many customers do we have?", "SELECT COUNT(*) FROM customers", False),
    ("Paid revenue by region", "SELECT c.region, SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.customer_id "
                               "WHERE o.status = 'paid' GROUP BY c.region", False),
    ("Average paid order value", "SELECT ROUND(AVG(amount), 2) FROM orders WHERE status = 'paid'", False),
]

def same(a, b, ordered):
    return a == b if ordered else sorted(a) == sorted(b)

exec_ok = text_ok = 0
for question, gold, ordered in GOLD:
    pred = fake_llm(question)
    want, got = db.execute(gold).fetchall(), db.execute(pred).fetchall()
    ok = same(want, got, ordered)
    exec_ok += ok
    text_ok += " ".join(pred.lower().split()) == " ".join(gold.lower().split())
    print(f"{'PASS' if ok else 'FAIL'}  {question:26s} want {want}  got {got}")
print(f"execution accuracy {exec_ok}/{len(GOLD)}   exact SQL text match {text_ok}/{len(GOLD)}")
