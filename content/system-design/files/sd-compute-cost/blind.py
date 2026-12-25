# 7.7 Compute, autoscaling and cost
# Program "blind.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Four connections to the database, and more and more customers. What does the processor meter show?
import os, queue, threading, time
import psycopg

CONNECTIONS, WORK = 4, 0.1                                  # each question keeps the database connection for 0.1 s
pool = queue.Queue()
for _ in range(CONNECTIONS):
    pool.put(psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True))

def round_(rate, seconds=3):
    waits, lock = [], threading.Lock()
    def request():
        t = time.perf_counter()
        c = pool.get()                                      # wait here until a connection is free
        waited = time.perf_counter() - t
        c.execute("SELECT pg_sleep(%s)", (WORK,))           # the database works, our own processor does nothing
        pool.put(c)
        with lock:
            waits.append(waited)
    cpu, start, threads, most = time.process_time(), time.perf_counter(), [], 0
    for i in range(int(rate * seconds)):
        time.sleep(max(0, start + i / rate - time.perf_counter()))
        t = threading.Thread(target=request); t.start(); threads.append(t)
        most = max(most, sum(x.is_alive() for x in threads[-200:]))
    for t in threads: t.join()
    share = (time.process_time() - cpu) / (time.perf_counter() - start)
    return share, max(waits), most

print(f"room for {CONNECTIONS / WORK:.0f} requests per second")
for rate in (20, 60):
    share, wait, most = round_(rate)
    print(f"{rate} per second: processor {'below 25%' if share < 0.25 else 'busy'}, longest wait "
          f"{'under 0.1 s' if wait < 0.1 else f'about {wait:.0f} s'}, most requests inside at once: "
          f"{'under 10' if most < 10 else f'about {round(most, -1)}'}")
