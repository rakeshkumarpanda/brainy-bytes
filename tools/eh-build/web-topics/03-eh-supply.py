# Web 1.3: software supply chain defence (OWASP A03:2025, which grew out of "Vulnerable and Outdated Components"
# of 2021). Checked against the OWASP Top 10:2025 list, SolarWinds' SEC filing of 14 December 2020 (fewer than
# 18,000 customers installed the affected Orion updates), the Apache Log4j advisory for CVE-2021-44228 (9 December
# 2021, CVSS 10.0), the xz utils advisory CVE-2024-3094 (found by Andres Freund, disclosed 29 March 2024, versions
# 5.6.0 and 5.6.1), Sansec's polyfill.io report (June 2024, more than 100,000 sites), the Codecov security update
# (April 2021), the npm event-stream incident (November 2018), US Executive Order 14028 (12 May 2021), SPDX (ISO/IEC
# 5962:2021) and OWASP CycloneDX, SLSA v1.0 (April 2023, build levels 0 to 3), Sigstore, OpenSSF Scorecard, the
# OSV database, pip's --require-hashes mode and npm ci.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-supply')
K = Kit()

K.code('sbom_match', r'''
# Match a software bill of materials (SBOM) against advisories (all names and versions made up)
sbom = {"web-framework": "4.2.0", "tiny-logger": "2.14.1", "date-helper": "3.3.1", "http-client": "5.0.2"}
advisories = [
    {"id": "ADV-1", "pkg": "tiny-logger", "bad_from": "2.0.0", "fixed": "2.17.1", "sev": "critical"},
    {"id": "ADV-2", "pkg": "date-helper", "bad_from": "1.0.0", "fixed": "3.0.0", "sev": "low"},
    {"id": "ADV-3", "pkg": "http-client", "bad_from": "5.0.0", "fixed": "5.0.3", "sev": "high"},
]

def v(s):
    return tuple(int(x) for x in s.split("."))

for a in advisories:
    have = sbom.get(a["pkg"])
    if have and v(a["bad_from"]) <= v(have) < v(a["fixed"]):
        print(f'{a["sev"]:8s} {a["id"]}: {a["pkg"]} {have} is affected, upgrade to {a["fixed"]} or later')
    elif have:
        print(f'ok       {a["id"]}: {a["pkg"]} {have} is not affected')
''')

K.code('hash_verify', r'''
# What a lockfile with hashes does: refuse any download whose fingerprint is not the reviewed one
import hashlib

reviewed = b"def log(msg): print(msg)\n"                       # the package you checked
lock = {"tiny-logger==1.0.3": hashlib.sha256(reviewed).hexdigest()}

downloads = {
    "tiny-logger==1.0.3 (from the registry)": reviewed,
    "tiny-logger==1.0.3 (from a tampered mirror)": reviewed + b"import os  # extra hidden line\n",
}
for name, data in downloads.items():
    got = hashlib.sha256(data).hexdigest()
    ok = got == lock["tiny-logger==1.0.3"]
    print(f"{name:45s} {'install' if ok else 'REFUSE: hash does not match the lockfile'}")
''')

K.code('cooldown', r'''
# A cooldown policy: do not adopt package versions younger than 7 days (dates made up)
from datetime import date

TODAY = date(2026, 12, 2)
MIN_AGE_DAYS = 7
candidates = [("web-framework", "4.3.0", date(2026, 11, 10)),
              ("tiny-logger", "1.0.4", date(2026, 12, 1)),
              ("http-client", "5.0.3", date(2026, 11, 28))]

for pkg, ver, published in candidates:
    age = (TODAY - published).days
    verdict = "adopt" if age >= MIN_AGE_DAYS else f"wait {MIN_AGE_DAYS - age} more day(s)"
    print(f"{pkg:14s} {ver:6s} published {age:2d} days ago -> {verdict}")
print("Exception: a security fix for a critical advisory may skip the wait after review.")
''')

REQ = '''# requirements.txt written by: pip-compile --generate-hashes
requests==2.32.3 \\
    --hash=sha256:<the exact hash pip-compile wrote>
# install with:
#   pip install --require-hashes -r requirements.txt'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'A03: trusting code you did not write', f'''
<h3>The nut in the biscuit</h3>
<p>A bakery bakes biscuits. Flour from the mill, butter from the dairy, and a ready made chocolate cream from a large supplier. One day a customer has an allergic reaction. The bakery has never used nuts. But the supplier of the cream had changed their own supplier, and in the factory there nuts are processed. Nobody in the bakery had done anything wrong. And nevertheless it was their biscuit.</p>
<p>A program is such a biscuit. You write 2,000 lines yourself. Around them there are packages from others, and these are using packages from others again. In the end 300,000 lines are running, and you have never seen the names of most of the people who wrote them. The whole path from their keyboard to your customers is called the supply chain. In 2025 OWASP put it in third place.</p>
{risk('A single poisoned or flawed package anywhere in your dependency tree runs with the same rights as your own code, and your build server, which holds your secrets and signs your releases, runs it first.')}
{wwh('The supply chain is everything that turns other people’s code into your running app: packages, build tools, CI, images and updates.',
     'You inherit every weakness and every compromise in it, often without knowing which components you have.',
     'Know what you use (SBOM), pin it (lockfiles with hashes), check it (scanning, signatures, cooldowns), protect the build (SLSA), and be ready to find and replace anything fast.')}
<h3>Six cases and what they have in common</h3>
{table(['Incident', 'Year', 'Link that failed', 'Defence that helps most'], [
    ['event-stream (npm)', '2018', 'A new maintainer added harmful code to a popular package', 'Lockfiles, cooldowns, review of new maintainers'],
    ['SolarWinds Orion', '2020', 'The vendor’s build system was compromised', 'Build integrity (SLSA), monitoring of vendor software'],
    ['Codecov', '2021', 'A script downloaded by CI pipelines was altered', 'Verify checksums of downloaded tools, least privilege CI secrets'],
    ['Log4Shell', '2021', 'A critical flaw in a deep, common library', 'SBOM to find it fast, quick patching'],
    ['xz utils', '2024', 'A long term contributor planted a backdoor', 'Reproducible builds, careful review, slow adoption of new versions'],
    ['polyfill.io', '2024', 'A script loaded from a third party domain changed owner', 'Self host scripts, Subresource Integrity, CSP']])}
<p>Take the one with xz. For more than two years somebody had been helping with a small tool for compressing files. Friendly, hard working. The maintainer was exhausted and glad of the help. In March 2024 this helper built something harmful into a new version. It would have ended up in a large part of all the Linux servers in the world. It was found because one single developer, Andres Freund, noticed that logging in took half a second longer than usual, and this left him no peace.</p>
<p>Half a second. This story tells two things. How much hangs on a few tired people whom nobody pays. And how valuable somebody is who asks, &ldquo;Why is this different from yesterday?&rdquo;</p>
<p>With Log4Shell nobody had bad intentions. It was an ordinary mistake, but in a small part that was built into thousands of products. In December 2021 half of the world asked the same question for weeks. &ldquo;Do we have this somewhere?&rdquo; The next lesson is about how to answer it in one minute.</p>
''', kw=['software supply chain', 'A03:2025', 'dependencies', 'SolarWinds', 'Log4Shell', 'CVE-2021-44228', 'xz utils', 'CVE-2024-3094', 'polyfill.io', 'Codecov', 'event-stream'])

K.lesson('sbom', 'Know what you use: the SBOM', f'''
<h3>The list of ingredients</h3>
<p>On every packet of soup there is a list. Celery, milk powder, colouring E 160a. You hardly ever read it. But if somebody in the family is allergic to celery, it decides in three seconds whether you may cook it.</p>
<p>The SBOM is this list for software. Every part, with its name, exact version and origin, also the parts of the parts. One does not write it by hand. The tool that builds the program produces it at the same time, each time anew.</p>
{run('sbom_match')}
<h3>Three warnings and three answers</h3>
<p>There is a list of the parts in our program, and there are three new warnings. For the first, <code>tiny-logger</code>: we have 2.14.1, everything below 2.17.1 is affected. So we are hit, and critically.</p>
<p>For the second, <code>date-helper</code> 3.3.1: we have it, but our version is not affected. All clear. For the third, <code>http-client</code> 5.0.2, a small update is enough.</p>
<p>It took less than a second. Without the list somebody would now have to ring up 14 teams.</p>
{table(['SBOM part', 'Example', 'Why it matters'], [
    ['Component name', 'log4j-core', 'What to search for when an advisory lands'],
    ['Version', '2.14.1', 'Whether you are inside the affected range'],
    ['Supplier and source', 'Apache, Maven Central', 'Where to get the fix, and whether it is genuine'],
    ['Package URL (purl)', 'pkg:maven/org.apache.logging.log4j/log4j-core@2.14.1', 'One exact name that every tool understands'],
    ['Dependency relationships', 'web-framework needs log4j-core', 'Which of your direct packages to upgrade']])}
{fxs(fx('Affected check', 'bad_from &le; version &lt; fixed', 'Compare versions number by number, not as text.', key=True))}
<h3>2.9 and 2.14</h3>
<p>There is a trap in comparing. Which one is newer, 2.9 or 2.14? If one compares them as text, then 2.9 is larger, since 9 comes after 1. But it is five versions older. So one compares number by number, first 2 with 2, then 9 with 14. A scanner that does this wrongly says &ldquo;all clear&rdquo; precisely when it matters.</p>
<p>The list also says which way something came in. <code>tiny-logger</code> was not ordered by you at all. <code>web-framework</code> brought it along. So updating <code>tiny-logger</code> alone perhaps does not work, you need a newer <code>web-framework</code>. Whoever does not know this looks for a line in their own file that does not exist there.</p>
''', kw=['SBOM', 'software bill of materials', 'SPDX', 'CycloneDX', 'purl', 'OSV', 'advisory', 'Executive Order 14028', 'Cyber Resilience Act', 'dependency tree'])

K.lesson('pin', 'Pin it: lockfiles, hashes and cooldowns', f'''
<h3>&ldquo;The same as always, please&rdquo;</h3>
<p>You order the same cream each week. &ldquo;The usual, please.&rdquo; For years the same thing comes. One day the supplier changes the recipe and sends you the new one, since you said &ldquo;the usual&rdquo;. If you had written, &ldquo;Cream number 4711, batch from March, with this seal&rdquo;, then you would have got precisely this. Or nothing, and a call.</p>
<p>In most programs it says something like, &ldquo;tiny-logger, version 1.0.3 or a newer one&rdquo;. This is convenient. And it means that tomorrow a version can come in which nobody with you has ever seen.</p>
{viz('ehsupply')}
<h3>Letting a bad update come</h3>
<p>In the animation somebody takes over the account of a person who looks after a small package. They publish 1.0.4, and there is something bad in it. Without protection your next build simply fetches it. It runs on the server that builds, and there lie your keys.</p>
<p>Switch on the lockfile. In it there is the exact version of each package, and in addition a fingerprint. The build fetches 1.0.3 as always. 1.0.4 exists, but nobody asked for it. Then switch the lockfile off and the waiting time on. New versions are only taken after seven days. Most of the bad ones are discovered and removed within a few days, and so you never get to see them.</p>
{run('hash_verify')}
<h3>The same name with a different content</h3>
<p>In the second line somebody offers <code>tiny-logger==1.0.3</code>, precisely the right version. But it comes from a copy of the warehouse, and the content has been changed. The version number says nothing about this, since it is only a label. The fingerprint does, it is calculated from the content. If one letter is different, then it does not match. REFUSE.</p>
{show('Python: pinned and hashed requirements (lab example)', REQ, {1: 'pip-compile, from pip-tools, writes exact versions and every hash.', 3: 'Paste the real hash that the tool wrote. pip refuses any file that does not match.', 5: 'Require hashes for every package, so nothing unpinned slips in.'}, 'text')}
{run('cooldown')}
<h3>Waiting, with one exception</h3>
<p>Three updates are lying there. 22 days old, take it. One day old, wait for another six. Four days, another three. The last line is important: a repair for a critical hole may jump the queue, after somebody has looked at it.</p>
<p>These are two dangers pulling in different directions. Whoever updates at once catches the bad new versions. Whoever never updates keeps the known holes. Seven days are a good compromise for ordinary things. And let a machine, Dependabot or Renovate, make the suggestion, let the tests run, and let a person press the button. Then updating is a small task each week and not a huge one every two years.</p>
''', kw=['lockfile', 'pinning', 'hashes', 'npm ci', 'package-lock.json', 'pip-compile', 'require-hashes', 'Dependabot', 'Renovate', 'cooldown', 'version range'])

K.lesson('build', 'Protect the build: SLSA, signing and CI secrets', f'''
<h3>The kitchen in which it is bottled</h3>
<p>The ingredients are fine, the recipe is good. But at night somebody gets into the hall in which the jars are filled. On each jar there is your label. The customers trust your label.</p>
<p>This is what happened with SolarWinds in 2020. The code itself was clean. Somebody was sitting in the place where the finished program is made out of it, and added something there. Then it was signed properly and sent out as an ordinary update. Fewer than 18,000 customers installed it, among them government departments.</p>
{table(['SLSA build level', 'What it means', 'Stops'], [
    ['L0', 'No guarantees', 'Nothing'],
    ['L1', 'Provenance exists, showing how the package was built', 'Mistakes, and lets you trace what went into a release'],
    ['L2', 'Provenance signed by a hosted build platform', 'Tampering after the build'],
    ['L3', 'Hardened, isolated builds that cannot alter each other or their provenance', 'Tampering during the build']])}
<h3>What the levels say</h3>
<p>SLSA is a ladder. At level 1 there is a slip in every parcel, &ldquo;built on this day, from this code, in this manner&rdquo;. It can be forged, but it already helps against muddle. At level 2 the slip is signed, by a service that does the building. At level 3 the building takes place in a closed room that is empty before and after. Two jobs cannot see each other.</p>
<p>For the reader of this ladder the most important step is the one from 0 to 1. Most programs in the world are at 0. If you build yours with a hosted service and switch on the proof of origin, then in one afternoon you are at 2.</p>
{steps('Hardening a CI pipeline', ['Give each job only the secrets it needs, and prefer short lived tokens (OIDC) over stored keys.',
       'Pin third party CI actions and downloaded scripts to a full commit hash, and verify checksums.',
       'Do not expose secrets to builds triggered by outside pull requests.',
       'Require reviews and protected branches for anything that reaches release.',
       'Sign releases and images, publish provenance, and verify signatures before deploying.'])}
<h3>The most dangerous machine in the house</h3>
<p>The server that builds has the keys to everything. It may sign, publish, reach the production servers. And at the same time it runs foreign code all day, hundreds of packages. When you think about it, this is an odd mixture.</p>
<p>So give each step only the key that it needs. The step that runs tests needs none at all. Use keys that are valid for ten minutes. And if somebody whom nobody knows sends in a suggestion, then their code is built and tested in a room in which there are no keys.</p>
''', kw=['SLSA', 'provenance', 'build integrity', 'Sigstore', 'cosign', 'signing', 'CI secrets', 'OIDC', 'pinned actions', 'protected branches'])

K.lesson('choose', 'Choosing and watching dependencies', f'''
<h3>The new flatmate</h3>
<p>Before somebody moves into the shared flat, one meets for a coffee. What do they do? How long did they live in the last place? Why did they leave? One does not hire a detective. But one asks.</p>
<p>With a new package most people type one line, and it is in. Yet it gets the key to every room.</p>
{detect('Signals of supply chain trouble', [
    ['New advisory for a component in your SBOM', 'OSV, GitHub advisories, Dependabot alerts', 'Check reachability, patch or mitigate, track to closure'],
    ['A dependency changes maintainer or owner', 'Registry metadata, Scorecard changes', 'Review the next release closely before adopting it'],
    ['Install script makes network connections', 'Build sandbox or egress logs', 'Block, investigate the package version'],
    ['Third party script content changes', 'Subresource Integrity failures, CSP reports', 'Keep the block, self host a reviewed copy'],
    ['Build produced an artefact with no valid signature', 'Deployment verification step', 'Stop the deployment and investigate the build']])}
<h3>Five questions that take two minutes</h3>
<p>Do we need it at all, or would 20 lines of our own do? When was the last change, three weeks or three years ago? How many people look after it? One is not a bad sign, but it is a risk. What does it bring along? And does it say anywhere how one can report a hole?</p>
<p>For open projects there is a tool, the OpenSSF Scorecard, which answers many of these questions with a number.</p>
<h3>Programs from a stranger&rsquo;s address</h3>
<p>A special case is a line in a web page that fetches a program directly from another address. In 2024 there was <code>polyfill.io</code>, a small helper on more than 100,000 pages. The address changed hands. From one day to the next something harmful came out of it, and all of these pages passed it on to their visitors. Nobody had touched the pages.</p>
<p>There are two remedies. Put a copy on your own server. Or write the fingerprint into the line. If something else comes, then the browser throws it away. This is called Subresource Integrity, it is a single word more in the line, and it would have protected all of them.</p>
{note('Removing an unneeded dependency is the cheapest supply chain fix there is.', 'tip')}
''', kw=['OpenSSF Scorecard', 'maintainers', 'dependency review', 'Subresource Integrity', 'SRI', 'install scripts', 'advisory alerts', 'polyfill.io'])

K.lesson('respond', 'When a supply chain alert lands', f'''
<h3>Friday, 4 pm</h3>
<p>A message is making the rounds. &ldquo;Critical hole in a widespread library.&rdquo; Nobody goes home now. How the evening turns out was decided months ago.</p>
{steps('Supply chain incident runbook', ['Search all SBOMs for the component and affected versions.',
       'Rank hits: internet facing and reachable first.',
       'Patch, or mitigate until a patch exists (WAF rule, feature off).',
       'If the package was poisoned: rotate secrets the builds could see, rebuild from clean versions.',
       'Check logs for signs the weakness was used before you fixed it.',
       'Record time to answer “are we affected?” and improve it.'])}
<h3>Two evenings</h3>
<p>Company A has lists of ingredients for all of its 60 programs. At 4:10 they know: nine are affected, three of them can be reached from the internet. At 4:30 a rule in the firewall in front of these three buys them some time. At 6 the three are up to date. The other six on Monday. At 7 everybody is at home.</p>
<p>Company B writes an email to all the teams, &ldquo;Please check whether you are using this.&rdquo; By Sunday evening 11 of 14 have replied. One of the three that did not has been on holiday since Wednesday. His program is the one that is attached to the internet.</p>
<p>The difference is not cleverness. It is a file that was written automatically at each build.</p>
<h3>Flawed or poisoned</h3>
<p>Always ask which of the two it is. Flawed, that is a mistake in the part: bring in the new version, look in the log to see whether somebody has used it, done. Poisoned, that means somebody put something in on purpose: then the thing has already run with you. In your building server, with all its keys. Then a new version is not enough. All the keys that it could see have to be exchanged, and everything that was built since then has to be built again. Many people do the first and forget the second.</p>
{teams('With permission, checks a test environment for outdated components and unpinned dependencies, and reviews the CI configuration for exposed secrets.',
       'Owns SBOM generation, lockfiles, scanning, signature checks and the supply chain runbook.',
       'Runs a drill: “a package we use is announced as poisoned at 10:00”, and times each step of the runbook.')}
{lab('In your lab, generate an SBOM for the Juice Shop container with a free tool such as Syft or Trivy, then scan it for known vulnerabilities. Count how many components it has. Most learners are surprised by the number.')}
''', kw=['incident response', 'runbook', 'reachability', 'mitigation', 'WAF', 'secret rotation', 'rebuild', 'Syft', 'Trivy', 'drill'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Your app is mostly other people’s code. Know what is in it, update carefully and remove what you do not need.</p>',
    '<p>SBOMs in SPDX or CycloneDX, OSV matching, lockfiles with hashes, npm ci, pip require-hashes, cooldowns, Subresource Integrity.</p>',
    '<p>SLSA levels, signed releases with Sigstore, CI least privilege with OIDC, pinned actions, supply chain runbooks and drills.</p>',
    '<p>Reproducible builds, organisation wide provenance verification, maintainer support programmes, and research into detecting malicious packages.</p>')}
{grow('Explain the supply chain and why updates need care.', 'Pin, hash, scan and SBOM a real project.', 'Run supply chain security for an organisation.')}
<h3>How probable is it with 800 parts</h3>
<p>Your program has 800 packages. Suppose that the chance of one of them being poisoned in a given year is one in 50,000. That sounds harmless. 800 divided by 50,000 is 1.6 percent per year. If you have 60 programs with different packages, together perhaps 6,000 different ones, then it is 12 percent. Every eighth year.</p>
<p>What does a waiting time of seven days do for this? If nine out of ten poisoned versions are discovered within the first week, then 12 become 1.2 percent. This is a setting in one file. There is hardly any other measure that brings so much for so little.</p>
<p>And what does throwing things out do? If out of 800 packages 200 are not even used any more, then the risk drops by a quarter, and the program becomes smaller into the bargain. Going through the list once a year is like clearing out the cellar. Nobody feels like doing it, and afterwards everybody is glad.</p>
<h3>A second example: the herbal tea of Milica Jovanović</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On Mount Zlatibor in Serbia Milica Jovanović mixes teas, 14 kinds. She collects some of the herbs herself. The rest comes from 22 people in the villages around, and some of these also buy from others.</p>
<p>One spring a notice came from the authority: in a batch of peppermint from the south something had been found which does not belong in it. Milica rang up everybody. &ldquo;Is your mint from the south?&rdquo; It took eight days. Two of them did not know. She took all the teas with mint off the shelves, 900 packets. In the end it was 40.</p>
<p>Since then there has been a card for each mixture. Which herb, from whom, which sack, picked where. &ldquo;Card for the sleep tea,&rdquo; she says, and pulls it out of a box. Last autumn there was another notice, this time about lime blossom. It took four minutes. &ldquo;Two mixtures. One sack. Not sold yet.&rdquo;</p>
<p>Old Radovan had been bringing her thyme for years. She never looked. One day a young man was standing there, &ldquo;Radovan is ill, I am doing it now.&rdquo; The thyme looked good. She put the sack in the corner and left it standing. Not for long, a week. On the fourth day someone rang from the next village. The young man was not a relative of Radovan&rsquo;s at all, and what was in the sacks was half thyme and half something from the side of the road. &ldquo;He was very polite,&rdquo; says Milica. &ldquo;This is why I left it standing.&rdquo;</p>
<p>For each herb she has a small jar with a sample, sealed. When a delivery comes, she lays both side by side on white paper. The label on the sack says &ldquo;thyme, first quality&rdquo;. It always says that.</p>
<p>The filling takes place in a room at the back. In the past it was open during the summer, because of the heat. Then she thought about the fact that all the care with the herbs ends in this room, and that at the end her name is stuck on the packet. Now only her sister and she have a key, and on each packet there is a number that says who filled it and when.</p>
<p>A trader from Belgrade wanted to talk her into a ready made mixture, with 30 ingredients, very cheap. &ldquo;Who picks them?&rdquo; He did not know. &ldquo;What is in it?&rdquo; &ldquo;Everything natural.&rdquo; She stayed with her 14. &ldquo;I know the people,&rdquo; she said. &ldquo;Not all of them. But I know which ones I do not know.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Open source is unsafe, because anybody can write in it.&rdquo; Or the opposite, &ldquo;Open source is safe, because everybody can look.&rdquo; Neither is true. With xz somebody was able to slip something in, and somebody was able to find it, for the same reason. With closed programs both happen too, only one hears about it later. What makes the difference is whether somebody really looks. For the packages on which your company depends this somebody could be you, for an hour per month, or a small sum for the person who does it all in their free time.</p>
''', kw=['beginner', 'expert', 'supply chain career', 'reproducible builds'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a ready made meal from the cupboard and read the list of ingredients aloud. How many of the things do you know? Which of them have ingredients of their own? If tomorrow it said on the radio, &ldquo;Recall because of ingredient X&rdquo;, how quickly could you check your entire kitchen?</p>
<p>Then do this with a program. In a folder with a <code>package-lock.json</code> or a <code>requirements.txt</code>, count how many you ordered yourself and how many came along. Most people are out by a factor of ten.</p>
{recap([
    '<b>A03:2025</b>: Software Supply Chain Failures. event-stream 2018, SolarWinds 2020, Codecov and Log4Shell 2021, xz utils and polyfill.io 2024.',
    '<b>SBOM</b>: SPDX or CycloneDX, generated every build, matched against OSV. Affected if bad_from &le; version &lt; fixed.',
    '<b>Pin</b>: lockfiles with hashes (npm ci, pip require-hashes), reviewed update pull requests, cooldowns for new versions.',
    '<b>Build</b>: SLSA levels 1 to 3, signed provenance and releases (Sigstore), CI least privilege, pinned actions.',
    '<b>Watch</b>: OpenSSF Scorecard, maintainer changes, install script behaviour, Subresource Integrity for third party scripts.',
    '<b>Respond</b>: search SBOMs, rank by exposure, patch or mitigate, rotate secrets and rebuild if poisoned.'],
    'Web 2.1: injection defence (A05).')}
{files('Two tasks: an SBOM advisory matcher and a lockfile hash verifier.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is an SBOM?', ['A firewall', 'A list of every component inside a piece of software', 'A password manager', 'A type of malware'], 1, 'Ingredients list.', 'Software bill of materials.')
K.quiz('e', 'What does a lockfile do?', ['Locks the screen', 'Records the exact versions (and often hashes) of every package to install', 'Encrypts code', 'Blocks users'], 1, 'Exact versions.', 'Builds then install the same reviewed versions every time.')
K.quiz('e', 'Which 2021 flaw was hidden inside thousands of products that used a small logging library?', ['Heartbleed', 'Log4Shell', 'WannaCry', 'Spectre'], 1, 'Log4j.', 'CVE-2021-44228, rated 10.0.')
K.quiz('e', 'What is the cheapest supply chain fix?', ['Buy a new server', 'Remove dependencies you do not need', 'Turn off updates', 'Use more packages'], 1, 'Fewer suppliers.', 'Every removed package is one less risk.')
K.quiz('m', 'What does pip install with --require-hashes do?', ['Speeds up installs', 'Refuses any package file whose hash is not listed', 'Skips tests', 'Installs the newest versions'], 1, 'Fingerprints.', 'A tampered file has a different hash.')
K.quiz('m', 'Why add a short cooldown before adopting brand new package versions?', ['To save disk', 'Most poisoned releases are discovered and removed within days', 'Registries require it', 'It makes builds faster'], 1, 'Let others notice first.', 'Security fixes can skip it after review.')
K.quiz('m', 'Which two formats are the main SBOM standards?', ['PDF and DOCX', 'SPDX and CycloneDX', 'JSON and XML only', 'CSV and TXT'], 1, 'ISO and OWASP.', 'SPDX is ISO/IEC 5962, CycloneDX is from OWASP.')
K.quiz('m', 'What would have protected websites in the polyfill.io case?', ['A faster CDN', 'Self hosting the script or Subresource Integrity with CSP', 'More cookies', 'A bigger server'], 1, 'Hash in the script tag.', 'The browser refuses a changed file.')
K.quiz('m', 'Who found the xz utils backdoor in 2024, and how?', ['A scanner, by signature', 'Andres Freund, by noticing slow SSH logins', 'The FBI', 'A bug bounty hunter on day one'], 1, 'Half a second.', 'Curiosity about a performance oddity exposed it.')
K.quiz('h', 'What does SLSA build level 2 add over level 1?', ['Nothing', 'Provenance signed by a hosted build platform', 'Free hosting', 'Unit tests'], 1, 'Signed record.', 'Level 3 adds hardened, isolated builds.')
K.quiz('h', 'A package you used was poisoned and ran in CI. Besides upgrading, what must you do?', ['Nothing more', 'Rotate every secret that CI could reach and rebuild from clean versions', 'Delete the logs', 'Turn off CI forever'], 1, 'The build server ran it first.', 'Assume its secrets are exposed.')
K.quiz('h', 'Why pin CI actions to a full commit hash rather than a tag?', ['Hashes are shorter', 'A tag can be moved to different code, a commit hash cannot', 'Tags are slow', 'It is required by Git'], 1, 'Moving targets.', 'A changed action could steal CI secrets.')
K.quiz('x', 'In the style of a secure SDLC exam: SBOM shows tiny-logger 2.14.1. Advisory: affected from 2.0.0, fixed in 2.17.1. Affected?', ['No', 'Yes, because 2.0.0 &le; 2.14.1 &lt; 2.17.1', 'Only on Windows', 'Cannot tell'], 1, 'Compare numerically.', '14 is less than 17 in the minor number.')
K.quiz('x', 'Why compare versions as numbers, not text?', ['Text is slower', 'As text "2.9" sorts after "2.14", which is wrong', 'Numbers are shorter', 'There is no difference'], 1, '9 versus 14.', 'Split on dots and compare each part as an integer.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Your app has 12 direct dependencies, and each brings 9 indirect ones on average (no overlap). Total packages?', '120', '12 + 12 &times; 9.', ['Indirect: 108.', 'Plus 12 direct.', eq('120 packages')], check=12 + 12 * 9)
K.calc('e', 'A package was published 2 days ago. With a 7 day cooldown, how many more days to wait?', '5', '7 &minus; 2.', ['Required age 7.', 'Current age 2.', eq('5 days')], check=5)
K.calc('e', 'SolarWinds said fewer than 18,000 customers installed the affected updates. If 18,000 were all, and each took 5 minutes to check, how many hours of checking?', '1500', '18,000 &times; 5 / 60.', ['Total minutes: 90,000.', '/ 60.', eq('1,500 hours')], check=18000 * 5 / 60)
K.calc('m', 'Without an SBOM, a team checks 40 apps at 3 hours each. With an SBOM, one 10 minute search. How many hours saved? Round to 2 decimals.', '119.83', '120 &minus; 10/60.', ['Manual: 120 hours.', 'SBOM: 0.1667 hours.', eq('&asymp; 119.83 hours saved')], check=round(120 - 10 / 60, 2))
K.calc('m', 'xz utils was planted over about 2 years. If 6 versions came out each year, how many releases is that?', '12', '2 &times; 6.', ['Releases per year: 6.', '&times; 2.', eq('12 releases')], check=12)
K.calc('m', 'A SHA-256 hash has 256 bits. How many hex characters is that?', '64', '4 bits per hex character.', ['256 / 4.', 'Each hex digit is 4 bits.', eq('64 characters')], check=64)
K.calc('h', 'polyfill.io was used by more than 100,000 sites. If 3% had Subresource Integrity, how many sites were protected?', '3000', '0.03 &times; 100,000.', ['3% = 0.03.', '0.03 &times; 100,000.', eq('3,000 sites')], check=3000)
K.calc('h', 'Each of 120 packages has a 0.2% chance a year of a malicious release. Expected malicious releases a year in your tree? Round to 2 decimals.', '0.24', '120 &times; 0.002.', ['Expected = n &times; p.', '120 &times; 0.002.', eq('0.24 a year, about one every four years')], check=round(120 * 0.002, 2))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('affected', 'e', 'SBOM advisory matcher',
         '<p>Write <code>affected(sbom, advisories)</code>. sbom maps package names to version strings like <code>"2.14.1"</code>. Each advisory is a dict with pkg, bad_from and fixed. Return the sorted list of package names whose version v satisfies bad_from &lt;= v &lt; fixed, comparing versions as tuples of integers.</p>',
         '''
def affected(sbom, advisories):
    # your code here
    pass
''', [('affected({"a": "2.14.1"}, [{"pkg": "a", "bad_from": "2.0.0", "fixed": "2.17.1"}])', ['a']),
      ('affected({"a": "2.9.0"}, [{"pkg": "a", "bad_from": "2.10.0", "fixed": "3.0.0"}])', []),
      ('affected({"a": "1.0.0", "b": "5.0.2"}, [{"pkg": "b", "bad_from": "5.0.0", "fixed": "5.0.3"}, {"pkg": "c", "bad_from": "1.0.0", "fixed": "2.0.0"}])', ['b'])],
         '''
def affected(sbom, advisories):
    v = lambda s: tuple(int(x) for x in s.split("."))
    out = set()
    for a in advisories:
        have = sbom.get(a["pkg"])
        if have and v(a["bad_from"]) <= v(have) < v(a["fixed"]):
            out.add(a["pkg"])
    return sorted(out)
''', 'Turn each version into a tuple of ints, then use Python’s tuple comparison.', '<p>This is the core of every dependency scanner. Real ones also handle pre release tags and different version schemes.</p>')
K.assign('verify', 'm', 'Lockfile hash verifier',
         '<p>Write <code>verify(lock, files)</code>. lock maps a name to a SHA-256 hex digest, files maps a name to bytes. Return a sorted list of names to refuse: any file whose name is not in lock or whose hash differs.</p>',
         '''
import hashlib

def verify(lock, files):
    # your code here
    pass
''', [('verify({"a": hashlib.sha256(b"x").hexdigest()}, {"a": b"x"})', []),
      ('verify({"a": hashlib.sha256(b"x").hexdigest()}, {"a": b"y"})', ['a']),
      ('verify({}, {"b": b"z"})', ['b'])],
         '''
import hashlib

def verify(lock, files):
    bad = []
    for name, data in files.items():
        if lock.get(name) != hashlib.sha256(data).hexdigest():
            bad.append(name)
    return sorted(bad)
''', 'lock.get(name) is None for unknown names, so one comparison covers both cases.', '<p>pip and npm do exactly this check when hashes are present, which is why a tampered mirror cannot slip a changed file in.</p>')

K.must('A03:2025', 'Software Supply Chain Failures (grew from Vulnerable and Outdated Components). event-stream 2018, SolarWinds 2020, Codecov and Log4Shell 2021, xz utils and polyfill.io 2024.')
K.must('SBOM', 'List of all components: SPDX (ISO/IEC 5962) or CycloneDX. Generate every build, match with OSV. Affected if bad_from &le; v &lt; fixed (numeric compare). EO 14028.')
K.must('Pinning', 'Lockfiles with hashes (npm ci, pip --require-hashes), reviewed update PRs (Dependabot, Renovate), 7 day cooldown for new versions, remove unneeded packages.')
K.must('Build integrity', 'SLSA v1.0: L1 provenance, L2 signed by hosted build, L3 hardened isolated builds. Sigstore signing. CI: least privilege, OIDC, pinned actions, no secrets for outside PRs.')
K.must('Respond', 'Search SBOMs, rank by exposure, patch or mitigate, rotate CI secrets and rebuild if poisoned, use SRI and self hosting for third party scripts.')

T = K.topic(
    slug='eh-supply', topic='eh-supply', step=(1, 'Who may do what', 'eh-w1', 'Access control, configuration and the software supply chain: the top three risks of the OWASP Top 10:2025.', 'Defending web applications'),
    title='Software supply chain defence: SBOMs, lockfiles, signing and SLSA (OWASP A03:2025)', short='Supply chain defence', badge='1.3', minutes=75,
    lead='How defenders protect the path from other people’s code to their users: SBOMs, lockfiles with hashes, cooldowns, signed builds and SLSA levels, CI hardening, watching dependencies and responding fast when the next Log4Shell lands.',
    desc='software supply chain, A03:2025, SBOM, SPDX, CycloneDX, OSV, lockfile, hashes, npm ci, pip require-hashes, cooldown, SLSA, provenance, Sigstore, cosign, CI secrets, OIDC, OpenSSF Scorecard, Subresource Integrity, SolarWinds, Log4Shell, xz utils, polyfill.io, Codecov, event-stream',
    summary='Supply chain incidents, SBOMs and advisory matching, pinning with hashes and cooldowns, build integrity with SLSA and signing, choosing and watching dependencies, and the response runbook.',
    keywords=['supply chain', 'SBOM', 'lockfile', 'SLSA', 'Sigstore', 'Log4Shell', 'xz utils', 'A03:2025'],
    recap='<p>Know every component, pin it with hashes, adopt new versions slowly, protect and sign your builds, and be able to answer “are we affected?” in minutes.</p>',
    added='2026-12-02')
