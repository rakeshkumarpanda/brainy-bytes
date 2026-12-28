# 3.2 Django 6 in production: settings, static files, CSP, migrations
# Example "dj_settings" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Settings from the environment: what the deploy check says, what DEBUG shows to strangers, and how to change the secret key.
# pip install django
import os
import re
import subprocess
import sys
import tempfile

FILES = {"manage.py": '''
import sys
from django.core.management import execute_from_command_line
execute_from_command_line(sys.argv)
''', "site_settings.py": '''
import os

from django.core.exceptions import ImproperlyConfigured


def need(name):
    value = os.environ.get(name)
    if not value:
        raise ImproperlyConfigured(f"{name} is not set")        # stop now, not at the first visitor
    return value


DEBUG = os.environ.get("DEBUG") == "yes"                      # nothing said means off
SECRET_KEY = "only-for-my-laptop" if DEBUG else need("SECRET_KEY")
SECRET_KEY_FALLBACKS = os.environ.get("OLD_SECRET_KEYS", "").split()
ALLOWED_HOSTS = ["*"] if DEBUG else need("ALLOWED_HOSTS").split(",")
ROOT_URLCONF = "site_urls"
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
              "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
              "django.middleware.clickjacking.XFrameOptionsMiddleware"]
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600                                # start small, a year when all is well
    SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]   # subdomains and preload: decided later, on purpose
''', "site_urls.py": '''
from django.urls import path


def pay(request):
    card_number = "4111 1111 1111 1111"
    discount = {}["summer"]                                   # a mistake


urlpatterns = [path("pay/", pay)]
''', "ask.py": '''
import sys
import django
django.setup()
from django.core import signing
from django.test import Client

if sys.argv[1] == "page":
    page = Client(raise_request_exception=False).get("/pay/", secure=True).content.decode()
    print(f"{len(page):6} characters, shows the card number: {'4111 1111' in page}, shows the source: {'a mistake' in page}")
elif sys.argv[1] == "sign":
    print(signing.dumps({"user": 7}))
else:
    try:
        print(signing.loads(sys.argv[2]))
    except signing.BadSignature as error:
        print(type(error).__name__)
'''}
folder = tempfile.mkdtemp()
for name, text in FILES.items():
    with open(os.path.join(folder, name), "w") as f:
        f.write(text.lstrip())
KEY, NEW = "k7-" + "first-key" * 4 + "Qz!81x_mP9#vL2dR4tY6", "n3-" + "second-key" * 4 + "Wd?52c_bT8%hJ7sF1gE0"
GOOD = {"SECRET_KEY": KEY, "ALLOWED_HOSTS": "shop.example,testserver"}


def run(*args, **env):
    r = subprocess.run([sys.executable, *args], cwd=folder, capture_output=True, text=True,
                       env={"PATH": os.environ["PATH"], "DJANGO_SETTINGS_MODULE": "site_settings", **env})
    return (r.stdout or r.stderr).strip()


print("no variables at all:", run("manage.py", "check").splitlines()[-1].split(": ", 1)[1])
bad = run("manage.py", "check", "--deploy", "--fail-level", "ERROR", DEBUG="yes")
print("check --deploy with the settings of a laptop:")
for number, text in re.findall(r"\(security\.(W\d+)\) (.+)", bad):
    print("  ", number, " ".join(text.split()[:11]), "...")
print("check --deploy with the settings of production:", run("manage.py", "check", "--deploy", **GOOD))

print("an error in a view")
print("   DEBUG on: ", run("ask.py", "page", DEBUG="yes"))
print("   DEBUG off:", run("ask.py", "page", **GOOD))

ticket = run("ask.py", "sign", **GOOD)                          # a session, a link to reset a password: all signed with the key
print("the secret key is changed, and a visitor comes with something signed yesterday")
print("   only the new key:       ", run("ask.py", "read", ticket, **{**GOOD, "SECRET_KEY": NEW}))
print("   old key in FALLBACKS:   ", run("ask.py", "read", ticket, **{**GOOD, "SECRET_KEY": NEW, "OLD_SECRET_KEYS": KEY}))
