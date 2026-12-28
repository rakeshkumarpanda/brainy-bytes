# 7.8 Security and privacy architecture
# Program "shred.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A log that nobody may change, a backup that nobody may change, and a customer who wants to be forgotten.
import json, os
import psycopg
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

db = psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True)
db.execute("""CREATE TABLE keys (customer int PRIMARY KEY, key bytea);
              CREATE TABLE events (id serial PRIMARY KEY, customer int, cents int, private bytea);
              CREATE FUNCTION no() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'events are never changed'; END $$;
              CREATE TRIGGER fixed BEFORE UPDATE OR DELETE ON events FOR EACH ROW EXECUTE FUNCTION no();""")

def buy(customer, name, street, cents):
    row = db.execute("SELECT key FROM keys WHERE customer = %s", (customer,)).fetchone()
    key = bytes(row[0]) if row else AESGCM.generate_key(256)
    if not row:
        db.execute("INSERT INTO keys VALUES (%s, %s)", (customer, key))
    nonce = os.urandom(12)
    private = nonce + AESGCM(key).encrypt(nonce, json.dumps([name, street]).encode(), str(customer).encode())
    db.execute("INSERT INTO events (customer, cents, private) VALUES (%s, %s, %s)", (customer, cents, private))

def show(events, keys):
    for customer, cents, private in events:
        try:
            box, key = bytes(private), bytes(keys[customer])
            who = json.loads(AESGCM(key).decrypt(box[:12], box[12:], str(customer).encode()))[0]
        except (KeyError, InvalidTag):
            who = "(forgotten)"
        print(f"   customer {customer}: {cents} cents, {who}")

def events(): return db.execute("SELECT customer, cents, private FROM events ORDER BY id").fetchall()
def keys(): return dict(db.execute("SELECT customer, key FROM keys").fetchall())

buy(1, "Asha", "Lake Road", 900); buy(2, "Ben", "Hill Street", 400); buy(2, "Ben", "Hill Street", 250)
backup, backup_with_keys = events(), keys()
try:
    db.execute("DELETE FROM events WHERE customer = 2")
except psycopg.Error as e:
    print("delete the rows:", e.diag.message_primary)

db.execute("DELETE FROM keys WHERE customer = 2")
print("the live system after the key of customer 2 is destroyed")
show(events(), keys())
print("   sales are still right:", db.execute("SELECT sum(cents) FROM events").fetchone()[0], "cents")
print("the old backup, opened with the keys of today")
show(backup, keys())
print("the old backup, if the keys were saved in it as well")
show(backup, backup_with_keys)
