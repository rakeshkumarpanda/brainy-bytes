# 3.2 Django 6 in production: settings, static files, CSP, migrations
# Example "dj_csp" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# A Content Security Policy with Django 6: the header, the nonce, a page with a foreign script in it, and the test mode.
# pip install "django>=6.1"
import re

import django
from django.conf import settings
from django.utils.csp import CSP

POLICY = {"default-src": [CSP.SELF], "script-src": [CSP.SELF, CSP.NONCE], "object-src": [CSP.NONE], "base-uri": [CSP.NONE],
          "report-uri": "/csp-reports/"}
settings.configure(
    SECRET_KEY="demo-only", ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"], SECURE_CSP=POLICY,
    MIDDLEWARE=["django.middleware.csp.ContentSecurityPolicyMiddleware"],
    TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates",
                "OPTIONS": {"context_processors": ["django.template.context_processors.csp"]}}])
django.setup()
from django.core.checks import run_checks
from django.http import HttpResponse
from django.template import engines
from django.test import Client, override_settings
from django.urls import path
from django.views.decorators.csp import csp_override

PAGE = engines["django"].from_string("""
<script src="/static/shop.js"></script>
<script nonce="{{ csp_nonce }}">startShop()</script>
<p>{{ comment|safe }}</p>
<button onclick="buy()">Buy</button>
""")
COMMENT = 'Nice book <script>sendCookiesAway()</script><script src="https://evil.example/x.js"></script>'


def page(request):
    return HttpResponse(PAGE.render({"comment": COMMENT}, request))         # |safe is the mistake here


@csp_override({"default-src": [CSP.SELF], "script-src": [CSP.SELF, "https://maps.example"]})
def with_map(request):
    return HttpResponse("a page with a map")


urlpatterns = [path("", page), path("map/", with_map)]


def judge(response):
    """What a browser decides for each script, with the rules of this one policy. A real browser knows many more."""
    allowed = dict(d.split(" ", 1) for d in response["Content-Security-Policy"].split("; "))["script-src"]
    for tag, inside in re.findall(r"<(script[^>]*|button[^>]*)>([^<]*)", response.content.decode()):
        nonce, source = re.search(r'nonce="([^"]+)"', tag), re.search(r'src="([^"]+)"', tag)
        ok = bool(nonce and f"'nonce-{nonce[1]}'" in allowed) or bool(source and source[1].startswith("/") and "'self'" in allowed)
        print(f"   {'runs   ' if ok else 'blocked'}  {source[1] if source else inside if tag.startswith('script') else 'onclick of the button'}")


def hide(text):
    return re.sub(r"nonce-[\w+/=-]+", "nonce-...", text)


client = Client()
one, two = client.get("/"), client.get("/")
print("the header:", hide(one["Content-Security-Policy"]))
judge(one)
nonces = [re.search(r"nonce-([\w+/=-]+)", r["Content-Security-Policy"])[1] for r in (one, two)]
print("the nonce is new for each answer:", nonces[0] != nonces[1], "  length:", len(nonces[0]))
print("the page with the map:", client.get("/map/")["Content-Security-Policy"])
with override_settings(SECURE_CSP={}, SECURE_CSP_REPORT_ONLY=POLICY):
    r = client.get("/")
    print("test mode sends:", [h for h in r.headers if "Security" in h])
with override_settings(TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates"}]):
    print("context processor forgotten:", [m.id for m in run_checks(include_deployment_checks=True) if m.id == "security.W027"])
