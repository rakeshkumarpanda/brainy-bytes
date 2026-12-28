# 3.2 Django 6 in production: settings, static files, CSP, migrations
# Example "dj_upgrade" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Before an upgrade: let Django tell you what the next version will no longer accept.
# pip install "django==6.1.*"
import os
import subprocess
import sys
import tempfile

FILES = {"site_settings.py": '''
SECRET_KEY = "demo-only"
INSTALLED_APPS = ["django.contrib.contenttypes", "django.contrib.auth", "shop"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
EMAIL_HOST = "smtp.example.com"
''', "shop/__init__.py": "", "shop/models.py": '''
from django.db import models


class Author(models.Model):
    name = models.CharField(max_length=80)


class Book(models.Model):
    title = models.CharField(max_length=80)
    author = models.ForeignKey(Author, on_delete=models.CASCADE)
''', "shop/tests.py": '''
from django.core.mail import send_mail
from django.test import TestCase

from shop.models import Book


class ShopTests(TestCase):
    def test_list(self):
        self.assertEqual(list(Book.objects.select_related()), [])

    def test_ids(self):
        self.assertEqual(list(Book.objects.values_list(flat=True)), [])

    def test_mail(self):
        self.assertEqual(send_mail("Hello", "text", "shop@example.com", ["ann@example.com"], fail_silently=True), 1)
'''}
folder = tempfile.mkdtemp()
for name, text in FILES.items():
    os.makedirs(os.path.dirname(os.path.join(folder, name)), exist_ok=True)
    with open(os.path.join(folder, name), "w") as f:
        f.write(text)


def tests(*flags):
    r = subprocess.run([sys.executable, *flags, "-m", "django", "test", "shop"], cwd=folder, capture_output=True, text=True,
                       env={**os.environ, "DJANGO_SETTINGS_MODULE": "site_settings", "PYTHONPATH": folder})
    return r.stderr


quiet = tests()
print("normal run:        ", [line for line in quiet.splitlines() if line.startswith(("OK", "FAILED"))], " warnings:", quiet.count("Warning"))
seen = sorted({line.split("RemovedIn")[1] for line in tests("-Wd").splitlines() if "RemovedIn" in line})
print("with python -Wd:   ", len(seen), "different warnings")
for text in seen:
    print("   RemovedIn" + " ".join(text.split()[:13]))
strict = tests("-W", "error::PendingDeprecationWarning")
print("warnings as errors: the run stops with", strict.strip().splitlines()[-1].split(":")[0].split(".")[-1])
