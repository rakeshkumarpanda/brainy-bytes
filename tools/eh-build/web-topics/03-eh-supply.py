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
{talk('Most of the code in a modern app was not written by the team that ships it. It comes from open source packages, which depend on other packages, plus build tools, container images and update servers. That whole path from someone’s keyboard to your users is the software supply chain. OWASP made Software Supply Chain Failures number three in 2025, growing out of the old category about outdated components. History shows why. In December 2020 SolarWinds revealed that attackers had planted code in its Orion product updates, and that fewer than 18,000 customers had installed them. In December 2021 the Log4Shell flaw in the tiny Log4j logging library, rated 10 out of 10, turned up inside thousands of products whose owners did not even know they used it. In March 2024 a developer called Andres Freund noticed a half second delay in SSH logins and uncovered a backdoor hidden in xz utils, a compression library, that had been planted over two years by a trusted looking contributor. In June 2024 the polyfill.io domain, used by more than 100,000 websites, began serving harmful code after it changed owner.')}
{risk('A single poisoned or flawed package anywhere in your dependency tree runs with the same rights as your own code, and your build server, which holds your secrets and signs your releases, runs it first.')}
{wwh('The supply chain is everything that turns other people’s code into your running app: packages, build tools, CI, images and updates.',
     'You inherit every weakness and every compromise in it, often without knowing which components you have.',
     'Know what you use (SBOM), pin it (lockfiles with hashes), check it (scanning, signatures, cooldowns), protect the build (SLSA), and be ready to find and replace anything fast.')}
{table(['Incident', 'Year', 'Link that failed', 'Defence that helps most'], [
    ['event-stream (npm)', '2018', 'A new maintainer added harmful code to a popular package', 'Lockfiles, cooldowns, review of new maintainers'],
    ['SolarWinds Orion', '2020', 'The vendor’s build system was compromised', 'Build integrity (SLSA), monitoring of vendor software'],
    ['Codecov', '2021', 'A script downloaded by CI pipelines was altered', 'Verify checksums of downloaded tools, least privilege CI secrets'],
    ['Log4Shell', '2021', 'A critical flaw in a deep, common library', 'SBOM to find it fast, quick patching'],
    ['xz utils', '2024', 'A long term contributor planted a backdoor', 'Reproducible builds, careful review, slow adoption of new versions'],
    ['polyfill.io', '2024', 'A script loaded from a third party domain changed owner', 'Self host scripts, Subresource Integrity, CSP']])}
''', kw=['software supply chain', 'A03:2025', 'dependencies', 'SolarWinds', 'Log4Shell', 'CVE-2021-44228', 'xz utils', 'CVE-2024-3094', 'polyfill.io', 'Codecov', 'event-stream'])

K.lesson('sbom', 'Know what you use: the SBOM', f'''
{talk('A software bill of materials, SBOM, is a list of every component inside a piece of software, with names, versions and where each came from, like the ingredients list on a food packet. When Log4Shell was announced, teams with SBOMs answered “are we affected?” in minutes, while others spent weeks searching. The two main formats are SPDX, which is an ISO standard, and OWASP CycloneDX. Build tools can generate an SBOM automatically on every build. You then match it against advisory databases such as OSV, the open source vulnerability database, or GitHub’s advisories. The US government pushed SBOMs widely after Executive Order 14028 in May 2021, and the EU Cyber Resilience Act now expects manufacturers to know their components too.')}
{run('sbom_match')}
{table(['SBOM part', 'Example', 'Why it matters'], [
    ['Component name', 'log4j-core', 'What to search for when an advisory lands'],
    ['Version', '2.14.1', 'Whether you are inside the affected range'],
    ['Supplier and source', 'Apache, Maven Central', 'Where to get the fix, and whether it is genuine'],
    ['Package URL (purl)', 'pkg:maven/org.apache.logging.log4j/log4j-core@2.14.1', 'One exact name that every tool understands'],
    ['Dependency relationships', 'web-framework needs log4j-core', 'Which of your direct packages to upgrade']])}
{fxs(fx('Affected check', 'bad_from &le; version &lt; fixed', 'Compare versions number by number, not as text.', key=True))}
''', kw=['SBOM', 'software bill of materials', 'SPDX', 'CycloneDX', 'purl', 'OSV', 'advisory', 'Executive Order 14028', 'Cyber Resilience Act', 'dependency tree'])

K.lesson('pin', 'Pin it: lockfiles, hashes and cooldowns', f'''
{talk('Package managers usually let you say “any version 2 point something”. That is convenient, but it means a build tomorrow may pull a version nobody on your team has seen. A lockfile records the exact version of every package, direct and indirect, and with hashes it also records each file’s fingerprint, so the build refuses anything different even from a tampered mirror. For npm, use npm ci, which installs exactly what package-lock.json lists. For Python, pip-compile can write hashes and pip install with require-hashes enforces them. Updates then become a deliberate step: a bot such as Dependabot or Renovate opens a pull request, tests run, a person reviews. A cooldown adds a short wait before adopting brand new versions, because most poisoned releases are found and removed within days.')}
{viz('ehsupply')}
{run('hash_verify')}
{show('Python: pinned and hashed requirements (lab example)', REQ, {1: 'pip-compile, from pip-tools, writes exact versions and every hash.', 3: 'Paste the real hash that the tool wrote. pip refuses any file that does not match.', 5: 'Require hashes for every package, so nothing unpinned slips in.'}, 'text')}
{run('cooldown')}
''', kw=['lockfile', 'pinning', 'hashes', 'npm ci', 'package-lock.json', 'pip-compile', 'require-hashes', 'Dependabot', 'Renovate', 'cooldown', 'version range'])

K.lesson('build', 'Protect the build: SLSA, signing and CI secrets', f'''
{talk('Even perfect source code can be poisoned on the way to users if the build system is compromised, as at SolarWinds. The SLSA framework, pronounced salsa, version 1.0 from April 2023, describes build levels. Level 1 means the build produces provenance, a record of how and from what it was built. Level 2 means that record is signed by a hosted build service. Level 3 means the build runs in an isolated, hardened environment so even other builds cannot tamper with it. Signing tools such as Sigstore’s cosign let you sign releases and container images and let users verify them. CI pipelines need care too. They should get only the secrets each step needs, use short lived credentials instead of stored keys, pin third party actions and scripts to exact versions or hashes, and never run untrusted code from outside contributors with access to secrets.')}
{table(['SLSA build level', 'What it means', 'Stops'], [
    ['L0', 'No guarantees', 'Nothing'],
    ['L1', 'Provenance exists, showing how the package was built', 'Mistakes, and lets you trace what went into a release'],
    ['L2', 'Provenance signed by a hosted build platform', 'Tampering after the build'],
    ['L3', 'Hardened, isolated builds that cannot alter each other or their provenance', 'Tampering during the build']])}
{steps('Hardening a CI pipeline', ['Give each job only the secrets it needs, and prefer short lived tokens (OIDC) over stored keys.',
       'Pin third party CI actions and downloaded scripts to a full commit hash, and verify checksums.',
       'Do not expose secrets to builds triggered by outside pull requests.',
       'Require reviews and protected branches for anything that reaches release.',
       'Sign releases and images, publish provenance, and verify signatures before deploying.'])}
''', kw=['SLSA', 'provenance', 'build integrity', 'Sigstore', 'cosign', 'signing', 'CI secrets', 'OIDC', 'pinned actions', 'protected branches'])

K.lesson('choose', 'Choosing and watching dependencies', f'''
{talk('Every new dependency is a new supplier. Before adding one, ask whether you really need it, whether it is actively maintained, how many people maintain it, and whether it has a security policy. The OpenSSF Scorecard tool scores open source projects on practices such as code review, branch protection and signed releases. Once a package is in, watch it: advisory alerts, new maintainers, sudden ownership changes and unusual new behaviour, such as an install script that starts making network calls. For scripts loaded straight into web pages from other domains, prefer hosting a copy yourself, or add Subresource Integrity, a hash in the script tag that makes the browser refuse a changed file. That alone would have protected sites in the polyfill.io case.')}
{detect('Signals of supply chain trouble', [
    ['New advisory for a component in your SBOM', 'OSV, GitHub advisories, Dependabot alerts', 'Check reachability, patch or mitigate, track to closure'],
    ['A dependency changes maintainer or owner', 'Registry metadata, Scorecard changes', 'Review the next release closely before adopting it'],
    ['Install script makes network connections', 'Build sandbox or egress logs', 'Block, investigate the package version'],
    ['Third party script content changes', 'Subresource Integrity failures, CSP reports', 'Keep the block, self host a reviewed copy'],
    ['Build produced an artefact with no valid signature', 'Deployment verification step', 'Stop the deployment and investigate the build']])}
{note('Removing an unneeded dependency is the cheapest supply chain fix there is.', 'tip')}
''', kw=['OpenSSF Scorecard', 'maintainers', 'dependency review', 'Subresource Integrity', 'SRI', 'install scripts', 'advisory alerts', 'polyfill.io'])

K.lesson('respond', 'When a supply chain alert lands', f'''
{talk('When the next Log4Shell arrives, speed matters. A good response follows a fixed path. First, search every SBOM for the component and the affected versions. Second, decide for each hit whether the vulnerable code can actually be reached, and how exposed the system is, for example internet facing first. Third, patch or apply the vendor’s mitigation, and if a patch is days away, add temporary protections such as a web application firewall rule or switching a feature off. Fourth, if a package was actually poisoned rather than just flawed, treat every build that used it as compromised: rotate the secrets those builds could see and rebuild from known good versions. Finally, write down what slowed you down and fix it before the next one.')}
{steps('Supply chain incident runbook', ['Search all SBOMs for the component and affected versions.',
       'Rank hits: internet facing and reachable first.',
       'Patch, or mitigate until a patch exists (WAF rule, feature off).',
       'If the package was poisoned: rotate secrets the builds could see, rebuild from clean versions.',
       'Check logs for signs the weakness was used before you fixed it.',
       'Record time to answer “are we affected?” and improve it.'])}
{teams('With permission, checks a test environment for outdated components and unpinned dependencies, and reviews the CI configuration for exposed secrets.',
       'Owns SBOM generation, lockfiles, scanning, signature checks and the supply chain runbook.',
       'Runs a drill: “a package we use is announced as poisoned at 10:00”, and times each step of the runbook.')}
{lab('In your lab, generate an SBOM for the Juice Shop container with a free tool such as Syft or Trivy, then scan it for known vulnerabilities. Count how many components it has. Most learners are surprised by the number.')}
''', kw=['incident response', 'runbook', 'reachability', 'mitigation', 'WAF', 'secret rotation', 'rebuild', 'Syft', 'Trivy', 'drill'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows apps are built from other people’s packages and that updates must be checked. A student can generate an SBOM, pin dependencies with hashes and read advisories. A professional runs supply chain security for a product: scanning, signing, SLSA levels and CI hardening. An expert designs organisation wide programmes and contributes to the open source security ecosystem.')}
{ladder(
    '<p>Your app is mostly other people’s code. Know what is in it, update carefully and remove what you do not need.</p>',
    '<p>SBOMs in SPDX or CycloneDX, OSV matching, lockfiles with hashes, npm ci, pip require-hashes, cooldowns, Subresource Integrity.</p>',
    '<p>SLSA levels, signed releases with Sigstore, CI least privilege with OIDC, pinned actions, supply chain runbooks and drills.</p>',
    '<p>Reproducible builds, organisation wide provenance verification, maintainer support programmes, and research into detecting malicious packages.</p>')}
{grow('Explain the supply chain and why updates need care.', 'Pin, hash, scan and SBOM a real project.', 'Run supply chain security for an organisation.')}
''', kw=['beginner', 'expert', 'supply chain career', 'reproducible builds'])

K.lesson('recap', 'Chapter summary', f'''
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
