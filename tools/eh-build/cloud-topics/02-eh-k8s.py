# Cloud 1.2: container and Kubernetes defence. Checked against the NSA and CISA Kubernetes Hardening Guide (August
# 2021, revised August 2022), the Kubernetes Pod Security Standards (privileged, baseline, restricted) and Pod Security
# Admission (stable in Kubernetes 1.25, the release that removed PodSecurityPolicy), Kubernetes documentation on RBAC,
# NetworkPolicy and encrypting Secrets at rest, the CIS Docker and Kubernetes Benchmarks with kube-bench, the CNCF
# projects Falco and Trivy-style image scanning, Sigstore cosign image signing, the 2018 RedLock report on Tesla's
# Kubernetes console left without a password and used for crypto mining, and the March 2025 ingress-nginx flaws
# (CVE-2025-1974, nicknamed IngressNightmare, rated 9.8) with thousands of clusters found exposing the admission webhook.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-k8s')
K = Kit()

K.code('podcheck', r'''
# Check pod settings against the restricted Pod Security Standard (made up pods, simplified)
pods = {"web":    {"privileged": False, "runAsNonRoot": True,  "allowPrivilegeEscalation": False, "drop": ["ALL"], "hostPath": False},
        "legacy": {"privileged": False, "runAsNonRoot": False, "allowPrivilegeEscalation": True,  "drop": [],      "hostPath": False},
        "debug":  {"privileged": True,  "runAsNonRoot": False, "allowPrivilegeEscalation": True,  "drop": [],      "hostPath": True}}
for name, s in pods.items():
    fails = []
    if s["privileged"]: fails.append("privileged")
    if s["hostPath"]: fails.append("hostPath volume")
    if not s["runAsNonRoot"]: fails.append("may run as root")
    if s["allowPrivilegeEscalation"]: fails.append("privilege escalation allowed")
    if "ALL" not in s["drop"]: fails.append("capabilities not dropped")
    print(f"{name:7}", "meets restricted" if not fails else "fails: " + ", ".join(fails))
''')

K.code('rbac', r'''
# Look for risky RBAC grants (made up roles and bindings)
roles = {"viewer": [("get", "pods"), ("list", "pods")],
         "ci-deployer": [("*", "deployments")],
         "app-reader": [("get", "secrets"), ("list", "secrets")],
         "ops": [("*", "*")]}
bindings = [("alice", "viewer"), ("ci-bot", "ci-deployer"), ("default", "app-reader"), ("old-job", "ops")]
for subject, role in bindings:
    notes = []
    for verb, res in roles[role]:
        if verb == "*" and res == "*": notes.append("full control, like cluster-admin")
        elif verb == "*": notes.append(f"every verb on {res}")
        if res == "secrets" and verb in ("get", "list"): notes.append(f"can {verb} secrets")
    if subject == "default": notes.append("granted to the default service account")
    print(f"{subject:8} -> {role:12}", "; ".join(sorted(set(notes))) if notes else "ok")
''')

K.code('netpol', r'''
# With a default deny NetworkPolicy, only listed flows are allowed (made up app)
allowed = {("ingress", "web"), ("web", "api"), ("api", "db")}
attempts = [("ingress", "web"), ("web", "api"), ("api", "db"), ("web", "db"), ("db", "internet"), ("api", "metadata")]
for src, dst in attempts:
    ok = (src, dst) in allowed
    print(f"{src:8} -> {dst:9}", "allowed" if ok else "DENIED by default deny")
print("A pod taken over in 'web' can no longer reach the database or the internet directly.")
''')

K.code('images', r'''
# An admission check for images: no latest tag, pinned by digest, signed, no critical CVEs (made up images)
images = [("registry.example/shop/web@sha256:3f1a", True, 0),
          ("registry.example/shop/api:latest", True, 0),
          ("docker.io/someone/tool:1.2", False, 1),
          ("registry.example/shop/worker@sha256:9b2c", True, 3)]
for ref, signed, critical in images:
    why = []
    if ref.endswith(":latest"): why.append("uses :latest")
    if "@sha256:" not in ref: why.append("not pinned by digest")
    if not signed: why.append("not signed")
    if critical: why.append(f"{critical} critical CVE" + ("s" if critical > 1 else ""))
    print("ADMIT " if not why else "REJECT", ref.split("/")[-1], "" if not why else "(" + ", ".join(why) + ")")
''')

K.code('runtime', r'''
# Runtime detection in the style of Falco rules (made up events from containers)
events = [("web-7d9", "process", "node server.js"), ("web-7d9", "process", "/bin/sh -c id"),
          ("api-55c", "file_write", "/etc/passwd"), ("worker-1a", "connect", "pool.mining.example:3333"),
          ("api-55c", "file_write", "/tmp/cache.json")]
for pod, kind, detail in events:
    alert = ""
    if kind == "process" and detail.split()[0] in ("/bin/sh", "/bin/bash", "sh", "bash"): alert = "shell started in a container"
    if kind == "file_write" and detail.startswith("/etc/"): alert = "write below /etc"
    if kind == "connect" and detail.endswith(":3333"): alert = "connection to a common mining pool port"
    print(f"{pod:9} {kind:10} {detail:26}", "ALERT: " + alert if alert else "")
''')

PODSPEC = '''apiVersion: v1
kind: Pod
metadata:
  name: web
  namespace: shop                      # namespace labelled pod-security.kubernetes.io/enforce: restricted
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: web
    image: registry.example/shop/web@sha256:3f1a...
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      limits: {cpu: "500m", memory: "256Mi"}'''

DENY = '''apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: shop
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why containers and Kubernetes need their own defences', f'''
{talk('A container packs an app with everything it needs, and Kubernetes runs many containers across many machines, called nodes. This is powerful, and it brings new places for mistakes. In 2018, researchers found that Tesla had left a Kubernetes admin console open with no password, and intruders were using its cloud account to mine cryptocurrency. In March 2025, flaws in the popular ingress-nginx controller, nicknamed IngressNightmare, were rated 9.8 out of 10, and researchers found thousands of clusters whose vulnerable component could be reached from the internet. The good news is that Kubernetes has strong built in controls: Pod Security, RBAC, network policies and secret encryption. NSA and CISA published a free Kubernetes Hardening Guide that pulls them together.')}
{risk('A container that runs as root with host access can be used to take over the node beneath it, and an open dashboard or wide RBAC role can hand over the whole cluster.')}
{wwh('Container and Kubernetes defence means building small, trusted images, running pods with the least power possible, limiting who can do what in the cluster, separating network traffic, and watching what containers do at runtime.',
     'Clusters run many apps side by side, so one weak pod or setting can affect all of them.',
     'Scan and sign images, enforce Pod Security restricted, use least privilege RBAC, start from default deny network policies, encrypt secrets, keep the control plane private and patched, and run runtime detection.')}
{viz('ehk8s')}
''', kw=['containers', 'Kubernetes', 'nodes', 'Tesla 2018', 'IngressNightmare', 'CVE-2025-1974', 'NSA CISA hardening guide', 'cluster security'])

K.lesson('images', 'Building trusted images', f'''
{talk('Security starts before a container ever runs. Build from small base images, such as distroless or a minimal Alpine or Debian slim, because fewer packages means fewer vulnerabilities. Scan images in the pipeline with a tool such as Trivy or Grype and stop builds with critical issues that have fixes. Pin images by their digest, the long sha256 value, rather than a tag like latest that can change underneath you. Sign images, for example with Sigstore cosign, and let the cluster admit only signed images from your own registry. Never bake passwords or keys into an image, because anyone who can pull it can read them.')}
{run('images')}
''', kw=['container images', 'distroless', 'base image', 'Trivy', 'Grype', 'image scanning', 'digest', 'latest tag', 'cosign', 'Sigstore', 'image signing', 'secrets in images'])

K.lesson('pods', 'Pod Security: running with the least power', f'''
{talk('Kubernetes defines three Pod Security Standards. Privileged allows anything and is meant only for system components. Baseline blocks the well known ways to break out to the node, such as privileged containers, host folders and the host network. Restricted goes further and requires hardened settings: run as a non-root user, no privilege escalation, drop all Linux capabilities and use the default seccomp profile. Since Kubernetes 1.25, the built in Pod Security Admission controller enforces these levels through a label on each namespace. Start in warn or audit mode to see which pods would fail, fix them, then switch to enforce.')}
{run('podcheck')}
{show('A pod that meets the restricted standard', PODSPEC, {4: 'The namespace label is what turns enforcement on.', 6: 'Most apps never need to talk to the Kubernetes API, so do not give them a token.', 8: 'Refuse to start if the image would run as root.', 13: 'Pinned by digest, so the image cannot change silently.', 15: 'A process cannot gain more rights than it started with.', 16: 'Nothing can be written inside the container except mounted volumes.', 18: 'Drop every Linux capability, add back only what is truly needed.'}, 'yaml')}
''', kw=['Pod Security Standards', 'privileged', 'baseline', 'restricted', 'Pod Security Admission', 'runAsNonRoot', 'allowPrivilegeEscalation', 'capabilities', 'seccomp', 'readOnlyRootFilesystem', 'automountServiceAccountToken', 'PodSecurityPolicy removed'])

K.lesson('access', 'RBAC, secrets and the control plane', f'''
{talk('RBAC, role based access control, decides who can do what in the cluster. Give people and service accounts the smallest roles they need, scoped to one namespace where possible, and avoid wildcards and cluster-admin. Reading secrets is a sensitive right, because it reveals passwords and keys. Turn on encryption of Secrets at rest in the cluster’s database, or keep secrets in an external manager such as Vault or the cloud’s secret store. The control plane, meaning the API server and its database, should not be open to the internet. Keep it on a private network or behind an allow list, keep audit logging on, and patch the cluster and add ons such as ingress controllers promptly.')}
{run('rbac')}
{steps('Checking a cluster with the CIS benchmark', ['Run kube-bench as a job on a test cluster you own.',
       'Read the FAIL lines first, then WARN.',
       'Fix control plane settings, such as anonymous auth and audit logging.',
       'Fix node settings, such as kubelet authentication.',
       'Run it again and keep the report as evidence.'])}
''', kw=['RBAC', 'roles', 'role bindings', 'service accounts', 'cluster-admin', 'secrets', 'encryption at rest', 'Vault', 'API server', 'etcd', 'audit logging', 'kube-bench', 'CIS Kubernetes Benchmark', 'patching add ons'])

K.lesson('network', 'Network policies and runtime detection', f'''
{talk('By default, every pod in a cluster can talk to every other pod. A NetworkPolicy changes that. A good start is a default deny policy in each namespace, then small policies that allow only the flows the app really needs, such as web to API and API to database. Blocking pods from the cloud metadata address is also wise. Even with all this, something may slip through, so runtime detection watches what containers actually do. Falco, a CNCF project, raises alerts when a container starts a shell, writes to system folders or connects to unusual places.')}
{show('A default deny policy for one namespace', DENY, {6: 'An empty selector means every pod in the namespace.', 7: 'Blocks both incoming and outgoing traffic unless another policy allows it.'}, 'yaml')}
{run('netpol')}
{run('runtime')}
{attck([['T1610', 'Deploy container', 'RBAC limits on creating pods, admission checks'],
        ['T1611', 'Escape to host', 'Pod Security restricted, no privileged or hostPath'],
        ['T1613', 'Container and resource discovery', 'Disable unneeded service account tokens, audit logs']])}
''', kw=['NetworkPolicy', 'default deny', 'egress', 'metadata address', 'Falco', 'runtime detection', 'CNCF', 'T1610', 'T1611', 'T1613'])

K.lesson('setup', 'Setting it up: a local Kubernetes lab', f'''
{setup('Practise cluster defence on your own computer', [
    ['Cluster', 'Install Docker Desktop or Podman, then kind or minikube. Create a cluster with <code>kind create cluster</code>.'],
    ['Pod Security', 'Label a namespace: <code>kubectl label ns shop pod-security.kubernetes.io/enforce=restricted</code>, then try to start a root pod and read the error.'],
    ['Network policies', 'kind’s default network does not enforce policies, so install Calico or use minikube with <code>--cni=calico</code>.'],
    ['Image scanning', 'Install Trivy and run <code>trivy image nginx:latest</code>, then compare with a distroless image.'],
    ['Benchmarks', 'Run kube-bench as a job and read the FAIL lines.'],
    ['Runtime', 'Install Falco with its Helm chart and run <code>kubectl exec</code> into a pod to see the shell alert.']])}
{lab('In your local cluster, deploy a small web app that meets restricted, add a default deny policy plus one allow rule, scan its image with Trivy, and show a Falco alert when you open a shell in it.')}
''', kw=['setup', 'kind', 'minikube', 'Docker Desktop', 'Podman', 'kubectl label', 'Calico', 'Trivy', 'kube-bench', 'Falco', 'Helm', 'lab'])

K.lesson('teams', 'Red, Blue and Purple for clusters', f'''
{teams('With written permission, reviews cluster settings, RBAC and exposed services for paths from one pod to the whole cluster, without running harmful code.',
       'Enforces Pod Security, RBAC and network policies, scans and signs images, patches the cluster and watches Falco and audit logs.',
       'Runs agreed, harmless checks such as starting a shell in a test pod or creating a root pod in a test namespace, and confirms each control blocks or alerts.')}
{detect('Cluster warning signs', [
    ['Shell started in a production container', 'Falco', 'Find who ran it, isolate the pod if unknown'],
    ['New ClusterRoleBinding to cluster-admin', 'API audit log', 'Confirm with a change ticket, remove if unknown'],
    ['Pod refused by Pod Security', 'Admission events', 'Good, fix the pod spec, never relax the namespace'],
    ['Connection to a mining pool port', 'Falco, network logs', 'Kill the pod, find how it was deployed'],
    ['Dashboard or API reachable from the internet', 'Posture scan', 'Make it private, require authentication']])}
''', kw=['red team', 'blue team', 'purple team', 'Falco alerts', 'audit log'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows containers should not run as root. A student builds a hardened pod and a default deny policy in a local cluster. A professional runs secure clusters with admission control, signed images and runtime detection. An expert designs platform wide guard rails for many teams and clusters.')}
{ladder(
    '<p>Small images, no secrets in images, do not run as root.</p>',
    '<p>Pod Security levels, RBAC basics, network policies, image scanning.</p>',
    '<p>Signed images, admission policies, secret encryption, Falco, kube-bench, patching add ons.</p>',
    '<p>Platform guard rails for many clusters, policy as code (Kyverno or Gatekeeper), supply chain security.</p>')}
{grow('Explain the three Pod Security levels.', 'Harden a local cluster.', 'Design a secure platform for many teams.')}
''', kw=['beginner', 'expert', 'Kyverno', 'Gatekeeper'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: clusters run many apps together, so one weak pod or setting affects all. Tesla 2018, IngressNightmare 2025.',
    '<b>Images</b>: small bases, scan, pin by digest, sign, no secrets inside.',
    '<b>Pods</b>: privileged, baseline, restricted. Pod Security Admission since 1.25. Non-root, no escalation, drop ALL.',
    '<b>Access</b>: least privilege RBAC, careful with secrets, encrypt secrets at rest, private patched control plane.',
    '<b>Network and runtime</b>: default deny NetworkPolicy, block metadata, Falco alerts.',
    '<b>Check</b>: kube-bench, posture scans, purple exercises.'],
    'Cloud 2.1: mobile app defence.')}
{files('Two tasks: a restricted pod checker and a network policy evaluator.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does Kubernetes run?', ['Only databases', 'Containers across many machines', 'Email', 'Printers'], 1, 'Containers.', 'Grouped into pods on nodes.')
K.quiz('e', 'Should passwords be built into a container image?', ['Yes', 'No, anyone who can pull the image can read them', 'Only short ones', 'Only in test'], 1, 'Never.', 'Use a secret store.')
K.quiz('e', 'Which Pod Security level is the strictest?', ['privileged', 'baseline', 'restricted', 'open'], 2, 'Restricted.', 'Use it for normal apps.')
K.quiz('e', 'What happened at Tesla in 2018?', ['A fire', 'An open Kubernetes console was used for crypto mining', 'A phishing email', 'A lost laptop'], 1, 'No password.', 'Never expose dashboards.')
K.quiz('m', 'Why pin images by digest?', ['It is shorter', 'A digest cannot change, a tag like latest can', 'Digests are free', 'Required by law'], 1, 'Immutable reference.', 'You run exactly what you scanned.')
K.quiz('m', 'What does a default deny NetworkPolicy do?', ['Blocks the internet only', 'Blocks all pod traffic unless another policy allows it', 'Deletes pods', 'Encrypts traffic'], 1, 'Deny first.', 'Then allow only needed flows.')
K.quiz('m', 'Which setting stops a process gaining more rights than it started with?', ['readOnlyRootFilesystem', 'allowPrivilegeEscalation: false', 'hostNetwork: true', 'replicas: 3'], 1, 'No escalation.', 'Required by restricted.')
K.quiz('m', 'What does Falco do?', ['Builds images', 'Detects suspicious behaviour in running containers', 'Backs up etcd', 'Writes YAML'], 1, 'Runtime detection.', 'For example a shell in a container.')
K.quiz('m', 'Why set automountServiceAccountToken: false for most apps?', ['To save memory', 'Most apps never call the Kubernetes API, so the token is only a risk', 'It is faster', 'It enables logging'], 1, 'Remove unused power.', 'Least privilege.')
K.quiz('h', 'In which Kubernetes version did Pod Security Admission become stable and PodSecurityPolicy get removed?', ['1.18', '1.21', '1.25', '1.30'], 2, '1.25.', 'Released August 2022.')
K.quiz('h', 'Which RBAC grant is the most dangerous?', ['get pods', 'list pods', 'verb * on resource *', 'get configmaps'], 2, 'Full control.', 'Same as cluster-admin.')
K.quiz('h', 'Which ATT&CK technique is escaping from a container to the node?', ['T1610', 'T1611', 'T1613', 'T1566'], 1, 'Escape to host.', 'Blocked by baseline and restricted.')
K.quiz('x', 'What is kube-bench used for?', ['Load testing', 'Checking a cluster against the CIS Kubernetes Benchmark', 'Signing images', 'Mining'], 1, 'CIS checks.', 'Read FAIL lines first.')
K.quiz('x', 'Why did IngressNightmare (2025) matter so much?', ['It was a game', 'A critical flaw in a common add on, reachable in thousands of clusters', 'It deleted Kubernetes', 'It only affected laptops'], 1, 'Add ons need patching too.', 'Keep admission webhooks private.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'How many Pod Security Standards levels are there?', '3', 'Privileged, baseline, restricted.', ['Privileged.', 'Baseline and restricted.', eq('3')], check=3)
K.calc('e', 'An image has 2 critical, 5 high and 11 medium findings. How many findings in total?', '18', '2 + 5 + 11.', ['2 + 5 = 7.', '7 + 11.', eq('18')], check=18)
K.calc('e', 'A pod limit is 256 MiB. How many such pods fit in 2,048 MiB?', '8', '2048 / 256.', ['Divide.', '2048 / 256.', eq('8 pods')], check=8)
K.calc('m', 'Six flows are tried and three are on the allow list. How many are denied?', '3', '6 &minus; 3.', ['Tried 6.', 'Allowed 3.', eq('3 denied')], check=3)
K.calc('m', 'A namespace has 12 pods and 9 meet restricted. What percent meet it?', '75', '9 / 12 &times; 100.', ['9 / 12 = 0.75.', '&times; 100.', eq('75%')], check=75)
K.calc('m', 'CPU limit 500m means half a CPU. How many such pods can share 4 CPUs?', '8', '4 / 0.5.', ['500m = 0.5 CPU.', '4 / 0.5.', eq('8 pods')], check=8)
K.calc('h', 'IngressNightmare was rated 9.8. How far below the maximum of 10 is that?', '0.2', '10 &minus; 9.8.', ['Maximum 10.', 'Subtract.', eq('0.2')], check=0.2)
K.calc('h', 'With 5 services, how many one way pod to pod flows are possible between different services?', '20', '5 &times; 4.', ['Each of 5 can call 4 others.', '5 &times; 4.', eq('20 flows, which default deny cuts to the few you need')], check=20)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('restricted', 'e', 'A restricted pod checker',
         '<p>Write <code>fails(s)</code> where s is a dictionary with keys privileged, runAsNonRoot, allowPrivilegeEscalation (booleans) and drop (a list). Return the list of problems, in this order and with these exact words: <code>"privileged"</code>, <code>"root"</code>, <code>"escalation"</code>, <code>"capabilities"</code>.</p>',
         '''
def fails(s):
    # your code here
    pass
''', [('fails({"privileged": False, "runAsNonRoot": True, "allowPrivilegeEscalation": False, "drop": ["ALL"]})', []),
      ('fails({"privileged": True, "runAsNonRoot": False, "allowPrivilegeEscalation": True, "drop": []})', ['privileged', 'root', 'escalation', 'capabilities']),
      ('fails({"privileged": False, "runAsNonRoot": True, "allowPrivilegeEscalation": True, "drop": ["ALL"]})', ['escalation'])],
         '''
def fails(s):
    out = []
    if s["privileged"]: out.append("privileged")
    if not s["runAsNonRoot"]: out.append("root")
    if s["allowPrivilegeEscalation"]: out.append("escalation")
    if "ALL" not in s["drop"]: out.append("capabilities")
    return out
''', 'Four if statements in the given order.', '<p>This is the core of what Pod Security Admission does for restricted.</p>')
K.assign('netpolicy', 'm', 'A network policy evaluator',
         '<p>Write <code>decide(allowed, flows)</code>. allowed is a list of (source, destination) pairs. Return a list of <code>"allow"</code> or <code>"deny"</code> for each flow, as default deny would.</p>',
         '''
def decide(allowed, flows):
    # your code here
    pass
''', [('decide([("web", "api")], [("web", "api"), ("api", "web")])', ['allow', 'deny']), ('decide([], [("a", "b")])', ['deny']), ('decide([("a", "b"), ("b", "c")], [("b", "c")])', ['allow'])],
         '''
def decide(allowed, flows):
    ok = set(allowed)
    return ["allow" if f in ok else "deny" for f in flows]
''', 'Put the allowed pairs in a set, then check each flow.', '<p>Direction matters: web to api does not allow api to web.</p>')

K.must('Why', 'Clusters share nodes and networks, so one weak pod or setting spreads. Tesla 2018 open console, IngressNightmare 2025.')
K.must('Images', 'Small bases, scan with Trivy or Grype, pin by digest, sign with cosign, no secrets inside.')
K.must('Pod Security', 'Privileged, baseline, restricted. Enforce by namespace label (stable since 1.25). Non-root, no escalation, drop ALL, seccomp.')
K.must('Access', 'Least privilege RBAC, no wildcards, careful secret access, secrets encrypted at rest, private and patched control plane.')
K.must('Network and runtime', 'Default deny NetworkPolicy, block metadata, Falco alerts, kube-bench checks.')

T = K.topic(
    slug='eh-k8s', topic='eh-k8s', step=(1, 'Cloud and containers', 'eh-c1', 'Defending cloud accounts, containers and Kubernetes clusters.', 'Cloud, devices and crypto'),
    title='Container and Kubernetes defence: images, Pod Security, RBAC, network policies and runtime', short='Containers and Kubernetes', badge='1.2', minutes=85,
    lead='How defenders secure containers and clusters: trusted images, Pod Security Standards and admission, least privilege RBAC and secrets, default deny network policies, and runtime detection with Falco.',
    desc='containers, Kubernetes, Pod Security Standards, Pod Security Admission, restricted, RBAC, service accounts, secrets encryption, NetworkPolicy, default deny, Trivy, cosign, digest, Falco, kube-bench, CIS Kubernetes Benchmark, NSA CISA hardening guide, IngressNightmare, T1611',
    summary='Why clusters need defences, trusted images, Pod Security, RBAC and secrets, network policies and runtime detection, a local lab and team roles.',
    keywords=['Kubernetes', 'containers', 'Pod Security', 'RBAC', 'NetworkPolicy', 'Falco'],
    recap='<p>Build small signed images, enforce restricted, keep RBAC tight, start from default deny, encrypt secrets, keep the control plane private and patched, and watch runtime with Falco.</p>',
    added='2026-12-02')
