# 1.3 Latency numbers, percentiles and estimation
# Program "one_machine.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# How many small operations per second can one machine do? Two standard tools, one Postgres and one Redis.
# Everything runs on this one computer: the tools and the servers share its processor cores.
import os
import re
import subprocess

PGBENCH = os.environ.get("PGBENCH", "/usr/lib/postgresql/16/bin/pgbench")
REDIS_PORT = os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0").split(":")[2].split("/")[0]


def out(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def nice(n):
    return f"{round(float(n), -2):>9,.0f}"               # the last digits are noise, so round to hundreds


print("processor cores on this machine:", os.cpu_count())
out(PGBENCH, "-i", "-q", "-s", "10")                     # a table with 1,000,000 accounts
for clients in (1, 8, 32):
    text = out(PGBENCH, "-S", "-M", "prepared", "-c", str(clients), "-j", "2", "-T", "5")
    rate = re.search(r"tps = ([\d.]+)", text)[1]
    wait = re.search(r"latency average = ([\d.]+)", text)[1]
    print(f"Postgres, {clients:2d} clients {nice(rate)} indexed reads a second, {float(wait):.2f} ms each")
for clients in (1, 50):
    text = out("redis-benchmark", "-p", REDIS_PORT, "-t", "get", "-n", "200000", "-c", str(clients), "--csv")
    rate = text.strip().splitlines()[-1].split(",")[1].strip('"')
    print(f"Redis,    {clients:2d} clients {nice(rate)} reads a second")
