# Web 1.2: security misconfiguration and secure headers (OWASP A02:2025). Checked against the OWASP Top 10:2025
# list, the OWASP Secure Headers Project, MDN pages on Strict-Transport-Security (preload needs max-age of at least
# 31536000 with includeSubDomains), Content-Security-Policy, X-Content-Type-Options, Referrer-Policy and
# Permissions-Policy, RFC 6265bis cookie prefixes (__Host-), the MDN HTTP Observatory (which replaced Mozilla
# Observatory in 2024), CIS Benchmarks, UpGuard's report on Microsoft Power Apps portals (August 2021, 38 million
# records exposed by a default setting) and Toyota's statement of May 2023 (vehicle data of about 2.15 million
# customers in Japan reachable for about ten years because of a cloud setting).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-misconfig')
K = Kit()

K.code('header_audit', r'''
# Check one response's headers against a simple hardening list
headers = {
    "Server": "nginx/1.18.0",
    "Strict-Transport-Security": "max-age=86400",
    "X-Content-Type-Options": "nosniff",
    "Set-Cookie": "session=ab12; Path=/; HttpOnly",
}

def audit(h):
    found = []
    hsts = h.get("Strict-Transport-Security", "")
    if "max-age=" not in hsts:
        found.append("add Strict-Transport-Security")
    elif int(hsts.split("max-age=")[1].split(";")[0]) < 31536000:
        found.append("HSTS max-age should be at least 31536000")
    for need in ("Content-Security-Policy", "Referrer-Policy"):
        if need not in h:
            found.append("add " + need)
    if h.get("X-Content-Type-Options", "").lower() != "nosniff":
        found.append("add X-Content-Type-Options: nosniff")
    cookie = h.get("Set-Cookie", "")
    for flag in ("Secure", "HttpOnly", "SameSite"):
        if cookie and flag.lower() not in cookie.lower():
            found.append(f"cookie needs {flag}")
    if any(ch.isdigit() for ch in h.get("Server", "")):
        found.append("hide the server version (and keep it patched)")
    return found

for item in audit(headers):
    print("-", item)
''')

K.code('drift', r'''
# Configuration drift: compare the live settings with the approved baseline
baseline = {"debug": False, "directory_listing": False, "tls_min": "1.2", "admin_panel_public": False,
            "default_accounts": 0, "error_detail": "generic"}
live = {"debug": True, "directory_listing": False, "tls_min": "1.0", "admin_panel_public": False,
        "default_accounts": 1, "error_detail": "generic", "sample_app_installed": True}

for key in sorted(set(baseline) | set(live)):
    want, have = baseline.get(key, "(not in baseline)"), live.get(key, "(missing)")
    if want != have:
        print(f"DRIFT  {key:22s} baseline={want!s:18s} live={have}")
''')

K.code('error_page', r'''
# A safe error handler: a short message and a reference for the user, full details only in the server log
import traceback, uuid

def handle(func):
    try:
        return 200, func()
    except Exception:
        ref = uuid.uuid4().hex[:8]
        server_log = f"[{ref}] " + traceback.format_exc().splitlines()[-1]
        print("server log:", server_log)            # stays on the server
        return 500, f"Something went wrong. Please quote reference {ref}."

def broken():
    return {"total": 10 / 0}

status, body = handle(broken)
print("user sees :", status, body.split("reference")[0] + "reference ********")
''')

NGINX = '''server {
    listen 443 ssl;
    server_tokens off;
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
    add_header Content-Security-Policy "default-src 'self'; frame-ancestors 'none'; object-src 'none'" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
    autoindex off;
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'A02: when the settings are the weakness', f'''
<h3>The new flat with the old keys</h3>
<p>Somebody moves into a new flat. Good door, good lock. A few weeks later it turns out that the previous tenant still has a key. So has the tradesman who installed the kitchen. The window to the balcony was only ever pulled to. And on the letter box there is a note from the caretaker with the code for the front door, &ldquo;for the parcel service&rdquo;. Nobody has broken anything. Everything was simply left as it was when one arrived.</p>
<p>This is what &ldquo;misconfiguration&rdquo; means. The program is good. It was only set up in an unsafe way, or not set up at all. In 2025 it moved up to second place in the OWASP list.</p>
<p>In August 2021 it came out that 38 million records from many organisations could be read by everybody, among them data on vaccinations. In the software they used, one setting was open by default, and nobody had changed it. In May 2023 Toyota announced that data of about 2.15 million customers had been reachable for about ten years. One switch in the cloud. Ten years.</p>
{risk('A single unsafe setting, such as a public storage bucket, a debug mode left on or a default admin password, can expose a whole system without any clever attack at all.')}
{wwh('Misconfiguration is any setting that makes a system less safe than it should be: defaults, extras, open access, chatty errors or missing hardening.',
     'Systems have thousands of settings across many layers, defaults favour ease of use over safety, and live settings drift from what was approved.',
     'Start from a hardened baseline, remove what you do not need, set security headers, keep errors generic, store configuration as code, and scan for drift continuously.')}
<h3>The usual suspects</h3>
{table(['Common misconfiguration', 'Why it hurts'], [
    ['Default or shared admin passwords', 'Anyone who reads the manual can sign in'],
    ['Debug mode on in production', 'Shows code, settings and sometimes a live console'],
    ['Detailed error pages', 'Reveal file paths, versions and database names'],
    ['Directory listing', 'Lists every file in a folder, including backups'],
    ['Sample apps and unused features left installed', 'Extra code that nobody patches'],
    ['Public cloud storage or databases', 'Data readable by anyone who finds the address'],
    ['Missing security headers', 'Browsers do not get the extra protections they could apply'],
    ['Over wide CORS settings', 'Any website can read your API answers with the user’s cookies']])}
<p>Read the table and ask for each line, &ldquo;Who was supposed to have thought of this?&rdquo; With the default password it is the person who set up the device. With debug mode the person who was looking for a mistake on Friday and then went home. With the public folder the person who quickly wanted to show something to a partner. All of them are good people who were in a hurry.</p>
<p>So it does not help to say, &ldquo;Please be more careful.&rdquo; It helps if the safe state is the one that comes about by itself, and if a machine looks every day whether it is still like this. The whole chapter is about these two things.</p>
''', kw=['security misconfiguration', 'A02:2025', 'default password', 'debug mode', 'error pages', 'directory listing', 'public bucket', 'Power Apps 2021', 'Toyota 2023', 'CORS'])

K.lesson('headers', 'Security headers: free protection from the browser', f'''
<h3>The slip of paper at the parcel</h3>
<p>Somebody sends a parcel and sticks notes on it. &ldquo;Fragile.&rdquo; &ldquo;Only hand over in person.&rdquo; &ldquo;Do not leave with the neighbours.&rdquo; The postman reads them and acts on them. Without the notes he does what he thinks is right, and this is often fine but not always.</p>
<p>When a server sends a page, there are also such notes on it. They are called headers. The visitor does not see them, but the browser reads them, and it is a very conscientious postman. &ldquo;Only ever come to me over https.&rdquo; &ldquo;Only run programs that come from me.&rdquo; &ldquo;Do not show me inside a stranger&rsquo;s page.&rdquo; It costs nothing. One only has to write it on.</p>
{viz('ehheaders')}
<h3>Seven notes and no notes</h3>
<p>In the animation there is a page from an old server. Seven checks, and nearly all of them come out badly. In the end 2 points out of 14, grade F. In addition the server tells everybody which version it is, Apache 2.4.49. This is as if there were a sign on the front door, &ldquo;Lock by manufacturer X, model from 2021&rdquo;. For this version there were known holes.</p>
<p>Now choose &ldquo;Well hardened&rdquo;. Everything is green, and the page looks precisely the same to the visitor. Then put in the headers of a page of your own. You find them in the developer tools of the browser, under Network.</p>
{run('header_audit')}
<h3>Going through six lines</h3>
<p><code>HSTS max-age should be at least 31536000</code>. This is one year in seconds, 365 times 24 times 3,600. The note says, &ldquo;For this long, only come over https.&rdquo; If it is only valid for one hour, then somebody who comes every Monday has no protection each Monday morning.</p>
<p><code>add Content-Security-Policy</code>. This is the most powerful of them, and it gets its own part in the chapter on XSS. <code>Referrer-Policy</code>: when somebody clicks on a link to another page, the browser tells that page where they are coming from. If there is something private in the address, it goes along.</p>
<p><code>cookie needs Secure</code> and <code>SameSite</code>. The cookie is the wristband by which the server recognises you. Secure means, &ldquo;only show it over an encrypted connection&rdquo;. SameSite means, &ldquo;do not show it if somebody else sent you&rdquo;. The third one, HttpOnly, was there already: &ldquo;no program on the page may read it.&rdquo;</p>
{table(['Header', 'Good value', 'Protects against'], [
    ['Strict-Transport-Security', '<code>max-age=63072000; includeSubDomains</code>', 'Downgrade to http, cookie theft on public WiFi'],
    ['Content-Security-Policy', "<code>default-src 'self'; object-src 'none'</code>", 'Injected scripts (XSS), unwanted plugins'],
    ['CSP frame-ancestors or X-Frame-Options', "frame-ancestors 'none' or DENY", 'Clickjacking'],
    ['X-Content-Type-Options', 'nosniff', 'Files treated as a different type'],
    ['Referrer-Policy', 'strict-origin-when-cross-origin', 'Leaking full addresses with tokens in them'],
    ['Permissions-Policy', 'camera=(), microphone=()', 'Misuse of device features'],
    ['Set-Cookie flags', '__Host- prefix, Secure, HttpOnly, SameSite=Lax', 'Cookie theft and cross site requests']])}
<h3>Which one first</h3>
<p>If you have only one hour today, then take these three: HSTS, nosniff, and the flags on the cookie. They break almost nothing. For the Content-Security-Policy take your time, since a strict one can also stop things that you need. There is a mode for this in which it only reports and does not block. Leave it running for two weeks, read what it reports, and then switch it on.</p>
<h3>A small sum with one missing word</h3>
<p>A shop has 40,000 visitors a day. Suppose that one in 2,000 is sitting in a café or in an airport in whose Wi-Fi somebody is listening. This makes 20 a day. They type in the address of the shop without <code>https</code>, since nobody types that. The first request then goes out unprotected, and only after that does the server send them over to the encrypted side.</p>
<p>With HSTS the browser remembers, &ldquo;With this shop, never without encryption.&rdquo; From the second visit onwards this first unprotected request no longer exists. If 80 percent of the visitors come back, then 16 of the 20 are protected, with a line that somebody wrote once. For the other four there is a list which is built into the browsers and in which one can have one&rsquo;s address entered. Then even the first visit is encrypted.</p>
<p>This is a good example of how these notes work. None of them makes an attack impossible. Each one removes a little piece of luck that somebody would need.</p>
''', kw=['security headers', 'HSTS', 'Strict-Transport-Security', 'Content-Security-Policy', 'CSP', 'frame-ancestors', 'X-Frame-Options', 'nosniff', 'Referrer-Policy', 'Permissions-Policy', 'cookie flags', '__Host-', 'HTTP Observatory'])

K.lesson('harden', 'Hardening a web server step by step', f'''
<h3>The first day in the holiday flat</h3>
<p>There are people who go through a holiday flat once as soon as they arrive. Is the gas off? Do the windows close? Where is the fuse box? Is there a smoke detector? It takes ten minutes, and after that they enjoy the holiday. They do it in the same order each time, and so they never forget anything.</p>
<p>Hardening is this round. One does not begin with what one can think of at the moment, but with a list on which others have already thought. The CIS Benchmarks are such lists, free of charge, for nearly every system, and for each point it says why.</p>
{show('nginx: a hardened site block (lab example)', NGINX, {3: 'Hides the nginx version number in headers and error pages.', 4: 'Browsers use https only for two years, including subdomains.', 5: 'Scripts only from this site, no plugins, no framing.', 10: 'No automatic file listings for folders without an index page.'}, 'nginx')}
<h3>Ten lines for a web server</h3>
<p>Line 3 takes away the sign with the version. This does not repair anything. A lock does not get better if one no longer says what it is called. But the programs that search the internet for a particular version pass by.</p>
<p>Line 4 is HSTS with two years. Line 5 says where programs may come from. Line 10 is interesting. If somebody opens a folder in which there is no start page, some servers show a list of everything that is in it. In such lists people have found <code>backup-old.zip</code> and <code>customers-final-final.xlsx</code>. <code>autoindex off</code>, and it is over.</p>
{steps('A hardening routine', ['Start from the CIS Benchmark for your server and operating system.',
       'Remove sample apps, unused modules and unused accounts.',
       'Change every default password, and use unique strong ones.',
       'Turn off version banners, directory listing and debug modes.',
       'Add the security headers and require TLS 1.2 or newer.',
       'Put admin pages behind a VPN or allow list plus multi factor sign in.',
       'Keep the settings in version control and apply them automatically.'])}
<h3>What an error page tells</h3>
{run('error_page')}
<p>Something is broken, a division by zero. In the log there is the whole truth with a number, <code>4a1de812</code>. The user sees a friendly sentence and the same number.</p>
<p>If you leave it as it is by default, then in many frameworks the user sees the whole truth. File names, versions, the line in the code, sometimes even the address of the database. For somebody who is looking for a way in this is a plan of the house. For your customer it is merely frightening.</p>
<p>The number connects the two. &ldquo;Something went wrong with me, 4a1de812.&rdquo; And in one second you have found it.</p>
''', kw=['hardening', 'CIS Benchmarks', 'baseline', 'server_tokens', 'autoindex', 'TLS 1.2', 'admin panel', 'generic errors', 'configuration as code', 'nginx'])

K.lesson('drift', 'Configuration as code and drift detection', f'''
<h3>The kitchen drawer after half a year</h3>
<p>You sort the kitchen drawer. Knives on the left, spoons on the right. After half a year there is a screwdriver in it, three rubber bands and a key for which nobody knows the lock. Nobody decided this. It happened.</p>
<p>With servers it is the same. On Friday somebody switches on debug to find a mistake. They find it, everybody is relieved, and it stays on. Someone installs a sample program, &ldquo;only for a moment&rdquo;. This is called drift.</p>
{run('drift')}
<h3>Four deviations</h3>
<p>The program holds two lists side by side. This is how it was agreed, this is how it really is. <code>debug</code>: agreed False, is True. <code>default_accounts</code>: agreed 0, there is one. <code>sample_app_installed</code>: does not appear in the agreement at all, but exists. And <code>tls_min</code> is at 1.0 instead of 1.2, somebody probably had a customer with a very old device.</p>
<p>The third line is the most valuable. Many scanners only look at whether what is in the list is right. What nobody has thought of does not appear on any list. So compare in both directions: is something missing, and is there something too much?</p>
{detect('Signals of risky configuration', [
    ['Live setting differs from the baseline', 'Configuration scanners, Wazuh SCA, cloud posture tools', 'Revert through the code pipeline, find out who changed it'],
    ['Storage bucket or database made public', 'Cloud audit logs and posture alerts', 'Make it private at once, check access logs for downloads'],
    ['Debug or test endpoints answering', 'Scheduled scans of your own sites', 'Turn off, add a test to stop it returning'],
    ['Stack traces in responses', 'Web logs, response scanning', 'Switch to generic errors']])}
<h3>Not repairing by hand</h3>
<p>When a deviation has been found, one&rsquo;s fingers itch. Quickly log in, change it, done. Do not do that. The agreed state is in a file in a repository, somebody has looked at it, and a tool such as Ansible or Terraform brings the server into this state. If you repair by hand, then you are making precisely the same movement that brought about the mess, only in the good direction. Next time nobody knows what is right.</p>
<p>And ask why it was changed. Behind each deviation there is a person with a reason. If it was necessary, then it belongs in the file. If you only switch it off, then on Friday it is on again.</p>
{note('Fixing a public bucket is not the end. Read its access logs to learn whether anyone downloaded the data, because that decides whether people must be told.', 'warn')}
<h3>Why one compares and does not only check</h3>
<p>There are two ways of looking after a room. One can go through it with a list of rules, &ldquo;no candle burning, no window open&rdquo;. Or one can take a photograph on the first day and lay it beside the room later.</p>
<p>The rules find what somebody thought of. The photograph finds everything that is different, even if nobody would have thought of it. In the drift program this was the sample application. No rule said, &ldquo;There must be no sample application.&rdquo; But it was not in the picture.</p>
<p>Good teams do both. The rules come from the CIS list and are the same for everybody. The photograph is your own, and it is taken anew every time something is changed on purpose. If this second step is forgotten, then the comparison reports the same twelve differences every morning, and after two weeks nobody reads it any more. A photograph that is not kept up to date is worth less than none.</p>
''', kw=['configuration drift', 'configuration as code', 'Ansible', 'Terraform', 'Wazuh SCA', 'cloud posture', 'CSPM', 'baseline', 'audit logs'])

K.lesson('teams', 'Red, Blue and Purple on misconfiguration', f'''
<h3>Hide and seek with a light switch</h3>
<p>There is a purple exercise that is good for a rainy Tuesday. Purple goes to a test server and switches on debug mode, at 9:14, and tells nobody except the referee. Then everybody works as usual. When does somebody notice?</p>
{teams('With permission, reviews the test copy of the site for exposed admin pages, missing headers, default accounts and chatty errors, and reports each with the exact setting.',
       'Keeps hardened baselines as code, scans every environment daily, and treats any drift as a ticket with an owner.',
       'Plants an agreed misconfiguration on a test server, such as debug mode on, and measures how long until it is detected and reverted.')}
<p>The first time it is often never. After a week Purple says, &ldquo;It has been on for seven days.&rdquo; The scanner was running, it had even found it. The report was in a folder that nobody reads. So the repair is not a better scanner but a ticket with a name on it.</p>
<p>The second time it is 26 hours, since the scanner runs at night. &ldquo;Can it run every hour?&rdquo; It can. The third time, 40 minutes. From &ldquo;never&rdquo; to 40 minutes in three weeks, and nobody had to buy anything.</p>
{lab('Start your own Juice Shop or DVWA from the home lab chapter and check its headers in the browser’s developer tools (Network tab). Paste them into the animation above. Then put nginx in front of it with the hardened block from this chapter and check again.')}
''', kw=['red team', 'blue team', 'purple team', 'automation', 'scanning', 'drift ticket', 'Juice Shop', 'developer tools'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Change default passwords, hide errors, close what you do not use, and check your site’s headers.</p>',
    '<p>HSTS, CSP, frame-ancestors, nosniff, Referrer-Policy, cookie flags and prefixes, CIS Benchmarks, generic error handling.</p>',
    '<p>Configuration as code with reviews, drift detection, cloud posture management, scanning every environment, exceptions with owners and expiry dates.</p>',
    '<p>Secure by default platforms and paved roads, policy as code that blocks unsafe settings before deployment, and measuring configuration risk across an organisation.</p>')}
{grow('Spot unsafe defaults and missing headers.', 'Harden a server and its headers from a benchmark.', 'Run configuration as code with drift detection.')}
<h3>One switch and its price</h3>
<p>One folder in the cloud, by mistake public, with 12,000 customer files. How long until somebody finds it? There are programs that try out names all day long. In experiments with folders put up on purpose the first visitor often came within a day, sometimes within hours.</p>
<p>Your scanner runs once a week. On average a mistake then stays there for three and a half days, and in the worst case seven. If it runs every hour, half an hour on average. The scan costs a few cents each time. 24 times a day instead of once a week is 168 times as much, so perhaps 5 dollars per month instead of 3 cents. For 5 dollars you reduce the time from days to minutes.</p>
<p>It is even better if the folder cannot be made public in the first place. With large providers there is a switch for the entire account, &ldquo;never public, no matter what is set below&rdquo;. One click. This is the kind of protection to look for everywhere: not finding the mistake more quickly but making it impossible.</p>
<h3>A second example: the mountain hut above Zermatt</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Yannick Imboden looks after a hut at 3,000 metres. In the autumn he closes it, in the spring he opens it again. The first year he did this from memory.</p>
<p>In April the water pipe had burst. He had forgotten to drain it. In the second year he drained it, but left the window in the wood store open, and 40 centimetres of snow were lying on the beds. In the third he had thought of everything and left the emergency room locked. In January two climbers were standing in front of it in a storm. They broke the window. &ldquo;They were right to,&rdquo; says Yannick.</p>
<p>His predecessor, Old Theodul, had a yellowed sheet hanging in the kitchen, with 31 points on it. Yannick had always thought that this was for people who are not very bright. Then he read it. Point 14 was the water. Point 22 the window. Point 30, underlined twice, &ldquo;EMERGENCY ROOM OPEN&rdquo;. Beside it stood in small letters, &ldquo;1987&rdquo;. He asked. Theodul told him what had happened in 1987. After that Yannick copied out the sheet, laminated it, and added a 32nd point of his own.</p>
<p>In summer eleven people work in the hut. In June everything is where it belongs. In August the fire extinguisher is behind the potatoes, since somebody needed the hook for a jacket. The gas tap is taped open, because it is stiff. Nobody has done anything bad. &ldquo;The hut slides,&rdquo; says Yannick. &ldquo;Like the mountain. Slowly.&rdquo; So each Monday after breakfast somebody goes round with the sheet. Not always the same person, since after a while one no longer sees one&rsquo;s own hut.</p>
<p>When something is found, he does not simply put it back. &ldquo;Why was the tap taped open?&rdquo; &ldquo;Because it hurts one&rsquo;s hand.&rdquo; So he put on a new tap. The adhesive tape never came back. With the extinguisher he screwed on a second hook for jackets.</p>
<p>On the front door there used to hang a friendly sign. &ldquo;Key is under the third flower pot. Generator behind the hut. We are back on 15 May.&rdquo; It was meant for the helicopter pilot. In the fourth winter the generator was gone. Now there hangs, &ldquo;Closed. Emergency room open, door on the left. Emergency telephone 1414.&rdquo; Everything that somebody in need has to know. Nothing that somebody else would like to know.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We have a new and expensive product, so we are safe.&rdquo; With an expensive product come 400 settings, and somebody has to have looked at them. Among the large cases in this chapter there is not a single cheap program. The best lock in the world is delivered with the key in it. So for every new thing that you introduce, plan half a day for this one question: what is open here that ought to be closed?</p>
''', kw=['beginner', 'expert', 'hardening career'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through your own flat like a stranger. Who has a key? Which window is only pulled to? Which code has never been changed since you moved in, on the router for instance?</p>
<p>Then do the same with a device. Take the router. Is the password the one from the sticker? Can its administration page be reached from the internet? When was the last update? These are three lines from the table at the beginning, and they are standing in your hallway.</p>
{recap([
    '<b>A02:2025</b>: misconfiguration is number two. Power Apps 2021 (38 million records), Toyota 2023 (about 2.15 million customers, about ten years).',
    '<b>Usual suspects</b>: default passwords, debug mode, chatty errors, directory listing, sample apps, public storage, wide CORS.',
    '<b>Headers</b>: HSTS (max-age at least 31536000), CSP, frame-ancestors, nosniff, Referrer-Policy, Permissions-Policy, cookie flags and __Host-.',
    '<b>Hardening</b>: CIS Benchmarks, remove extras, hide versions, generic errors, admin behind VPN and MFA.',
    '<b>Drift</b>: configuration as code, automated apply, continuous comparison, check access logs after any exposure.'],
    'Web 1.3: software supply chain defence (A03).')}
{files('Two tasks: a header grader and a cookie flag checker.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is security misconfiguration?', ['A bug in the CPU', 'Software set up in an unsafe way, such as defaults or open settings', 'A strong password', 'A firewall rule'], 1, 'Settings, not code.', 'The software may be fine, but its settings are not.')
K.quiz('e', 'Which header tells browsers to use https only for a site?', ['Referrer-Policy', 'Strict-Transport-Security', 'X-Powered-By', 'Server'], 1, 'HSTS.', 'max-age says for how long.')
K.quiz('e', 'What should a public error page show?', ['The full stack trace', 'A short message and a reference number', 'The database password', 'The source code'], 1, 'Details stay on the server.', 'Log details privately, show a generic message.')
K.quiz('e', 'What is the first thing to do with a default admin password?', ['Share it', 'Change it to a unique strong one', 'Write it on the server', 'Leave it'], 1, 'Defaults are public.', 'Manuals publish them.')
K.quiz('m', 'Which header part stops other sites from framing your page?', ['nosniff', "CSP frame-ancestors (or X-Frame-Options)", 'Referrer-Policy', 'Server'], 1, 'Clickjacking.', "frame-ancestors 'none' blocks every framer.")
K.quiz('m', 'Which three cookie flags should a session cookie usually have?', ['Path, Domain, Expires', 'Secure, HttpOnly, SameSite', 'Max-Age, Size, Name', 'Public, Open, Shared'], 1, 'Transport, script, cross site.', 'Plus the __Host- prefix where possible.')
K.quiz('m', 'What is configuration drift?', ['A slow network', 'Live settings moving away from the approved baseline over time', 'A cloud region', 'A type of malware'], 1, 'Slowly changing.', 'Detect it by comparing live state with code.')
K.quiz('m', 'Why hide version numbers in Server headers?', ['It makes pages faster', 'It gives attackers less help, though patching matters far more', 'Browsers need it', 'It is the law'], 1, 'Less information.', 'Hiding is a small extra. Patching is the real fix.')
K.quiz('m', 'Where do you find free, detailed hardening settings for servers and cloud accounts?', ['CIS Benchmarks', 'Social media', 'The app store', 'Spam folders'], 0, 'Center for Internet Security.', 'Each setting comes with the reason for it.')
K.quiz('h', 'A storage bucket was public for a week. It is private now. What must happen next?', ['Nothing', 'Read its access logs to learn whether data was downloaded', 'Delete the logs', 'Make it public again'], 1, 'Was it read?', 'That decides who must be told.')
K.quiz('h', 'What is the minimum HSTS max-age for the browser preload list?', ['86400', '31536000 (one year)', '60', '3600'], 1, 'One year in seconds.', 'Preload also needs includeSubDomains.')
K.quiz('h', "Why does 'unsafe-inline' weaken a Content Security Policy?", ['It is slow', 'It allows inline scripts, which is how most injected scripts run', 'It blocks fonts', 'It breaks https'], 1, 'Inline is the danger.', 'Use nonces or hashes instead.')
K.quiz('x', 'In the style of a cloud security exam: what turned the Power Apps case into a large exposure?', ['A new exploit', 'A data feature that was public by default and left unchanged', 'Weak encryption', 'A phishing email'], 1, 'Defaults.', 'Secure by default settings prevent this class of problem.')
K.quiz('x', 'Which tool family continuously finds public buckets and open ports in cloud accounts?', ['Compilers', 'Cloud security posture management (CSPM)', 'Spreadsheets', 'Debuggers'], 1, 'Posture.', 'CSPM compares cloud settings with policy all the time.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'How many seconds are in 365 days (the HSTS one year value)?', '31536000', '365 &times; 24 &times; 3600.', ['24 &times; 3600 = 86,400 s a day.', '&times; 365.', eq('31,536,000')], check=365 * 86400)
K.calc('e', 'max-age=63072000 is how many days?', '730', '/ 86,400.', ['One day = 86,400 s.', '63,072,000 / 86,400.', eq('730 days, two years')], check=63072000 / 86400)
K.calc('e', 'A grader gives 2 points per good header and 1 per weak one. 4 good, 2 weak, 1 missing. Score?', '10', '4 &times; 2 + 2 &times; 1.', ['Good: 8.', 'Weak: 2, missing: 0.', eq('10 of 14')], check=10)
K.calc('m', 'A scan finds 9 drifted settings across 3 servers, equally spread. How many per server?', '3', '9 / 3.', ['Equal spread.', '9 / 3.', eq('3')], check=3)
K.calc('m', 'Toyota’s exposure lasted about 10 years. Roughly how many days is that, ignoring leap days?', '3650', '10 &times; 365.', ['One year &asymp; 365 days.', '10 &times; 365.', eq('3,650 days')], check=3650)
K.calc('m', 'A team fixes 12 of 40 findings in week 1 and 60% of the rest in week 2. How many remain?', '11.2', '28 &times; 0.4.', ['Left after week 1: 28.', '40% of 28 remain.', eq('11.2, so about 11 findings')], check=round(28 * 0.4, 1))
K.calc('h', 'An organisation has 250 servers. Scans show 2% drift each week and fixing clears it within the week. How many drifted servers to fix in a 52 week year?', '260', '250 &times; 0.02 &times; 52.', ['Drift a week: 5 servers.', '&times; 52.', eq('260 fixes a year')], check=250 * 0.02 * 52)
K.calc('h', '38 million records exposed. If 0.5% were downloaded, how many records?', '190000', '0.005 &times; 38,000,000.', ['0.5% = 0.005.', '0.005 &times; 38,000,000.', eq('190,000')], check=0.005 * 38_000_000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('grade', 'e', 'Count missing headers',
         '<p>Write <code>missing(headers)</code>. headers is a dict whose keys may be in any letter case. Return the sorted list of these names that are absent (compare without case): <code>Strict-Transport-Security</code>, <code>Content-Security-Policy</code>, <code>X-Content-Type-Options</code>, <code>Referrer-Policy</code>.</p>',
         '''
NEED = ["Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options", "Referrer-Policy"]

def missing(headers):
    # your code here
    pass
''', [('missing({})', sorted(["Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options", "Referrer-Policy"])),
      ('missing({"strict-transport-security": "max-age=1", "content-security-policy": "x"})', ['Referrer-Policy', 'X-Content-Type-Options']),
      ('missing({"Strict-Transport-Security": "a", "Content-Security-Policy": "b", "X-Content-Type-Options": "c", "Referrer-Policy": "d"})', [])],
         '''
NEED = ["Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options", "Referrer-Policy"]

def missing(headers):
    have = {k.lower() for k in headers}
    return sorted(n for n in NEED if n.lower() not in have)
''', 'Lower case the keys you have, then test each needed name in lower case.', '<p>Header names are not case sensitive in HTTP, so a real checker must ignore case.</p>')
K.assign('cookie', 'm', 'Cookie flag checker',
         '<p>Write <code>cookie_issues(line)</code> for a Set-Cookie value such as <code>"sid=1; Path=/; Secure"</code>. Return the sorted list of flags missing among <code>Secure</code>, <code>HttpOnly</code> and <code>SameSite</code> (SameSite counts if any SameSite=... part is present). Ignore case.</p>',
         '''
def cookie_issues(line):
    # your code here
    pass
''', [('cookie_issues("sid=1; Path=/; Secure")', ['HttpOnly', 'SameSite']), ('cookie_issues("sid=1; secure; httponly; samesite=Lax")', []),
      ('cookie_issues("sid=1")', ['HttpOnly', 'SameSite', 'Secure'])],
         '''
def cookie_issues(line):
    parts = [p.strip().lower() for p in line.split(";")[1:]]
    out = []
    if "secure" not in parts:
        out.append("Secure")
    if "httponly" not in parts:
        out.append("HttpOnly")
    if not any(p.startswith("samesite=") for p in parts):
        out.append("SameSite")
    return sorted(out)
''', 'Split on the separator, skip the first part (the name and value), lower case the rest.', '<p>Browsers apply these flags only if the server sends them, so a quick check on every Set-Cookie is worth it.</p>')

K.must('A02:2025', 'Misconfiguration is number two. Defaults, debug mode, chatty errors, directory listing, sample apps, public storage, wide CORS. Power Apps 2021, Toyota 2023.')
K.must('Headers', 'HSTS max-age at least 31536000 (preload adds includeSubDomains), CSP without unsafe-inline, frame-ancestors, nosniff, Referrer-Policy, Permissions-Policy.')
K.must('Cookies', 'Secure, HttpOnly, SameSite=Lax or Strict, __Host- prefix. Check with the MDN HTTP Observatory.')
K.must('Hardening', 'CIS Benchmarks, remove extras, change defaults, hide versions, generic errors with a reference, admin pages behind VPN and MFA.')
K.must('Drift', 'Configuration as code, reviewed and applied automatically, compared with live state, cloud posture tools, read access logs after any exposure.')

T = K.topic(
    slug='eh-misconfig', topic='eh-misconfig', step=(1, 'Who may do what', 'eh-w1', 'Access control, configuration and the software supply chain: the top three risks of the OWASP Top 10:2025.', 'Defending web applications'),
    title='Security misconfiguration and secure headers (OWASP A02:2025)', short='Misconfiguration and headers', badge='1.2', minutes=70,
    lead='How defenders stop unsafe settings: the usual misconfigurations, security headers and cookie flags, hardening a web server with CIS Benchmarks, generic error pages, configuration as code and drift detection.',
    desc='security misconfiguration, A02:2025, default password, debug mode, error page, directory listing, security headers, HSTS, CSP, frame-ancestors, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, cookie flags, __Host-, CIS Benchmarks, nginx hardening, configuration drift, configuration as code, Power Apps, Toyota',
    summary='Common misconfigurations, security headers and cookie flags, server hardening, generic errors, configuration as code and drift detection.',
    keywords=['misconfiguration', 'security headers', 'HSTS', 'CSP', 'cookie flags', 'CIS Benchmarks', 'drift'],
    recap='<p>Start from a hardened baseline, send the security headers, keep errors generic, keep configuration as code and catch drift before anyone else does.</p>',
    added='2026-12-02')
