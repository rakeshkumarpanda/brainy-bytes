# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
# Example "dj_async" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# The same Django page under WSGI and ASGI: three partners one after the other or together, and 40 visitors at once.
# Needs Linux, macOS or WSL. pip install django uvicorn gunicorn httpx
import asyncio
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx

PORT = os.environ.get("APP_PORT", "8000")
SITE = '''
import asyncio
import threading
import time

from django.conf import settings

settings.configure(ROOT_URLCONF=__name__, ALLOWED_HOSTS=["127.0.0.1"], SECRET_KEY="demo-only")
from django.core.asgi import get_asgi_application
from django.core.wsgi import get_wsgi_application
from django.http import HttpResponse
from django.urls import path


async def partner(name):
    await asyncio.sleep(0.2)                         # stands for an HTTP call with httpx to another service
    return name


def answer(text):
    return HttpResponse(text, headers={"X-Threads": threading.active_count()})       # threads in this process now


async def one_by_one(request):
    return answer(await partner("stock ") + await partner("price ") + await partner("rating"))


async def together(request):
    return answer(" ".join(await asyncio.gather(partner("stock"), partner("price"), partner("rating"))))


def sync_page(request):
    time.sleep(0.2)                                  # the same waiting in the old style
    return answer("ok")


urlpatterns = [path("one/", one_by_one), path("together/", together), path("sync/", sync_page)]
wsgi, asgi = get_wsgi_application(), get_asgi_application()
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "site_file.py"), "w") as f:
    f.write(SITE)
WSGI = ["gunicorn", "site_file:wsgi", "--bind", f"127.0.0.1:{PORT}", "--threads", "4", "--log-level", "error"]
ASGI = ["uvicorn", "site_file:asgi", "--port", PORT, "--no-access-log", "--lifespan", "off", "--log-level", "error"]


async def visit(path, n):
    async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{PORT}", timeout=60) as client:
        begin = time.perf_counter()
        answers = await asyncio.gather(*[client.get(path) for _ in range(n)])
        assert all(a.status_code == 200 for a in answers)
        return time.perf_counter() - begin, max(int(a.headers["X-Threads"]) for a in answers)


def case(title, command, visits):
    server = subprocess.Popen([sys.executable, "-m", *command], cwd=folder)
    for _ in range(100):
        try:
            httpx.get(f"http://127.0.0.1:{PORT}/sync/")
            break
        except httpx.TransportError:
            time.sleep(0.1)
    print(title)
    for path, n in visits:
        seconds, threads = asyncio.run(visit(path, n))
        print(f"   {n:2} x {path:10} {seconds:4.1f} s   threads: {'under 10' if threads < 10 else 'one for each visitor' if threads >= n else threads}")
    server.send_signal(signal.SIGTERM)
    server.wait(timeout=15)


case("gunicorn, WSGI, 1 process with 4 threads", WSGI, [("/one/", 1), ("/together/", 1), ("/sync/", 40), ("/together/", 40)])
case("uvicorn, ASGI, 1 process", ASGI, [("/together/", 1), ("/together/", 40), ("/sync/", 40)])
