# Ship and operate 5.1: containers and Kubernetes for customer installs. Checked against the Docker docs (build cache,
# multi-stage builds, Docker Hub pull limits page, read December 2026: 100 pulls per 6 hours for unauthenticated users
# and 200 for signed in Personal users), the Docker blog on rate limiting (November 2020), the Kubernetes docs
# (Deployments and rolling updates, probes, pod lifecycle and the crash loop back off capped at five minutes, Secrets),
# the Helm docs (values files and helm upgrade --install), the kind quick start, and The Pragmatic Engineer, "Real world
# engineering challenges 10" on Reddit's Pi Day outage (14 March 2023, a Kubernetes 1.23 to 1.24 upgrade, 314 minutes).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, setup, tmpl, stack

chapter('fd-containers')
K = Kit()

K.code('layercache', r'''
# How the Docker build cache decides: once one layer changes, every layer after it is rebuilt
NAIVE = [
    ("FROM python:3.12", "base", 1000),
    ("WORKDIR /app", None, 0),
    ("COPY . .", "code deps", 5),
    ("RUN pip install -r requirements.txt", None, 150),
    ('CMD ["python", "app.py"]', None, 0),
]
SMART = [
    ("FROM python:3.12-slim", "base", 130),
    ("WORKDIR /app", None, 0),
    ("COPY requirements.txt .", "deps", 1),
    ("RUN pip install -r requirements.txt", None, 150),
    ("COPY app/ ./app", "code", 5),
    ("USER 10001", None, 0),
    ('CMD ["python", "-m", "app"]', None, 0),
]

def build(layers, changed):
    dirty, rebuilt_mb = False, 0
    for line, watch, mb in layers:
        if watch and changed in watch.split():
            dirty = True
        if dirty:
            rebuilt_mb += mb
        print(f"  {'REBUILT' if dirty else 'cached ':7s} {mb:5d} MB  {line}")
    return rebuilt_mb

for name, layers in (("Naive Dockerfile", NAIVE), ("Deps first Dockerfile", SMART)):
    print(name, "after a one line code change:")
    print("  rebuilt", build(layers, "code"), "MB")
''')

K.code('valuescheck', r'''
# A Helm values linter: merge the chart defaults with each customer's file, then check the result
DEFAULTS = {
    "image": "registry.example.com/fde/app:1.4.1",
    "replicas": 1,
    "resources": {},
    "env": {"LOG_LEVEL": "info"},
}
CUSTOMERS = {
    "acme-bank": {
        "image": "registry.acme.example/mirror/fde/app@sha256:3f1c",
        "replicas": 3,
        "resources": {"requests": {"cpu": "500m", "memory": "512Mi"}, "limits": {"memory": "1Gi"}},
    },
    "city-hospital": {
        "replicas": 2,
        "env": {"LOG_LEVEL": "debug", "DB_PASSWORD": "hunter2"},
    },
}

def merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merge(out[key], value)
        else:
            out[key] = value
    return out

def lint(values):
    problems = []
    if "@sha256:" not in values["image"]:
        problems.append("image is a tag, pin it to a digest")
    if values["replicas"] < 2:
        problems.append("one replica means downtime on every upgrade")
    if "requests" not in values["resources"] or "limits" not in values["resources"]:
        problems.append("set resource requests and limits")
    for key, value in values["env"].items():
        if "PASSWORD" in key and value:
            problems.append(f"{key} is plain text, use a Secret reference")
    return problems

for customer, extra in CUSTOMERS.items():
    found = lint(merge(DEFAULTS, extra))
    print(customer, "OK" if not found else f"{len(found)} problems")
    for problem in found:
        print("  -", problem)
''')

K.code('backoff', r'''
# A pod in CrashLoopBackOff: the kubelet waits 10 s, then doubles the wait each time, up to five minutes
def restart_delays(crashes, first=10, cap=300):
    delays, wait = [], first
    for _ in range(crashes):
        delays.append(wait)
        wait = min(wait * 2, cap)
    return delays

delays = restart_delays(8)
clock = 0
for n, wait in enumerate(delays, start=1):
    clock += wait
    print(f"crash {n}: wait {wait:3d} s, next start at {clock // 60} min {clock % 60:02d} s")
print("A crash loop does not fix itself. Read the logs of the last run: kubectl logs POD --previous")
''')

VALUES_TS = '''// Merge chart defaults with one customer's values, the way helm -f does, and print what will really run
type Values = { [key: string]: unknown };

const defaults: Values = {
  image: "registry.example.com/fde/app:1.4.1",
  replicas: 1,
  resources: { requests: { cpu: "250m", memory: "256Mi" } },
  ingress: { enabled: false, host: "" },
};

const acme: Values = {
  replicas: 3,
  resources: { limits: { memory: "1Gi" } },
  ingress: { enabled: true, host: "fde.acme.example" },
};

function isObj(v: unknown): v is Values {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

function merge(base: Values, extra: Values): Values {
  const out: Values = { ...base };
  for (const [k, v] of Object.entries(extra)) {
    out[k] = isObj(v) && isObj(out[k]) ? merge(out[k] as Values, v) : v;
  }
  return out;
}

const result = merge(defaults, acme);
console.log(JSON.stringify(result, null, 2));
console.log("still a tag, not a digest:", !String(result.image).includes("@sha256:"));'''

DOCKERFILE = '''# syntax=docker/dockerfile:1
# Stage 1: build the wheels with compilers that never reach the customer
FROM python:3.12-slim AS build
WORKDIR /src
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

# Stage 2: the small image that ships
FROM python:3.12-slim
WORKDIR /app
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels
COPY app/ ./app
RUN useradd --uid 10001 --no-create-home appuser
USER 10001
EXPOSE 8080
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://localhost:8080/healthz')"
CMD ["python", "-m", "app"]'''

COMPOSE = '''# compose.yaml: the whole stack on one customer VM
name: fde-assistant
services:
  app:
    image: registry.acme.example/mirror/fde/app:1.4.1
    restart: unless-stopped
    ports:
      - "8080:8080"
    env_file: .env
    environment:
      DB_URL: postgresql://app@db:5432/app
    depends_on:
      db:
        condition: service_healthy
    read_only: true
    user: "10001"
  db:
    image: registry.acme.example/mirror/library/postgres:16
    restart: unless-stopped
    environment:
      POSTGRES_USER: app
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    secrets:
      - db_password
    volumes:
      - dbdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U app"]
      interval: 10s
      retries: 5
volumes:
  dbdata: {}
secrets:
  db_password:
    file: ./secrets/db_password.txt'''

K8S = '''apiVersion: apps/v1
kind: Deployment
metadata:
  name: fde-app
  labels: {app: fde-app}
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate: {maxSurge: 1, maxUnavailable: 0}
  selector:
    matchLabels: {app: fde-app}
  template:
    metadata:
      labels: {app: fde-app}
    spec:
      securityContext: {runAsNonRoot: true}
      containers:
        - name: app
          image: registry.acme.example/mirror/fde/app:1.4.1
          ports: [{containerPort: 8080}]
          envFrom:
            - configMapRef: {name: fde-config}
            - secretRef: {name: fde-secrets}
          resources:
            requests: {cpu: 250m, memory: 256Mi}
            limits: {memory: 512Mi}
          readinessProbe:
            httpGet: {path: /ready, port: 8080}
            periodSeconds: 5
          livenessProbe:
            httpGet: {path: /healthz, port: 8080}
            initialDelaySeconds: 10
            periodSeconds: 10
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
---
apiVersion: v1
kind: Service
metadata:
  name: fde-app
spec:
  selector: {app: fde-app}
  ports: [{port: 80, targetPort: 8080}]
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: fde-config
data:
  LOG_LEVEL: info
  MODEL_URL: http://model-gateway.ai.svc:8000
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: fde-app
spec:
  ingressClassName: nginx
  rules:
    - host: fde.acme.example
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service: {name: fde-app, port: {number: 80}}'''

VALUES = '''# values-acme.yaml: only what differs for this customer
image:
  repository: registry.acme.example/mirror/fde/app
  tag: "1.4.1"
  digest: "sha256:REPLACE_WITH_THE_DIGEST_FROM_YOUR_BUILD"
imagePullSecrets:
  - name: acme-registry
replicaCount: 3
resources:
  requests: {cpu: 500m, memory: 512Mi}
  limits: {memory: 1Gi}
ingress:
  enabled: true
  className: nginx
  host: fde.acme.example
  tlsSecret: fde-acme-tls
existingSecret: fde-secrets
proxy:
  https: http://proxy.acme.example:3128
  noProxy: ".svc,.cluster.local,10.0.0.0/8"
podSecurityContext:
  runAsUser: 10001
  runAsNonRoot: true'''

HELM_SH = '''# render first, read it, then install. Nothing here reaches the cluster until the last two commands
helm lint ./chart -f values-acme.yaml
helm template fde ./chart -f values-acme.yaml -n fde > rendered.yaml
kubectl apply --dry-run=server -f rendered.yaml
helm upgrade --install fde ./chart -f values-acme.yaml -n fde --create-namespace --atomic --timeout 10m
kubectl -n fde rollout status deployment/fde-app
# if the release is wrong: list the revisions and go back one
helm -n fde history fde
helm -n fde rollback fde 1'''

DEBUG_SH = '''$ kubectl -n fde get pods
NAME                       READY   STATUS             RESTARTS      AGE
fde-app-7d9c6b5f4-2xkqp    0/1     CrashLoopBackOff   5 (40s ago)   4m
fde-app-6b8f7c9d1-9wq4z    1/1     Running            0             2d

$ kubectl -n fde describe pod fde-app-7d9c6b5f4-2xkqp | tail -4
  Warning  BackOff  30s (x20 over 4m)  kubelet  Back-off restarting failed container app

$ kubectl -n fde logs fde-app-7d9c6b5f4-2xkqp --previous | tail -2
KeyError: 'DB_URL'
$ kubectl -n fde get events --sort-by=.lastTimestamp | tail -5
$ kubectl -n fde rollout undo deployment/fde-app'''

K.code('hpascale', r'''
# The HPA rule: desired = ceil(current * metric / target), skipped when the ratio is within 10 percent of 1
import math

def desired(current, metric, target, lo, hi, tolerance=0.1):
    ratio = metric / target
    if abs(ratio - 1) <= tolerance:
        return current
    return max(lo, min(hi, math.ceil(current * ratio)))

print("A web API scaled on CPU, target 60 percent")
for cpu in (30, 58, 90, 150):
    print(f"  CPU {cpu:3d}% on 4 pods -> {desired(4, cpu, 60, 2, 10)} pods")

print("An LLM service on 2 GPU pods: CPU stays low while the GPU is full")
low = desired(2, 20, 60, 1, 6)
print(f"  CPU 20% -> HPA on CPU goes from 2 pods to {low}, so it scales DOWN during the rush")
waiting = 48
print(f"  {waiting} requests waiting, target 8 per pod -> {desired(2, waiting / 2, 8, 1, 6)} pods")
load_minutes, gpu_nodes_free = 4, 2
print(f"  each new pod loads the model for {load_minutes} min and needs a free GPU node, {gpu_nodes_free} are free")
print("  so set minReplicas for the busy hour, and scale on queue depth, not CPU")
''')

K.code('quotafit', r'''
# Will my install fit the namespace quota the platform team gave me? Count the rollout surge too
QUOTA = {"cpu": 4.0, "memory_gi": 8.0, "pods": 10, "gpu": 1}
PLAN = [
    # name, replicas, cpu each, memory Gi each, gpu each, surge pods during an upgrade
    ("web", 3, 0.5, 0.5, 0, 1),
    ("worker", 2, 0.5, 1.0, 0, 1),
    ("model", 1, 1.0, 4.0, 1, 0),
]

def need(plan, with_surge):
    total = {"cpu": 0.0, "memory_gi": 0.0, "pods": 0, "gpu": 0}
    for name, n, cpu, mem, gpu, surge in plan:
        count = n + (surge if with_surge else 0)
        total["cpu"] += count * cpu
        total["memory_gi"] += count * mem
        total["pods"] += count
        total["gpu"] += count * gpu
    return total

for label, surge in (("steady state", False), ("during a rolling upgrade", True)):
    total = need(PLAN, surge)
    over = [k for k in QUOTA if total[k] > QUOTA[k]]
    print(f"{label}: " + ", ".join(f"{k} {total[k]:g}/{QUOTA[k]:g}" for k in QUOTA))
    print("  fits" if not over else f"  over quota on {', '.join(over)}: the new pods stay Pending")
''')

LOCKED_SH = '''# What may I do in the namespace I was given? Ask before you plan the install
$ kubectl auth can-i --list -n fde | head -4   # columns trimmed
Resources                                       Verbs
deployments.apps                                [get list watch create update patch delete]
services                                        [get list watch create update patch delete]
secrets                                         [get list watch create update patch delete]
$ kubectl auth can-i create customresourcedefinitions
no
$ kubectl -n fde describe resourcequota
Resource          Used   Hard
--------          ----   ----
limits.memory     0      16Gi
pods              0      10
requests.cpu      0      4
requests.nvidia.com/gpu  0  1
$ kubectl -n fde get limitrange -o yaml | grep -A3 default:'''

OPENSHIFT_DF = '''# OpenShift starts the container as a random user ID that belongs to group 0 (root group)
FROM python:3.12-slim
WORKDIR /app
COPY app/ ./app
# Give group 0 the same rights as the owner, so any user ID in group 0 can write here
RUN mkdir -p /app/cache && chgrp -R 0 /app && chmod -R g=u /app
# A numeric user for plain Kubernetes. OpenShift replaces it with a user from the project range
USER 10001
ENV HOME=/app
CMD ["python", "-m", "app"]'''

GPU_YAML = '''apiVersion: apps/v1
kind: Deployment
metadata:
  name: fde-model
spec:
  replicas: 1
  selector:
    matchLabels: {app: fde-model}
  template:
    metadata:
      labels: {app: fde-model}
    spec:
      nodeSelector:
        accelerator: nvidia-l4
      tolerations:
        - key: nvidia.com/gpu
          operator: Exists
          effect: NoSchedule
      containers:
        - name: model
          image: registry.acme.example/mirror/fde/model-server:2.0.0
          resources:
            requests: {cpu: "2", memory: 24Gi}
            limits: {memory: 24Gi, nvidia.com/gpu: 1}
          startupProbe:
            httpGet: {path: /ready, port: 8000}
            periodSeconds: 10
            failureThreshold: 60'''

HPA_YAML = '''apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: fde-app
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: fde-app
  minReplicas: 3
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target: {type: Utilization, averageUtilization: 60}
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300'''

EXTSECRET = '''# The platform team runs the External Secrets Operator. You only write this, the password never enters git
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: fde-secrets
  namespace: fde
spec:
  refreshInterval: 1h
  secretStoreRef:
    kind: ClusterSecretStore
    name: acme-vault
  target:
    name: fde-secrets
  data:
    - secretKey: DB_PASSWORD
      remoteRef:
        key: apps/fde/db
        property: password'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Installing into someone else\u2019s world, and your toolkit', f'''
<h3>The lunch box</h3>
<p>A child goes on a school trip. You could say: &ldquo;There will surely be something to eat there.&rdquo; Then there is only fish, and the child does not eat fish. Or you pack a box. In it is the sandwich, the apple cut up as it should be, and a small spoon because of the yoghurt. No matter where the bus stops, lunch is lunch.</p>
<p>&ldquo;But it works on my computer&rdquo; is the sentence of somebody who relied on there being something to eat there.</p>
{wwh('A container image packs an app with its runtime and libraries. Docker Compose runs a few containers on one machine. Kubernetes runs many containers across many machines and keeps them at the count you asked for. Helm packages Kubernetes files with settings you change per customer.',
     'Customers run your software on their own VMs and clusters, behind their own registries and security rules. An install that works only on your laptop fails on day one.',
     'Build a small, non root image, pin it, mirror it to the customer\u2019s registry, install with Compose on a single VM or a Helm chart on a cluster, and learn to read events and logs when a pod will not start.')}
<p>A container is the box. In it is your program, the right version of the language and every single library. The customer&rsquo;s machine only has to be able to open boxes.</p>
{note('Honest weighting: none of the twelve FDE job posts studied for this course names Docker or Kubernetes. They are install skills you will need at many customers, not the core of the role, so this chapter teaches the install and debug parts and links to the full container chapters for the basics.', 'tip')}
{table(['Customer setup', 'What you ship', 'How it runs'], [
    ['One VM, small team', 'Images plus a compose.yaml', 'docker compose up on that VM'],
    ['Their own Kubernetes cluster', 'Images plus a Helm chart and a values file', 'helm upgrade --install into a namespace they give you'],
    ['Managed Kubernetes in their cloud (EKS, AKS, GKE)', 'The same chart, with cloud specific values', 'The same Helm commands, see the cloud chapter'],
    ['OpenShift', 'The same chart, made to run as any user ID', 'OpenShift assigns a random user ID by default, so never rely on a fixed UID'],
    ['No internet at all', 'An offline bundle of images and charts', 'See the on-prem and air-gapped chapter']])}
<h3>Which of the five are you standing in front of</h3>
<p>Before you pack, ask where the box will be opened. The table shows five answers, and they are quite different in terms of work. One single machine is an afternoon. A cluster of the customer&rsquo;s own is a week, most of it spent waiting for permissions. A site without a network is a chapter of its own, the one after next.</p>
<p>Many beginners prepare for the most complicated case because it looks more professional. Then a friendly man is sitting there with one computer under his desk, and you have 40 files with you. The simplest one that is enough is the best one.</p>
{see('mlops', 'mlops-docker', 'Docker and CI/CD for models', 'Dockerfiles, builds and a CI pipeline from the start, if containers are new to you.')}
{see('linux', 'containers-inside', 'What a container really is', 'Namespaces, cgroups and layered file systems, the Linux parts under every container.')}
{note('Before you go to a customer, set up the same tools on your own laptop and practise. You need Docker to build and run images, kubectl to talk to any Kubernetes cluster, kind to run a small practice cluster inside Docker, and Helm to install charts. All four are free. The commands below are the official ones from each project\u2019s install page. At the customer you may get a locked down laptop or a jump host instead, so learn which of these you can run without admin rights.', 'tip')}
{setup('Docker', [
    ['Windows or macOS', 'Install Docker Desktop from <code>docs.docker.com/get-docker</code>. Large companies may need a paid Docker Desktop subscription, so check the customer\u2019s licence first. Podman Desktop and Rancher Desktop are free alternatives.'],
    ['Linux (Ubuntu or Debian)', 'Follow <code>docs.docker.com/engine/install/ubuntu</code> to add Docker\u2019s apt repository, then <code>sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin</code>.'],
    ['Run without sudo', '<code>sudo usermod -aG docker $USER</code>, then log out and back in.'],
    ['Check it', '<code>docker run --rm hello-world</code> prints Hello from Docker. <code>docker compose version</code> shows the Compose plugin.']])}
{setup('kubectl, kind and Helm', [
    ['macOS', '<code>brew install kubectl kind helm</code>'],
    ['Windows', '<code>winget install -e --id Kubernetes.kubectl</code>, <code>winget install -e --id Kubernetes.kind</code> and <code>winget install -e --id Helm.Helm</code>'],
    ['Linux', 'kubectl: download the binary as shown at <code>kubernetes.io/docs/tasks/tools</code>. kind: the release binary from <code>kind.sigs.k8s.io</code>. Helm: the install script or package listed at <code>helm.sh/docs/intro/install</code>.'],
    ['Make a practice cluster', '<code>kind create cluster --name fde</code>, then <code>kubectl cluster-info --context kind-fde</code>.'],
    ['Check it', '<code>kubectl get nodes</code> shows one node Ready. <code>helm version</code> prints the Helm version.'],
    ['Clean up', '<code>kind delete cluster --name fde</code> removes the whole practice cluster.']])}
<h3>Practise with the door closed</h3>
<p>Install these four tools at home, and not on the train on the way there. Then create a small cluster on your own laptop and break it. Really: enter a name that does not exist and see what it says. If you have seen the message once in peace, you will recognise it in front of four people.</p>
{ladder(
    '<p>A container is a packed box for software. docker run starts it.</p>',
    '<p>Write a multi-stage, non-root Dockerfile, run a stack with Compose and read pod logs.</p>',
    '<p>Install with Helm into a customer namespace, set requests, limits and probes, and debug crash loops and stuck rollouts.</p>',
    '<p>Design one chart for many customer clusters: OpenShift, proxies, private registries, GPU pools, admission policies and upgrades the customer can run alone.</p>')}
{grow('Run hello-world and a Compose stack.', 'Install your app on kind with Helm and roll it back.', 'Write the install guide a customer\u2019s platform team follows without you.')}
{lab('Break and fix a rollout on kind', 'Create a kind cluster. Build the image from the Dockerfile in the next lesson, load it with <code>kind load docker-image</code>, and install it with a small Helm chart. Now change the tag to one that does not exist and upgrade. Read the status, the events and the logs, and write down the exact reason. Roll back with <code>helm rollback</code>. Repeat with a missing ConfigMap key, and with a memory limit of 32Mi, and note which status each one shows.')}
{see('jmeter', 'jm-cloud', 'Load testing in the cloud and on Kubernetes', 'Run load tests against an app on a cluster, useful before you tell a customer how many replicas they need.')}
{note('kubectl works with a cluster up to one minor version older or newer than itself. A customer on an old cluster may need an older kubectl, so ask for their Kubernetes version in the first week.', 'warn')}
{stack([
    ['Docker Engine and Docker Desktop', 'Build and run images', 'Your laptop and most customer VMs'],
    ['Podman', 'Runs containers without a background daemon or root', 'Customers on Red Hat systems or who ban the Docker daemon'],
    ['kind', 'A Kubernetes cluster inside Docker containers', 'Practice and tests on your laptop'],
    ['k3s', 'A small Kubernetes distribution in one binary', 'Edge sites, single servers and air-gapped installs'],
    ['kubectl', 'The command line for any Kubernetes cluster', 'Every cluster, every day'],
    ['Helm', 'Templated packages of Kubernetes files', 'Installing the same app into many customer clusters']])}
''', kw=['container', 'image', 'Docker', 'Compose', 'Kubernetes', 'Helm', 'OpenShift', 'customer install', 'install Docker', 'Docker Desktop', 'kubectl', 'kind', 'practice cluster', 'version skew', 'beginner', 'expert', 'kind lab'])

K.lesson('image', 'Images that pass the customer\u2019s review', f'''
<h3>Dressing in winter</h3>
<p>Vest, shirt, pullover, coat. If you notice at the door that you have a stain on your coat, you change the coat. If the stain is on the vest, everything has to come off.</p>
<p>An image is made of layers like this. Whatever is at the bottom should be what never has to be changed.</p>
{viz('fdcontlayers')}
<h3>One letter and 155 megabytes</h3>
<p>In the animation somebody has corrected one single letter in the program. Docker goes through the lines from the top. The first two are unchanged, fine. The third copies everything, and this includes the changed letter: new. And from here on everything underneath is new as well, including the big one with all the libraries, although nothing about them has changed.</p>
<p>The stain was on the vest. 155 megabytes and two minutes, for one letter, twenty times a day.</p>
<p>Now choose the second kind. First only the list of libraries is copied in, then they are installed, and only at the very end does your own code come. The same letter: 5 megabytes. And tick the line with the user. At the end it then says that the customer&rsquo;s cluster will accept it.</p>
{run('layercache')}
<h3>Two times seven lines</h3>
<p>Read the output like two receipts. At the top &ldquo;REBUILT&rdquo; is in the middle and pulls everything with it. At the bottom it is only at the very end. Below: 155 against 5. The program is the same, the libraries are the same. Only the order is different.</p>
{cfg('Dockerfile', DOCKERFILE, {3: 'The build stage has compilers and caches. None of it ships.', 5: 'Copy only the library list first, so the slow install layer stays cached when code changes.', 9: 'A fresh slim base for the shipped image.', 11: 'Take only the built wheels from stage 1.', 13: 'Your code goes last, it changes most often.', 14: 'A fixed numeric user, so Kubernetes can check runAsNonRoot.', 15: 'From here on nothing runs as root.', 17: 'A health check the platform can call.'}, 'dockerfile')}
<h3>Two rooms</h3>
<p>In this file there are two sections. The first is the kitchen: there is flour everywhere, bowls, the big machine. The second is the dining room, and only the finished plate is carried in there. The customer never gets to see the kitchen, and it does not weigh anything in the box either.</p>
<p>The line with the number 10001 is there because of a different matter. Without it, the program inside is allowed to do everything. Most customers turn this away at the door, and rightly.</p>
{table(['Reviewer question', 'What to show them'], [
    ['Is it the image you tested?', 'The digest, such as <code>app@sha256:...</code>, in every manifest. A tag such as 1.4.1 can be moved, a digest cannot.'],
    ['Does it run as root?', 'USER with a numeric ID in the Dockerfile, and runAsNonRoot in the pod spec.'],
    ['What is inside it?', 'An SBOM, a list of every package, made with a tool such as Syft or docker buildx with the sbom option.'],
    ['Any known vulnerabilities?', 'A scan report from Trivy, Grype or the customer\u2019s own scanner, with a plan for each critical finding.'],
    ['Where does it come from?', 'Your registry, mirrored into theirs. Many customers block pulls from the public internet.']])}
<h3>A name that can move</h3>
<p>&ldquo;Version 1.4.1&rdquo; is a label, and labels can be stuck on something else. Somebody builds it again, a little different, under the same name. What was tested and what is running are now two things that are called the same.</p>
<p>The long number starting with sha256 is calculated from the content. If a single character is different, it is a different number. So in the end write this number, and not the label, in the files of the customer.</p>
{deep('Tags, digests and mirrors', '<p>A tag is a name that points to an image, and the owner can move it to a new image at any time. A digest is the sha256 hash of the image manifest, so it always means exactly the same bytes. Build once, record the digest, and use it in every values file. Customers often run a private registry such as Harbor, Artifactory, Nexus or their cloud registry. You push or they pull your image into it, and their clusters may only pull from there. Copy with <code>docker pull</code>, <code>docker tag</code> and <code>docker push</code>, or with a tool such as crane or skopeo that copies between registries without a Docker daemon.</p>')}
''', kw=['layer', 'build cache', 'multi-stage build', 'non-root', 'USER', 'digest', 'SBOM', 'image scan', 'private registry'])

K.lesson('compose', 'Compose for a single host install', f'''
<h3>One stove is enough</h3>
<p>For a birthday party with twelve people nobody rents a canteen kitchen. One stove, a list on the fridge: first the soup, then the potatoes, the cake is already done. Anyone can read the list, and if you have to go out, your brother carries on.</p>
{cfg('compose.yaml', COMPOSE, {5: 'Pulled from the customer\u2019s mirror, not straight from the internet.', 6: 'Start again after a crash or a reboot.', 9: 'Settings come from a .env file that stays on the VM, never in the image.', 12: 'Wait until the database says it is healthy, not just started.', 15: 'The app cannot write to its own file system.', 22: 'The password is read from a file, so it is not in the environment listing.', 26: 'A named volume keeps data when the container is replaced.', 27: 'Compose checks this command to decide the database is ready.'})}
<h3>Read it like the list on the fridge</h3>
<p>There are two dishes, the app and the database. The app only starts when the database says it is well, and not merely when it has been switched on. This is a small line with a big effect. Without it the app starts at once, finds nobody, and gives up. On your fast laptop you never see this. On the customer&rsquo;s slow computer you see it every Monday after the restart.</p>
<p>And the password is in a file of its own that stays there. It is not on the list on the fridge, for everybody walks past that.</p>
{steps('Install on the customer VM', [
    '<b>Copy</b> compose.yaml, a .env.example and the secrets folder layout to the VM. Never copy a filled .env from your laptop.',
    '<b>Fill</b> .env and the secret files on the VM with the customer\u2019s admin.',
    '<b>Pull</b>: <code>docker compose pull</code>. This is where proxy and registry problems show up.',
    '<b>Start</b>: <code>docker compose up -d</code>, then <code>docker compose ps</code> until every service is healthy.',
    '<b>Check</b>: <code>docker compose logs -f app</code> and one real request.',
    '<b>Upgrade later</b>: change the image tag, <code>docker compose pull</code>, then <code>docker compose up -d</code>. Keep the old tag written down so you can go back.'])}
<h3>Let the other person type</h3>
<p>At step four do not do it yourself. Slide the keyboard across to the customer&rsquo;s administrator and read it out. It takes ten minutes longer. But in November, when you are far away, somebody will know what it feels like, and there will be a slip of paper in their own handwriting.</p>
{story('Docker Hub starts limiting pulls', 'November 2020', '<p>Docker began limiting how many images anonymous and free users could pull from Docker Hub in a time window. Build pipelines and clusters that pulled public images without signing in started failing with rate limit errors. The lesson for FDEs: never let a customer install depend on anonymous pulls from a public registry. Mirror the images into a registry the customer controls and pin them. At the time of writing, the Docker docs list 100 pulls per 6 hours for unauthenticated users per IP address and 200 per 6 hours for signed in Personal accounts.</p>', 'https://www.docker.com/blog/what-you-need-to-know-about-upcoming-docker-hub-rate-limiting/')}
{field('the first install', [
    ['docker compose pull hangs', 'The VM needs the corporate proxy. Set it for the Docker daemon, not only in your shell'],
    ['The customer has no Docker, only Podman', 'Podman runs most Compose files with podman compose. Test that before you arrive'],
    ['Disk fills up after a month', 'Add log rotation for the containers and a <code>docker image prune</code> step to the upgrade runbook'],
    ['Nobody knows how to restart it after you leave', 'Write a one page runbook with the five commands above and who to call']])}
''', kw=['Docker Compose', 'compose.yaml', 'single host', 'healthcheck', 'volume', 'env file', 'Docker Hub rate limit', 'mirror'])

K.lesson('kube', 'Kubernetes objects you will touch', f'''
<h3>The head waiter with the plan</h3>
<p>In a large restaurant there is somebody who does not carry a single plate. They know: we need four people in the hall. If one goes home with a headache, they call somebody. If a new one comes who does not know the menu yet, they do not get a table for now. Guests do not ask for Peter or Ines. They ask for &ldquo;the service&rdquo;.</p>
<p>You do not tell this person how to do it. You tell them what it should look like, and they see to it that it does.</p>
{cfg('fde-app.yaml', K8S, {8: 'Replace pods one at a time and never drop below three ready pods.', 17: 'Refuse to start the pod if the image would run as root.', 22: 'Settings come from a ConfigMap and a Secret, not baked into the image.', 26: 'Requests are what the scheduler reserves. Limits are the ceiling.', 28: 'Readiness: only send traffic to the pod when this answers.', 31: 'Liveness: restart the container if this stops answering.', 36: 'The container cannot write to its own file system.', 43: 'The Service picks pods by label, so it follows them as they move.', 51: 'Normal settings. A model gateway inside the cluster, for example.', 63: 'The customer\u2019s host name. Their DNS and certificate team must agree to it.'})}
<h3>What each block says</h3>
<p>It is long, but it says only a few sentences. Four people in the hall is <code>replicas</code>. &ldquo;Do not send a new one to the tables until they have learned the menu&rdquo; is the readiness check. &ldquo;If one stands motionless in the corner for minutes, send them home and get another&rdquo; is the liveness check. And &ldquo;the service&rdquo; is the thing with the same name.</p>
{table(['Field', 'What it does', 'What goes wrong when you skip it'], [
    ['resources.requests', 'Reserves CPU and memory on a node', 'Pods packed onto one node and starved'],
    ['resources.limits.memory', 'Kills the container if it uses more', 'One leak takes down the node, or OOMKilled with exit code 137 if set too low'],
    ['readinessProbe', 'Gates traffic until the app is ready', 'Users hit pods that are still loading a model'],
    ['livenessProbe', 'Restarts a stuck container', 'A hung process stays up forever, or restarts forever if the check is too strict'],
    ['startupProbe', 'Gives slow starters time before liveness counts', 'A large model loads slower than the liveness timeout and is killed in a loop'],
    ['securityContext', 'Non-root, no privilege escalation, read only file system', 'The customer\u2019s admission policy rejects the pod']])}
<h3>Two checks that are always confused</h3>
<p>If the first check fails, the pod gets no guests for a while. That is all. If the second fails, it is thrown out and a new one comes.</p>
<p>Now imagine a program that needs three minutes to load a model. The second check asks after 30 seconds: &ldquo;Are you alive?&rdquo; No answer. Out. A new one starts, needs three minutes, and after 30 seconds somebody asks. This can go on all night. The program is not broken. It is only never left in peace long enough.</p>
{note('A Kubernetes Secret is only base64 encoded by default, which anyone can decode. Encryption at rest is a cluster setting. Many customers keep secrets in Vault or their cloud key store and sync them in, so ask which they use before you write a Secret by hand.', 'warn')}
{see('ethical-hacking', 'eh-k8s', 'Kubernetes security', 'Pod Security, RBAC and network policies from the defender\u2019s side, which is what the customer\u2019s platform team will check.')}
{see('golang', 'go-docker', 'Docker, Kubernetes and the cloud', 'Small images and graceful shutdown for a service, with a worked deploy.')}
''', kw=['Deployment', 'pod', 'Service', 'Ingress', 'ConfigMap', 'Secret', 'requests', 'limits', 'readiness probe', 'liveness probe', 'startup probe', 'securityContext'])

K.lesson('locked', 'Locked down clusters: no admin, OpenShift, GPUs and autoscaling', f'''
<h3>The allotment</h3>
<p>You have leased a garden in an allotment society. The hut may have 24 square metres. The hedge no higher than 1.25. No diesel generator. Water for so many hours. You can grow wonderful things there, and in the first week you will be better off reading the rules than digging.</p>
<p>You can also try to become chairman of the society so that you may do more. It takes longer than the tomatoes.</p>
{cfg('Read the house rules first', LOCKED_SH, {2: 'What you may do in your namespace. Edit rights on normal objects is the usual grant.', 7: 'Custom resource definitions are cluster wide, so only the platform team may add them.', 9: 'The quota caps the whole namespace, the sum of every pod.', 15: 'GPUs are often capped at one or two per team.', 16: 'A LimitRange fills in default requests and limits for containers that set none.'}, 'bash')}
<h3>Ask before you dig</h3>
<p>With these few lines you find out what you are allowed to do, how much space there is, and if there are any graphics cards at all. They change nothing. Run them on the first day and paste the output into your notes. Three quarters of all nasty surprises are already in it.</p>
{table(['You usually get', 'You usually do not get', 'What to do instead'], [
    ['Edit rights on Deployments, Services, ConfigMaps and Secrets in one namespace', 'cluster-admin', 'Design the install to need only namespace rights, and write down every exception'],
    ['A ResourceQuota on CPU, memory, pods and GPUs', 'Unlimited room for a rolling upgrade', 'Count the surge pods inside the quota, as the program below does'],
    ['The operators the platform team already runs', 'Permission to install your own CRDs or operators', 'Ship plain Deployments, or ask the platform team to install the operator through their own change process'],
    ['Restricted pods only', 'Privileged pods, hostPath volumes, host networking', 'Rewrite the feature. A request for privileged pods fails most security reviews'],
    ['A shared Ingress controller and certificate process', 'Your own load balancer or NodePort', 'Use their ingress class and their certificate issuer']])}
{run('quotafit')}
<h3>It fits, except when you change it</h3>
<p>The first line of the output says: 3.5 of 4 processors, everything fits. Wonderful. The second: during an upgrade 4.5 of 4. For a short time the old ones and the new ones are both there, side by side, and there is not enough room for that.</p>
<p>This is a mean mistake, because the installation works. Everybody shakes hands. Six weeks later comes the first new version, and nothing moves. Do this calculation before the first day, and ask for the little bit more right at the start.</p>
{deep('OpenShift is Kubernetes with stricter defaults', '<p>Red Hat OpenShift is common at banks, telecoms and governments. Its default security context constraint (SCC), restricted-v2 on current versions, starts every container as a random user ID taken from a range assigned to the project, and that user always belongs to group 0, the root group. An image that expects to run as user 1000, or that writes to a folder only its own user owns, fails with permission denied. The fix is in the image: make the folders the app writes to owned by group 0 and give the group the owner\u2019s rights. In the chart, leave runAsUser unset when you install on OpenShift so the platform picks the user. Asking for the anyuid SCC needs the customer\u2019s admin and a reason they will write into their risk register, so treat it as a last resort.</p>')}
{cfg('Dockerfile for any user ID', OPENSHIFT_DF, {6: 'Group 0 gets the same rights as the owner, so the random user can write to /app.', 8: 'Plain Kubernetes uses this numeric user. OpenShift overrides it.', 9: 'Some libraries write to HOME, so point it at a writable folder.'}, 'dockerfile')}
<h3>A stranger with a random number</h3>
<p>On many platforms your program is given a number as its name, which is a different one each time. If your folder only belongs to &ldquo;user 1000&rdquo;, it is standing in front of its own door and cannot get in. The solution is simple as soon as you know it: let the folder belong to the group that everybody is in.</p>
<p>Test this at home by starting it with a silly number, such as 54321. If it runs, it will run there too.</p>
{cfg('A model server on a GPU node', GPU_YAML, {13: 'Run only on nodes with this label. The label key and value are the customer\u2019s choice, ask for them.', 15: 'GPU nodes are often tainted so ordinary pods stay off. This toleration lets the model pod on.', 24: 'GPUs go in limits. If you also set a GPU request it must equal the limit, and whole GPUs only unless the admin set up sharing.', 25: 'Loading weights takes minutes. The startup probe gives it up to 600 s before liveness counts.'})}
{note('GPU pods need the vendor\u2019s device plugin on the node, which the platform team installs. If your pod stays Pending with the event Insufficient nvidia.com/gpu, every GPU in the pool or the quota is taken. Ask how many GPUs you really have before you size the model, not after.', 'warn')}
{cfg('hpa.yaml', HPA_YAML, {10: 'Never fewer than three pods, even at night.', 11: 'A ceiling, so a bug cannot fill the quota.', 16: 'Add pods when the average CPU passes 60 percent of the request.', 19: 'Wait five minutes of low load before removing pods, so a short dip does not cause flapping.'})}
{run('hpascale')}
<h3>The calculation that goes the wrong way</h3>
<p>The rule is simple: if everybody is working at 90 percent and 60 is the target, one needs half as many again. 4 becomes 6.</p>
<p>And now the second part of the output. A service with a model. The graphics card is at its limit, 48 people are waiting, the processor is at 20 percent since it is only watching. The rule looks at the processor and says: &ldquo;It is quiet here, one is enough.&rdquo; In the middle of the rush it sends somebody home.</p>
<p>It is as if in a restaurant one measured how busy the door is and not how many people are waiting for food. So measure those who are waiting.</p>
{table(['Why the HPA struggles with LLM services', 'What to do'], [
    ['The work runs on the GPU, so CPU stays low while users wait', 'Scale on requests in flight or queue depth, through a custom metrics adapter the platform team runs'],
    ['A new pod loads the model weights for minutes', 'Set minReplicas for the busy hour, and scale up early on a schedule if the load is predictable'],
    ['GPU nodes are few and fixed in number', 'maxReplicas can never exceed the GPUs in the quota. Put a queue in front and return a clear busy message'],
    ['A hosted model API is the real bottleneck', 'More pods only send more calls into the provider\u2019s rate limit. Limit concurrency in your own code']])}
''', kw=['cluster-admin', 'namespace', 'ResourceQuota', 'LimitRange', 'kubectl auth can-i', 'CRD', 'OpenShift', 'SCC', 'restricted-v2', 'arbitrary user ID', 'group 0', 'GPU', 'nvidia.com/gpu', 'device plugin', 'taint', 'toleration', 'nodeSelector', 'HPA', 'autoscaling'])

K.lesson('helm', 'Helm charts, secrets and tiers per customer', f'''
<h3>The invitation with gaps</h3>
<p>For a wedding there are 80 invitations. You do not write 80 letters. You write one, with gaps: &ldquo;Dear …, you are sitting at table …, and there will be … to eat.&rdquo; And next to it there is a list. If the time changes, you change it in one place.</p>
<p>If instead you had copied the letter 80 times, then aunt Gerda would still have the old time.</p>
{cfg('values-acme.yaml', VALUES, {2: 'Image from the customer\u2019s own mirror.', 5: 'The digest pins the exact bytes you tested.', 7: 'A pull secret for their private registry, created by their admin.', 13: 'Their host name and the TLS secret their certificate team created.', 17: 'Point at a Secret they manage. Never put a password in a values file.', 18: 'The corporate proxy, with in cluster addresses excluded.'})}
{cfg('install.sh', HELM_SH, {2: 'Lint catches template mistakes before anyone sees them.', 3: 'Render to plain YAML and read it. This is also what the customer\u2019s change board can review.', 4: 'Ask the API server to validate without changing anything.', 5: 'atomic rolls the release back by itself if it does not become ready in time.', 6: 'Watch the rollout until every new pod is ready.', 9: 'Go back to a known good revision.'}, 'bash')}
<h3>First on paper</h3>
<p>Look at the order in this file. It does not install straight away. First it checks for typing mistakes. Then it writes out what would come, as text, so that a person can read it. Then the cluster is asked if it would accept it, without doing it. And only then does it really happen, with an instruction to go back by itself if it does not work. In the newer version 4 of Helm this switch is called <code>--rollback-on-failure</code>, the old name <code>--atomic</code> still works for now.</p>
<p>Four steps and it takes two minutes. If somebody asks at the customer&rsquo;s what you are going to do, you hand them step two.</p>
{run('valuescheck')}
<h3>The bank passes, the hospital does not</h3>
<p>The small program looks at the lists of two customers. With the bank everything is fine. With the hospital three things: a label instead of the long number, no limits for memory, and a password in plain text. This list is in a repository that 60 people can read.</p>
<p>Nobody did this on purpose. Somebody wanted to try something out quickly. This is exactly why a program looks at it and not a person.</p>
{ts('helm_values.ts', VALUES_TS, {2: 'A values tree is nested objects.', 11: 'The customer file has only the differences.', 21: 'Objects merge key by key, everything else is replaced, as with helm -f.', 28: 'The effective values that will really run.', 30: 'acme did not set a digest, so the linter would flag the tag.'})}
{versus('How layered values win', ['Source', 'Wins over', 'Use it for'], [
    ['Chart values.yaml', 'nothing', 'Safe defaults for every customer'],
    ['-f values-acme.yaml', 'the chart defaults', 'What differs for this customer, kept in git'],
    ['A second -f file', 'the first -f file', 'An environment such as staging or production'],
    ['--set key=value', 'every file', 'One off overrides, avoid them because they are not in git']],
    'Put everything in files you can review. A --set typed at 2 a.m. is forgotten by the next upgrade.')}
{cfg('externalsecret.yaml', EXTSECRET, {1: 'Needs the operator and its CRDs, which only the platform team can install.', 3: 'Older installs serve external-secrets.io/v1beta1. Check with kubectl api-resources.', 9: 'How often to read the vault again, so a rotated password reaches the pod.', 11: 'The store the platform team set up, pointing at their Vault or cloud key store.', 13: 'The ordinary Kubernetes Secret the operator writes, which the chart reads as existingSecret.', 17: 'The path and field in the customer\u2019s vault.'})}
{versus('Three ways a password reaches your pod', ['Way', 'Who sets it up', 'Good for'], [
    ['A Secret the customer\u2019s admin creates by hand', 'Their admin, once', 'Small installs, and the fallback when nothing else exists'],
    ['External Secrets Operator syncing from their vault', 'Their platform team runs the operator', 'Rotation without a redeploy, and an audit trail in the vault'],
    ['Secrets Store CSI driver or a Vault agent sidecar', 'Their platform team', 'Customers who do not want the secret stored in Kubernetes at all']],
    'Ask which one they use in the first week. The chart should only need a Secret name, so the same chart works with all three.')}
{table(['Tier the customer buys', 'Where it runs', 'What changes in values'], [
    ['Shared', 'Your multi-tenant cloud', 'Nothing per customer except a tenant ID'],
    ['Dedicated', 'A single-tenant copy in your cloud or theirs', 'Size, region, their identity provider, their key'],
    ['Customer cluster', 'Their own Kubernetes or OpenShift', 'Registry mirror, proxy, ingress class, existing Secret, no fixed UID'],
    ['Disconnected', 'A site with no internet', 'Local model, telemetry off, offline licence, everything from the bundle']])}
<h3>The one exception</h3>
<p>&ldquo;Could you just quickly change this in the template for us?&rdquo; It would be quick. And from that day on there is a second letter. At the next change of time you have to think of both. In two years there are eleven, and only Thomas knows which one is whose, and Thomas has resigned.</p>
<p>If a customer needs something special, make a new gap in the common letter. Then everybody has it, and for most of them it is simply empty.</p>
{note('Every tier installs the same image digest and the same chart version. Only the values file differs. The moment one customer gets a forked chart, every later upgrade is a custom project, and one engineer becomes the only person who can do it.', 'warn')}
''', kw=['Helm', 'chart', 'values file', 'External Secrets Operator', 'ExternalSecret', 'deployment tiers', 'single tenant', 'release', 'helm upgrade --install', 'helm template', 'atomic', 'rollback', 'imagePullSecrets', 'proxy'])

K.lesson('debug', 'Reading a crash loop and a stuck rollout', f'''
<h3>The car does not start</h3>
<p>You turn the key. Nothing. A person without experience turns it again, harder, eleven times. A mechanic listens. Does it click? Then it is the battery. Does it turn over but not catch? Then the petrol. Completely silent? The key. Three questions, and they have not opened the bonnet yet.</p>
{viz('fdcontrollout')}
<h3>Nobody noticed anything</h3>
<p>In the animation a new version is rolled out at two in the afternoon, and one setting is missing in it. A new pod starts, falls over, again, falls over. And now look at the other three: they are still working, the old ones. The head waiter does not send anybody home as long as the new person does not know the menu.</p>
<p>After ten minutes it gives up and reports it. For the users nothing happened. Now set <code>maxUnavailable</code> to 1 and play it again. This time one of the old ones goes home before anybody has shown that the new one can do it.</p>
{cfg('Reading the clues', DEBUG_SH, {1: 'Step one, the status. The new pod is crashing, the old one still serves traffic.', 6: 'Step two, the events at the end of describe. BackOff means it keeps crashing.', 9: 'Step three, the logs of the run that crashed. Here a setting is missing.', 11: 'Events for the whole namespace, newest last.', 12: 'Go back to the last good version while you fix the setting.'}, 'bash')}
<h3>Three questions, always in this order</h3>
<p>What is the status? What do the events say? What did the program itself last write? With the third there is a little word that beginners do not know: <code>--previous</code>. Without it you see the notes of the pod that has just started, and there is nothing there yet. With it you see the last words of the one that fell over. And there it says: DB_URL is missing.</p>
{table(['Status or reason', 'Usual cause', 'First thing to check'], [
    ['ImagePullBackOff or ErrImagePull', 'Wrong name or tag, no pull secret, registry blocked', 'The image line, the pull secret, the proxy'],
    ['CrashLoopBackOff', 'The app exits: missing setting, bad config, cannot reach the database', '<code>kubectl logs POD --previous</code>'],
    ['OOMKilled, exit code 137', 'Memory limit too low for the real data', 'Raise the limit or fix the leak, then compare with real usage'],
    ['Pending', 'No node has the requested CPU, memory or GPU', '<code>kubectl describe pod</code>, look for FailedScheduling'],
    ['Running but 0/1 ready', 'Readiness probe fails', 'The probe path and port, and how long the app takes to start'],
    ['CreateContainerConfigError', 'A referenced ConfigMap or Secret does not exist', 'The names in envFrom']])}
{run('backoff')}
<h3>Why it takes longer and longer</h3>
<p>After the first crash ten seconds, then 20, 40, 80, 160, and then always five minutes. This is thoughtful, otherwise it would crash 60 times a minute. But for you it has an unpleasant consequence. You have found the mistake, corrected it, and nothing happens. It is waiting for up to five minutes. Do not start changing something else in this time! Restart the rollout by hand, or drink your coffee.</p>
{story('An upgrade takes Reddit down on Pi Day', '14 March 2023', '<p>Reddit upgraded a Kubernetes cluster from version 1.23 to 1.24. After about two minutes things broke, and the site was down for 314 minutes. The proximate cause was a node label whose name changed between the two releases, which an old part of their own setup still used. After trying to fix it live, the team restored the cluster from backup. The lesson for FDEs: read the release notes before an upgrade, try it on a copy of the customer\u2019s cluster first, and know your way back.</p>', 'https://newsletter.pragmaticengineer.com/p/real-world-engineering-10')}
{tmpl('message to the customer\u2019s platform team', """Subject: fde-app rollout to 1.4.2 paused, production still on 1.4.1

What happened: the new pods crash on start. Old pods keep serving, no user impact.
Cause: the 1.4.2 image needs the DB_URL setting, which is not in the fde-config ConfigMap.
What I did: kubectl rollout undo at 14:10. All 3 pods are on 1.4.1 and ready.
What I need from you: approval to add DB_URL to fde-config in the next change window.
Next step: I will retry the rollout in that window and watch it with you.""")}
<h3>Write before they ask</h3>
<p>In this message there are five lines, and the second one contains the most important sentence: no user has noticed anything. Whoever gets this at 14:15 is relieved. Whoever finds out from a colleague at 16:00 that &ldquo;something was going on&rdquo; is not, although exactly the same happened.</p>
''', kw=['CrashLoopBackOff', 'ImagePullBackOff', 'OOMKilled', 'Pending', 'events', 'kubectl logs --previous', 'rollout undo', 'Reddit Pi Day'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What the morning costs</h3>
<p>An example calculation. Eight developers build ten times a day, and with the naive order each build takes two minutes longer. That is 160 minutes a day, at 80 euros an hour a good 210 euros, around 4,500 a month. To swap two lines takes ten minutes. It is hard to find a better hourly wage.</p>
<h3>A second example: the river clinic in Iquitos</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Iquitos in Peru can only be reached by boat or by plane. From there a health service supplies 40 villages along the Amazon. Its program for vaccinations ran on a computer in the office, and nobody really knew how it had got there. The woman who had installed it was called Rosa and had moved to Lima. It was to be replaced by a new version. Joaquín Vela came for ten days.</p>
<p>On the first evening he wanted to know how strong the computer was: one machine, eight gigabytes. He had brought a beautiful chart for a cluster with him. He left it in his bag and wrote a page of 30 lines for a single machine.</p>
<p>The next morning he began to download the image. 1.1 gigabytes, over a line that everybody in the building shared. After four hours it was at 60 percent, and then the rain interrupted it. In the evening in his room he looked at the layers. Everything that was needed for building was still in it. He made two sections out of it. 190 megabytes. The next day it was there in 40 minutes.</p>
<p>On the third day it ran. On the fourth the power went, as it does on most days, and after that the app did not come back. It had started faster than the database. In Lima, where the power never goes, nobody had ever noticed. One line: wait until it says it is well. He pulled the plug six more times to be sure. The lady from reception asked if he was all right.</p>
<p>The administrator was called Nilda and was actually a nurse. From the fifth day on he only sat next to her. She typed. On the seventh she did an update alone, with a version in which he had hidden a mistake. The app did not start. She looked at the status, then at the last words, and read aloud: &ldquo;DB_URL&rdquo;. She said that he had taken it out on purpose. He said yes. She was angry for about a minute.</p>
<p>In March there was a new version. Joaquín was at a customer&rsquo;s in Chile. He got a message: a photo of the screen with the version number, and next to it a piece of paper in Nilda&rsquo;s handwriting. It had five lines. The fourth was underlined twice: &ldquo;If nothing happens, wait five minutes, do NOT press again.&rdquo;</p>
<h3>A wrong belief: a real installation needs a cluster</h3>
<p>At conferences people talk about clusters with 5,000 machines. It is easy to get the impression that everything below that is a makeshift solution.</p>
<p>A cluster is there so that something carries on when a machine fails, and so that 60 teams can share 400 computers. If somebody has one computer and twelve users, it brings them nothing except 300 new terms. And above all it has to be looked after. By whom?</p>
<p>Ask who will look after it on a rainy Tuesday in November. If the answer is &ldquo;Nilda&rdquo;, take the solution that Nilda can manage on five lines. If it one day becomes too small, the same box also fits into a cluster. That is what is good about boxes.</p>
<h3>What you should take with you</h3>
<p>The box contains everything that is needed. At the bottom what never changes, at the top what changes all the time. Ship the plate and not the kitchen. Name the thing by its long number. Take the simplest solution that is enough. Read the rules of the garden on the first day, and calculate whether an upgrade fits as well. One letter with gaps for everybody. And if it does not start: status, events, last words.</p>
<p>Something for today: look for something at home that you do in the wrong order, so that you have to begin again for every little thing. Many people find it in the kitchen cupboard, with the pan that is always at the very bottom.</p>
{recap([
    '<b>Images</b>: multi-stage, slow layers first and code last, a numeric non-root user, pinned by digest, scanned and mirrored into the customer\u2019s registry.',
    '<b>Compose</b>: the right choice for a single VM install that the customer can run after you leave.',
    '<b>Kubernetes</b>: Deployment, Service, Ingress, ConfigMap and Secret, with requests, limits, readiness and liveness probes on every container.',
    '<b>Locked clusters</b>: check your rights with kubectl auth can-i, fit inside the quota including the surge, run as any user ID for OpenShift, put GPUs in limits with a toleration, and scale LLM services on queue depth, not CPU.',
    '<b>Helm</b>: one chart, one small values file per customer, render and review before install, and roll back by revision.',
    '<b>Debug</b>: status, then events, then the logs of the crashed run. A crash loop never fixes itself.'],
    'Ship and operate 5.2: AWS, Azure and GCP for FDEs.')}
{files('Two tasks: decide which Docker layers rebuild after a change, and lint a customer\u2019s Helm values.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a container image hold?', ['Only your source code', 'The app with its runtime and libraries', 'The whole host operating system kernel', 'Only settings'], 1, 'The packed box.', 'An image packs the app, runtime and libraries. It shares the host kernel.')
K.quiz('e', 'Which tool runs a few containers on one machine from one file?', ['Helm', 'Docker Compose', 'kubectl', 'kind'], 1, 'One VM.', 'Compose reads compose.yaml and starts every service.')
K.quiz('e', 'In Kubernetes, what gives a set of pods one stable name inside the cluster?', ['A ConfigMap', 'A Service', 'A Secret', 'A node'], 1, 'Pods come and go.', 'The Service selects pods by label and keeps one name and address.')
K.quiz('m', 'You change one line of app code. Why does a Dockerfile with COPY . . before pip install rebuild everything after it?', ['Docker never caches', 'The COPY layer changed, so every later layer is rebuilt', 'pip always runs', 'The base image changed'], 1, 'The cache rule.', 'Once a layer changes, all layers after it rebuild. Copy the library list first, code last.')
K.quiz('m', 'Why pin an image by digest instead of a tag?', ['Digests are shorter', 'A tag can be moved to other bytes, a digest always means the same image', 'Tags are not allowed', 'Digests pull faster'], 1, 'Can it change?', 'The digest is a hash of the manifest, so it proves you run what you tested.')
K.quiz('m', 'A pod shows Running but 0/1 ready. What usually fails?', ['The image pull', 'The readiness probe', 'The node disk', 'Helm lint'], 1, 'Ready means traffic.', 'Readiness gates traffic. Check its path, port and timing.')
K.quiz('m', 'Which command shows the logs of the run that just crashed?', ['kubectl logs POD', 'kubectl logs POD --previous', 'kubectl get pods', 'helm history'], 1, 'The last run.', 'Without --previous you may see the new run that has not crashed yet.')
K.quiz('h', 'A container is killed with exit code 137 and the reason OOMKilled. What is the first fix to consider?', ['Add a liveness probe', 'Compare real memory use with the limit, then raise the limit or fix the leak', 'Change the image tag', 'Delete the Service'], 1, 'Out of memory.', 'The kernel killed it for passing the memory limit.')
K.quiz('h', 'Helm values come from the chart, then -f values-acme.yaml, then --set. Which wins?', ['The chart defaults', 'values-acme.yaml', '--set', 'The first one read'], 2, 'Last and most specific.', '--set wins, which is why it should be rare: it is not in git.')
K.quiz('h', 'The customer runs OpenShift and your pod fails because it cannot write to a folder owned by user 1000. What is the cause?', ['OpenShift has no storage', 'OpenShift runs containers as an arbitrary user ID by default', 'Helm is too old', 'The Service is wrong'], 1, 'Who is the user?', 'Make folders writable by group 0 and never rely on one fixed UID.')
K.quiz('e', 'Which command tells you what you may do in the namespace the customer gave you?', ['kubectl get pods', 'kubectl auth can-i --list -n fde', 'helm version', 'docker ps'], 1, 'Ask the API server.', 'can-i lists the verbs your account has on each resource, before you plan the install.')
K.quiz('m', 'Where do you put a GPU in a container spec?', ['Only in requests', 'In limits, and if also in requests the two must be equal', 'In a ConfigMap', 'In the nodeSelector only'], 1, 'The scheduling docs.', 'Kubernetes uses the GPU limit as the request. A request without a limit is not allowed.')
K.quiz('m', 'Your values reference an ExternalSecret, but kubectl says the resource type is unknown. Why?', ['The password is wrong', 'The External Secrets Operator and its CRDs are not installed in this cluster', 'Helm is too new', 'The pod is Pending'], 1, 'Who installs CRDs?', 'CRDs are cluster wide. Fall back to a Secret the admin creates, and ask the platform team about the operator.')
K.quiz('h', 'An LLM service on GPUs has an HPA on CPU at 60 percent. Users queue at the busy hour but no pods are added. Why?', ['The HPA is broken', 'The work is on the GPU, so CPU stays low and the HPA sees no reason to scale', 'GPUs cannot run on Kubernetes', 'The Service is wrong'], 1, 'What does the metric measure?', 'Scale on queue depth or requests in flight, keep enough minReplicas, and remember each new pod loads the model for minutes.')
K.quiz('h', 'A regulated customer wants a dedicated install. What keeps it from becoming a one off?', ['Fork the chart for them', 'The same image digest and chart version as every tier, with only a values file that differs', 'Let them edit the templates', 'Skip upgrades for them'], 1, 'One artifact.', 'Fixed tiers built from one artifact keep every upgrade the same job.')
K.quiz('x', 'Interview: the customer says your Helm install works in staging but production pods stay Pending. Talk us through it.', ['Reinstall the chart until it works', 'Describe the pod, read the FailedScheduling event, compare the requests with free node capacity, quotas and taints in production, then agree a fix with the platform team', 'Remove all resource requests', 'Ask for cluster admin'], 1, 'Read the event first.', 'Pending is a scheduling problem. Find which resource or rule blocks it, then fix it with the owner.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A Dockerfile has 5 layers. Your change touches layer 3. How many layers are rebuilt?', '3', 'The changed layer and every one after it.', ['Layers 1 and 2 are unchanged, so cached.', 'Layer 3 changed, so it and layers 4 and 5 rebuild.', eq('3 layers rebuilt')], check=3)
K.calc('e', 'A pipeline pulls 4 public images per run without signing in. The limit is 100 pulls per 6 hours. How many runs fit in 6 hours?', '25', 'Divide the limit by pulls per run.', ['Each run uses 4 pulls.', '100 / 4.', eq('25 runs, then the 26th fails')], check=25)
K.calc('m', 'A Deployment has 10 replicas with maxSurge 25 percent, which rounds up. What is the most pods that can exist during a rollout?', '13', 'Desired plus surge.', ['25 percent of 10 is 2.5.', 'maxSurge rounds up, so 3 extra pods.', eq('10 + 3 = 13 pods')], check=13)
K.calc('m', 'A node has 3.5 CPU cores free for pods. Each pod requests 500m (half a core). How many pods fit on it by CPU?', '7', 'Divide free CPU by the request.', ['500m is 0.5 cores.', '3.5 / 0.5.', eq('7 pods')], check=7)
K.calc('h', 'A made up naive image is 1155 MB and the multi-stage one is 285 MB. The customer pulls it to 20 nodes. How many MB of pulls does the small image save?', '17400', 'Saving per node times nodes.', ['1155 &minus; 285 = 870 MB per node.', '870 &times; 20.', eq('17,400 MB saved')], check=17400)
K.calc('h', 'A crash loop waits 10 s, then doubles each time, capped at 300 s. How many seconds of waiting are there across the first 5 restarts?', '310', 'Add the waits.', ['The waits are 10, 20, 40, 80 and 160 s.', 'None reach the 300 s cap.', eq('10 + 20 + 40 + 80 + 160 = 310 s')], check=310)

K.calc('e', 'A startup probe checks every 10 s and allows 60 failures. How many seconds can the model take to load before the container is restarted?', '600', 'Period times failures.', ['periodSeconds is 10.', 'failureThreshold is 60.', eq('10 &times; 60 = 600 s, which is 10 minutes')], check=600)
K.calc('m', 'An HPA targets 60 percent CPU. 4 pods average 90 percent. How many pods does it ask for?', '6', 'desired = ceil(current &times; metric / target).', ['90 / 60 = 1.5, more than 10 percent from 1, so it acts.', '4 &times; 1.5 = 6.', eq('ceil(6) = 6 pods')], check=6)
K.calc('h', 'The quota allows 4 CPU. web has 3 pods plus 1 surge at 0.5 CPU, worker 2 plus 1 surge at 0.5 CPU, and model 1 pod at 1 CPU with no surge. How many CPU does the upgrade need?', '4.5', 'Count the surge pods too.', ['web: 4 &times; 0.5 = 2.', 'worker: 3 &times; 0.5 = 1.5, model: 1 &times; 1 = 1.', eq('2 + 1.5 + 1 = 4.5 CPU, over the quota of 4')], check=4.5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('rebuilt', 'e', 'Which layers rebuild',
         '<p>Write <code>rebuilt(n, changed)</code>. A Dockerfile has <code>n</code> layers numbered from 1. <code>changed</code> is the number of the first layer whose input changed, or 0 when nothing changed. Return a list of <code>n</code> strings, <code>"cached"</code> for each layer before the change and <code>"rebuilt"</code> for the changed layer and every layer after it.</p>',
         '''
def rebuilt(n, changed):
    # your code here
    pass
''', [('rebuilt(5, 3)', ['cached', 'cached', 'rebuilt', 'rebuilt', 'rebuilt']), ('rebuilt(3, 0)', ['cached', 'cached', 'cached']), ('rebuilt(2, 1)', ['rebuilt', 'rebuilt']), ('rebuilt(4, 4)', ['cached', 'cached', 'cached', 'rebuilt'])],
         '''
def rebuilt(n, changed):
    out = []
    for layer in range(1, n + 1):
        out.append("rebuilt" if changed and layer >= changed else "cached")
    return out
''', 'Compare each layer number with changed, and treat 0 as no change.', '<p>This one rule explains why the order of lines in a Dockerfile decides how fast every build is.</p>')
K.assign('lintvals', 'm', 'Lint a customer\u2019s values',
         '<p>Write <code>lint(values)</code>. values is a dict with <code>image</code> (a string), <code>replicas</code> (an int), <code>resources</code> (a dict) and <code>env</code> (a dict of strings). Return a list of problems, in this order, only for the rules that fail: <code>"pin digest"</code> when the image does not contain <code>@sha256:</code>, <code>"one replica"</code> when replicas is under 2, <code>"no resources"</code> when resources lacks either <code>requests</code> or <code>limits</code>, and <code>"plain secret"</code> once when any env key contains <code>PASSWORD</code> and has a non empty value.</p>',
         '''
def lint(values):
    # your code here
    pass
''', [('lint({"image": "r/app@sha256:ab", "replicas": 3, "resources": {"requests": {}, "limits": {}}, "env": {}})', []),
      ('lint({"image": "r/app:1.0", "replicas": 1, "resources": {}, "env": {}})', ['pin digest', 'one replica', 'no resources']),
      ('lint({"image": "r/app@sha256:ab", "replicas": 2, "resources": {"requests": {}}, "env": {"DB_PASSWORD": "x", "API_PASSWORD": "y"}})', ['no resources', 'plain secret']),
      ('lint({"image": "r/app@sha256:ab", "replicas": 2, "resources": {"requests": {}, "limits": {}}, "env": {"DB_PASSWORD": ""}})', [])],
         '''
def lint(values):
    problems = []
    if "@sha256:" not in values["image"]:
        problems.append("pin digest")
    if values["replicas"] < 2:
        problems.append("one replica")
    res = values["resources"]
    if "requests" not in res or "limits" not in res:
        problems.append("no resources")
    if any("PASSWORD" in k and v for k, v in values["env"].items()):
        problems.append("plain secret")
    return problems
''', 'Check the four rules in order and use any() for the secrets so it is reported once.', '<p>A ten line linter run before every install catches the mistakes a customer\u2019s reviewer would find, and finds them first.</p>')

K.must('Image', 'Multi-stage, code last for the cache, a numeric non-root user, pinned by digest and mirrored into the customer\u2019s registry.')
K.must('Every container', 'Requests, a memory limit, a readiness probe, a liveness probe and a non-root security context.')
K.must('Helm', 'Compose for one VM, otherwise one chart for every tier with a small values file per customer in git, helm template to review, atomic upgrades and rollback by revision.')
K.must('Locked clusters', 'Read kubectl auth can-i and the quota on day one, count surge pods, run as any user ID, and never plan on cluster-admin, CRDs or privileged pods.')
K.must('Debug order', 'Status, then events, then kubectl logs --previous. CrashLoopBackOff waits up to five minutes between tries and never fixes itself.')

T = K.topic(
    slug='fd-containers', topic='fd-containers', step=(1, 'Package and place', 'fd-s1', 'Containers, Kubernetes, the big clouds and disconnected sites.', 'Intermediate'),
    title='Containers and Kubernetes for customer installs', short='Containers and Kubernetes', badge='5.1', minutes=55,
    lead='Ship images and Helm charts that run on the customer\u2019s VM or cluster: small non-root images pinned by digest, Compose for one host, the Kubernetes objects you will touch, locked down clusters with OpenShift, quotas, GPUs and autoscaling, values, secrets and tiers per customer, and how to read a crash loop.',
    desc='Docker for customer installs, multi-stage Dockerfile, non-root image, image digest, Docker Compose, Kubernetes Deployment Service Ingress, Helm values per customer, CrashLoopBackOff, kind, OpenShift SCC, ResourceQuota, GPU scheduling, HPA for LLM services, External Secrets Operator',
    summary='Package your app as a small pinned image, install it with Compose or Helm into the customer\u2019s world, and debug pods that will not start.',
    keywords=['Docker', 'Kubernetes', 'Helm', 'CrashLoopBackOff', 'Compose', 'OpenShift', 'GPU', 'HPA'],
    recap='<p>Build small pinned images, fit the customer\u2019s quota and rules, install with Compose or a Helm values file per customer, and debug from status to events to logs.</p>',
    added='2026-12-19')
