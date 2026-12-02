# 2.2 Endpoint monitoring: Sysmon, EDR, osquery and hunting on laptops and servers
# Example "osquery_sql" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# osquery lets you ask a computer questions in SQL. Here a tiny copy of two of its tables lives in SQLite (made up rows).
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE processes (pid INT, name TEXT, path TEXT, on_disk INT)")
db.execute("CREATE TABLE listening_ports (pid INT, port INT, address TEXT)")
db.executemany("INSERT INTO processes VALUES (?,?,?,?)", [
    (1, "systemd", "/usr/lib/systemd/systemd", 1), (812, "sshd", "/usr/sbin/sshd", 1),
    (944, "nginx", "/usr/sbin/nginx", 1), (1377, "kworkerd", "/tmp/.x/kworkerd", 0)])
db.executemany("INSERT INTO listening_ports VALUES (?,?,?)", [
    (812, 22, "0.0.0.0"), (944, 443, "0.0.0.0"), (1377, 4444, "0.0.0.0")])

print("Programs whose file was deleted after starting:")
for row in db.execute("SELECT pid, name, path FROM processes WHERE on_disk = 0"):
    print("  ", row)
print("Who listens on which port:")
q = "SELECT p.name, l.port, p.path FROM listening_ports l JOIN processes p USING (pid) ORDER BY l.port"
for row in db.execute(q):
    print("  ", row)
