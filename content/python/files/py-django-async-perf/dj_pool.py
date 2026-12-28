# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
# Example "dj_pool" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# How often does Django open a connection to PostgreSQL? Three settings, the same 120 requests, a real server.
# Needs Linux, macOS or WSL. pip install django "psycopg[binary,pool]" uvicorn gunicorn httpx
import asyncio
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx

PORT = os.environ.get("APP_PORT", "8000")
os.environ.setdefault("PG_DSN", "postgresql://postgres:postgres@localhost:5432/bookshop")
SITE = '''
import json
import os
from urllib.parse import urlsplit

from django.conf import settings

PG = urlsplit(os.environ["PG_DSN"])
DB = {"ENGINE": "django.db.backends.postgresql", "NAME": PG.path[1:], "USER": PG.username, "PASSWORD": PG.password or "",
      "HOST": PG.hostname, "PORT": PG.port, **json.loads(os.environ["HOW"])}
settings.configure(ROOT_URLCONF=__name__, ALLOWED_HOSTS=["127.0.0.1"], SECRET_KEY="demo-only", DATABASES={"default": DB})
from django.core.asgi import get_asgi_application
from django.core.wsgi import get_wsgi_application
from django.db import connection
from django.http import HttpResponse
from django.urls import path


def page(request):
    with connection.cursor() as c:
        c.execute("SELECT pg_backend_pid(), pg_sleep(0.02)")
        pid = c.fetchone()[0]
        c.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()")
        return HttpResponse(f"{pid} {c.fetchone()[0]}")


urlpatterns = [path("", page), path("up/", lambda request: HttpResponse("ok"))]
wsgi, asgi = get_wsgi_application(), get_asgi_application()
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "site_file.py"), "w") as f:
    f.write(SITE)
WSGI = ["gunicorn", "site_file:wsgi", "--bind", f"127.0.0.1:{PORT}", "--threads", "4", "--log-level", "error"]
ASGI = ["uvicorn", "site_file:asgi", "--port", PORT, "--no-access-log", "--lifespan", "off", "--log-level", "error"]
url = f"http://127.0.0.1:{PORT}/"


async def load(n, at_once):
    gate = asyncio.Semaphore(at_once)
    async with httpx.AsyncClient(timeout=60) as client:
        async def one():
            async with gate:
                r = await client.get(url)
                assert r.status_code == 200, r.text[:300]
                return map(int, r.text.split())
        return [tuple(x) for x in await asyncio.gather(*[one() for _ in range(n)])]


def case(title, command, how):
    server = subprocess.Popen([sys.executable, "-m", *command], cwd=folder, env={**os.environ, "HOW": how})
    for _ in range(100):
        try:
            httpx.get(url + "up/")
            break
        except httpx.TransportError:
            time.sleep(0.1)
    rows = asyncio.run(load(120, 24))
    most = max(n for _, n in rows)                    # a closed one can be counted for a moment longer, so not to the last digit
    print(f"{title:44} {len({pid for pid, _ in rows}):3} connections opened, {'about 4' if most < 8 else 'more than 20' if most > 20 else most} at the same time")
    server.send_signal(signal.SIGTERM)
    server.wait(timeout=15)


case("WSGI, 4 threads, nothing set", WSGI, "{}")
case("WSGI, 4 threads, CONN_MAX_AGE = 60", WSGI, '{"CONN_MAX_AGE": 60}')
case("ASGI, nothing set", ASGI, "{}")
case("ASGI, pool with at most 4", ASGI, '{"OPTIONS": {"pool": {"min_size": 2, "max_size": 4}}}')
