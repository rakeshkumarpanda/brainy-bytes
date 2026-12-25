# 3.6 Partitioning and sharding
# Program "slots.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A real Redis Cluster of three servers. We look at the slots, at the redirections, and move one slot while it is in use.
import binascii
import os
import shutil
import subprocess
import tempfile
import time

import redis

PORTS = [int(os.environ.get("SD_HTTP_PORT", "8601")) + i for i in range(3)]


def slot(key):
    """Only the part in curly brackets counts, if there is one."""
    a = key.find("{")
    b = key.find("}", a + 1)
    if a >= 0 and b > a + 1:
        key = key[a + 1:b]
    return binascii.crc_hqx(key.encode(), 0) % 16384


folder = tempfile.mkdtemp()
servers = []
try:
    for port in PORTS:
        os.mkdir(f"{folder}/{port}")
        servers.append(subprocess.Popen(["redis-server", "--port", str(port), "--bind", "127.0.0.1", "--cluster-enabled", "yes",
                                         "--dir", f"{folder}/{port}", "--save", ""], stdout=subprocess.DEVNULL))
    nodes = [redis.Redis(port=p, decode_responses=True) for p in PORTS]
    for n in nodes:
        while True:
            try:
                n.ping()
                break
            except redis.ConnectionError:
                time.sleep(0.05)
    for i, n in enumerate(nodes):
        n.execute_command("CLUSTER ADDSLOTSRANGE", i * 5462, min(i * 5462 + 5461, 16383))
        n.execute_command("CLUSTER SET-CONFIG-EPOCH", i + 1)
        nodes[0].execute_command("CLUSTER MEET", "127.0.0.1", PORTS[i])
    while any("cluster_state:ok" not in str(n.execute_command("CLUSTER INFO")).replace("'", "").replace(": ", ":") for n in nodes):
        time.sleep(0.1)
    ids = [n.execute_command("CLUSTER MYID") for n in nodes]

    def ask(node, *command):
        """Send a command as it is, without the help of a cluster client, and show what comes back."""
        try:
            return nodes[node].execute_command(*command)
        except redis.ResponseError as e:
            text = str(e)
            for i, p in enumerate(PORTS):
                text = text.replace(f"127.0.0.1:{p}", f"server {i}")
            return f"{type(e).__name__}: {text}"

    print("slot of basket:42 by hand", slot("basket:42"), "and by Redis", nodes[0].execute_command("CLUSTER KEYSLOT", "basket:42"))
    home = slot("basket:42") // 5462
    print("asking server", (home + 1) % 3, "->", ask((home + 1) % 3, "SET", "basket:42", "milk"))
    print("asking server", home, "->", ask(home, "SET", "basket:42", "milk"))
    print("two keys at once:   ", ask(slot("user:42:name") // 5462, "MSET", "user:42:name", "Asha", "user:42:city", "Pune"))
    same = slot("{user:42}")
    print("with a common part: ", ask(same // 5462, "MSET", "{user:42}:name", "Asha", "{user:42}:city", "Pune"), "in slot", same)

    old, new = same // 5462, (same // 5462 + 1) % 3
    print(f"moving slot {same} from server {old} to server {new}")
    nodes[new].execute_command("CLUSTER SETSLOT", same, "IMPORTING", ids[old])
    nodes[old].execute_command("CLUSTER SETSLOT", same, "MIGRATING", ids[new])
    nodes[old].execute_command("MIGRATE", "127.0.0.1", PORTS[new], "{user:42}:name", 0, 1000)
    print("   city, not moved yet:", ask(old, "GET", "{user:42}:city"))
    print("   name, already gone: ", ask(old, "GET", "{user:42}:name"))
    nodes[old].execute_command("MIGRATE", "127.0.0.1", PORTS[new], "{user:42}:city", 0, 1000)
    for i in (new, old):
        nodes[i].execute_command("CLUSTER SETSLOT", same, "NODE", ids[new])
    print("   after the move:     ", ask(old, "GET", "{user:42}:name"))
    print("   the new home says:  ", ask(new, "GET", "{user:42}:name"))
finally:
    for s in servers:
        s.kill()
        s.wait()
    shutil.rmtree(folder, ignore_errors=True)
