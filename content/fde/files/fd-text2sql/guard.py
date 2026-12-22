# 3.7 Text-to-SQL on the customer’s warehouse
# Example "guard" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Check model written SQL before it runs: one statement, read only, allowed tables, a row cap,
# a look at the query plan, and a timeout. The database here is a made up shop in SQLite.
import re, sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INT, order_date TEXT, amount REAL, status TEXT);
CREATE TABLE payroll (employee_id INT, salary REAL);
CREATE INDEX orders_date ON orders(order_date);
INSERT INTO customers VALUES (1,'Acme','EU'),(2,'Bolt','US'),(3,'Cora','EU');
INSERT INTO orders VALUES (1,1,'2026-03-02',400,'paid'),(2,2,'2026-03-05',450,'paid'),
  (3,1,'2026-03-09',300,'paid'),(4,3,'2026-03-20',120,'refunded'),(5,3,'2026-04-01',200,'paid');
""")
db.execute("PRAGMA query_only = ON")                 # this connection can never write
ALLOWED = {"customers", "orders"}
FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|pragma|replace)\b", re.I)

def guard(sql, row_cap=100, budget=20000):
    sql = sql.strip().rstrip(";")
    if ";" in sql:
        return "BLOCK: more than one statement"
    if not re.match(r"(?is)^\s*(select|with)\b", sql) or FORBIDDEN.search(sql):
        return "BLOCK: not a read only query"
    tables = {t.lower() for t in re.findall(r"(?i)\b(?:from|join)\s+(\w+)", sql)}
    if tables - ALLOWED:
        return f"BLOCK: table not allowed {sorted(tables - ALLOWED)}"
    capped = f"SELECT * FROM ({sql}) LIMIT {row_cap}"
    plan = [row[-1] for row in db.execute("EXPLAIN QUERY PLAN " + capped)]
    steps = [0]
    def tick():
        steps[0] += 1000
        return steps[0] > budget                     # True stops the query: the timeout
    db.set_progress_handler(tick, 1000)
    try:
        rows = db.execute(capped).fetchall()
    finally:
        db.set_progress_handler(None, 1000)
    return f"RUN  plan={plan}  rows={rows}"

tests = [
    "SELECT c.region, SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.customer_id WHERE o.status = 'paid' GROUP BY c.region",
    "SELECT * FROM payroll",
    "DELETE FROM orders",
    "SELECT 1; DROP TABLE orders",
    "SELECT COUNT(*) FROM orders WHERE order_date >= '2026-03-01' AND order_date < '2026-04-01'",
]
for sql in tests:
    print(sql[:60].ljust(60), "->", guard(sql))
