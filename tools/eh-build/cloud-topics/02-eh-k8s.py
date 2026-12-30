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
<h3>The street food market</h3>
<p>In the evening the square is full of stalls. Each stall brings everything with it that it needs, its gas bottle, its pans, its spices, even its own table. If it rains in one corner, then it is set up again in another corner within ten minutes. If one dish is popular, then a second stall with the same dish is put next to it. The organiser does not have to know anything about cooking. They only have to share out the places.</p>
<p>A container is such a stall. A program is packed together with everything that it needs, and then it runs everywhere in the same way. And Kubernetes is the organiser. It has a number of computers, called nodes, shares out the containers among them, replaces those that fail, and sets up further ones if there is a rush.</p>
<p>But if you think about it a little longer, then questions come up. All the stalls stand on the same square. What if one of them has a leaking gas bottle? Who may hang something on the power line? And who has the organiser&rsquo;s keys?</p>
{risk('A container that runs as root with host access can be used to take over the node beneath it, and an open dashboard or wide RBAC role can hand over the whole cluster.')}
{wwh('Container and Kubernetes defence means building small, trusted images, running pods with the least power possible, limiting who can do what in the cluster, separating network traffic, and watching what containers do at runtime.',
     'Clusters run many apps side by side, so one weak pod or setting can affect all of them.',
     'Scan and sign images, enforce Pod Security restricted, use least privilege RBAC, start from default deny network policies, encrypt secrets, keep the control plane private and patched, and run runtime detection.')}
<h3>An open office</h3>
<p>In 2018 researchers found that at Tesla the administration page of a Kubernetes cluster was open to the internet, without a password. Somebody else had found it before them and was calculating cryptocurrency on Tesla&rsquo;s cloud account. The organiser&rsquo;s office had been unlocked, with the keys on the table.</p>
<p>And in March 2025 serious flaws became known in a very widespread component that receives visitors from outside and leads them to the right stall. They were given 9.8 out of 10 points for severity. The component is called ingress-nginx, and thousands of installations could be reached from the internet.</p>
<p>The good news is that Kubernetes has strong protections built in. The less good news is that many of them are not switched on by themselves. This chapter goes through them one after the other: what is packed into the stall, what a stall may do, who may give orders to the organiser, and who may talk to whom.</p>
{viz('ehk8s')}
<h3>The doorman of the square</h3>
<p>In the animation a new container wants to start, and the doorman checks it against a list. How strict they are depends on the area. Begin with the old program and the middle level, <code>baseline</code>. It is let in. But look at the comments: it runs as root, it could get itself more rights, it has kept all its special permissions. Three rules broken, and the middle level does not mind.</p>
<p>Switch to <code>restricted</code>. Refused, for precisely these three reasons. Now somebody has to sit down and repair the settings. This is annoying for an afternoon.</p>
<p>And then the debug container with <code>privileged</code>. Everything is allowed here. This one may do what the computer underneath may do. If somebody takes it over, then they do not have one stall. They have the ground on which all the stalls are standing.</p>
''', kw=['containers', 'Kubernetes', 'nodes', 'Tesla 2018', 'IngressNightmare', 'CVE-2025-1974', 'NSA CISA hardening guide', 'cluster security'])

K.lesson('images', 'Building trusted images', f'''
<h3>The jar of jam from the cellar</h3>
<p>At a village fête jam is sold. One jar has a printed label with the contents, the date and a seal on the lid. The other one says &ldquo;Jam&rdquo;, in pencil. Both are probably good. But if somebody becomes ill, then with the first one you know within a minute who made it and which other jars belong to it. With the second you know nothing.</p>
<p>An image is the packed form of a container, the jar in the cellar. Everything that will later run is already in it. So one has to look before one opens it.</p>
{run('images')}
<h3>Four jars</h3>
<p>One is admitted. <code>web</code> has a long number behind the <code>@</code>, the digest. You know such fingerprints: if a single character in the jar changes, then the number is a different one. So with this number you always get precisely what was tested.</p>
<p><code>api:latest</code> is rejected. <code>latest</code> is only a pencil mark on the shelf, &ldquo;the newest jar&rdquo;. What is behind it today may be a different one tomorrow, without anybody telling you. One day your program starts anew at night, fetches &ldquo;the newest one&rdquo;, and it is a different program. Nobody did anything, and nevertheless nothing works any more, or worse, something works that should not.</p>
<p><code>tool</code> has three faults at once, no fixed number, no signature, one critical gap. And <code>worker</code> is packed quite correctly, with a fixed number, but three critical gaps are known in it. A clean label does not make bad jam good. One needs both.</p>
<h3>The smallest possible jar</h3>
<p>Many images contain a complete small operating system, with tools for downloading, editing and searching. Your program needs none of this. But somebody who has got in through a gap is delighted by it. It is as if you left a burglar a toolbox in the hall.</p>
<p>There are images in which there is practically nothing except the program itself. They are called distroless. There is not even a command line in them. They are smaller, start more quickly, and the scanner finds five gaps instead of a hundred and fifty, simply because there is less there. This is one of the rare cases in which the safer way is also the faster one.</p>
<p>And one rule without any exception: never pack a password into an image. It cannot be taken out again. Even if a later step deletes the file, it is still there in the layer underneath, and everybody who may fetch the jar can look at it.</p>
''', kw=['container images', 'distroless', 'base image', 'Trivy', 'Grype', 'image scanning', 'digest', 'latest tag', 'cosign', 'Sigstore', 'image signing', 'secrets in images'])

K.lesson('pods', 'Pod Security: running with the least power', f'''
<h3>The babysitter</h3>
<p>You are going out for the evening and somebody is looking after the children. What do they get? The key to the front door, the telephone number, permission to go to the refrigerator. They do not get the key to the safe or the PIN of your card, and not because you think that they are thieves. They do not need them for the evening. If they lose the key ring on the way home, then it is a small matter.</p>
<p>A pod, which is one or several containers that belong together, should be treated in the same way. What does it need for this one task?</p>
{run('podcheck')}
<h3>Three guests</h3>
<p><code>web</code> meets the strictest level. <code>legacy</code> fails at three points, and all three are the usual ones: it is running as root, it may get more rights, it has kept special permissions. In most cases nobody decided this. It is simply what happens if one writes nothing.</p>
<p><code>debug</code> additionally has two things that should wake you up at once. <code>privileged</code> means that the wall between the stall and the ground has been removed. And <code>hostPath</code> means that a folder of the computer underneath has been passed into the container. Somebody needed this for looking for a fault, on an evening in the spring, and then forgot about it.</p>
<h3>Reading the good example</h3>
{show('A pod that meets the restricted standard', PODSPEC, {4: 'The namespace label is what turns enforcement on.', 6: 'Most apps never need to talk to the Kubernetes API, so do not give them a token.', 8: 'Refuse to start if the image would run as root.', 13: 'Pinned by digest, so the image cannot change silently.', 15: 'A process cannot gain more rights than it started with.', 16: 'Nothing can be written inside the container except mounted volumes.', 18: 'Drop every Linux capability, add back only what is truly needed.'}, 'yaml')}
<p>Go through the lines like the instructions for the babysitter. Line 6: no pass for the organiser&rsquo;s office. Most programs never have to talk to Kubernetes itself, but they are given a pass all the same if one does not say no. Line 8: do not start if it wants to run as root. Line 13 is the fixed number of the jar. Line 15: nobody may give themselves more rights than they came with. Line 16: the container cannot write to itself, so nothing can be hidden in it either. And line 18 takes away all of the special permissions, and one gives back only what is really missing.</p>
<p>It is about ten lines more. One writes them once, puts them into a template, and from then on everybody has them.</p>
<h3>Do not switch over on a Monday morning</h3>
<p>If you set a whole area to <code>restricted</code> straight away, then half of it will not start any more, and you have made enemies. Kubernetes has two gentle levels for this, <code>warn</code> and <code>audit</code>. With these everything still starts, but it is written down what would have been refused. After two weeks you have a list. Work through it, and then switch over. On this day nothing happens, and that is precisely how it should be.</p>
''', kw=['Pod Security Standards', 'privileged', 'baseline', 'restricted', 'Pod Security Admission', 'runAsNonRoot', 'allowPrivilegeEscalation', 'capabilities', 'seccomp', 'readOnlyRootFilesystem', 'automountServiceAccountToken', 'PodSecurityPolicy removed'])

K.lesson('access', 'RBAC, secrets and the control plane', f'''
<h3>The keys in the zoo</h3>
<p>In a zoo there are many keepers. The one who looks after the penguins has the keys for the penguins. They cannot get to the lions. This is not a question of honour. If one day somebody steals their jacket, then one is glad that there were only penguins in it.</p>
<p>In Kubernetes this is called RBAC. Three things belong to it. A role says what may be done, for example, &ldquo;look at the penguins&rdquo;. A binding says who has this role. And a service account is an identity for a program, since programs also need a jacket.</p>
{run('rbac')}
<h3>Four bindings</h3>
<p>Alice may look at things, good. The build job may do everything with deployments. &ldquo;Every verb&rdquo;, that includes deleting. Perhaps creating and changing would be enough.</p>
<p>The third line is the one at which you should stop. The account called <code>default</code> may read secrets. In every area there is an account with this name, and every program that does not say anything else gets it. So this right was not given to one program. It was given to all of them, also to those which will only be written next year. It is as if one had put the lions&rsquo; key into every jacket that hangs in the changing room.</p>
<p>And <code>old-job</code> has full control. A job that has probably not been running for a long time, with the master key of the whole zoo.</p>
<h3>Reading is not harmless</h3>
<p>People often think that reading is the small right and changing is the big one. With secrets it is the other way round. If somebody may read secrets, then they have the password of the database. After that they do not need Kubernetes any more.</p>
<p>Something else surprises many: in the standard setting the secrets are not encrypted in the cluster&rsquo;s database. They are only written in a different alphabet, which every computer can turn back. So one switches on the encryption, or keeps the secrets in a separate safe such as Vault, and Kubernetes only fetches them for the moment in which they are needed.</p>
{steps('Checking a cluster with the CIS benchmark', ['Run kube-bench as a job on a test cluster you own.',
       'Read the FAIL lines first, then WARN.',
       'Fix control plane settings, such as anonymous auth and audit logging.',
       'Fix node settings, such as kubelet authentication.',
       'Run it again and keep the report as evidence.'])}
<h3>The office itself</h3>
<p>The place that gives all the orders is called the control plane. It does not belong on the internet. This was the mistake in the story at the beginning. It is put in a private network, one only gets to it with a second factor, and everything that is ordered there is written down. The checklist in the box is worked through by a program within a few minutes, and the first time it finds something in almost every cluster.</p>
''', kw=['RBAC', 'roles', 'role bindings', 'service accounts', 'cluster-admin', 'secrets', 'encryption at rest', 'Vault', 'API server', 'etcd', 'audit logging', 'kube-bench', 'CIS Kubernetes Benchmark', 'patching add ons'])

K.lesson('network', 'Network policies and runtime detection', f'''
<h3>Aquariums side by side</h3>
<p>In a pet shop there are thirty aquariums. If all of them were connected by one pipe, then it would be easy to look after them, one filter, one heater. And a single sick fish would be enough to lose all thirty.</p>
<p>In a fresh cluster all of the tanks are connected. Each container can talk to every other one, across all areas. Hardly anybody knows this at the beginning, since everything works.</p>
{show('A default deny policy for one namespace', DENY, {6: 'An empty selector means every pod in the namespace.', 7: 'Blocks both incoming and outgoing traffic unless another policy allows it.'}, 'yaml')}
<h3>An empty bracket that closes everything</h3>
<p>The policy in the box is only a few lines long. Line 6 selects the pods for which it applies, and the bracket is empty. In this language empty means all. Line 7 names both directions, in and out. And since no exception follows, everything is forbidden.</p>
<p>After this one switches on what is needed, one pipe after the other. Does the shop have to talk to the database? No, only the interface in between has to. So there is one pipe from the shop to the interface and one from there to the database.</p>
{run('netpol')}
<h3>Six connections</h3>
<p>Three are allowed, the way from the outside through the shop and the interface to the database. Three are not. Read what is forbidden as a story. Somebody has taken over the shop. They want to go straight to the database, no. They want to send something from the database to the internet, no. They want to ask the cloud for the keys of the machine, no. You know this last attempt from the previous chapter.</p>
<p>They are sitting in one aquarium. It is still bad for the fish in there. The other twenty-nine have not noticed anything.</p>
<p>One warning. Not every network in Kubernetes obeys these rules. If the network plugin does not support them, then the policy is accepted and nothing happens, without any message. So test it. Try to reach something that should be forbidden.</p>
{run('runtime')}
<h3>Somebody taps on the glass</h3>
<p>In the last program somebody is watching what the containers are doing. A web server starts a web server program, normal. Then it starts a command line. ALERT. In a finished container nobody types anything. If a command line opens all the same, then either a colleague is looking for a fault, or it is somebody else, and in both cases one would like to know.</p>
<p>The second alert is a write access to the file with the user accounts. The third is a connection to an address where cryptocurrency is calculated. And the last line, a file in the folder for temporary things, is quiet. A well-known tool for this is Falco. It does not look at what is in the jar. It watches what the jar does.</p>
{attck([['T1610', 'Deploy container', 'RBAC limits on creating pods, admission checks'],
        ['T1611', 'Escape to host', 'Pod Security restricted, no privileged or hostPath'],
        ['T1613', 'Container and resource discovery', 'Disable unneeded service account tokens, audit logs']])}
''', kw=['NetworkPolicy', 'default deny', 'egress', 'metadata address', 'Falco', 'runtime detection', 'CNCF', 'T1610', 'T1611', 'T1613'])

K.lesson('setup', 'Setting it up: a local Kubernetes lab', f'''
<h3>A cluster on the kitchen table</h3>
{setup('Practise cluster defence on your own computer', [
    ['Cluster', 'Install Docker Desktop or Podman, then kind or minikube. Create a cluster with <code>kind create cluster</code>.'],
    ['Pod Security', 'Label a namespace: <code>kubectl label ns shop pod-security.kubernetes.io/enforce=restricted</code>, then try to start a root pod and read the error.'],
    ['Network policies', 'kind’s default network does not enforce policies, so install Calico or use minikube with <code>--cni=calico</code>.'],
    ['Image scanning', 'Install Trivy and run <code>trivy image nginx:latest</code>, then compare with a distroless image.'],
    ['Benchmarks', 'Run kube-bench as a job and read the FAIL lines.'],
    ['Runtime', 'Install Falco with its Helm chart and run <code>kubectl exec</code> into a pod to see the shell alert.']])}
<p>All of this runs on one ordinary laptop. Pay attention to the third point, which contains precisely the trap from the last lesson: the small standard network of <code>kind</code> accepts policies and ignores them. Whoever does not know this practises for an hour and believes that they have protected something.</p>
{lab('In your local cluster, deploy a small web app that meets restricted, add a default deny policy plus one allow rule, scan its image with Trivy, and show a Falco alert when you open a shell in it.')}
<h3>The error message as a teacher</h3>
<p>Read the message that comes when your root container is refused. It names every single rule that has been broken, with the name of the setting. Correct one after the other and try again each time. After four rounds it starts, and you know by heart what is in the good example, without having learned it.</p>
''', kw=['setup', 'kind', 'minikube', 'Docker Desktop', 'Podman', 'kubectl label', 'Calico', 'Trivy', 'kube-bench', 'Falco', 'Helm', 'lab'])

K.lesson('teams', 'Red, Blue and Purple for clusters', f'''
<h3>One command in the wrong stall</h3>
{teams('With written permission, reviews cluster settings, RBAC and exposed services for paths from one pod to the whole cluster, without running harmful code.',
       'Enforces Pod Security, RBAC and network policies, scans and signs images, patches the cluster and watches Falco and audit logs.',
       'Runs agreed, harmless checks such as starting a shell in a test pod or creating a root pod in a test namespace, and confirms each control blocks or alerts.')}
<p>For one exercise Purple opens a command line in a test container on a Tuesday at eleven and types <code>whoami</code>. A single harmless word. Then they look at their watches.</p>
<p>The alert came after two seconds. It landed in a channel with 340 other messages from the same morning. All of them were from the same job, which starts a small script every night and sets off the same rule. So the real one was number 341. Nobody had seen it.</p>
<p>They did not write any new rule on this day. They changed the job, so that it no longer needs a command line. The next day there were three messages in the channel, and somebody read all of them.</p>
{detect('Cluster warning signs', [
    ['Shell started in a production container', 'Falco', 'Find who ran it, isolate the pod if unknown'],
    ['New ClusterRoleBinding to cluster-admin', 'API audit log', 'Confirm with a change ticket, remove if unknown'],
    ['Pod refused by Pod Security', 'Admission events', 'Good, fix the pod spec, never relax the namespace'],
    ['Connection to a mining pool port', 'Falco, network logs', 'Kill the pod, find how it was deployed'],
    ['Dashboard or API reachable from the internet', 'Posture scan', 'Make it private, require authentication']])}
''', kw=['red team', 'blue team', 'purple team', 'Falco alerts', 'audit log'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Small images, no secrets in images, do not run as root.</p>',
    '<p>Pod Security levels, RBAC basics, network policies, image scanning.</p>',
    '<p>Signed images, admission policies, secret encryption, Falco, kube-bench, patching add ons.</p>',
    '<p>Platform guard rails for many clusters, policy as code (Kyverno or Gatekeeper), supply chain security.</p>')}
{grow('Explain the three Pod Security levels.', 'Harden a local cluster.', 'Design a secure platform for many teams.')}
<h3>How far does one stolen stall get</h3>
<p>A cluster has 120 pods. Without any network rules somebody who has taken over one of them can knock at the other 119. With a default ban and only the pipes that are needed there are, let us say, two on average.</p>
{f"Without rules: {120*119:,} possible connections. With rules: {120*2} connections. That is {120*2/(120*119)*100:.1f} percent"}
<p>For somebody who is defending, this has a second advantage which is at least as valuable. If only 240 connections are possible at all, then every attempt outside of these is an event. Without rules there are 14,280 normal paths, and one wrong one does not stand out. The rules do not only close doors. They also make the house quiet enough for one to hear somebody knocking.</p>
<h3>A second example: the night market in George Town</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In George Town on the island of Penang the stalls open at six in the evening. Lim Siew Ling is in charge of a market with 44 places. In her office, which is actually a converted garage, there is a plan with coloured pins.</p>
<p>In the first year everybody brought what they wanted. One had wired a cable to the street lamp himself. When it rained, it was not only his stall that was dark, but the whole row and two traffic lights. &ldquo;He had only wanted to have it a little brighter,&rdquo; says Siew Ling. Since then nobody goes to the lamp themselves. Each place has a socket with a small fuse of its own. If somebody plugs in too much, then it gets dark at their place and nowhere else.</p>
<p>New stalls must show a card, which she calls the jam label: who cooks, where the meat comes from, when somebody last had a look at the gas bottle. On one evening someone came with a bottle without a sticker. &ldquo;It&rsquo;s the latest one,&rdquo; he said. &ldquo;The latest what?&rdquo; asked Siew Ling. He did not know. He was allowed to set up on the next day, with a sticker.</p>
<p>At first the doors to the storage rooms at the back had one common key, and everybody had it. Then on a Sunday 30 kilos of prawns were gone, and there were 44 people who could have done it. Now each has a key to their own compartment. The cleaner has one for the water and one for the bins. She had asked for this herself. &ldquo;If something is missing, then at least nobody looks at me.&rdquo;</p>
<p>The best rule, though, came from a fire. In the third year a pan burst into flames, nothing serious, but the cloths of the neighbouring stalls were hanging on the same line. Three were burnt within a minute. Since then there has been a gap of one arm&rsquo;s length between each two. The dealers grumbled, it cost her four places. In the fifth year there was another pan. One stall was black. To the left and right they went on cooking.</p>
<p>In the evening Siew Ling walks along the rows with a cup of tea. She does not look at the cards, they were in order at six. She looks at what people do. Somebody who sells juice and is standing with a screwdriver at the fuse box is something that is not on any card.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The container is a wall, so what is inside cannot get out.&rdquo; It is more like a tent wall. It keeps apart what behaves itself. All the containers on one computer share the same core of the operating system, and if one gives a container special rights, then one is opening the zip oneself. This is why there are five layers in this chapter and not one: what is packed in, what it may do, who gives orders, who talks to whom, and somebody who walks along the rows in the evening.</p>
''', kw=['beginner', 'expert', 'Kyverno', 'Gatekeeper'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go to a market, a fair or a flea market and look at it with new eyes. Who shares out the places? What does each stall bring along itself, and what do they all share? What would happen if one of them caught fire? How far are they from each other?</p>
<p>If you have Docker on your computer, then look at which images are lying there, with <code>docker images</code>. How many of them say <code>latest</code>? How old is the oldest? Choose one and scan it with Trivy. The number that comes out will make you want to use a smaller jar.</p>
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
