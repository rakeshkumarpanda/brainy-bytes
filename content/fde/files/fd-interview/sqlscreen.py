# 6.6 FDE interviews and the decomposition round
# Example "sqlscreen" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A timed SQL screen: revenue per region from paid orders, keeping regions with no paid orders.
# The trap: a filter in WHERE turns a LEFT JOIN back into an inner join and drops the empty region.
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, amount INTEGER, status TEXT);
INSERT INTO customers VALUES (1, 'Made up bakery', 'North'), (2, 'Made up garage', 'South'), (3, 'Made up clinic', 'West');
INSERT INTO orders VALUES (1, 1, 100, 'paid'), (2, 1, 50, 'refunded'), (3, 2, 200, 'paid'), (4, 3, 80, 'refunded');
""")
wrong = """
SELECT c.region, COALESCE(SUM(o.amount), 0) AS revenue
FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
WHERE o.status = 'paid'
GROUP BY c.region ORDER BY revenue DESC"""
right = """
SELECT c.region, COALESCE(SUM(o.amount), 0) AS revenue
FROM customers c LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'paid'
GROUP BY c.region ORDER BY revenue DESC, c.region"""
print("filter in WHERE:", db.execute(wrong).fetchall())
print("filter in ON:   ", db.execute(right).fetchall())
