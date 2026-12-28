# 7.6 Containers and Kubernetes from zero
# Program "box.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A container without Docker: one ordinary program, started behind walls that Linux itself offers.
import os, subprocess, sys

LOOK = r"""
import os, socket
names = [open(f"/proc/{p}/comm").read().strip() for p in os.listdir("/proc") if p.isdigit()]
print("   my name for this machine:", socket.gethostname())
print("   my process number:", os.getpid(), " programs I can see:", len(names) if len(names) > 9 else names)
print("   network cards:", sorted(os.listdir("/sys/class/net")))
"""

def look(title, *walls):
    print(title)
    here = os.uname().nodename
    out = subprocess.run([*walls, sys.executable, "-c", LOOK], capture_output=True, text=True, check=True).stdout
    print(out.replace(here, "(the real name)"), end="")

look("without walls")
new = ["unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net"]
inside = "mount -t sysfs none /sys; hostname tea-shop; exec \"$@\""
look("behind walls", *new, "sh", "-c", inside, "sh")
print("outside, afterwards")
print("   the name of the machine is unchanged:", os.uname().nodename != "tea-shop")
