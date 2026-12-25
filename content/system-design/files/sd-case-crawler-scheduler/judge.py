# 8.9 Design a web crawler and a job scheduler
# Program "judge.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A tiny judge: run small programs of strangers with limits and compare their output. Linux or macOS, for learning only.
import resource
import subprocess
import sys
import tempfile
import time

CPU, WALL, MEMORY = 1, 3, 512 * 1024 * 1024                     # seconds of work, seconds on the clock, bytes

SENT = {
    "right": "n = int(input())\nprint(n * (n + 1) // 2)",
    "wrong": "n = int(input())\nprint(n * n // 2)",
    "never ends": "while True: pass",
    "sleeps": "import time\ntime.sleep(60)",
    "too hungry": "x = bytearray(2 * 1024 ** 3)\nprint(len(x))",
    "crashes": "print(1 // 0)",
    "talks too much": "while True: print('la' * 1000)",
}
TESTS = [("10", "55"), ("1", "1")]


def limits():                                                   # runs in the new process, before the strange program begins
    resource.setrlimit(resource.RLIMIT_CPU, (CPU, CPU))
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
    resource.setrlimit(resource.RLIMIT_FSIZE, (100_000, 100_000))


def judge(program):
    for given, wanted in TESTS:
        with tempfile.TemporaryDirectory() as room, open(room + "/out", "w+") as out:
            try:
                p = subprocess.run([sys.executable, "-I", "-c", program], input=given, stdout=out, stderr=subprocess.PIPE,
                                   text=True, cwd=room, env={}, timeout=WALL, preexec_fn=limits)
            except subprocess.TimeoutExpired:
                return "time on the clock is over"
            out.seek(0)
            said = out.read(100_001)
        if p.returncode in (-9, -24):
            return "time of the processor is over"
        if len(said) >= 100_000:
            return "too much output"
        if "MemoryError" in p.stderr:
            return "memory is over"
        if p.returncode:
            return "stopped with an error"
        if said.strip() != wanted:
            return f"wrong answer for {given}"
    return "accepted"


start = time.monotonic()
for name, program in SENT.items():
    print(f"{name:15s} {judge(program)}")
print("the judge itself is still alive:", time.monotonic() - start < 30)
