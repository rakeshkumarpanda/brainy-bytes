# Ship and operate 5.3: on-prem, private cloud and air-gapped deployments. Checked against the Palantir press release
# on DISA authorisation of PFCS Forward (BusinessWire, February 2026: IL5 and IL6 provisional authorisations extended
# to on-premises and edge deployments, "authorize once, use many"), the Llama 3.3 Community License (700 million
# monthly active users clause, "Built with Llama", "Llama" at the start of derived model names), OpenAI's gpt-oss
# release page (Apache 2.0), the Google Open Source Blog on Gemma 4 under Apache 2.0 (2026), the GNU AGPL version 3
# (section 13, remote network interaction), Artifex's licensing page for PyMuPDF (AGPL or commercial), the CycloneDX
# 1.6 specification (machine-learning-model components), the Syft README (install script and output formats), the
# Trivy air-gap and database docs (databases are OCI images you can mirror), the skopeo docs, and the vLLM and
# Ollama install pages. Job post counts come from the course's market study.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, setup, tmpl, stack

chapter('fd-onprem')
K = Kit()

K.code('bundlemanifest', r'''
# Build a manifest of sha256 checksums for an offline bundle, then verify it on the far side of the air gap.
# The files are small made up byte strings so the program runs anywhere.
import hashlib

def sha256(data):
    return hashlib.sha256(data).hexdigest()

bundle = {
    "images/app-1.4.1.tar": b"app image layers " * 1000,
    "images/model-server-2.0.0.tar": b"model server layers " * 1000,
    "charts/fde-1.4.1.tgz": b"helm chart",
    "models/model-m-q4.gguf": b"weights " * 5000,
    "sbom/bundle.cdx.json": b'{"bomFormat": "CycloneDX"}',
}
manifest = {name: sha256(data) for name, data in bundle.items()}
print("SHA256SUMS written on the connected side:")
for name, digest in manifest.items():
    print(f"  {digest[:16]}...  {name}")

# On the disconnected side one file was cut short when it was copied, and one never arrived
arrived = dict(bundle)
arrived["models/model-m-q4.gguf"] = bundle["models/model-m-q4.gguf"][:-100]
del arrived["sbom/bundle.cdx.json"]

def verify(manifest, files):
    report = []
    for name, digest in manifest.items():
        if name not in files:
            report.append((name, "MISSING"))
        elif sha256(files[name]) != digest:
            report.append((name, "BAD CHECKSUM"))
        else:
            report.append((name, "ok"))
    return report

print("Verify on the disconnected side:")
for name, state in verify(manifest, arrived):
    print(f"  {state:12s} {name}")
bad = [n for n, s in verify(manifest, arrived) if s != "ok"]
print("Do not install. Ask for these again:" if bad else "All good, install.", ", ".join(bad))
''')

K.code('licencecheck', r'''
# Read an SBOM style list of parts with licences and flag what the customer's legal team must look at.
# Policy rules are made up for the example. Your legal team writes the real ones.
PARTS = [
    ("fastapi", "library", "MIT"),
    ("uvicorn", "library", "BSD-3-Clause"),
    ("numpy", "library", "BSD-3-Clause"),
    ("pymupdf", "library", "AGPL-3.0"),
    ("model-l", "model", "Llama 3.3 Community License"),
    ("model-g", "model", "Apache-2.0"),
    ("pdf-fonts", "data", "UNKNOWN"),
]
PERMISSIVE = {"MIT", "BSD-3-Clause", "BSD-2-Clause", "Apache-2.0", "ISC"}
COPYLEFT = {"GPL-2.0", "GPL-3.0", "LGPL-3.0", "AGPL-3.0"}
MODEL_TERMS = {
    "Llama 3.3 Community License": "check the 700 million monthly user clause, show 'Built with Llama', start derived model names with Llama",
}

def review(parts):
    for name, kind, lic in parts:
        if lic in PERMISSIVE:
            verdict = "ok, keep the notice file"
        elif lic == "AGPL-3.0":
            verdict = "FLAG: network use can oblige you to offer source. Ask legal, or buy the commercial licence"
        elif lic in COPYLEFT:
            verdict = "FLAG: copyleft, ask legal how it is linked and shipped"
        elif lic in MODEL_TERMS:
            verdict = "FLAG: model licence terms: " + MODEL_TERMS[lic]
        else:
            verdict = "BLOCK: licence unknown, find it before this ships"
        yield name, kind, lic, verdict

for name, kind, lic, verdict in review(PARTS):
    print(f"{name:10s} {kind:8s} {lic:28s} {verdict}")
''')

K.code('gpusize', r'''
# Will the model fit on the GPUs the customer already bought? Weights plus a rough allowance for the KV cache.
def weights_gb(params_billion, bits):
    return params_billion * bits / 8          # 1 billion parameters at 8 bits is about 1 GB

def fits(params_billion, bits, gpus, gb_per_gpu, cache_share=0.25):
    need = weights_gb(params_billion, bits) * (1 + cache_share)
    have = gpus * gb_per_gpu * 0.9            # keep 10 percent free for the runtime
    return need, have, need <= have

SITE = {"gpus": 2, "gb_per_gpu": 48}          # a made up site with two 48 GB cards
print(f"Site: {SITE['gpus']} GPUs x {SITE['gb_per_gpu']} GB")
for params in (8, 32, 70):
    for bits in (16, 8, 4):
        need, have, ok = fits(params, bits, **SITE)
        print(f"  {params:3d}B at {bits:2d} bit: needs {need:6.1f} GB of {have:5.1f} GB  {'fits' if ok else 'too big'}")
print("Fewer bits fit a bigger model on the same cards. Re-run the acceptance evals: quality can drop, most at 4 bit.")
''')

K.code('offlicence', r'''
# An offline licence file: signed by the vendor, checked on site with no phone home, and it never stops a live site
# without warning. Real products sign with a public key scheme (the site holds only the public key). HMAC stands in.
import hmac, hashlib, json

VENDOR_KEY = b"made-up-signing-key"

def sign(body):
    raw = json.dumps(body, sort_keys=True).encode()
    return hmac.new(VENDOR_KEY, raw, hashlib.sha256).hexdigest()

def state(lic, today, warn_days=30, grace_days=30):
    if not hmac.compare_digest(sign(lic["body"]), lic["sig"]):
        return "invalid: keep running on the last valid licence and alert the admin"
    left = lic["body"]["expires_day"] - today
    if left > warn_days:
        return f"ok, {left} days left"
    if left > 0:
        return f"warn: banner for admins, {left} days left, send the renewal file"
    if left > -grace_days:
        return f"grace: everything still works, {grace_days + left} grace days left"
    return "expired: read only, no new jobs, existing data stays readable"

body = {"customer": "a made up agency", "features": ["chat", "search"], "expires_day": 400}
lic = {"body": body, "sig": sign(body)}
for today in (300, 380, 410, 440):
    print(f"day {today}: {state(lic, today)}")

tampered = {"body": dict(body, expires_day=9999), "sig": lic["sig"]}
print("edited file:", state(tampered, 300))
''')

LICENCE_TS = '''// Check an SBOM's components against a licence policy before the bundle is built
type Component = { name: string; type: string; licence: string };

const permissive = new Set(["MIT", "BSD-3-Clause", "BSD-2-Clause", "Apache-2.0", "ISC"]);
const copyleft = new Set(["GPL-2.0", "GPL-3.0", "LGPL-3.0", "AGPL-3.0"]);

const sbom: Component[] = [
  { name: "fastapi", type: "library", licence: "MIT" },
  { name: "pymupdf", type: "library", licence: "AGPL-3.0" },
  { name: "model-l", type: "machine-learning-model", licence: "Llama 3.3 Community License" },
  { name: "pdf-fonts", type: "data", licence: "" },
];

function verdict(c: Component): string {
  if (!c.licence) return "BLOCK unknown licence";
  if (permissive.has(c.licence)) return "ok";
  if (copyleft.has(c.licence)) return "FLAG copyleft, ask legal";
  if (c.type === "machine-learning-model") return "FLAG read the model licence terms";
  return "FLAG custom licence";
}

let blocked = 0;
for (const c of sbom) {
  const v = verdict(c);
  if (v.startsWith("BLOCK")) blocked++;
  console.log(c.name.padEnd(10), c.type.padEnd(24), v);
}
console.log(blocked ? `${blocked} blocked, the bundle is not built` : "the bundle can be built");'''

BUILD_SH = '''#!/usr/bin/env bash
# build-bundle.sh: run on the connected side. Everything the site needs goes into one folder
set -euo pipefail
V=1.4.1
OUT=fde-bundle-$V
mkdir -p $OUT/images $OUT/charts $OUT/models $OUT/sbom $OUT/db
# images, pinned by digest, saved as archives
skopeo copy docker://registry.example.com/fde/app@sha256:REPLACE docker-archive:$OUT/images/app-$V.tar
skopeo copy docker://registry.example.com/fde/model-server@sha256:REPLACE docker-archive:$OUT/images/model-server.tar
helm package ./chart --version $V -d $OUT/charts
cp models/model-m-q4.gguf models/LICENSE-model-m $OUT/models/
# a bill of materials per image, with licences
syft docker-archive:$OUT/images/app-$V.tar -o cyclonedx-json=$OUT/sbom/app.cdx.json
# the vulnerability database, so the site can scan offline
trivy image --download-db-only --cache-dir $OUT/db
# checksums of every file, then the list of checksums is signed
(cd $OUT && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
gpg --detach-sign --armor $OUT/SHA256SUMS
tar -cf $OUT.tar $OUT

# on the disconnected side, before anything is loaded:
# gpg --verify SHA256SUMS.asc SHA256SUMS && sha256sum -c SHA256SUMS'''

CDX = '''{
  "bomFormat": "CycloneDX",
  "specVersion": "1.6",
  "metadata": {"component": {"type": "application", "name": "fde-assistant", "version": "1.4.1"}},
  "components": [
    {
      "type": "library",
      "name": "fastapi",
      "version": "0.115.0",
      "purl": "pkg:pypi/fastapi@0.115.0",
      "licenses": [{"license": {"id": "MIT"}}]
    },
    {
      "type": "library",
      "name": "pymupdf",
      "version": "1.24.0",
      "purl": "pkg:pypi/pymupdf@1.24.0",
      "licenses": [{"license": {"id": "AGPL-3.0-only"}}]
    },
    {
      "type": "machine-learning-model",
      "name": "model-m-q4",
      "version": "2026-06",
      "hashes": [{"alg": "SHA-256", "content": "REPLACE_WITH_THE_WEIGHTS_HASH"}],
      "licenses": [{"license": {"name": "See LICENSE-model-m"}}]
    }
  ]
}'''

MODEL_DF = '''# A model server image that never reaches for the internet at start up
FROM registry.acme.example/mirror/vllm/vllm-openai@sha256:REPLACE
# The weights are mounted from a local volume, never downloaded
ENV HF_HUB_OFFLINE=1 \\
    TRANSFORMERS_OFFLINE=1 \\
    HF_HUB_DISABLE_TELEMETRY=1 \\
    VLLM_NO_USAGE_STATS=1 \\
    DO_NOT_TRACK=1
USER 10001
ENTRYPOINT ["vllm", "serve", "/models/model-m", "--served-model-name", "model-m", "--port", "8000"]
# Test it with no network at all:
#   docker run --rm --network none -v $PWD/models:/models:ro --gpus all model-server:offline'''

VALUES_OFF = '''# values-offline.yaml: the same chart, for a disconnected site
image:
  repository: harbor.site.local/fde/app
  digest: "sha256:REPLACE_WITH_THE_DIGEST_FROM_THE_BUNDLE"
  pullPolicy: IfNotPresent
model:
  provider: local
  url: http://model-server.fde.svc:8000/v1
  name: model-m
  hostedFallback: false
telemetry:
  enabled: false
updateCheck:
  enabled: false
licence:
  mode: offline
  file: /etc/fde/licence.json
  warnDays: 30
  graceDays: 30
webUi:
  fontsFromCdn: false
networkPolicy:
  denyEgress: true
  allowTo:
    - model-server.fde.svc
    - postgres.fde.svc'''

NETPOL = '''apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: fde-deny-egress
  namespace: fde
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
    - to:
        - podSelector: {}
    - to:
        - namespaceSelector:
            matchLabels: {kubernetes.io/metadata.name: kube-system}
      ports:
        - {protocol: UDP, port: 53}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Where there is no internet', f'''
<h3>The hut in winter</h3>
<p>A mountain hut is supplied by helicopter in September. After that it snows, and until May nobody comes up. The warden makes a list. Flour, gas, candles, medicine. And then the things that one only thinks of in the second winter: a spare part for the pump. The tin opener. A second tin opener.</p>
<p>If something is missing in January, then it is missing. There is no shop, there is no &ldquo;I will just quickly&rdquo;.</p>
{wwh('An on-prem install runs on the customer\u2019s own hardware. A private cloud is their own virtualised data centre. An air-gapped or disconnected site has no network path to the internet at all, so software, models and updates arrive on approved media.',
     'Government, defence, health and finance customers keep their most sensitive data on networks like this. If your product cannot run there, it cannot be sold there.',
     'Pack images, charts, model weights, an SBOM and checksums into one signed bundle, mirror images into their registry, serve an open-weight model on their GPUs, prove there is no outbound traffic, and plan patches, licences and support without remote access.')}
{note('Honest weighting: none of the FDE job posts studied for this course names air-gapped deployment. The government posts at Palantir, Cohere and NATO imply it, and Palantir\u2019s platforms run on-prem and at the edge under defence accreditation. When this work comes up it is hard, so this chapter teaches it in full, because the rest of the site does not.', 'tip')}
{table(['Mode', 'Network', 'How software arrives', 'What breaks first'], [
    ['Connected', 'Normal internet, maybe through a proxy', 'Pulled from registries and APIs', 'Proxies and certificate inspection'],
    ['Restricted', 'Outbound only to an allow list', 'Pulled from approved hosts, or a mirror', 'Every new host needs a firewall change and an approval'],
    ['Disconnected (air-gapped)', 'No path to the internet', 'Media carried in and scanned at an intake station', 'Anything that downloads at start up, and every update']])}
<h3>&ldquo;We are on-prem&rdquo;</h3>
<p>Three very different things are called by the same word. The first has the internet, only with a gate in front of it. The second lets through a few addresses. The third has nothing, no cable, not even for five minutes.</p>
<p>People say &ldquo;on-prem&rdquo; and mean one of the three, and each thinks that it is clear which. Ask: &ldquo;If somebody in your building types a web address into the browser, what happens?&rdquo; With this question you know in ten seconds where you are.</p>
{story('Palantir\u2019s cloud accreditation is extended to on-prem and edge sites', 'February 2026', '<p>The US Defense Information Systems Agency authorised Palantir Federal Cloud Service Forward. It extends Palantir\u2019s Impact Level 5 and 6 provisional authorisations, normally given to cloud services, to on-premises and edge deployments on hardware the customer chooses, from data centres to a small unit in the back of a vehicle. Each end customer inherits the authorisation package, which Palantir describes as authorise once, use many. The point for an FDE: at this level the install is judged as a whole system, so the bundle, the patches and the support process are part of what is approved.</p>', 'https://www.businesswire.com/news/home/20260212887851/en/Palantir-Receives-DISA-Authorization-for-PFCS-Forward-Extending-IL5-and-IL6-Accreditation-to-On-Premises-and-Edge-Deployments')}
{field('the first call with a disconnected site', [
    ['They say "on-prem" but mean a private cloud with a proxy', 'Ask the exact mode: any outbound path at all, and to which hosts'],
    ['Media must pass an intake process', 'Ask the allowed media, the size limit, the scan process and how many days it takes'],
    ['You will not be allowed to log in remotely', 'Plan support as diagnostic bundles the site runs and sends back, as in the incidents chapter'],
    ['Their GPUs were bought last year', 'Size the model to the cards they have, not the ones you wish they had']])}
<h3>A week for a comma</h3>
<p>If it takes a week for something to be carried in, then every mistake costs a week. You notice on Thursday that a comma is missing. On your side it is a minute. Then the disc, the scan, the form, the officer who is on duty on Tuesdays and Fridays. The comma arrives the Thursday after.</p>
<p>This changes the way you work. You no longer try things out there. You try them out at home until there is nothing left to try.</p>
''', kw=['on-prem', 'private cloud', 'air-gapped', 'disconnected', 'restricted network', 'intake', 'IL5', 'IL6', 'DISA', 'Palantir'])

K.lesson('setup', 'Set up the offline toolkit', f'''
<h3>Packing with the light off</h3>
<p>Before a night hike an experienced guide has everybody pack their rucksack and then turns off the light in the hut. &ldquo;And now find your head torch.&rdquo; It sounds like a joke. Half of them have it right at the bottom.</p>
{setup('skopeo, copy images without a Docker daemon', [
    ['Ubuntu or Debian', '<code>sudo apt-get install skopeo</code>'],
    ['Fedora or RHEL', '<code>sudo dnf install skopeo</code>'],
    ['macOS', '<code>brew install skopeo</code>'],
    ['Check it', '<code>skopeo copy docker://docker.io/library/alpine:3.20 docker-archive:alpine.tar</code> writes the image to a file.']])}
{setup('Syft, the SBOM generator', [
    ['Linux or macOS', '<code>curl -sSfL https://get.anchore.io/syft | sudo sh -s -- -b /usr/local/bin</code>, or install it with Homebrew.'],
    ['Make an SBOM', '<code>syft docker-archive:alpine.tar -o cyclonedx-json=alpine.cdx.json</code>. Use <code>-o spdx-json=FILE</code> if the customer wants SPDX.'],
    ['Check it', '<code>syft version</code>']])}
{setup('Trivy, the scanner, ready for offline use', [
    ['Install', '<code>brew install trivy</code> on macOS, or the apt or rpm repository listed on <code>trivy.dev</code> for Linux.'],
    ['Fetch the database while online', '<code>trivy image --download-db-only --cache-dir ./db</code>'],
    ['Scan with no network', '<code>trivy image --cache-dir ./db --skip-db-update --input alpine.tar</code>'],
    ['At a real site', 'The databases are OCI images, so a site can mirror them into its own registry and point Trivy at the mirror.']])}
{setup('A local model server', [
    ['Ollama (laptop practice)', '<code>curl -fsSL https://ollama.com/install.sh | sh</code> on Linux, or the installer from <code>ollama.com/download</code>. Pull a small model while online, then turn the network off and run it.'],
    ['vLLM (GPU servers)', 'On a Linux machine with an NVIDIA GPU: <code>pip install vllm</code>, then <code>vllm serve /path/to/model</code>. It serves an OpenAI compatible API on port 8000.'],
    ['Check it', '<code>curl localhost:8000/v1/models</code> lists the served model with the network cable out.']])}
<h3>The only honest test</h3>
<p>Switch off the Wi-Fi. Pull the cable out. And then try to install your own program. Not in your head, really.</p>
<p>Practically everybody is surprised the first time. Something wants to fetch a word list. Something wants to know if there is a newer version. Something hangs for 60 seconds and you do not know what it is waiting for. Each of these is a tin opener. Better in your living room in September.</p>
{ladder(
    '<p>An air-gapped site has no internet, so everything must be packed in advance.</p>',
    '<p>Build a bundle of images, a chart and a model with checksums, and verify it.</p>',
    '<p>Add an SBOM with licences, mirror into the site registry, serve an open-weight model and prove no egress.</p>',
    '<p>Run a patch cadence, offline licences and support by diagnostic bundle for many sites at once, and pass an accreditation review.</p>')}
{grow('Copy one image to a file and make its SBOM.', 'Build and verify a full bundle, then install it on kind with the network off.', 'Write the transfer procedure and patch promise a site\u2019s security officer signs.')}
{lab('Install with the cable out', 'Build a bundle with the script in the next lesson for a small app and a small model. Turn off Wi-Fi. Load the images with <code>docker load</code>, run the model server with <code>--network none</code>, install the chart on kind, and ask one question. Note every error caused by something that tried to download. Fix each one, rebuild the bundle and repeat until a clean run.')}
{stack([
    ['skopeo, crane', 'Copy images between registries and files, no daemon', 'Building bundles and loading them into the site registry'],
    ['Harbor', 'A private registry with scanning and replication', 'Sites that need their own registry inside the gap'],
    ['Zarf, Hauler', 'Tools that package images, charts and files for air-gapped Kubernetes', 'Repeated installs at many disconnected sites'],
    ['Syft', 'Makes SBOMs in CycloneDX or SPDX', 'Every bundle'],
    ['Trivy, Grype', 'Scan images and SBOMs for known vulnerabilities, with an offline database', 'Before shipping and at the site'],
    ['vLLM, Ollama, llama.cpp', 'Serve open-weight models locally', 'GPU servers, laptops and small edge boxes']])}
''', kw=['skopeo', 'Syft', 'Trivy', 'offline database', 'Ollama', 'vLLM', 'Harbor', 'Zarf', 'Hauler', 'crane', 'beginner', 'expert'])

K.lesson('bundle', 'The offline bundle and the transfer', f'''
<h3>The list on the lid</h3>
<p>If a removal firm transports a kitchen, there is a list on each crate: twelve plates, six deep ones, one jug. On arrival somebody opens it, counts, and signs. If there are only eleven, one knows it now and not at Christmas, and one knows on which stretch it happened.</p>
{viz('fdprembundle')}
<h3>34 gigabytes on two discs</h3>
<p>In the animation the case is being packed. Four images, just over one gigabyte. The instructions, almost nothing. Then the model: 32 gigabytes. The database of the scanner, one. The lists. At the end 34.2, and a disc holds 25. So two. And since the model alone does not fit on one, it has to be cut up, and each part gets a line on the list.</p>
<p>Switch the model from 8 to 4 bits, and it is halved. Then choose the 70 billion with 16 bits and a USB stick. You see: the model decides how large your suitcase is. Everything else is toothbrushes.</p>
{cfg('build-bundle.sh', BUILD_SH, {3: 'Stop on the first error, so a half built bundle is never shipped.', 8: 'Images are copied by digest into plain archive files.', 10: 'The chart is packaged with the same version as the images.', 11: 'The model licence file travels with the weights.', 13: 'One SBOM per image, with licences, in CycloneDX JSON.', 15: 'The vulnerability database, so the site can scan offline.', 17: 'Checksums of every file, in a stable order.', 18: 'A signature on the checksum list proves who built it.', 22: 'The site checks the signature first, then every checksum.'}, 'bash')}
{run('bundlemanifest')}
<h3>One is broken and one is missing</h3>
<p>The program writes a fingerprint of every file. On the other side it takes the fingerprints again. Three are fine. The model has a different one: BAD CHECKSUM. It was cut off during copying. And the list of ingredients did not arrive at all.</p>
<p>Now read the last line. It does not say &ldquo;almost everything is there&rdquo;. It says: do not install.</p>
<p>A model with a piece missing does not necessarily crash. Perhaps it starts and gives answers that are a little strange. You would search for three weeks, in the wrong place.</p>
{steps('A transfer procedure the site can sign', [
    '<b>Build</b> the bundle in a clean pipeline, never on a laptop, and record its version and checksum list.',
    '<b>Write</b> it to the media the site allows, within the size limit, and log the chain of custody.',
    '<b>Intake</b>: the site scans the media at its intake station and copies it to a holding area.',
    '<b>Verify</b>: check the signature and every checksum. Any mismatch means the whole bundle is rejected.',
    '<b>Load</b>: push the images into the site registry, for example with <code>skopeo copy docker-archive:app.tar docker://harbor.site.local/fde/app:1.4.1</code>, then install the chart with the offline values file.',
    '<b>Record</b> what was installed, by whom and when, and keep the previous bundle for rollback.'])}
{note('Count the days. A bundle that takes a week to pass intake means a fix also takes a week. Agree with the site how urgent security fixes can take a faster path, before the first one is needed.', 'warn')}
<h3>Who sealed the crate</h3>
<p>A list alone does not help if somebody exchanges the crate and the list. This is why somebody signs it, with a signature that only your company can make. On arrival one looks first at whether the signature is genuine, then at whether the list fits the crate. In this order. The other way round one would have checked very carefully that a forgery is complete.</p>
{see('linux', 'containers-inside', 'What a container really is', 'Layers and archives explain what an image file in the bundle really holds.')}
''', kw=['offline bundle', 'checksum', 'sha256sum', 'signature', 'gpg', 'chain of custody', 'intake', 'transfer media', 'skopeo copy', 'private registry', 'mirror'])

K.lesson('sbom', 'The SBOM and licences of packages and models', f'''
<h3>What is in the sausage</h3>
<p>At the butcher&rsquo;s a mother asks if there are nuts in this sausage. One butcher says: &ldquo;I do not think so.&rdquo; Another takes a folder from the shelf, opens it and reads out seven ingredients. The child can eat with the second.</p>
{cfg('app.cdx.json', CDX, {2: 'CycloneDX is one standard SBOM format. SPDX is the other common one.', 7: 'Every library with name, version and a package URL.', 11: 'The licence, as an SPDX identifier.', 18: 'AGPL here is a flag for the customer\u2019s legal team.', 21: 'Models can be listed too, as machine-learning-model components.', 24: 'The hash of the weights proves which model was shipped.'}, 'json')}
{table(['Licence', 'In short', 'What the FDE does'], [
    ['MIT, BSD, Apache 2.0', 'Permissive: use, change and ship, keep the notices', 'Ship the notice files with the bundle'],
    ['LGPL', 'Copyleft for the library itself, linking is usually allowed', 'Ask legal how it is linked and shipped'],
    ['GPL', 'Copyleft: if you distribute a derived work, its source must be offered under the GPL', 'Flag it before it ships to a customer site'],
    ['AGPL 3.0', 'Like the GPL, and section 13 also covers users who reach a modified version over a network', 'Flag it. PyMuPDF, for example, is AGPL or a paid commercial licence from Artifex'],
    ['Llama 3.3 Community License', 'Free use, but companies with more than 700 million monthly active users must ask Meta for a licence, products must show "Built with Llama", and derived models must start their name with Llama', 'Check the terms against the customer\u2019s use and naming'],
    ['Apache 2.0 models', 'OpenAI\u2019s gpt-oss models and Google\u2019s Gemma 4 ship under Apache 2.0. Earlier Gemma versions came with Google\u2019s own Gemma terms', 'Read the licence of the exact model version you ship'],
    ['No licence found', 'All rights reserved by default', 'Block it until the licence is found']])}
<h3>Free is not the same as free</h3>
<p>All of these things can be downloaded for nothing. But each has a slip attached. On most of them it says: do what you like, but mention my name. On some: if you change it and pass it on, you have to pass on your changes as well. On some models: not if you are very large, and name it after us.</p>
<p>And then there are those without a slip. Many people think that these are the freest of all. It is the other way round. Without a slip nobody has given you permission.</p>
{run('licencecheck')}
<h3>Seven parts, one stop</h3>
<p>Four are fine. Two get a flag: somebody from the legal department has to look. One is blocked: &ldquo;pdf-fonts, UNKNOWN.&rdquo; These are fonts that somebody downloaded from somewhere once. Nobody thinks of fonts. This is exactly why a program does the reading.</p>
<p>A flag does not mean no. It means: ask now, while there is still time. If you ask in the week of delivery, the legal department has only one word left, and it is not yes.</p>
{ts('licence_gate.ts', LICENCE_TS, {2: 'One SBOM component: name, type and licence.', 7: 'The parts read from the SBOM file.', 14: 'The policy, in order: unknown blocks, permissive passes, copyleft and model licences are flagged.', 28: 'A blocked part stops the build, so nothing unknown reaches a site.'})}
{note('This lesson is not legal advice. Licence terms change between model versions, so read the licence on the official page for the exact version you ship, and let the customer\u2019s legal team decide. Your job is to give them a complete, accurate SBOM early.', 'warn')}
{see('ethical-hacking', 'eh-supply', 'Supply chain security', 'Dependency attacks, signing and provenance, the security side of the same ingredient list.')}
''', kw=['SBOM', 'CycloneDX', 'SPDX', 'licence', 'MIT', 'Apache 2.0', 'GPL', 'AGPL', 'copyleft', 'Llama licence', 'gpt-oss', 'Gemma', 'open-weight model licence', 'PyMuPDF'])

K.lesson('models', 'Open-weight models on a fixed GPU budget', f'''
<h3>The boot of the small car</h3>
<p>You are going on holiday for two weeks and have a small car. Your neighbour advises you to buy an estate car. This is good advice, and you are leaving tomorrow.</p>
<p>So you fold. You take the soft bag instead of the hard case. You leave the second pair of boots at home. It fits. And in the evening you look at whether you miss anything.</p>
{run('gpusize')}
<h3>Two cards of 48</h3>
<p>The site bought these cards two years ago. They have 86.4 gigabytes, if one leaves a little free. The table shows what fits. The 70 billion with 16 bits need 175: no. With 8 bits 87.5: no, by one single gigabyte. With 4 bits 43.8: yes, with room to spare.</p>
<p>And look at the 32 billion with 8 bits: 40. This also fits. So you have two candidates: a large one, strongly folded, and a medium one, only slightly. Which is better? It is not in the table, and it is not on the internet either. Only your own tasks know it.</p>
{table(['Bits per weight', 'Size of a 70B model', 'Typical effect', 'When to use it'], [
    ['16 (FP16 or BF16)', 'About 140 GB', 'The reference quality', 'When the site has the memory'],
    ['8 (INT8 or FP8)', 'About 70 GB', 'Usually close to 16 bit on most tasks', 'A good default when memory is tight'],
    ['4 (GPTQ, AWQ, GGUF Q4)', 'About 35 GB', 'Noticeable loss on some tasks, such as maths and long reasoning', 'Small sites and edge boxes, after re-running the acceptance evals']])}
<h3>Room for the conversation</h3>
<p>The table calculates more than the bare size of the model, and this is easy to overlook. With 32 billion at 8 bits the weights are 32 gigabytes, but the program says 40. The difference is the space for the conversation itself. Everything that somebody has written to the model, and everything it has already answered, has to lie on the table while it goes on.</p>
<p>If one person asks a short question, this is little. If 20 people each paste in a document of 50 pages, it is a lot, and then a model that fitted perfectly in the morning no longer fits at eleven. In the car it is like the food for the journey: one tends to pack the boot full and then stands there with three bags of sandwiches. So ask not only &ldquo;Which cards do you have?&rdquo; but also &ldquo;How many people will use it at the same time, and how long are their texts?&rdquo;</p>
<h3>Do not only believe that folding costs nothing</h3>
<p>&ldquo;You will not notice a difference.&rdquo; With most texts it is right. With arithmetic, with long chains of thought or in a small language, something can be missing after all. It is like a photo made smaller: the faces are still there, you can no longer read the sign in the background.</p>
<p>So let the exact file that is going on the disc answer the same exam as the one before. Then put both results on the table.</p>
{note('Never assume the quantised model is good enough. Run the same acceptance suite you used for the hosted model on the exact quantised file you will ship, and show the customer both scores.', 'warn')}
{cfg('Dockerfile.model', MODEL_DF, {2: 'Pinned by digest, from the site mirror.', 4: 'The Hugging Face libraries must never try to download.', 6: 'Turn off usage reporting that would try to call out.', 10: 'Serve from a local folder. The name is what the app asks for.', 12: 'The test that matters: no network at all.'}, 'dockerfile')}
{cfg('values-offline.yaml', VALUES_OFF, {3: 'Images from the registry inside the gap.', 7: 'The app talks to the local model server.', 10: 'No hosted model to fall back to.', 11: 'Telemetry and update checks are off at the source, not only blocked.', 15: 'The licence is a local file, checked with no phone home.', 20: 'The web UI must not load fonts or scripts from a CDN.', 22: 'A deny all egress policy, with the two allowed services.'})}
{see('genai', 'ga-local', 'Running models locally', 'Local runtimes, model formats and what fits on which machine.')}
{see('genai', 'ga-serve', 'Serving models', 'Batching, throughput and the serving engines behind an API.')}
{see('edge-ai', 'ea-llmlocal', 'LLMs on edge devices', 'Small models and quantised formats on constrained hardware.')}
''', kw=['open-weight model', 'GPU memory', 'quantisation', 'INT8', 'FP8', '4 bit', 'GGUF', 'AWQ', 'GPTQ', 'KV cache', 'vLLM', 'HF_HUB_OFFLINE', 'offline values'])

K.lesson('egress', 'Harden it and prove it never calls home', f'''
<h3>Before you go on holiday</h3>
<p>You lock up the house for three weeks. Windows closed, water turned off. And then the timer switches on the lamp in the evening, the freezer beeps, and the garden watering wants to be connected to the Wi-Fi. A house does a lot on its own.</p>
{viz('fdpremegress')}
<h3>Four who wanted to get out</h3>
<p>In the animation the program is started without a network. Four times something knocks from inside. A word list on the first start. A statistic every five minutes. A font. And the fourth is the sneakiest: if the local model is busy, the app wants to ask one on the internet instead. You would only see this one at busy times, that is, on the third day, when everybody is there.</p>
<p>Then each is switched off at the source. After that the program is started again: zero.</p>
<p>Tick the licence as well and start it. Now nothing works at all. In a building without a line this means a wasted week.</p>
{table(['Hidden caller', 'How it shows up', 'The fix'], [
    ['Tokenizer or model download on first use', 'A long hang at start up, then a connection error', 'Ship the files in the bundle and set the libraries to offline mode'],
    ['Usage telemetry and error reporting', 'Blocked connections in the firewall log every few minutes', 'Turn it off in config, and test that it is off'],
    ['Update check', 'A warning banner, or a start up delay', 'Disable it, and show the version from the bundle instead'],
    ['Fonts, scripts or maps from a CDN', 'A broken looking web page', 'Bundle the assets with the web app'],
    ['Licence server', 'The app refuses to start', 'An offline signed licence file'],
    ['Hosted model fallback', 'Errors only when the local model is busy', 'Remove the fallback, queue instead']])}
<h3>Do not just hold the door shut</h3>
<p>You could say: &ldquo;It does not matter, the firewall blocks it anyway.&rdquo; It is true that nothing gets out. But the app waits for a minute every time. And in the security team&rsquo;s log there is a line every five minutes: &ldquo;Attempted connection to the outside&rdquo;. They have a job, and it consists of taking such lines seriously. After a week you have a meeting that you do not want to have.</p>
{cfg('networkpolicy.yaml', NETPOL, {7: 'Applies to every pod in the namespace.', 8: 'Only outbound traffic is controlled here.', 11: 'Pods may talk to each other inside the namespace.', 15: 'And to the cluster DNS, nothing else.'})}
{deep('Hardened images and FIPS mode', '<p>Government and defence sites often accept only hardened base images, such as the US Department of Defense Iron Bank repository, Red Hat UBI, or a vendor\u2019s hardened catalogue, rebuilt and scanned on a schedule. Many also require cryptography from FIPS 140 validated modules, with the operating system in FIPS mode. In that mode some algorithms are refused. In Python, for example, <code>hashlib.md5()</code> can fail unless the call says it is not for security with <code>usedforsecurity=False</code>, and old TLS settings stop working. Test your images on a host in FIPS mode before the site does, and keep a list of every place your code uses cryptography.</p>')}
{field('proving no egress to the security team', [
    ['They ask for evidence, not a promise', 'Run the full acceptance suite with <code>--network none</code> or a deny all policy, and hand over the firewall log that shows zero blocked attempts'],
    ['A new release adds a library', 'Repeat the no egress test in the release pipeline, every time'],
    ['Their scanner flags a base image', 'Rebuild on the hardened base they approve, and rerun the evals'],
    ['FIPS mode breaks a hash call', 'Replace MD5 or SHA-1 used for security with SHA-256, and mark non security uses explicitly']])}
''', kw=['no egress', 'network none', 'NetworkPolicy', 'deny egress', 'telemetry', 'CDN', 'hardened image', 'Iron Bank', 'UBI', 'FIPS 140', 'FIPS mode', 'usedforsecurity'])

K.lesson('operate', 'Patches, licences and support without access', f'''
<h3>The supply ship</h3>
<p>On a small island the ship comes every second Thursday. Everybody has adapted to it. The shop has enough for three weeks, in case it is stormy. Nobody asks if it is coming tomorrow. The nice thing about a timetable is not that it is fast. It is that one can rely on it.</p>
{table(['Patch type', 'A cadence to promise', 'What travels'], [
    ['Regular release', 'Monthly or quarterly bundle', 'New images, chart, SBOM, scanner database, release notes'],
    ['Critical security fix', 'An agreed number of days after a fix exists', 'Only the changed images, through the fast intake path agreed in advance'],
    ['Scanner database only', 'Weekly or with each bundle', 'So the site can scan what it already runs against new CVEs'],
    ['Model update', 'Only after the acceptance suite passes on the new weights', 'Weights, hash, licence file and eval report']])}
{run('offlicence')}
<h3>What happens on the day after</h3>
<p>In the output you can see the same licence on four days. On day 300 all is well. On day 380 a yellow line for the administrator: 20 days left. On day 410 it has expired, and everything still works: a period of grace. On day 440 no new jobs are possible, but everything that is there can still be read.</p>
<p>At no point does it say: off.</p>
<p>Imagine it is a hospital, and the renewal is on a disc that is lying at the gate because the officer is ill. The invoice is not the thing that matters at this moment. You want your money, and you should get it. But not by switching off the light in the operating theatre.</p>
<p>And the last line: somebody has changed the file. Here too it does not simply go dark. It carries on with the last valid one and calls the administrator.</p>
{versus('What happens when an offline licence expires', ['Design', 'Effect on the site', 'Verdict'], [
    ['Hard stop on the expiry date', 'A hospital or a defence site goes dark because a file was late', 'Never'],
    ['Warning, then grace, then read only', 'Admins see the date coming, work goes on in grace, data stays readable after', 'The safe pattern'],
    ['No checks at all', 'Easy, but the vendor cannot enforce terms', 'A business decision, not an engineering default']],
    'Warn early, keep a grace period, and never lock a customer out of their own data.')}
{steps('Support when you cannot log in', [
    '<b>Diagnostic bundle</b>: a script the site runs that collects versions, config hashes, recent logs and health checks, with secrets removed, as the incidents chapter shows.',
    '<b>Review</b>: the site\u2019s security officer reads the bundle before it leaves, so keep it plain text and small.',
    '<b>Reproduce</b>: load the same bundle version into a lab copy at your office and recreate the problem there.',
    '<b>Guided session</b>: if allowed, a screen share where the site admin types and you guide, with an agreed script of safe commands.',
    '<b>Fix</b>: ship a patched bundle through intake, never a quick edit by phone.'])}
<h3>A rehearsal of the update</h3>
<p>The first delivery is always a big event. Everybody is there, everybody pays attention. The second one, three months later, is done by one person on a Thursday, while the telephone rings. It is this second one that you have to prepare for.</p>
<p>So do the update once already on the first visit. Take a version with one tiny change with you, for example a different word on the login page. Let their administrator do it alone, from the disc to the new word. Then let them go back to the old one. You will notice which sentence in the instructions was not clear. It is always one, and it is always one that seemed obvious to you.</p>
<h3>Helping by letter</h3>
<p>You may not log in. You may not even call and have the screen shown to you. What you get is an envelope with a report that somebody has read beforehand, whether there is anything secret in it.</p>
<p>So think about what has to be in the report before the first one is needed. Versions, settings, the last errors, what is running and what is not. And build it so that the officer can understand it in five minutes. If they do not understand something, they cross it out, and it will be precisely the line that you would have needed.</p>
{tmpl('patch promise for the site security officer', """Product: fde-assistant, disconnected edition, version 1.4.1

Regular bundles: quarterly, with images, chart, SBOM, scanner database and release notes.
Critical security fixes: a patched bundle within 10 working days of a fix being available.
Scanner database: refreshed in every bundle, and on request between bundles.
Licence: offline signed file. Admin warning 30 days before expiry, then 30 grace days. After that the
product is read only, and no data is ever locked away.
Support: diagnostic bundle reviewed by your officer before it leaves the site. No remote access is needed.""")}
''', kw=['patch cadence', 'CVE', 'offline patching', 'offline licence', 'grace period', 'expiry', 'read only', 'diagnostic bundle', 'support without access', 'lab reproduction'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What a second journey costs</h3>
<p>An example calculation. Two people travel to a site for three days: travel, hotel, time, together 6,500 euros. On the first morning they notice that a file is missing. The next date is in three weeks. A second journey, the same again. In these three weeks 80 people do not have the program they were promised.</p>
<p>A rehearsal at home with the cable pulled out takes two people one day: 1,600. It would have found the file at ten past nine.</p>
<h3>A second example: the power station at Kariba</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At Lake Kariba, between Zambia and Zimbabwe, stands a large dam with a power station. The control area has no connection to the outside, and rightly so. The operating team wanted an assistant that searches through 11,000 pages of manuals and fault reports. Chipo Mwale was given two months for it, of which she was allowed to be on site for four days.</p>
<p>On the first call she asked the question with the web address. &ldquo;Nothing happens,&rdquo; said the shift leader, Tendai Ncube. &ldquo;There is not even a socket.&rdquo; Media: DVDs, single use, scanned by two people. She worked out what fits on a DVD. 4.7 gigabytes. Then she asked about the graphics cards. There was one, with 24 gigabytes, bought for something that had never come.</p>
<p>So a small model, 8 billion, at 8 bits. She tested it with 90 questions that Tendai&rsquo;s colleagues had asked in the past year. 81 right. The one that was half the size managed 70. She took the first one, and it was two discs more.</p>
<p>In her flat in Lusaka she built the whole thing up on an old computer and pulled the cable. On the first evening it took four minutes to start. Something wanted to know if there was a new version. She found five of these. The fifth was a picture of a small lock on the login page that came from the internet. Without it there was a grey box. It did not break anything. She fixed it all the same, because she knew what 40 engineers would ask about first.</p>
<p>On the day itself the intake took from eight until two. One disc could not be read. It was the third of the model. On the list was its fingerprint, and it was clear within a minute that it was this one and no other. She had every disc with her twice. Tendai asked whether this was superstition. She said that it was arithmetic.</p>
<p>At four in the afternoon somebody asked the first question. Pump three was vibrating. The assistant found a report from 1998, handwritten, scanned, with a sketch. The man who had drawn it, Mr Phiri, had retired. Tendai called him anyway, from outside, in the car park.</p>
<p>Chipo cannot log in there. Every three months she sends discs, and every three months she gets an envelope with one page. On the last one somebody had written something by hand at the bottom: the officer had checked it, there was nothing secret in it, and he had one question himself about how to scan old drawings.</p>
<h3>A wrong belief: without a network it is secure by itself</h3>
<p>&ldquo;Nothing can happen here, there is no internet.&rdquo; It sounds convincing. And it is why such places are sometimes less careful than others.</p>
<p>Something does come in, though: with every disc, with every laptop of a technician, with every new device. And what came in once stays for longer, because updates are rare. A gap that was closed everywhere else within three days can stay open here for a year, and nobody even knows about it, as the list of gaps did not come along.</p>
<p>So do not pack only your program in the suitcase. Pack the latest list of known gaps as well. It is one gigabyte. It tells the people inside what they would otherwise be the last to find out.</p>
<h3>What you should take with you</h3>
<p>Ask what happens if somebody types in a web address. Pack for the whole winter, and pack with the light off. A list on the lid, a signature on the list, and one missing piece means no. Know what is in the sausage, including the fonts. The boot is as big as it is, so fold, and then test the folded one. Switch off at the source whatever knocks from inside. The ship comes on time, the licence never turns the light off, and help comes by letter.</p>
<p>Something for today: switch your phone to flight mode for one hour and try to do what you would normally do with it. Note what does not work, although you had thought that it was &ldquo;on the phone&rdquo;.</p>
{recap([
    '<b>Modes</b>: connected, restricted or disconnected. Ask which, and how media gets in.',
    '<b>Bundle</b>: images by digest, chart, weights and licence files, SBOM, scanner database, a checksum list and a signature, verified before anything loads.',
    '<b>Licences</b>: permissive, copyleft and AGPL, and model licences with their own terms, checked on the official page and flagged to legal from the SBOM.',
    '<b>Models</b>: fit the GPUs the site has, quantise with care and re-run the acceptance suite on the exact file.',
    '<b>No egress, patches, licences, support</b>: prove zero outbound calls, harden for FIPS sites, promise a patch cadence, never brick on expiry, and support by diagnostic bundle.'],
    'Ship and operate 5.4: infrastructure as code, pipelines and safe releases.')}
{files('Two tasks: find the files in a bundle whose checksums do not match, and decide the state of an offline licence.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is an air-gapped site?', ['A site with slow internet', 'A network with no path to the internet', 'A public cloud region', 'A site without GPUs'], 1, 'No path out.', 'Software and updates arrive on approved media.')
K.quiz('e', 'Why does every file in the bundle get a sha256 checksum?', ['To compress it', 'So the site can prove each file arrived unchanged', 'To encrypt it', 'To name it'], 1, 'A fingerprint.', 'One changed bit gives a different checksum.')
K.quiz('e', 'What does an SBOM list?', ['The servers', 'Every component with its version and licence', 'The users', 'The budget'], 1, 'Ingredients.', 'A software bill of materials is the ingredient list of the bundle.')
K.quiz('m', 'Which licence can oblige you to offer source to users who reach a modified version over a network?', ['MIT', 'Apache 2.0', 'AGPL 3.0', 'BSD-3-Clause'], 2, 'Section 13.', 'The AGPL extends copyleft to network use, so flag it early.')
K.quiz('m', 'A 70B model at 16 bits needs about 140 GB for weights. About how much at 4 bits?', ['70 GB', '35 GB', '17 GB', '140 GB'], 1, 'Bits divided by 8.', '70 billion times 4 bits is 280 billion bits, 35 GB.')
K.quiz('m', 'The app hangs at start on a disconnected site and then fails with a connection error. What is a likely cause?', ['The GPU is too small', 'A library tries to download a tokenizer or model file on first use', 'The licence is valid', 'The SBOM is too long'], 1, 'Hidden callers.', 'Ship the files and set offline mode.')
K.quiz('m', 'Which test best proves to a security team that the app makes no outbound calls?', ['Reading the code once', 'Running the full acceptance suite with no network or a deny all egress policy, and showing zero blocked attempts', 'Asking the vendor', 'Turning off the firewall'], 1, 'Evidence.', 'A clean run with a log is evidence, a promise is not.')
K.quiz('h', 'An offline licence file reaches its expiry date. What is the safe design?', ['Stop the app at midnight', 'Warn ahead, give a grace period, then go read only and keep data readable', 'Delete the data', 'Ignore it'], 1, 'Never brick.', 'Warn, grace, read only.')
K.quiz('h', 'On a host in FIPS mode a Python call to hashlib.md5() fails. What is the right fix?', ['Turn FIPS mode off', 'Use SHA-256 where it is for security, and pass usedforsecurity=False only where it is not', 'Catch and ignore the error', 'Use a different language'], 1, 'Validated crypto.', 'FIPS mode refuses weak algorithms for security use.')
K.quiz('h', 'Your product ships a model under the Llama 3.3 Community License. What must you check?', ['Nothing, it is open source', 'The monthly active user threshold, the Built with Llama notice and the naming rule for derived models', 'Only the file size', 'That it is MIT'], 1, 'Read the official terms.', 'Model licences carry use, attribution and naming terms.')
K.quiz('x', 'Interview: a defence customer wants your AI assistant on a disconnected network with two 48 GB GPUs. Walk us through it.', ['Ship the cloud version and open a firewall port', 'Agree the mode and intake process, size and quantise an open-weight model to 96 GB and re-run evals, build a signed bundle with SBOM, licences and scanner database, prove no egress, then agree patch cadence, offline licence and support by diagnostic bundle', 'Ask them to buy new GPUs first', 'Email them the code'], 1, 'Pack, fit, prove, sustain.', 'A strong answer covers the bundle, the model fit, no egress evidence and how the site is supported over time.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A 70B model is stored at 8 bits per weight. How many GB do the weights need?', '70', 'Parameters times bits over 8.', ['70 billion weights.', '8 bits is 1 byte each.', eq('70 &times; 8 / 8 = 70 GB')], check=70)
K.calc('e', 'A bundle has 6 images of 300 MB, a 30 GB model and 2 GB of other files. How many GB in total?', '33.8', 'Add the parts.', ['6 &times; 300 MB = 1,800 MB = 1.8 GB.', '1.8 + 30 + 2.', eq('33.8 GB')], check=33.8)
K.calc('m', 'Two 48 GB GPUs, keeping 10 percent free. Weights plus 25 percent for the cache. What is the largest model in billions of parameters at 4 bits?', '138.24', 'Memory available, then divide.', ['2 &times; 48 &times; 0.9 = 86.4 GB available.', '86.4 / 1.25 = 69.12 GB for weights.', eq('69.12 GB &times; 8 / 4 = 138.24 billion parameters')], check=138.24)
K.calc('m', 'A 33.8 GB bundle must go on 25 GB discs. How many discs?', '2', 'Round up.', ['33.8 / 25 = 1.352.', 'A partial disc still needs a whole disc.', eq('2 discs')], check=2)
K.calc('h', 'A licence expires on day 400 with 30 warning days and 30 grace days. On which day does it go read only?', '430', 'Expiry plus grace.', ['Warnings start on day 370.', 'Grace runs from day 400 to day 430.', eq('read only from day 430')], check=430)
K.calc('h', 'Intake takes 5 working days and the patch promise for a critical fix is 10 working days. How many working days remain to build and test the patched bundle?', '5', 'Subtract the intake time.', ['The promise is 10 days end to end.', 'Intake uses 5 of them.', eq('10 &minus; 5 = 5 working days')], check=5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('badfiles', 'e', 'Check a bundle against its checksums',
         '<p>Write <code>bad_files(manifest, actual)</code>. Both are dicts from file name to a checksum string. manifest is what was built, actual is what arrived. Return a sorted list of file names from manifest that are missing from actual or whose checksum differs. Ignore extra files in actual.</p>',
         '''
def bad_files(manifest, actual):
    # your code here
    pass
''', [('bad_files({"a": "1", "b": "2"}, {"a": "1", "b": "2"})', []),
      ('bad_files({"a": "1", "b": "2", "c": "3"}, {"a": "1", "b": "9"})', ['b', 'c']),
      ('bad_files({}, {"x": "1"})', []),
      ('bad_files({"z": "1", "m": "2"}, {})', ['m', 'z'])],
         '''
def bad_files(manifest, actual):
    return sorted(name for name, digest in manifest.items() if actual.get(name) != digest)
''', 'actual.get(name) returns None for a missing file, which never equals a checksum.', '<p>The site runs exactly this check, with sha256sum -c, before any file from the bundle is loaded.</p>')
K.assign('licstate', 'm', 'Offline licence state',
         '<p>Write <code>licence_state(today, expires, warn_days, grace_days)</code>. All are whole day numbers. Let <code>left = expires - today</code>. Return <code>"ok"</code> when left is more than warn_days, <code>"warn"</code> when left is from 1 to warn_days, <code>"grace"</code> when left is from 0 down to more than minus grace_days, and <code>"read only"</code> otherwise.</p>',
         '''
def licence_state(today, expires, warn_days, grace_days):
    # your code here
    pass
''', [('licence_state(300, 400, 30, 30)', 'ok'), ('licence_state(370, 400, 30, 30)', 'warn'), ('licence_state(371, 400, 30, 30)', 'warn'),
      ('licence_state(400, 400, 30, 30)', 'grace'), ('licence_state(429, 400, 30, 30)', 'grace'), ('licence_state(430, 400, 30, 30)', 'read only')],
         '''
def licence_state(today, expires, warn_days, grace_days):
    left = expires - today
    if left > warn_days:
        return "ok"
    if left > 0:
        return "warn"
    if left > -grace_days:
        return "grace"
    return "read only"
''', 'Compute left once, then test the bands from the safest down.', '<p>The boundaries are where real outages happen, so the tests check the first and last day of each band.</p>')

K.must('Modes', 'Connected, restricted or disconnected. Ask which, which media are allowed and how long intake takes.')
K.must('Bundle', 'Images by digest, chart, weights with licence files, SBOM, scanner database, checksums and a signature, verified before loading.')
K.must('Licences', 'Read each package and model licence on its official page, flag copyleft, AGPL and model terms from the SBOM, block unknown licences.')
K.must('Model fit', 'Size the model to the GPUs on site, quantise with care and re-run the acceptance suite on the exact file you ship.')
K.must('Sustain', 'Prove zero egress, harden for FIPS sites, promise a patch cadence, never brick on licence expiry, support by diagnostic bundle.')

T = K.topic(
    slug='fd-onprem', topic='fd-onprem', step=(1, 'Package and place', 'fd-s1', 'Containers, Kubernetes, the big clouds and disconnected sites.', 'Intermediate'),
    title='On-prem, private cloud and air-gapped deployments', short='On-prem and air-gapped', badge='5.3', minutes=60,
    lead='Ship where there is no internet: a signed offline bundle with checksums and an SBOM, package and model licences, open-weight models sized to the site\u2019s GPUs, proof of no egress, hardened images, patches, offline licences and support without remote access.',
    desc='air-gapped deployment, disconnected install, offline bundle, sha256 checksums, SBOM CycloneDX, open-weight model licence, Llama licence, AGPL, quantisation GPU sizing, no egress, FIPS, offline licence, patch cadence',
    summary='Pack everything into a verified bundle, check every licence, fit an open-weight model to the site\u2019s GPUs, prove nothing calls home, and keep the site patched and supported without access.',
    keywords=['air-gapped', 'on-prem', 'SBOM', 'licence', 'open-weight model', 'quantisation', 'FIPS'],
    recap='<p>Ask the mode, ship a signed bundle with an SBOM, check licences, fit the model, prove no egress, and plan patches, licences and support.</p>',
    added='2026-12-19')
