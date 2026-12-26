# 3.2 Django 6 in production: settings, static files, CSP, migrations
# Example "dj_static" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Static files with a hash in their name, served by WhiteNoise, across two releases.
# pip install django whitenoise
import json
import os
import re
import subprocess
import sys
import tempfile

FILES = {"site_file.py": '''
import sys
from pathlib import Path

import django
from django.conf import settings

HERE = Path(__file__).parent
settings.configure(
    SECRET_KEY="demo-only", ALLOWED_HOSTS=["testserver"], ROOT_URLCONF=__name__,
    INSTALLED_APPS=["django.contrib.staticfiles"], STATIC_URL="/static/", STATIC_ROOT=HERE / "collected", STATICFILES_DIRS=[HERE / "assets"],
    STORAGES={"staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}},
    MIDDLEWARE=["django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware"],
    TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates"}])
django.setup()
from django.http import HttpResponse
from django.template import engines
from django.urls import path


def page(request):
    name = request.GET.get("file", "shop.css")
    return HttpResponse(engines["django"].from_string("{% load static %}{% static name %}").render({"name": name}))


urlpatterns = [path("", page)]
if __name__ == "__main__" and sys.argv[1] == "collect":
    from django.core.management import call_command
    call_command("collectstatic", interactive=False, verbosity=0)
elif __name__ == "__main__":
    from django.test import Client
    client = Client(raise_request_exception=False)
    for url in sys.argv[2:]:
        r = client.get(url, headers={"Accept-Encoding": "gzip"})
        body = b"".join(r.streaming_content) if r.streaming else r.content
        print(r.status_code, "|", r.get("Cache-Control"), "|", r.get("Content-Encoding"), "|", len(body), "|", body[:60].decode(errors="ignore"))
''', "assets/shop.css": "body { background: url(logo.svg) }\n" + ".book { color: navy }\n" * 200, "assets/logo.svg": "<svg></svg>"}
folder = tempfile.mkdtemp()


def write(name, text):
    os.makedirs(os.path.dirname(os.path.join(folder, name)), exist_ok=True)
    with open(os.path.join(folder, name), "w") as f:
        f.write(text)


def run(*args):
    r = subprocess.run([sys.executable, "site_file.py", *args], cwd=folder, capture_output=True, text=True)
    return [line.split(" | ") for line in (r.stdout or r.stderr[-300:]).splitlines()]


def release(css):
    write("assets/shop.css", css)
    run("collect")
    manifest = json.load(open(os.path.join(folder, "collected/staticfiles.json")))
    return "/static/" + manifest["paths"]["shop.css"]


for name, text in FILES.items():
    write(name, text)
css = FILES["assets/shop.css"]
first = release(css)
print("release 1, the template writes:", run("get", "/")[0][4])
print("files after collectstatic:", sorted(os.listdir(os.path.join(folder, "collected"))))
inside = open(os.path.join(folder, "collected", first.split("/")[-1])).readline().strip()
print("inside the new css:", inside)

second = release(css.replace("navy", "teal"))
print("release 2, the template writes:", run("get", "/")[0][4])
print("same name as before:", first == second)
print("what the browser gets")
for title, url in (("name with hash", second), ("plain name", "/static/shop.css"), ("css of release 1", first)):
    status, cache, encoding, size, _ = run("get", url)[0]
    print(f"   {title:17} {status}  Cache-Control: {cache:40} {encoding}, about {round(int(size), -2)} of {len(css)} bytes")
print("a file name with a typing mistake:", "status", run("get", "/?file=shopp.css")[0][0])
