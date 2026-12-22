# 3.7 Text-to-SQL on the customer’s warehouse
# Example "rls" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Row level security comes from the user, never from the model. The app builds a per session view
# from the region in the user's identity token. The model may only query the view.
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE orders (id INTEGER PRIMARY KEY, region TEXT, amount REAL, status TEXT);
INSERT INTO orders VALUES (1,'EU',400,'paid'),(2,'US',450,'paid'),(3,'EU',300,'paid'),(4,'US',900,'paid');
""")
REGIONS = {"EU", "US", "APAC"}

def session(user_claims):
    region = user_claims["region"]
    if region not in REGIONS:                       # a value from the IdP, still checked against a list
        raise ValueError("unknown region")
    db.execute("DROP VIEW IF EXISTS my_orders")
    db.execute(f"CREATE TEMP VIEW my_orders AS SELECT * FROM orders WHERE region = '{region}'")

model_sql = "SELECT COUNT(*), SUM(amount) FROM my_orders"
for user in ({"name": "eva", "region": "EU"}, {"name": "sam", "region": "US"}):
    session(user)
    print(user["name"], user["region"], "->", db.execute(model_sql).fetchone())

session({"name": "eva", "region": "EU"})
sneaky = "SELECT COUNT(*), SUM(amount) FROM my_orders WHERE region = 'US'"
print("eva asks for US rows ->", db.execute(sneaky).fetchone(), "(the view holds no US rows to find)")
