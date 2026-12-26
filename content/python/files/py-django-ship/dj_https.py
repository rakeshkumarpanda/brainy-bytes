# 3.2 Django 6 in production: settings, static files, CSP, migrations
# Example "dj_https" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Django behind a proxy that does the HTTPS part: the redirect without an end, the form that is refused, the health check.
# The program plays the proxy and sends what a proxy sends. pip install django
import django
from django.conf import settings

settings.configure(SECRET_KEY="demo-only", ROOT_URLCONF=__name__, ALLOWED_HOSTS=["shop.example"],
                   MIDDLEWARE=[__name__ + ".health", "django.middleware.security.SecurityMiddleware",
                               "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware"],
                   SECURE_SSL_REDIRECT=True, CSRF_COOKIE_SECURE=True, SECURE_HSTS_SECONDS=3600)
django.setup()
import logging

from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.test import Client, override_settings
from django.urls import path

logging.disable(logging.CRITICAL)                          # we read the answers, not the log
HTTPS = {"X-Forwarded-Proto": "https", "Host": "shop.example"}     # the browser used https, the proxy tells us so
KNOWN = {"SECURE_PROXY_SSL_HEADER": ("HTTP_X_FORWARDED_PROTO", "https")}


def health(get_response):
    """First in the list, so it answers before the checks for the host name and for https."""
    return lambda request: HttpResponse("alive") if request.path == "/livez" else get_response(request)


def form(request):
    return HttpResponse(get_token(request))


urlpatterns = [path("form/", form)]


def browser(title, client):
    where, hops = "/form/", 0
    r = client.get(where, headers=HTTPS)
    while r.status_code in (301, 302) and hops < 20:       # a browser gives up after about 20
        r, hops = client.get(where, headers=HTTPS), hops + 1
    print(f"{title:38}", "gave up after 20 redirects to " + r["Location"] if hops == 20 else
          f"status {r.status_code}, Strict-Transport-Security: {r.get('Strict-Transport-Security')}")
    return r


print("1. the page")
browser("Django does not know about the proxy", Client())
with override_settings(**KNOWN):
    browser("SECURE_PROXY_SSL_HEADER is set", Client())

print("2. sending a form, with a correct token")


def send(title, **settings_):
    with override_settings(**settings_):
        client = Client(enforce_csrf_checks=True)
        token = client.get("/form/", headers=HTTPS).content.decode()
        r = client.post("/form/", headers={**HTTPS, "Origin": "https://shop.example", "X-CSRFToken": token})
        print(f"{title:38} status {r.status_code}")


send("redirect done by the proxy only", SECURE_SSL_REDIRECT=False)
send("the same, origin named as trusted", SECURE_SSL_REDIRECT=False, CSRF_TRUSTED_ORIGINS=["https://shop.example"])
send("SECURE_PROXY_SSL_HEADER is set", **KNOWN)

print("3. the platform asks with an IP address as the host name")
with override_settings(**KNOWN):
    for url in ("/form/", "/livez"):
        print(f"   {url:8} status", Client().get(url, headers={"Host": "10.0.0.7:8000", "X-Forwarded-Proto": "https"}).status_code)
