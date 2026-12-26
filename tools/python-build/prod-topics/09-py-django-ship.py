# Production web backends 3.2: Django in production. Checked against the Django 6.1 docs and release notes (settings,
# deployment checklist, CSP, static files, migrations, databases, release process, all read in the stable/6.1.x branch),
# DEP 20, WhiteNoise 6.12.0, the penalty notice of the ICO about British Airways (October 2020), the report of GoCardless
# about its migration, a hand check of the CSP rules in Chromium, and real runs on PostgreSQL 16.
# All programs run on the build machine, see tools/python-build/PROD.md.
import os

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import versus, recap, src
from pykit import chapter, server, local, run, lc, leet, files, leet_items, show, fill, lines, spread

chapter('py-django-ship')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('dj_settings', 'dj_https', 'dj_static', 'dj_csp', 'dj_migrate', 'dj_versions', 'dj_upgrade'):
    K.code(key, SRC(key), long=True)

K.lesson('settings', 'Settings that refuse to start', fill('''
[[src]]
<p>Before a small plane takes off, the pilot goes through a list. Fuel, flaps, doors. He has done it a thousand times and could say it in his sleep, and he reads it from the paper all the same. If one line is wrong, the plane stays on the ground. Nobody finds that annoying, because the ground is the best place to discover that a door is open.</p>
<p>A Django project has a list like this too. On your laptop nearly every line of it may be wrong, and the site works. <code>DEBUG = True</code>, a secret key that everybody can read on GitHub, cookies that travel without protection. The danger is that it works just as well on the server. No page looks different. The pilot can feel that a plane is heavy. You feel nothing at all, and that is why you need a list that a machine reads for you.</p>
<h3>What differs between two computers</h3>
<p>Chapter 1.1 had a class for the settings of a FastAPI project, which read its values from <b>environment variables</b>, named texts that the system hands to a program when it starts. The rule is the same here. What differs from one computer to the next comes from outside, and what is the same everywhere stands in the code. In Django you can do this with a few lines of Python in <code>settings.py</code>, because this file is an ordinary module.</p>
<p>The important decision is what happens when a value is missing. Look at two versions of the same line.</p>
[[before]]
<p>The first version is friendly. If the variable is missing, it takes the other key, and the site starts. Now picture the morning after a move to a new server. Somebody has forgotten the variable. The site runs, and everybody who can read the code of your project knows the key with which it signs its cookies. No line in the log says so. The second version does not start. The deploy fails, the old copies go on serving, and the message names the missing variable.</p>
<h3>The rule for DEBUG</h3>
<p>For <code>DEBUG</code> the safe answer is no. So the program below compares with one exact word, <code>yes</code>. Everything else means off, also a missing variable and a typing mistake. Beginners often write <code>DEBUG = os.environ.get("DEBUG")</code>, and then the text <code>"False"</code> switches it on, since a text that is not empty counts as true in Python.</p>
<h3>Let Django read the list</h3>
<p>Django has the list built in. <code>python manage.py check --deploy</code> looks at your settings and reports what is not fit for the public. The program creates a small project, runs this command with two sets of variables, then provokes a mistake in a view, and in the end changes the secret key. Before you read on, guess how much a visitor sees of an error when <code>DEBUG</code> is on.</p>
[[prog]]
[[notes]]
<p>Without variables the program stopped at once with "SECRET_KEY is not set". With the settings of a laptop the check named six points, and with those of production none.</p>
<p>The middle part shows why <code>DEBUG</code> is the most important of them. The page for a failed request had 145 characters with DEBUG off. With DEBUG on it had almost 50,000, and among them were the card number from a local variable and the source code around the mistake. Django hides settings with names such as KEY, PASS or TOKEN on this page. It cannot know that your variable <code>card_number</code> is a secret. One failed payment is enough, and a stranger can read it.</p>
<h3>Changing the key without throwing everybody out</h3>
<p>Django signs things with <code>SECRET_KEY</code>, for example sessions, links to reset a password, and messages. The signature proves that nobody has changed them. When a key has leaked, or somebody leaves the team, you want a new one. In the output the new key alone could not read what the old one had signed, and the answer was <code>BadSignature</code>. For a real site this means that all users are logged out at once, and each link in yesterday's mail is dead.</p>
<p>The setting <code>SECRET_KEY_FALLBACKS</code> softens this. New things are signed with the new key, and for reading the old one is still accepted. After some weeks, when nothing old is around any more, take it out. If the key has really been stolen, do not use the fallback at all. Then throwing everybody out is exactly what you want.</p>
<h3>One file or several</h3>
<p>Many projects have <code>settings/base.py</code>, <code>dev.py</code> and <code>prod.py</code>. That works, and it has a trap. A setting that stands only in <code>prod.py</code> is never run on your laptop, so its first test is the live site. One file with one switch, as in the program, keeps the difference small enough to see on one screen. Take whichever your team can read, and run <code>check --deploy</code> in CI with the production settings and invented values. Add <code>--fail-level WARNING</code>, or the command reports the problems and still ends as a success.</p>
<p>Two warnings are silenced in the program, W005 and W021. They ask about subdomains and a list inside the browsers, which the next lesson explains. Silencing is fine when a reason stands beside it. Then the empty output keeps its meaning, and the next warning gets noticed.</p>
<h3>What the list does not see</h3>
<p>A common belief is that a clean check means a safe site. It looks at settings and not at your views. It does not see that somebody may open the order of another customer, or that your admin page has the password "bookshop". It is the list of the pilot, and it says nothing about the weather.</p>
<p>Let the project refuse to start when a secret is missing, keep DEBUG off unless somebody says yes, and have a machine read the list on every deploy.</p>
''', src=src('The documentation of Django 6.1 (deployment checklist, settings, Content Security Policy, static files, migrations, databases, release process), DEP 20 about the new release rhythm, WhiteNoise 6.12.0, the penalty notice of the British data protection office ICO about British Airways from October 2020, and the report of GoCardless about its own migration. The System Design subject has a chapter about deployments. You can read it, but you do not need it here.'),
    before=show('Two answers to a missing secret', '''# before
SECRET_KEY = os.environ.get("SECRET_KEY", "django-insecure-abc123")

# after
SECRET_KEY = need("SECRET_KEY")        # raises ImproperlyConfigured when it is missing''',
        {2: 'Starts always, sometimes with a key that is public.', 5: 'Starts only when the key is there. The function stands in the program below.'}),
    prog=local('dj_settings', 'It creates a project in a temporary folder and starts manage.py in new processes.'),
    notes=lines(SRC('dj_settings'), [
        ('raise ImproperlyConfigured', 'The exception of Django for wrong settings. Every command of manage.py that needs the settings stops here.'),
        ('os.environ.get("DEBUG") == "yes"', 'One exact word switches it on. Nothing else does.'),
        ('SECRET_KEY_FALLBACKS =', 'A list of old keys that are still accepted when something is read.'),
        ('SILENCED_SYSTEM_CHECKS', 'Two points that were looked at and put off on purpose.'),
        ('card_number = "4111', 'A well known test number. On the error page with DEBUG on it is printed with all local variables.')])),
    kw=['settings', 'DEBUG', 'SECRET_KEY', 'SECRET_KEY_FALLBACKS', 'ImproperlyConfigured', 'environment variable', 'check --deploy', 'SILENCED_SYSTEM_CHECKS', 'ALLOWED_HOSTS', 'BadSignature'])

K.lesson('https', 'Behind the proxy: HTTPS, hosts and forms', fill('''
<p>A company has a front desk. Visitors show their pass there, and the desk phones the office on the third floor and says "Mrs Lee is here". In the office nobody sees the pass. If the desk does not mention that it was checked, a careful clerk says "please have your pass checked first" and sends Mrs Lee down. The desk checks it again, phones again, and the clerk gives the same answer. She could go up and down all day.</p>
<p>The desk is the <b>proxy</b>, for example nginx or the load balancer of a cloud. It speaks HTTPS with the browser. Behind it, inside the private network, it talks to Django in plain HTTP. Django is the clerk, and from where it stands every visitor comes without protection. Chapter 2.3 dealt with the address of the visitor, which gets lost at the same place. This lesson is about the other thing that gets lost, the fact that the way was encrypted. In real life Mrs Lee would complain after the second round. A browser goes round silently and only gives up after about twenty.</p>
<h3>Three things that break together</h3>
<p>Django uses this fact in three places. With <code>SECURE_SSL_REDIRECT</code> it sends everybody who comes over plain HTTP to the HTTPS address. For forms it compares the <b>origin</b>, the scheme and the name of the site that sent the form, with its own. And it only sends the header for HSTS, which comes below, over a secure connection. If Django believes that nothing is secure, all three go wrong, and the three symptoms do not look related.</p>
<p>The remedy is one line that tells Django which header the proxy uses to pass the fact on.</p>
[[line]]
<h3>See the three of them</h3>
<p>The program plays the proxy. It sends the headers that a proxy would send after a visit over HTTPS, first to a Django that knows nothing about them and then to one that does. Watch the second part most closely, because the form with a <b>correct</b> token is refused.</p>
[[prog]]
[[notes]]
<p>In the first case the browser asked for the HTTPS address, was sent to the HTTPS address, and gave up after 20 redirects to the page on which it already was. With the setting the page came at once, and with it the header <code>Strict-Transport-Security</code>.</p>
<p>In the second part the redirect was switched off in Django, which many people do as the quick cure for the loop. The pages work again. The form does not. The browser said that the form comes from <code>https://shop.example</code>. Django built its own address, thought it was <code>http://shop.example</code>, saw two different texts, and answered 403. So the quick cure moves the problem from the first page to the login form. Naming the origin in <code>CSRF_TRUSTED_ORIGINS</code> helped, and so did the header setting, which repairs the cause.</p>
<h3>When the line is dangerous</h3>
<p>The setting means that Django believes a note. If a visitor can write this note himself, he can claim HTTPS where there is none. The documentation therefore demands three things: there is a proxy, the proxy throws away a header of this name that comes from outside, and it sets the header itself only for visits over HTTPS. Without a proxy, leave the setting alone.</p>
<h3>Cookies and HSTS</h3>
<p><code>SESSION_COOKIE_SECURE</code> and <code>CSRF_COOKIE_SECURE</code> tell the browser to send these cookies over HTTPS only. Without them a single visit to the plain address in a café shows the session cookie to everybody who listens on the network.</p>
<p><b>HSTS</b> closes the gap before that. It is a header that says "for the next so many seconds, never talk to me without HTTPS". The browser remembers it and corrects the address by itself, before anything is sent. This memory is also the danger. If you announce a year and your certificate breaks the next day, visitors cannot get around it, and you cannot take the announcement back from their browsers. Start with 3600 seconds, as the program does. Watch for some days, then raise it. Subdomains and the <b>preload</b> list, a list of sites that is built into the browsers, come last, because they are the hardest to undo.</p>
<h3>The host name, and the visitor who has none</h3>
<p><code>ALLOWED_HOSTS</code> is the list of names under which your site may be called. Django uses the name from the request to build complete links, for instance in the mail for a new password. If any name were accepted, a stranger could make your site send a mail with a link to his own server. Write the real names, and never <code>"*"</code> in production.</p>
<p>The third part of the output shows a side effect. A platform such as Kubernetes asks each copy "are you alive" and uses its IP address as the name. Django answered 400 on <code>/form/</code>, and a health check on such a path would restart a healthy copy again and again. The program solves it with a tiny middleware at the very top of the list, which answers <code>/livez</code> before anybody looks at names. Some teams put a correct Host header into the health check, and that is just as good.</p>
<h3>Which server runs it</h3>
<p><code>runserver</code> is a tool for development, and the documentation says clearly that it is not made for production. For normal views take gunicorn with a few threads, and for the async views of chapter 3.1 an ASGI server such as uvicorn. All that chapter 2.3 said about containers, about stopping, and about replacing copies holds here too.</p>
<h3>Seeing what Django sees</h3>
<p>When something is wrong at this place, do not guess. Write a view for your own people that shows <code>request.scheme</code>, <code>request.get_host()</code> and <code>request.is_secure()</code>, and call it through the proxy. If it says http, the header does not arrive or has another name. If the host is an inner name such as <code>web:8000</code>, the proxy replaces the Host header, and you have to tell it to pass the original on. In nginx these are two lines, <code>proxy_set_header Host $host</code> and <code>proxy_set_header X-Forwarded-Proto $scheme</code>. The second one also overwrites whatever a visitor has sent, and that is exactly the cleaning that Django demands. Remove the view when you are done.</p>
<p>It is a common mistake to look for the cause of a 403 in the token. If the template has its <code>{% csrf_token %}</code> and it fails only on the server, compare the scheme that Django sees with the one in the address bar.</p>
<p>Tell Django how it can recognise HTTPS, let nobody but the proxy write this note, and raise HSTS slowly.</p>
''', line=show('The line that repairs all three', '''SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")''',
        {1: 'If the header X-Forwarded-Proto says https, the request counts as secure. Django writes header names in capitals with HTTP_ in front.'}),
    prog=local('dj_https', 'It uses the test client of Django and needs no network.'),
    notes=lines(SRC('dj_https'), [
        ('MIDDLEWARE=[__name__ + ".health"', 'The health check is first, so it answers before all others.'),
        ('HTTPS = {', 'What the proxy adds. The real connection between proxy and Django is plain HTTP.'),
        ('while r.status_code in (301, 302)', 'A browser follows redirects by itself. Here we do it by hand and count.'),
        ('Client(enforce_csrf_checks=True)', 'The test client normally switches the check for forms off. That is why your tests do not find this problem.'),
        ('"Origin": "https://shop.example"', 'Browsers send this header with a form that is posted.')])),
    kw=['SECURE_PROXY_SSL_HEADER', 'X-Forwarded-Proto', 'SECURE_SSL_REDIRECT', 'redirect loop', 'too many redirects', 'CSRF', '403', 'CSRF_TRUSTED_ORIGINS', 'HSTS', 'preload', 'SESSION_COOKIE_SECURE', 'ALLOWED_HOSTS', 'health check', 'gunicorn'])

K.lesson('static', 'Static files with a fingerprint in the name', fill('''
<p>A pizza shop prints a new menu. The old one is still stuck to the refrigerators of two thousand families. For months people call and order number 14 for the old price. The shop cannot walk into their kitchens. If the new menu had a new telephone number, and the old number were still answered with the old prices, nobody would ever be confused.</p>
<p>The refrigerator is the memory of the browser, its <b>cache</b>. The menu is your CSS file. You change a colour, deploy, look at the site, and everything is right. A customer who was there last week sees the new HTML with the old CSS, and a button covers the price. You cannot reach into her browser. But you decide under which name the page asks for the file. Unlike a telephone number, a new file name costs nothing, so you can take one for every single change.</p>
<h3>The choice without fingerprints is bad on both sides</h3>
<p>For each file you tell the browser with the header <code>Cache-Control</code> how long it may keep it. If you say 7 days, visits are fast, and a change needs up to 7 days to reach everybody. If you say 0, a change is visible at once, and each visit has to ask for every file again. Suppose that a page has 12 files and the way to the server takes 50 ms. Even when the answer is only "nothing has changed", the visitor pays for these trips each time.</p>
<p>The way out is to make the name depend on the content. A <b>hash</b> turns the bytes of a file into a short text. Other bytes give another text. Put it into the name, and <code>shop.css</code> becomes <code>shop.e4d1a1164ed1.css</code>. A file with this name will never have another content, so the browser may keep it for ever. When the content changes, the name changes, and the browser has never heard of it.</p>
<p>Try the first setting in the animation, then switch to the hash. After that, take away the files of the last release and look at the tab that was still open.</p>
[[viz]]
<p>With one name for everything you had to choose between slow and wrong. With the hash both problems were gone, and a third one appeared that few people expect. A page that was loaded before the deploy asks for the old files. If they are gone, this page has no style, although nobody made a mistake.</p>
<h3>How Django does it</h3>
<p>Files that belong to the program, like CSS, scripts and logos, are called <b>static files</b>. The command <code>collectstatic</code> copies them from all apps into one folder, <code>STATIC_ROOT</code>. With a storage that knows about hashes it also makes the second copy with the hash in its name and writes a list, the <b>manifest</b>, that says which name belongs to which file. The template tag <code>{% static "shop.css" %}</code> looks into the list and writes the name with the hash. So you must use the tag everywhere. A path that you type by hand gets the plain name.</p>
<p>Somebody has to send the files. That can be nginx, a storage service with a CDN in front, or Django itself with the package WhiteNoise. WhiteNoise is one line in the middleware and one in <code>STORAGES</code>, and with a CDN in front, a network of servers near the visitors, it is enough for most sites. The program makes two releases of a small site and looks at the answers.</p>
[[prog]]
[[notes]]
<p>Seven files lay in the folder after the first release: both names of the logo, both of the CSS, a compressed copy of each CSS, and the manifest. Look inside the CSS. We had written <code>url(logo.svg)</code>, and the new file says <code>url("logo.7b56e1eab00e.svg")</code>. Django changed the reference, and if you exchange the logo, the CSS gets a new name as well. That is right, because its content is then different.</p>
<p>The file with the hash was sent with <code>max-age=315360000</code>, which is ten years, and with <code>immutable</code>, a promise that it never changes. The plain name got 60 seconds. Both came compressed, about 100 bytes in place of 4,435. Our CSS repeats one line two hundred times, so do not expect that much from yours.</p>
<p>The css of release 1 was still there, since <code>collectstatic</code> does not delete anything unless you say <code>--clear</code>. In a container this is different. A new image has only the files of its own release. If old and new copies run side by side during a deploy, a page of the new one may ask an old one for a file that it does not have. A storage or a CDN in front that keeps the files of the last releases solves both cases.</p>
<h3>The page that fails with 500</h3>
<p>The last line of the output is a surprise for many. A wrong name in <code>{% static %}</code> gave no missing picture but status 500 for the whole page. The manifest storage is strict. On your laptop with DEBUG on the hashes are not used, so the mistake sleeps there. Run <code>collectstatic</code> while you build the image, and let one test in CI open your main pages with the production storage. Then the mistake stops the build and not the shop.</p>
<h3>Files of your users are something else</h3>
<p>Pictures that users upload are called <b>media files</b>, and they need the opposite care. Nobody has checked them. A file that claims to be a picture may be a page with a script, and if it is served from your own address, the browser treats it like a part of your site. Keep them in a storage service and serve them from another domain. WhiteNoise says itself that it is not made for them, and it only looks for files when it starts. Chapter 2.1 showed how the upload itself should run.</p>
<p>A widespread belief is that you must tell users to clear their cache after a deploy. If you ever have to write that sentence, a file has changed its content and kept its name.</p>
<p>Give each content its own name, let browsers keep it for ever, and keep the old files as long as old pages may be open.</p>
''', viz=viz('pystatichash'),
    prog=local('dj_static', 'It builds a small site in a temporary folder and runs collectstatic twice.'),
    notes=lines(SRC('dj_static'), [
        ('STATICFILES_DIRS=[HERE / "assets"]', 'Where your own files lie. The files of the apps are found without being named.'),
        ('CompressedManifestStaticFilesStorage', 'Hash, manifest and compressed copies in one. Without WhiteNoise it is ManifestStaticFilesStorage of Django.'),
        ('"whitenoise.middleware.WhiteNoiseMiddleware"', 'Directly after the SecurityMiddleware, before everything else.'),
        ('{% static name %}', 'Reads the manifest and writes the name with the hash.'),
        ('call_command("collectstatic"', 'The same as python manage.py collectstatic --no-input.')])),
    kw=['static files', 'collectstatic', 'STATIC_ROOT', 'manifest', 'hash', 'fingerprint', 'cache busting', 'Cache-Control', 'immutable', 'WhiteNoise', 'CDN', 'media files', 'STORAGES'])

K.lesson('csp', 'A guest list for scripts: Content Security Policy', fill('''
<p>In August 2018 somebody changed a script file on the website of British Airways. From then on, whoever paid for a flight sent the card details to the airline, as always, and at the same time to a foreign address with the name BAways.com. The page looked the same. According to the British data protection office this ran for 15 days, until 5 September. The penalty in the end was 20 million pounds.</p>
<p>A web page trusts everything that is in it. A script that got in through a comment, a foreign file or a changed package may do what your own code may do: read the page, fill in forms, send data away. The browser cannot tell the difference, since nobody has told it who belongs to you. A <b>Content Security Policy</b>, CSP for short, tells it. It is a header with a guest list. Who is not on it does not get in.</p>
<p>A doorman at a party can be talked into something. A browser cannot. It also has no common sense, and it will throw out your own people if you forget to write them down.</p>
<h3>The second wall, not the first</h3>
<p>The first wall is that Django escapes text in templates. A comment with <code>&lt;script&gt;</code> in it is shown as text. This works until somebody writes <code>|safe</code> or <code>mark_safe</code> at a place where a user can write. In a large project that happens at some time. The policy is the second wall for this day.</p>
<p>It consists of <b>directives</b>, each with a list of allowed sources. <code>script-src 'self'</code> allows script files from your own address. <code>default-src</code> holds for all kinds that have no list of their own. An <b>inline script</b>, code that stands directly in the HTML, is not allowed by <code>'self'</code>, because the browser cannot see who wrote it there.</p>
<p>For your own inline scripts there is the <b>nonce</b>, a random text that is made new for each answer. It stands in the header and in your script tag, and the browser compares the two. The attacker wrote his comment yesterday. He cannot know today's number.</p>
<p>Go through the five scripts with each policy. Before you start the third one, think about which of the foreign scripts gets in.</p>
[[viz]]
<p>With the nonce both foreign scripts were stopped, and one of your own as well, the old <code>onclick</code> in the button. With <code>'unsafe-inline'</code> the button worked again, and the comment of the attacker ran too. The word unsafe is meant seriously. A policy with it looks good in a report and gives away the most important protection.</p>
<h3>In Django it is a setting</h3>
<p>Until Django 5.2 you needed an extra package. Since version 6.0 it is built in. You add a middleware, a dictionary <code>SECURE_CSP</code>, and for the nonce a context processor. The program has a page with the mistake <code>|safe</code> and a comment with two scripts. A small function plays the browser. We compared its decisions by hand with those of a real Chromium for the same kinds of script, and they were the same.</p>
[[prog]]
[[notes]]
<p>Your file and your inline script with the nonce ran. The two scripts from the comment and the <code>onclick</code> were blocked. The nonce was different in the second answer and has 22 characters, which is 16 random bytes in writing.</p>
<p>The page with the map got its own policy from the decorator <code>csp_override</code>. It <b>replaces</b> the whole policy and does not add to it, so everything the page needs must be named again. In our output the directives <code>object-src</code> and <code>base-uri</code> are gone on this page. If you forget the context processor, <code>csp_nonce</code> is empty in the template and your own scripts are blocked. Since version 6.1 the deploy check warns about that with W027, as the last line shows.</p>
<h3>Bringing it into a site that has none</h3>
<p>If you switch a strict policy on today, half of an old site stops. So begin with <code>SECURE_CSP_REPORT_ONLY</code>. The browser then blocks nothing and sends a report about everything that it would have blocked, to the address in <code>report-uri</code>. This address is a view that you write yourself. Expect noise there. Browser extensions put scripts into pages, and they show up in your reports as if they were yours.</p>
<p>Then work through the list. Move <code>onclick</code> into a file with <code>addEventListener</code>. Give inline scripts the nonce. Name the few foreign services that you really use. When the reports are quiet for a week, make the policy strict and keep the reports.</p>
[[inline]]
<h3>What it would have done, and what not</h3>
<p>Be honest about its reach. At British Airways a file on the own site was changed. A rule for the address of scripts lets such a file pass, since it does come from there. What helps in this case is the other direction. <code>connect-src</code> and <code>form-action</code> name the addresses to which a page may send data, and a foreign address would not have been on them. <code>default-src 'self'</code> covers connections that a script opens. It does not cover <code>form-action</code>, which you have to name yourself.</p>
<p>Under the hood the order of events matters. The middleware does not make a number for each visit in advance. It hands a promise to the page, and the number comes into being at the moment when the template asks for it. If the template never asks, the header has no nonce at all. That is why a page without inline scripts can be cached without any worry, and a page with one cannot.</p>
<p>There is one conflict to know. A page with a nonce must not come from a cache, or everybody gets the same number, and then it is no secret. So do not combine it with <code>cache_page</code> from chapter 3.1. If the whole page must be cached, move the inline script into a file. Then you need no nonce.</p>
<p>Some people think that a policy makes checking the input unnecessary. It limits the damage of one kind of hole. The hole is still there, and older pages, other clients and mails do not know your header.</p>
<p>Write down who may run scripts on your pages, try the list in report mode first, and never buy silence with unsafe-inline.</p>
''', viz=viz('pycspgate'),
    inline=show('An old button that fits every policy', '''<!-- before -->
<button onclick="buy(12)">Buy</button>

<!-- after, in the template -->
<button class="buy" data-book="12">Buy</button>

// after, in shop.js
document.querySelectorAll(".buy").forEach(button =>
  button.addEventListener("click", () => buy(button.dataset.book)));''',
        {2: 'Code inside an attribute. A nonce is not possible here.', 5: 'The HTML only carries data.', 9: 'The code is in a file from your own address.'}, lang='html'),
    prog=local('dj_csp', 'It asks the site twice through the test client and reads the headers.'),
    notes=lines(SRC('dj_csp'), [
        ('POLICY = {', 'Each entry is a directive with its sources. CSP.NONCE is a placeholder that Django fills for each answer.'),
        ('"object-src": [CSP.NONE]', 'Old plugins, nobody needs them. base-uri stops a trick that bends all relative links.'),
        ('ContentSecurityPolicyMiddleware', 'Writes the header. It is not in a new project by default.'),
        ('context_processors.csp', 'Gives the templates the variable csp_nonce.'),
        ('{{ comment|safe }}', 'The mistake. Without |safe Django would show the tags as text.'),
        ('SECURE_CSP_REPORT_ONLY=POLICY', 'The same policy as a test. Both can also be active together, a loose one that blocks and a strict one that reports.')])),
    kw=['CSP', 'Content Security Policy', 'nonce', 'unsafe-inline', 'script-src', 'connect-src', 'form-action', 'XSS', 'report-only', 'SECURE_CSP', 'csp_override', 'W027', 'British Airways', 'Magecart'])

K.lesson('migrate', 'A migration on a table that is in use', fill('''
<p>There is a queue at the counter of a post office. The customer at the front tells a long story, and nobody minds much, because a second clerk serves the others beside him. Then the manager comes. He wants to change the sign above the counters, which takes ten seconds, and for that both counters must be free. He stands in the queue, and from that moment on nobody is sent forward, since it is his turn next. The story goes on for a quarter of an hour. Everybody waits, for a sign that needs ten seconds.</p>
<p>The payment company GoCardless described such a day. Its API was down for about 15 seconds because of a migration that was quick in itself. A long read held a table, the change waited behind it, and all normal queries waited behind the change. The company ran a careful team, and its advice afterwards was short: better to give up a deploy than to take the application down.</p>
<p>Chapter 1.2 showed this queue with Alembic, together with rules that are added without looking at old rows. Here you learn what Django sends for its own operations and how to give each migration a limit. Our post office has one difference to a database. In a database nobody gets angry and leaves. The connections stay occupied until the pool is empty, and then pages stop that never touched this table.</p>
<h3>See the queue</h3>
<p>Let the report run long and the migration wait without a limit. Then give it one second.</p>
[[viz]]
<p>Without a limit every visitor after the migration waited until the report had finished, although reading and reading would have gone well together. With a limit the migration failed and the visitors waited at most a second. If the report ends early, there is hardly any difference. That is why the problem never appears on your laptop, where nobody writes reports.</p>
<h3>Read the SQL before the database does</h3>
<p>A migration file is Python, and what counts is the SQL behind it. <code>python manage.py sqlmigrate shop 0007</code> prints it without running it. The program does the same for four operations. Then it builds an index twice, on a table with 400,000 orders, while somebody keeps ordering. At the end it repeats the scene from the post office.</p>
[[prog]]
[[notes]]
<p>Compare the first two operations. With <code>default="EUR"</code> Django gives the old rows their value and in the next statement takes the default away from the table. From then on only Python knows it. With <code>db_default="EUR"</code> the default stays in the table. The next lesson shows how much depends on this. Both are quick, since PostgreSQL can add a column with a fixed default without rewriting the rows.</p>
<p>Now the index. While <code>AddIndex</code> was building, not one order got through. A <code>CREATE INDEX</code> lets others read and stops every write until it has finished. On our table that is a fraction of a second. On a table with 200 million rows it can be many minutes in which nobody can buy anything. <code>AddIndexConcurrently</code> needed longer, and more than 50 orders got through in the meantime.</p>
<p>In the last scene the visitor waited more than a second for one row while the migration stood in front. With a limit of 0.2 s he hardly noticed, and the migration "gave up: canceling statement due to lock timeout". Nothing was changed, and you can run it again.</p>
<p>Here is what happened inside. PostgreSQL has several strengths of locks. Reading takes the weakest one, and changing a table takes the strongest, which gets along with no other. When a statement asks for a lock that somebody else blocks, it goes into a queue, and everyone who comes later and does not get along with <b>it</b> must wait behind it. The rule is fair. Without it, a site with many readers would never let a change through. The limit does not change the rule. It only takes the big one out of the queue when it has stood there for too long.</p>
<h3>How to write it in a project</h3>
<p>The concurrent index has a condition. PostgreSQL does not allow it inside a transaction, and Django wraps every migration in one. So the migration needs <code>atomic = False</code>, and the operation should be alone in its file. If it is interrupted, there is no rollback, and an index stays behind that PostgreSQL marks as invalid. Drop it and start again.</p>
[[code]]
<p>The limit for waiting is a setting of the connection. The simplest way is an environment variable for the one command that migrates: <code>PGOPTIONS="-c lock_timeout=2s" python manage.py migrate</code>. The normal web processes do not get it. Let the deploy script try five times with a pause in between. If all five fail, look for the query that holds the table.</p>
<h3>Filling a new column</h3>
<p>Often the new column needs a value that is calculated from others. One <code>update()</code> over five million rows holds all of them locked until its end and leaves five million old versions of rows behind. Do it in groups of some thousand, each in its own short transaction, with <code>atomic = False</code> and <code>RunPython</code>. If it takes longer than a few minutes, do not make it part of the deploy at all. Write a management command that you can stop and start again, and that only takes rows which are still empty.</p>
<p>Inside <code>RunPython</code>, get the model with <code>apps.get_model("shop", "Order")</code> and do not import it. The import gives you the class of today. When a colleague runs all migrations on an empty database next year, the class will have fields that the table does not have at this step.</p>
<h3>When you may ignore all this</h3>
<p>On a table with some thousand rows, every one of these operations is over before anybody notices, and the plain form is right. The limit for waiting costs nothing and helps on small tables too, because the queue does not depend on the size of the table. It depends on the slowest reader.</p>
<p>The wrong belief behind most of these outages is that a quick change is a safe change. Its own time was never the problem. What counts is how long it waits, and who has to stand behind it.</p>
<p>Read the SQL, build large indexes concurrently, and give every migration a limit for waiting.</p>
''', viz=viz('pymiglock'),
    code=show('An index for a table in use', '''from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("shop", "0006_order_cents")]
    operations = [AddIndexConcurrently("order", models.Index(fields=["cents"], name="order_cents"))]''',
        {6: 'No transaction around it. PostgreSQL insists on that for CONCURRENTLY.', 8: 'makemigrations writes AddIndex. You change this one word and the import by hand.'}),
    prog=server('dj_migrate', 'Three threads meet on one table: a report, a migration and a visitor.', needs=('pg',)),
    notes=lines(SRC('dj_migrate'), [
        ('"other": DB', 'The same database a second time, so that two connections can disturb each other.'),
        ('def apply(operation', 'Does for one operation what migrate does. In a project you never need this function.'),
        ('schema_editor(collect_sql=collect', 'The schema editor turns operations into SQL. With collect_sql it only writes it down.'),
        ('sum(begin + 0.02 < x < end - 0.02', 'Counts the orders that were finished while the index was being built.'),
        ("SET lock_timeout", 'The longest time that a statement may wait for a lock. 0 means without end, and it is the default.')])),
    kw=['migration', 'sqlmigrate', 'lock_timeout', 'AddIndexConcurrently', 'CREATE INDEX CONCURRENTLY', 'atomic = False', 'RunPython', 'backfill', 'PGOPTIONS', 'db_default', 'ACCESS EXCLUSIVE', 'lock queue', 'GoCardless'])

K.lesson('versions', 'Two versions of the code, one table', fill('''
<p>Two people share a kitchen and cook from the same recipe book. One of them has learned that the salt now stands in the left cupboard, and moves it there. The other still looks on the right, finds nothing, and the soup is ruined. If the salt had been in both places for a day, everybody could have eaten.</p>
<p>During a deploy your old and your new code cook in the same kitchen. The copies are replaced one after the other, as chapter 2.3 showed, and for a minute or an hour both ask the same database. The table is the kitchen. Django has a property that makes this harder than you would think. When it reads a book, it names <b>every</b> field of the model in the SELECT, also those that the page never shows. So a missing column hurts pages that have nothing to do with it. Salt can stand in two cupboards without trouble. With two columns you have to say which one is right, and that is where the work comes from.</p>
<h3>Which change can the old code live with</h3>
<p>Do not guess, try it. The program defines a model with <code>title</code> and <code>blurb</code>, a short text about the book. This is version 1, and it stays the same. Then it changes the table in six ways and lets version 1 write a book and read all books after each one. Before you look at the output, decide about case 2, the new column with <code>default=0</code>. Most people get it wrong.</p>
[[prog]]
[[notes]]
<p>Case 2 broke the writing. You saw the reason in the SQL of the last lesson. Django filled the old rows with 0 and then removed the default from the table. Version 1 knows nothing of <code>pages</code>, so it does not send it. The database finds no value and no default and refuses the row. Reading went well. So for as long as old copies were running, every page looked fine, and nobody could save a book. In case 3 the default stayed in the table, and version 1 noticed nothing. The two migrations differ in three characters.</p>
<p>Cases 4 and 5 broke reading and writing. A removed column and a renamed one are the same for the old code, because the name that it asks for is gone.</p>
<h3>Removing takes more than one release</h3>
<p>Case 6 is the way out. <code>SeparateDatabaseAndState</code> splits a migration into two parts: what Django believes about the model, and what happens in the database. We only gave it the first part. Django then thinks that the field is gone, the new code does not ask for it, and the column is still there for the old code.</p>
<p>The last lines of the output show the trap in this trap. Version 2 does not send <code>blurb</code> any more, and the column does not accept an empty value. So now the <b>new</b> code could not write. The column needs a default in the table before the field leaves the code. This is why removing a field properly takes three small steps. Choose "remove" and "in small steps" and watch each side. Then look at the rename.</p>
[[viz]]
<p>In the short way there was always one state that one of the versions could not live with. In the careful way every state fitted every running version. The rename took four releases. This is the add, move over, remove from chapter 1.2, and for a mere name it is seldom worth it. Django has a cheaper answer: <code>summary = models.TextField(db_column="blurb")</code>. The code gets the good name, and the table keeps the old one.</p>
<h3>The three migrations</h3>
[[code]]
<p>Between step 2 and step 3 you should wait some days. As long as the column exists, you can go back to version 1 with one command, and the database fits. After step 3 the way back leads through a backup.</p>
<h3>Rules for reading a pull request</h3>
<p>You can keep the outcome in a small table. It helps when you look at the migration of a colleague and have two minutes.</p>
[[table]]
<p>The row about <code>null=False</code> deserves a word. As long as one running version may still write an empty value, the rule in the table will refuse it. So the order is: first release code that always writes a value, then fill the old rows, and then make the field strict. It is the same thought as before, seen from the other side. A table may become stricter only after everybody has already been following the new rule.</p>
<h3>Going back</h3>
<p>Django can run a migration backwards with <code>migrate shop 0006</code>. In production this is rarely what you want. If the new version has a mistake, bring back the old <b>code</b> and leave the table as it is. This works exactly when each migration fits the version before it, and that is the same rule as above. So the careful order pays twice, once during the deploy and once when it goes wrong.</p>
<h3>Testing it</h3>
<p>Your tests always run new code on the new table, and that pair is never the problem. You can test the other pair. In CI, check out the last release, build its test database, apply the migrations of the new branch to it, and run the old tests with <code>--keepdb</code>. It takes a few more minutes. If that is too much, run at least the few tests that write.</p>
<p>All of this has a price. You have more releases, more small files, and a column that lies around for a week. For a tool that ten people use, five minutes with a notice "back soon" are cheaper and quite honest. For a shop, or for anything that other programs call, they are not.</p>
<p>People often say that zero downtime is a matter of the platform, and that Kubernetes does it. The platform replaces the copies gently. Whether old and new can live together is decided in your migration.</p>
<p>Every state of the table has to fit every version that is running, so add first, give new columns a default in the database, and remove last.</p>
''', viz=viz('pydeploysteps'),
    prog=server('dj_versions', 'Version 1 of a model meets six different tables.', needs=('pg',)),
    notes=lines(SRC('dj_versions'), [
        ('class Book(models.Model):', 'Version 1. It never changes, just as the code in a running container does not.'),
        ('def fresh():', 'A new table as version 1 left it, so that the cases do not influence each other.'),
        ('operation.database_forwards', 'Changes the table. The class Book does not notice.'),
        ('SeparateDatabaseAndState(state_operations', 'Only the state changes. No SQL is sent.'),
        ('class BookV2(models.Model):', 'Version 2 on the same table, without blurb.')]),
    code=show('Removing a field in three releases', '''# 0007, release A: the column gets a default inside the table
migrations.AlterField("book", "blurb", models.TextField(default="", db_default=""))

# 0008, release B: the field leaves models.py, the table stays
migrations.SeparateDatabaseAndState(state_operations=[migrations.RemoveField("book", "blurb")])

# 0009, release C, some days later: the column goes
migrations.RunSQL('ALTER TABLE shop_book DROP COLUMN blurb', migrations.RunSQL.noop)''',
        {2: 'Quick. Existing rows are not touched.', 5: 'makemigrations writes a plain RemoveField. You wrap it by hand.', 8: 'Django has forgotten the field, so this is plain SQL. noop means that going backwards does nothing.'}),
    table=table(['In the migration', 'Old code keeps working', 'What to ask for'], [
        ['AddField with null=True or db_default', 'yes', 'nothing'],
        ['AddField with default only', 'reads, but cannot write', 'add db_default'],
        ['RemoveField', 'no', 'three steps as above'],
        ['RenameField, RenameModel', 'no', 'db_column or db_table in the model'],
        ['AlterField to null=False', 'only if it never writes an empty value', 'fill first, new code first'],
        ['CreateModel', 'yes', 'nothing'],
        ['AddIndex on a large table', 'yes, but writes wait', 'AddIndexConcurrently']])),
    kw=['zero downtime', 'expand and contract', 'db_default', 'SeparateDatabaseAndState', 'RemoveField', 'RenameField', 'db_column', 'rolling deploy', 'rollback', 'IntegrityError', 'backward compatible', 'RunSQL'])

K.lesson('release', 'The order of a release, and the next Django', fill('''
<p>When a theatre changes the scenery between two acts, the order is written down. First the lights go out, then the wall moves, then the actors take their places. All the steps are easy. If two of them are swapped, somebody walks into a wall in the dark.</p>
<p>You now have the pieces of a release, and most accidents come from their order. In the theatre the audience waits behind a curtain. You have no curtain, and people keep walking across the stage. So each step has to leave a site that works.</p>
<h3>One order that works</h3>
<p>Here is a release for a project in a container. The lines before the empty one run in CI, and those after it change production.</p>
[[order]]
<p>The first half makes sure that the build is complete and that its settings are fit for the public. The second half gets the table ready before the code that needs it. The first check, <code>makemigrations --check</code>, fails when somebody has changed a model and forgotten the migration. Because the migrations only add, the old copies live well with the new table, and the new copies find what they need when they start.</p>
<p>The removal of a column is the one thing for which the order is turned around. It must come <b>after</b> the code. The last lesson solved this by moving it into a later release, so this list can stay as it is.</p>
<h3>Migrate once, and not in each container</h3>
<p>You will find examples in which each container runs <code>migrate</code> when it starts. With one container this works. With four that start at the same time, four commands look at the table of finished migrations, all see that 0007 is missing, and all begin it. The command <code>migrate</code> of Django takes no lock against a second one. With luck three of them stop with an error. A concurrent index has no transaction, and there it can end in a mess. Run it once, as a separate step before the new copies start. A platform calls this a job or a release command.</p>
<h3>A backup is only one if you have used it</h3>
<p>Before a migration that removes something, make a backup and know how long it takes to bring it back. If you have never restored one, you do not know whether you have one. Try it on another machine twice a year, and write down the minutes.</p>
<h3>The next Django</h3>
<p>A framework goes on living too, and versions run out of support. The table shows the state at the end of 2026.</p>
[[table]]
<p>The rhythm changes. The Django project decided in 2026 to publish one feature release per year, in January, and to name it after the year. What was planned as 7.0 is now called Django 2028. From then on every release is supported for three years, and there are no special long term versions any more. Django 6.2 is the last one of the old kind.</p>
<h3>Let Django tell you what will break</h3>
<p>Django does not remove things overnight. It first marks them as <b>deprecated</b>, which means that they still work and that a warning says when they will stop. Python hides most of these warnings. So your tests are green, and you learn nothing. The program has a small project with three tests that all pass on 6.1, and runs them in three ways.</p>
[[prog]]
[[notes]]
<p>The normal run said OK and showed no warning. The same tests with <code>-Wd</code> found five things that Django 2028 will no longer accept. Two of them are settings for mail. Django 6.1 has a new setting <code>MAILERS</code> for several ways to send mail, and the old <code>EMAIL_HOST</code> and its relatives will go. The other three stand in the code. In the last run the first warning became an error. This is a good state for CI once the list is empty, because nobody can bring an old habit back.</p>
<p>The documentation has a guide for the way to a new version, and its order is a good one. Read the release notes of every version between yours and the new one. Bring the packages around Django up to date, since they are more often the obstacle than Django itself. Run the tests with warnings and repair what they name, still on the old version. Only then take the new Django, and if you are several versions behind, go one feature version at a time. Warnings from inside a package are not yours to repair. They tell you which package will keep you waiting.</p><p>Suppose that you are on 5.2 and want to reach 6.2. That is three steps, 6.0, 6.1 and 6.2. Each of them can be a small release of its own that runs in production for a week. If something is wrong after the second one, you know that the reason is in one list of changes and not in three.</p>
<h3>What tests do not show</h3>
<p>Some changes have no warning. With 6.1, the keys under which whole pages are cached have changed, so the first visitors after the update find an empty cache. If your site can only just carry its load with a warm cache, update on a quiet morning. Signed cookies from the time before the update may no longer be readable, because an old and weaker way of building the signature is off by default now. And PostgreSQL 14 is no longer supported, so the database may have to move first. All of this stands in the release notes, in the part about incompatible changes that few people read.</p>
<p>The price of staying current is perhaps two days a year. The price of waiting is paid at once, usually in the week in which a security hole becomes known and your version gets no repair. Many teams believe that an old version is the stable choice. It is stable until that week.</p>
<p>Write the order of your release down, migrate once and before the code, and run your tests with warnings long before you need the next version.</p>
''', order=show('A release in the right order', '''python manage.py makemigrations --check --dry-run
python -W error::PendingDeprecationWarning manage.py test
docker build -t shop:$VERSION .                       # runs collectstatic inside
docker run --env-file ci.env shop:$VERSION python manage.py check --deploy --fail-level WARNING

pg_dump --format=custom "$DATABASE_URL" > before-$VERSION.dump
docker run --env-file prod.env -e PGOPTIONS="-c lock_timeout=2s" shop:$VERSION python manage.py migrate --no-input
./replace_copies_one_by_one.sh shop:$VERSION          # waits for the health check each time
curl --fail https://shop.example/livez''',
        {1: 'Fails when a model has changed without a migration.', 2: 'What Django 2028 will remove is still in the class PendingDeprecationWarning in 6.1. Later it moves to DeprecationWarning.', 4: 'The same image that will go to production, with invented secrets.',
         6: 'For a large database use the snapshots of your provider.', 7: 'Once, in a container of its own, with a limit for waiting.', 8: 'Your platform does this. Chapter 2.3 shows what it has to wait for.'}, lang='shell'),
    table=table(['Version', 'Published', 'Python', 'Security fixes until'], [
        ['5.2, long term', 'April 2025', '3.10 to 3.14', 'April 2028'],
        ['6.0', 'December 2025', '3.12 to 3.14', 'April 2027'],
        ['6.1', 'August 2026', '3.12 to 3.15', 'December 2027'],
        ['6.2, long term', 'planned for April 2027', '', 'April 2030'],
        ['2028', 'planned for January 2028', '', 'three years later']]),
    prog=local('dj_upgrade', 'It creates a small project in a temporary folder and runs its tests three times.'),
    notes=lines(SRC('dj_upgrade'), [
        ('EMAIL_HOST = "smtp.example.com"', 'Works in 6.1 and will not in Django 2028.'),
        ('select_related()', 'Without names it follows every relation it finds. In future you have to say which.'),
        ('values_list(flat=True)', 'Without a field it silently takes the first one. In future you have to name it.'),
        ('tests("-Wd")', 'Python shows each warning once per place. The documentation of Django uses -Wa, which shows all of them each time.'),
        ('error::PendingDeprecationWarning', 'A warning becomes an exception, and the run stops. Python has two classes for this, one for what goes soon and one for what goes later.')])),
    kw=['release', 'deploy order', 'makemigrations --check', 'migrate', 'backup', 'pg_dump', 'restore', 'upgrade', 'deprecated', 'RemovedInDjango2028Warning', 'MAILERS', 'LTS', 'CalVer', 'Django 6.2', 'Django 2028', 'release notes'])

lc(2192, 'All Ancestors of a Node in a Directed Acyclic Graph', 'all-ancestors-of-a-node-in-a-directed-acyclic-graph', 'm', 'What must have run before a step', 'Migrations depend on each other in the same way. Start at each node, walk forward along the arrows, and write the start into the list of every node that you reach. If the starts come in rising order, the lists are sorted by themselves.', r"""
def getAncestors(n, edges):
    after = [[] for _ in range(n)]
    for a, b in edges:
        after[a].append(b)
    ancestors = [[] for _ in range(n)]
    for start in range(n):
        seen, stack = {start}, [start]
        while stack:
            for node in after[stack.pop()]:
                if node not in seen:
                    seen.add(node)
                    ancestors[node].append(start)
                    stack.append(node)
    return ancestors
""", [('getAncestors(5, [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4]])', [[], [0], [0], [0, 1, 2], [0, 1, 2, 3]]), ('getAncestors(3, [[2, 0], [2, 1]])', [[2], [2], []])])
lc(986, 'Interval List Intersections', 'interval-list-intersections', 'm', 'When two versions run at the same time', 'One list has the times of the old copies, the other those of the new ones. The overlap of two spans begins at the later start and ends at the earlier end. Then move on in the list whose span ended first.', r"""
def intervalIntersection(firstList, secondList):
    i = j = 0
    both = []
    while i < len(firstList) and j < len(secondList):
        start = max(firstList[i][0], secondList[j][0])
        end = min(firstList[i][1], secondList[j][1])
        if start <= end:
            both.append([start, end])
        if firstList[i][1] < secondList[j][1]:
            i += 1
        else:
            j += 1
    return both
""", [('intervalIntersection([[0, 2], [5, 10], [13, 23], [24, 25]], [[1, 5], [8, 12], [15, 24], [25, 26]])', [[1, 2], [5, 5], [8, 10], [15, 23], [24, 24], [25, 25]]), ('intervalIntersection([[1, 3], [5, 9]], [])', [])])

K.lesson('practice', 'Lab, project files and LeetCode', fill('''
<p>You need PostgreSQL for the two lessons about migrations. All the other programs run with Django alone. On Windows the programs run as they are, and only gunicorn needs WSL.</p>
[[setup]]
[[lab]]
[[leet]]
''', setup=setup('Django for production', [
        ('Windows', 'winget install PostgreSQL.PostgreSQL.16, or work inside WSL as in chapter 3.1'),
        ('macOS', 'brew install postgresql@16, then brew services start postgresql@16'),
        ('Linux', 'sudo apt install postgresql'),
        ('Packages', 'uv add "django>=6.1,<6.2" "psycopg[binary]" whitenoise gunicorn'),
        ('Look at your settings', 'python manage.py check --deploy'),
        ('Look at the SQL of a migration', 'python manage.py sqlmigrate shop 0007'),
        ('Look for old habits', 'python -Wa manage.py test')]),
    lab=lab('bring one project to production', '<p>1. Run check --deploy in a project of yours and repair every point, or silence it with a reason beside it. 2. Start the project without its variables and see that it refuses. 3. Put nginx or Caddy in front, open the site over HTTPS and send a form. Take SECURE_PROXY_SSL_HEADER out and watch what happens. 4. Switch on the manifest storage, run collectstatic, and write one test that opens your three main pages with it. 5. Set SECURE_CSP_REPORT_ONLY to self and a nonce, write a view that logs the reports, and click through the site. Repair what appears, then make the policy strict. 6. Open psql, start a transaction with BEGIN and read a table. In a second window run a migration that adds a column, and in a third one a page. Then do it again with PGOPTIONS and a lock_timeout. 7. Remove a field in three steps. After each one, start the version before it and save an object. 8. Run your tests with -Wa and write down what Django 2028 will no longer accept.</p>'),
    leet=leet('<h3>LeetCode practice</h3><p>One problem about what has to come before a step, and one about the times at which two versions run together.</p>')),
    kw=['setup', 'PostgreSQL', 'WhiteNoise', 'gunicorn', 'lab', 'LeetCode'])

K.lesson('recap', 'Chapter summary', fill('''
[[recap]]
[[ladder]]
[[files]]
''', recap=recap([
    'A project that lacks a secret should not start. DEBUG is off unless one exact word switches it on, and check --deploy reads the list for you.',
    'Behind a proxy Django does not see HTTPS. SECURE_PROXY_SSL_HEADER repairs the endless redirect, the refused form and the missing HSTS header together.',
    'Put a hash of the content into the names of static files, let browsers keep them for ever, and keep the files of the last release for open pages.',
    'A Content Security Policy names who may run scripts. Give your own inline scripts a nonce, start in report mode, and leave unsafe-inline out.',
    'A quick migration can stop a site while it waits. Read the SQL, set a lock_timeout, and build large indexes concurrently.',
    'Old and new code share the table during a deploy. Use db_default for new columns, and remove a field in three releases.',
    'Migrate once and before the new code. Run the tests with warnings long before the next Django.'],
    'This was the last chapter of the part about production web backends. The whole path from a first project to a release that nobody notices is now behind you. Take the lab and do it with a project of your own.'),
    ladder=ladder('<p>Say why DEBUG must be off, what collectstatic does, and what a migration is.</p>',
        '<p>Configure a project behind a proxy, serve static files with hashes, and add a column without an error for anybody.</p>',
        '<p>Introduce a Content Security Policy into an old site, plan the removal of a field over three releases, and set limits for the waiting of migrations.</p>',
        '<p>Own the release of a busy site. Write down its order, prove that the old code runs on the new table, practise the way back, and keep the project one version behind the newest at most.</p>', title='What to be able to do at each level'),
    files=files('Three tasks: build the name of a static file, decide which script a policy lets in, and find the step of a release that breaks a running version.')),
    kw=['summary', 'recap'])

K.quiz('e', 'A stranger causes an error in a view of a site that runs with DEBUG = True. What does he see?', ['Source code, local variables and many settings', 'Only the text Server Error', 'An empty page', 'The login form of the admin'], 0, 'Remember the length of the two pages.', 'The debug page is made for you and shows everything that helps to find the mistake. In the program it had almost 50,000 characters and contained the card number. With DEBUG off it had 145.')
K.quiz('e', 'Why does the name of a static file get a hash of its content?', ['A changed file gets a new name, so no browser uses an old copy', 'So that nobody can guess the name', 'To make the file smaller', 'To encrypt the content'], 0, 'Think of the menu on the refrigerator.', 'Browsers remember files by their name. A new content under a new name cannot be confused with the old one, and each file may be kept for ever.')
K.quiz('e', 'Which command shows the SQL of a migration without running it?', ['python manage.py sqlmigrate shop 0007', 'python manage.py migrate --fake', 'python manage.py showmigrations', 'python manage.py makemigrations --check'], 0, 'The name says what you get.', 'sqlmigrate prints the statements. showmigrations lists which ones have run, and --fake marks one as done without doing it.')
K.quiz('m', 'After a move behind a load balancer, the browser reports too many redirects. What is the cause?', ['Django sees plain HTTP from the balancer and redirects to HTTPS for ever', 'The certificate has expired', 'ALLOWED_HOSTS is empty', 'The session cookie is too large'], 0, 'What does Django see of the way between browser and balancer?', 'The visitor already uses HTTPS, but the last part of the way does not. SECURE_PROXY_SSL_HEADER tells Django which header carries this fact.')
K.quiz('m', 'You switch SECURE_SSL_REDIRECT off to stop the loop. What still fails?', ['Forms, with status 403', 'All pages, with status 500', 'Static files', 'Nothing'], 0, 'Django compares two addresses when a form arrives.', 'Django takes itself for http://shop.example, and the form says it comes from https://shop.example. The correct token does not help. The header setting repairs both.')
K.quiz('m', 'A page needs its own inline script, and you want a strict policy. What do you do?', ['Give the script a nonce', "Add 'unsafe-inline'", 'Switch the policy off for this page', 'Write the script into an onclick attribute'], 0, 'What can an attacker not know?', "The nonce is new for each answer. 'unsafe-inline' would also let in every script from a comment, and an attribute cannot carry a nonce.")
K.quiz('m', 'A field gets default=0 in a plain AddField. During the deploy old copies are still running. What happens to them?', ['They can read books, but not save new ones', 'Nothing', 'They cannot read books', 'They write 0 into the new column'], 0, 'What does Django do with the default after the column has been added?', 'It removes it from the table. The old code does not send the column, the database has no default, and it refuses the row. db_default keeps it in the table.')
K.quiz('m', 'Why should migrate not run in the start command of each container?', ['Several containers would run the same migration at the same time', 'Containers have no database driver', 'migrate needs DEBUG', 'It would make the image larger'], 0, 'Four containers start in the same second.', 'migrate takes no lock against a second one. Run it once, as a step of its own, before the new copies start.')
K.quiz('h', 'A migration needs 5 ms, and still the whole site stood for 40 s. What happened?', ['It waited for a lock behind a long query, and all others waited behind it', 'It rewrote the table', 'PostgreSQL restarted', 'The migration ran twice'], 0, 'Look at the queue and not at the clock of the migration.', 'The strong lock has to wait for every reader, and new readers stand behind it. A lock_timeout limits this time to a value that you choose.')
K.quiz('h', 'A field has left the code through SeparateDatabaseAndState, and the column still exists as NOT NULL without a default. Who has a problem?', ['The new code, when it writes', 'The old code, when it reads', 'The old code, when it writes', 'Nobody'], 0, 'Which version no longer sends the column?', 'The new version does not know the column and sends no value for it. That is why the column gets a db_default one release earlier.')
K.quiz('h', 'A script file on your own server was changed by an attacker and sends card data away. Which directive could stop it?', ['connect-src, since it limits where data may go', "script-src 'self'", 'A nonce for inline scripts', 'object-src'], 0, 'The file comes from an allowed address.', "script-src 'self' lets it run, because it does come from your site. A list of allowed targets for data does not contain the address of the attacker. form-action does the same for forms.")
K.quiz('x', 'A team wraps a page in cache_page and also uses {{ csp_nonce }} in its template. What is wrong with that?', ['All visitors get the same nonce, so an attacker can learn it', 'The nonce makes the cache key too long', 'The header is lost in the cache', 'Nothing, the nonce belongs to the page'], 0, 'What makes the number a secret?', 'It is only worth something if it is new for each answer. From the cache comes the same page with the same number for everybody, and whoever loads it can put this number into his own script.')

K.calc('e', 'A server sends Cache-Control: max-age=31536000. How many days are that?', '365', 'A day has 86,400 seconds.', ['60 &times; 60 &times; 24 = 86,400 s per day.', '31,536,000 / 86,400.', eq('365 days')], check=31536000 / 86400)
K.calc('e', 'During a migration no request to a table gets through for 15 s. 40 requests per second need this table. How many requests are waiting at the end?', '600', 'They all stay in the queue.', ['Each second 40 more arrive.', '15 &times; 40.', eq('600')], check=15 * 40)
K.calc('e', 'A nonce is made from 16 random bytes and written with an alphabet of 64 signs, so each sign carries 6 bits. How many signs are needed?', '22', 'Count the bits first.', ['16 &times; 8 = 128 bits.', '128 / 6 = 21.3.', 'The rest needs one more sign, so round up.', eq('22')], check=-(-16 * 8 // 6))
K.calc('m', 'A site has 20,000 visits a day, and 75 percent of the visitors still have the CSS file of 120 KB in their browser. How many MB per day are not sent, with 1,000 KB in one MB?', '1800', 'Only count the visitors who have the file.', ['0.75 &times; 20,000 = 15,000 visits.', '15,000 &times; 120 = 1,800,000 KB.', '1,800,000 / 1,000.', eq('1,800 MB')], check=20000 * .75 * 120 / 1000)
K.calc('m', 'A new column is filled for 6,000,000 rows in groups of 5,000. One group takes 40 ms, and then the job pauses for 60 ms. How many minutes does it take?', '2', 'How many groups are there?', ['6,000,000 / 5,000 = 1,200 groups.', '1,200 &times; (0.04 + 0.06) = 120 s.', '120 / 60.', eq('2 minutes')], check=6000000 / 5000 * .1 / 60)
K.calc('m', 'A deploy script runs migrate with lock_timeout = 2 s. It tries at most 5 times and waits 30 s between two attempts. After how many seconds does it give up at the latest?', '130', 'There are fewer pauses than attempts.', ['5 &times; 2 = 10 s of waiting for the lock.', '4 pauses &times; 30 = 120 s.', '10 + 120.', eq('130 s')], check=5 * 2 + 4 * 30)
K.calc('m', 'A report reads a table from second 0 to second 10. At second 3 a migration asks for the lock, with lock_timeout = 2 s. A visitor comes at second 3.5. How many seconds does he wait?', '1.5', 'When does the migration leave the queue?', ['The migration gives up at 3 + 2 = 5 s.', 'Then the visitor may read beside the report.', '5 &minus; 3.5.', eq('1.5 s')], check=3 + 2 - 3.5)
K.calc('m', 'A site sends HSTS with 3,600 s. At 14:00 its certificate breaks. The last visit of a customer was at 13:45. For how many minutes after 14:00 does her browser still insist on HTTPS?', '45', 'The memory counts from her last visit.', ['3,600 s are 60 minutes.', '13:45 plus 60 minutes is 14:45.', '14:45 &minus; 14:00.', eq('45 minutes')], check=60 - 15)
K.calc('h', '8 copies are replaced 2 at a time, and each pair takes 45 s until the new ones serve. A migration at the start has removed a column, so all requests to old copies fail. 30 requests per second are spread evenly over 8 serving copies. How many requests fail?', '3375', 'Write down the share of old copies in each of the four rounds.', ['Old copies in the four rounds: 8, 6, 4 and 2 of 8.', 'The shares add up to 20 / 8 = 2.5.', '2.5 &times; 45 s &times; 30.', eq('3,375')], check=sum((8 - 2 * r) / 8 for r in range(4)) * 45 * 30)
K.calc('h', 'A plain CREATE INDEX runs for 90 s and stops all writes. The site has 12 writes per second, each one holds a connection while it waits, and the pools have 60 connections in all. After how many seconds is no connection left?', '5', 'Nobody gives a connection back.', ['Each second 12 more connections are occupied.', '60 / 12.', 'From then on pages that only read fail as well.', eq('5 s')], check=60 / 12)

K.assign('hashed_name', 'e', 'The name of a static file',
         'Write <code>hashed_name(name, content)</code>. It returns the name with the first 12 characters of the MD5 hash of the content before the last ending, as Django does. <code>shop.css</code> becomes <code>shop.</code>, then the 12 characters, then <code>.css</code>. If the name has no ending, put the hash at the end with a dot in front. The content is a text, so turn it into bytes with UTF-8. A dot in a folder name is not an ending.',
         '''import hashlib


def hashed_name(name, content):
    return name
''',
         [('hashed_name("logo.svg", "<svg></svg>")', 'logo.7b56e1eab00e.svg'), ('hashed_name("js/app.min.js", "")', 'js/app.min.d41d8cd98f00.js'), ('hashed_name("LICENSE", "")', 'LICENSE.d41d8cd98f00'), ('hashed_name("v1.2/LICENSE", "")', 'v1.2/LICENSE.d41d8cd98f00')],
         '''import hashlib


def hashed_name(name, content):
    digest = hashlib.md5(content.encode()).hexdigest()[:12]
    folder, slash, file = name.rpartition("/")
    stem, dot, ending = file.rpartition(".")
    if not dot:
        return f"{folder}{slash}{file}.{digest}"
    return f"{folder}{slash}{stem}.{digest}.{ending}"
''',
         'rpartition splits at the last place where a text occurs. Split off the folder first.',
         'The first name is the one from the program in the lesson about static files. MD5 is not good enough for passwords or signatures. Here it only has to notice a change, and nobody attacks it.')
K.assign('may_run', 'm', 'What a policy lets in',
         'Write <code>may_run(sources, script)</code>. <code>sources</code> is the list from script-src. <code>script</code> is a dict that may have <code>"src"</code>, the address of a file, and <code>"nonce"</code>. Without <code>"src"</code> it is an inline script. A matching nonce, written as <code>\'nonce-abc\'</code> in the list, lets every script in. A file whose address begins with <code>/</code> needs <code>\'self\'</code>. Another file needs its host in the list, for example <code>https://maps.example</code>. An inline script needs <code>\'unsafe-inline\'</code>, and this word is ignored as soon as the list contains any nonce, as real browsers do.',
         '''def may_run(sources, script):
    return True
''',
         [('may_run(["\'self\'"], {"src": "/static/shop.js"})', True), ('may_run(["\'self\'"], {})', False), ('may_run(["\'self\'", "\'nonce-abc\'"], {"nonce": "abc"})', True), ('may_run(["\'self\'", "\'nonce-abc\'"], {"nonce": "old"})', False),
          ('may_run(["\'unsafe-inline\'"], {})', True), ('may_run(["\'unsafe-inline\'", "\'nonce-abc\'"], {})', False), ('may_run(["\'self\'", "https://maps.example"], {"src": "https://maps.example/map.js"})', True), ('may_run(["https://maps.example"], {"src": "https://maps.example.evil.example/map.js"})', False)],
         '''def may_run(sources, script):
    if "nonce" in script and f"'nonce-{script['nonce']}'" in sources:
        return True
    src = script.get("src")
    if src is None:
        has_nonce = any(s.startswith("'nonce-") for s in sources)
        return "'unsafe-inline'" in sources and not has_nonce
    if src.startswith("/"):
        return "'self'" in sources
    host = "/".join(src.split("/")[:3])
    return host in sources
''',
         'Look at the nonce first. For a foreign file, cut the address after the host and compare the whole piece.',
         'The last test is the classic mistake. With startswith a foreign host that only begins like an allowed one would get in. Real policies know more forms, such as paths and stars.')
K.assign('first_break', 'h', 'The step that breaks a running version',
         'Write <code>first_break(steps)</code>. Go through the steps of a release and return the number of the first one, counted from 1, after which a running version does not fit the table, or 0 if there is none. The steps are <code>("add", column, optional)</code>, where optional means that the column may be left out when writing because it has a default in the table or may be empty, <code>("optional", column)</code>, which makes an existing column optional, <code>("drop", column)</code>, <code>("start", version, columns)</code> and <code>("stop", version)</code>. A version does not fit if it uses a column that is missing, or if there is a column that it does not use and that is not optional. The table is empty at the start.',
         '''def first_break(steps):
    return 0
''',
         [('first_break([("add", "title", False), ("start", "v1", ["title"]), ("add", "pages", False)])', 3),
          ('first_break([("add", "title", False), ("start", "v1", ["title"]), ("add", "pages", True), ("start", "v2", ["title", "pages"]), ("stop", "v1")])', 0),
          ('first_break([("add", "title", False), ("add", "blurb", False), ("start", "v1", ["title", "blurb"]), ("start", "v2", ["title"])])', 4),
          ('first_break([("add", "title", False), ("add", "blurb", False), ("start", "v1", ["title", "blurb"]), ("optional", "blurb"), ("start", "v2", ["title"]), ("drop", "blurb"), ("stop", "v1")])', 6),
          ('first_break([("add", "title", False), ("add", "blurb", False), ("start", "v1", ["title", "blurb"]), ("optional", "blurb"), ("start", "v2", ["title"]), ("stop", "v1"), ("drop", "blurb")])', 0)],
         '''def first_break(steps):
    table, running = {}, {}
    for number, (kind, name, *rest) in enumerate(steps, 1):
        if kind == "add":
            table[name] = rest[0]
        elif kind == "optional":
            table[name] = True
        elif kind == "drop":
            table.pop(name)
        elif kind == "start":
            running[name] = set(rest[0])
        else:
            running.pop(name)
        needed = {column for column, optional in table.items() if not optional}
        for uses in running.values():
            if not needed <= uses <= set(table):
                return number
    return 0
''',
         'Keep a dict for the table and one for the running versions. After each step compare every version with the table.',
         'The whole rule fits into one line: what is needed must be a part of what the version uses, and that must be a part of the table. The last two tests differ only in the order of the last two steps, and only one of them is safe.')

spread(K, 61)

K.must('Settings', 'Raise ImproperlyConfigured for a missing secret. DEBUG only on with one exact word. manage.py check --deploy --fail-level WARNING in CI. SECRET_KEY_FALLBACKS for a planned change of the key.')
K.must('Behind a proxy', 'SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https"), only if the proxy sets and cleans the header. Repairs the redirect loop, the 403 on forms and HSTS.')
K.must('HTTPS', 'SESSION_COOKIE_SECURE, CSRF_COOKIE_SECURE, SECURE_HSTS_SECONDS = 3600 at first, a year later. ALLOWED_HOSTS with real names. Health check in the first middleware.')
K.must('Static files', '{% static %}, collectstatic in the build, a manifest storage, WhiteNoise directly after SecurityMiddleware. Keep the files of the last release. Media files on another domain.')
K.must('CSP (6.0)', 'ContentSecurityPolicyMiddleware, SECURE_CSP, CSP.SELF, CSP.NONCE, context processor csp. First SECURE_CSP_REPORT_ONLY. No unsafe-inline, no cache for pages with a nonce. Name form-action yourself.')
K.must('Migrations', 'sqlmigrate, PGOPTIONS="-c lock_timeout=2s", AddIndexConcurrently with atomic = False, fill in groups, apps.get_model in RunPython.')
K.must('Old and new code', 'AddField with db_default. Remove: db_default, then SeparateDatabaseAndState, then DROP COLUMN days later. A new name: db_column.')
K.must('Release', 'makemigrations --check, tests with -W error::PendingDeprecationWarning, build, check --deploy, backup, migrate once, replace the copies. For an upgrade: python -Wa manage.py test.')

T = K.topic(
    slug='py-django-ship', topic='py-django-ship',
    step=(3, 'Django in production', 'py-p3', 'Make a Django project fast with query budgets, fetch modes, indexes and a cache that stays right, use async views where they help, then bring it to production with safe settings, static files, a Content Security Policy and migrations that do not stop the site.', 'Advanced'),
    title='Django 6 in production: settings, static files, CSP, migrations', short='Django in production', badge='3.2', minutes=135,
    lead='Bring a Django project to the public and keep it there. You write settings that refuse to start with a hole, put the site behind a proxy, give static files a fingerprint, write a guest list for scripts, change tables while people use them, and plan the order of a release and the way to the next Django.',
    desc='Django 6.1 in production: settings from the environment and check --deploy, SECRET_KEY_FALLBACKS, HTTPS behind a proxy with SECURE_PROXY_SSL_HEADER, CSRF and HSTS, static files with a manifest and WhiteNoise, the built in Content Security Policy with nonces and report mode, migrations on PostgreSQL 16 with lock_timeout and AddIndexConcurrently, old and new code on one table with db_default and SeparateDatabaseAndState, the order of a release, and upgrades up to Django 2028. All programs were really run.',
    summary='Safe settings, HTTPS behind a proxy, static files with hashes, Content Security Policy, migrations without downtime, release order and upgrades.',
    keywords=['Django', 'Django 6.1', 'deployment', 'check --deploy', 'static files', 'WhiteNoise', 'CSP', 'zero downtime migrations', 'db_default', 'upgrade'],
    recap='<p>Refuse to start without secrets, tell Django about HTTPS, give files a hash, write a guest list for scripts, limit the waiting of migrations, let every table fit every running version, and test with warnings.</p>',
    added='2026-12-26', leet=leet_items())
