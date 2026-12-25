# 7.6 Containers and Kubernetes from zero
# Program "limits.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two promises that the Linux kernel keeps for every container: how much memory, and how much processor time.
import os, signal, subprocess, sys, time

ROOT = "/sys/fs/cgroup"
V2 = os.path.exists(ROOT + "/cgroup.controllers")          # newer systems have version 2, older ones version 1

def group(kind, name):
    path = f"{ROOT}/{name}" if V2 else f"{ROOT}/{kind}/{name}"
    if V2:
        write(ROOT + "/cgroup.subtree_control", f"+{kind}")
    os.makedirs(path, exist_ok=True)
    return path

def write(path, text):
    with open(path, "w") as f:
        f.write(str(text))

def run_in(path, program):
    # the child waits on its first line until we have put it into the group
    child = subprocess.Popen([sys.executable, "-c", "input()\n" + program], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    write(path + "/cgroup.procs", child.pid)
    out, _ = child.communicate("go\n")
    return child.returncode, out.strip().splitlines()

HUNGRY = """
held = []
for i in range(1, 21):
    held.append(bytearray(b"x") * 10_000_000)      # ten million bytes, really written
    print(i * 10, flush=True)
"""
mem = group("memory", "sd-memory")
write(mem + ("/memory.max" if V2 else "/memory.limit_in_bytes"), 100_000_000)
code, lines = run_in(mem, HUNGRY)
print("memory limit 100 MB, the program wants 200 MB")
print("   last size it reported:", lines[-1], "MB")
print("   it ended with signal:", signal.Signals(-code).name if code < 0 else code)

BUSY = """
import time
start = time.perf_counter()
while time.perf_counter() - start < 3:
    pass
print(round(time.process_time(), 1))
"""
cpu = group("cpu", "sd-cpu")
for share in (100, 50, 20):                                # thousandths of a second in each tenth of a second
    if V2:
        write(cpu + "/cpu.max", f"{share * 1000} 100000")
    else:
        write(cpu + "/cpu.cfs_quota_us", share * 1000)
    before = int(open(cpu + "/cpu.stat").read().split("nr_throttled ")[1].split()[0])
    code, lines = run_in(cpu, BUSY)
    after = int(open(cpu + "/cpu.stat").read().split("nr_throttled ")[1].split()[0])
    print(f"limit {share:3d} ms of every 100 ms: 3 seconds on the clock, about {lines[-1]} s of work, stopped {'often' if after - before > 5 else 'hardly ever'}")
os.rmdir(mem)
os.rmdir(cpu)
