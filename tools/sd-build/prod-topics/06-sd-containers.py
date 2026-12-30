# Production 7.6: containers and Kubernetes from zero. Checked against the Linux manual pages namespaces(7) and unshare(1),
# the kernel documentation of cgroup v2 (memory.max, cpu.max with quota and period) and of overlayfs (whiteouts), the OCI
# image specification (layers as change sets, whiteout files), the Docker manual (build best practices, cache
# invalidation, resource constraints, docker container run), the Kubernetes documentation v1.38 read in its source (pods, probes,
# deployments, services and virtual IPs, resource management, horizontal pod autoscaling, pod lifecycle, components, secrets),
# Indeed "Unthrottled: Fixing CPU Limits in the Cloud" (December 2019), Reddit's report on the outage of 14 March 2023
# (314 minutes, upgrade from 1.23 to 1.24) and the abstract of the Borg paper (EuroSys 2015). There is no Docker daemon in
# the build machine, so box.py, limits.py, layers.py and rollout.py use what Linux itself offers, and they really ran (cgroup
# version 1, kernel 6.18). Docker and kubectl commands are listings. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-containers')
K = Kit()

K.code('cache', r'''
# The name of a layer is a fingerprint of the instruction, of the files it uses and of everything below it.
import hashlib

def build(steps, files, cache):
    below, report = "", []
    for text, uses in steps:
        content = "".join(files[f] for f in uses)
        name = hashlib.sha256((below + text + content).encode()).hexdigest()[:8]
        report.append((text, name, "cache" if name in cache else "built"))
        cache.add(name)
        below = name
    return report

files = {"requirements.txt": "flask", "shop.py": "print('tea')"}
steps = [("FROM python:3.13-slim", []), ("COPY requirements.txt .", ["requirements.txt"]),
         ("RUN pip install -r requirements.txt", []), ("COPY . .", ["requirements.txt", "shop.py"])]
cache = set()
for change in ("first build", "new line in shop.py", "new library"):
    if change == "new line in shop.py":
        files["shop.py"] = "print('coffee')"
    if change == "new library":
        files["requirements.txt"] = "flask redis"
    print(change)
    for text, name, how in build(steps, files, cache):
        print(f"  {name}  {how}  {text}")
''')

K.code('hpa', r'''
# The rule of the Horizontal Pod Autoscaler, minute by minute. Each pod uses 1 percent of its request for each request per second.
from math import ceil

target = 60                      # percent of the requested processor time
lowest, highest = 2, 20
pods = 3
traffic = [150, 180, 190, 420, 900, 900, 400, 120]      # requests per second in each minute

for minute, rps in enumerate(traffic):
    use = rps / pods                                    # average percent for each pod
    ratio = use / target
    want = pods if abs(ratio - 1) <= 0.1 else ceil(pods * ratio)
    want = max(lowest, min(highest, want))
    print(f"minute {minute}: {rps:4d} per second, {pods:2d} pods at {use:4.0f}%, ratio {ratio:4.2f}, next: {want:2d} pods")
    pods = want
''')

BOX = r'''
# A container without Docker: one ordinary program, started behind walls that Linux itself offers.
import os, subprocess, sys

LOOK = r"""
import os, socket
names = [open(f"/proc/{p}/comm").read().strip() for p in os.listdir("/proc") if p.isdigit()]
print("   my name for this machine:", socket.gethostname())
print("   my process number:", os.getpid(), " programs I can see:", len(names) if len(names) > 9 else names)
print("   network cards:", sorted(os.listdir("/sys/class/net")))
"""

def look(title, *walls):
    print(title)
    here = os.uname().nodename
    out = subprocess.run([*walls, sys.executable, "-c", LOOK], capture_output=True, text=True, check=True).stdout
    print(out.replace(here, "(the real name)"), end="")

look("without walls")
new = ["unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net"]
inside = "mount -t sysfs none /sys; hostname tea-shop; exec \"$@\""
look("behind walls", *new, "sh", "-c", inside, "sh")
print("outside, afterwards")
print("   the name of the machine is unchanged:", os.uname().nodename != "tea-shop")
'''

LIMITS = r'''
# Two promises that the Linux kernel keeps for every container: how much memory, and how much processor time.
import os, signal, subprocess, sys, time

ROOT = "/sys/fs/cgroup"
V2 = os.path.exists(ROOT + "/cgroup.controllers")          # newer systems have version 2, older ones version 1

def group(kind, name):
    path = f"{ROOT}/{name}" if V2 else f"{ROOT}/{kind}/{name}"
    if V2:
        write(ROOT + "/cgroup.subtree_control", f"+{kind}")
    os.makedirs(path, exist_ok=True)
    return path

def write(path, text):
    with open(path, "w") as f:
        f.write(str(text))

def run_in(path, program):
    # the child waits on its first line until we have put it into the group
    child = subprocess.Popen([sys.executable, "-c", "input()\n" + program], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    write(path + "/cgroup.procs", child.pid)
    out, _ = child.communicate("go\n")
    return child.returncode, out.strip().splitlines()

HUNGRY = """
held = []
for i in range(1, 21):
    held.append(bytearray(b"x") * 10_000_000)      # ten million bytes, really written
    print(i * 10, flush=True)
"""
mem = group("memory", "sd-memory")
write(mem + ("/memory.max" if V2 else "/memory.limit_in_bytes"), 100_000_000)
code, lines = run_in(mem, HUNGRY)
print("memory limit 100 MB, the program wants 200 MB")
print("   last size it reported:", lines[-1], "MB")
print("   it ended with signal:", signal.Signals(-code).name if code < 0 else code)

BUSY = """
import time
start = time.perf_counter()
while time.perf_counter() - start < 3:
    pass
print(round(time.process_time(), 1))
"""
cpu = group("cpu", "sd-cpu")
for share in (100, 50, 20):                                # thousandths of a second in each tenth of a second
    if V2:
        write(cpu + "/cpu.max", f"{share * 1000} 100000")
    else:
        write(cpu + "/cpu.cfs_quota_us", share * 1000)
    before = int(open(cpu + "/cpu.stat").read().split("nr_throttled ")[1].split()[0])
    code, lines = run_in(cpu, BUSY)
    after = int(open(cpu + "/cpu.stat").read().split("nr_throttled ")[1].split()[0])
    print(f"limit {share:3d} ms of every 100 ms: 3 seconds on the clock, about {lines[-1]} s of work, stopped {'often' if after - before > 5 else 'hardly ever'}")
os.rmdir(mem)
os.rmdir(cpu)
'''

LAYERS = r'''
# An image is a pile of thin layers. We build such a pile with the overlay file system of Linux.
import os, shutil, stat, subprocess, tempfile

home = tempfile.mkdtemp(prefix="layers-")

def put(layer, name, text):
    os.makedirs(f"{home}/{layer}", exist_ok=True)
    with open(f"{home}/{layer}/{name}", "w") as f:
        f.write(text)

def show(folder):
    return {n: open(f"{home}/{folder}/{n}").read() for n in sorted(os.listdir(f"{home}/{folder}"))}

put("base", "python", "version 3")
put("base", "readme", "from the base")
put("app", "shop.py", "print('tea')")
put("app", "readme", "from the app")                       # hides the file of the same name below

def container(name):
    for part in ("top", "work", "view"):
        os.makedirs(f"{home}/{name}/{part}")
    options = f"lowerdir={home}/app:{home}/base,upperdir={home}/{name}/top,workdir={home}/{name}/work"
    subprocess.run(["mount", "-t", "overlay", "overlay", "-o", options, f"{home}/{name}/view"], check=True)

try:
    container("one")
    container("two")
    print("container one sees:", show("one/view"))
    with open(f"{home}/one/view/shop.py", "w") as f:
        f.write("print('coffee')")
    os.remove(f"{home}/one/view/python")
    print("after a change and a delete in container one")
    print("  one sees:       ", show("one/view"))
    print("  two still sees: ", show("two/view"))
    print("  the image has:  ", show("app"), show("base"))
    for name in sorted(os.listdir(f"{home}/one/top")):
        kind = "a marker that says deleted" if stat.S_ISCHR(os.lstat(f"{home}/one/top/{name}").st_mode) else "a changed copy"
        print(f"  top layer of one: {name}, {kind}")
finally:
    for name in ("one", "two"):
        subprocess.run(["umount", f"{home}/{name}/view"], capture_output=True)
    shutil.rmtree(home)
'''

ROLLOUT = r'''
# A tiny Deployment and Service: three copies of a real web server are replaced while customers keep asking.
import http.client, os, subprocess, sys, threading, time

FIRST = int(os.environ.get("SD_HTTP_PORT", "8601"))

SERVER = """
import sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, version, warm_up = int(sys.argv[1]), sys.argv[2], float(sys.argv[3])
born = time.time()
class H(BaseHTTPRequestHandler):
    wbufsize = -1
    def do_GET(self):
        warm = time.time() - born > warm_up               # it loads its data first
        text = version.encode()
        self.send_response(200 if warm else 503)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)
    def log_message(self, *a): pass
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
"""

def ask(port):
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
        c.request("GET", "/")
        r = c.getresponse()
        return r.status, r.read().decode()
    except OSError:
        return 0, ""

class Pod:
    count = 0
    def __init__(self, version):
        self.port, self.version = FIRST + Pod.count % 8, version
        Pod.count += 1
        self.process = subprocess.Popen([sys.executable, "-c", SERVER, str(self.port), version, "0.6"])
    def ready(self):
        return ask(self.port)[0] == 200                    # the readiness probe
    def wait_ready(self):
        while not self.ready():
            time.sleep(0.05)

def rollout(careful):
    pods = [Pod("v1") for _ in range(3)]
    for p in pods:
        p.wait_ready()
    listed = list(pods)                                    # the Service: who may get requests
    good, bad, going = {"v1": 0, "v2": 0}, 0, True

    def customers():
        nonlocal bad
        n = 0
        while going:
            n += 1
            status, text = ask(listed[n % len(listed)].port)
            if status == 200:
                good[text] += 1
            else:
                bad += 1
            time.sleep(0.01)

    t = threading.Thread(target=customers)
    t.start()
    for old in pods:                                       # one after another
        new = Pod("v2")
        if careful:
            new.wait_ready()                               # only a warm copy is put on the list
        listed[listed.index(old)] = new
        time.sleep(0.2)                                    # let running requests finish
        old.process.terminate()
        old.process.wait()
    time.sleep(0.3)
    going = False
    t.join()
    for p in listed:
        p.process.terminate()
        p.process.wait()
    return good, bad

for careful in (False, True):
    good, bad = rollout(careful)
    print("with a readiness probe:   " if careful else "without a readiness probe:",
          "served by v1 and by v2:", good["v1"] > 0 and good["v2"] > 0, "  failed requests:", "none" if bad == 0 else "dozens" if bad > 20 else bad)
'''

DOCKERFILE = '''FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --no-log-init --uid 10001 shop
USER 10001
EXPOSE 8080
CMD ["python", "shop.py"]'''

DOCKERCMD = '''docker build -t registry.example/tea-shop:1.4.2 .          # read the Dockerfile here and build the image
docker run --rm -p 8080:8080 --memory 256m --cpus 0.5 \\
  --read-only registry.example/tea-shop:1.4.2             # start one container with limits and fixed files
docker push registry.example/tea-shop:1.4.2                # give the image to the registry'''

DEPLOY = '''apiVersion: apps/v1
kind: Deployment
metadata:
  name: tea-shop
spec:
  replicas: 4
  selector:
    matchLabels:
      app: tea-shop
  strategy:
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: tea-shop
    spec:
      terminationGracePeriodSeconds: 30
      containers:
        - name: shop
          image: registry.example/tea-shop:1.4.2
          ports:
            - containerPort: 8080
          resources:
            requests:
              cpu: 250m
              memory: 256Mi
            limits:
              memory: 256Mi
          startupProbe:
            httpGet: {path: /healthz, port: 8080}
            periodSeconds: 5
            failureThreshold: 24
          readinessProbe:
            httpGet: {path: /ready, port: 8080}
            periodSeconds: 5
          livenessProbe:
            httpGet: {path: /healthz, port: 8080}
            periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: tea-shop
spec:
  selector:
    app: tea-shop
  ports:
    - port: 80
      targetPort: 8080'''

HPAYAML = '''apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: tea-shop
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: tea-shop
  minReplicas: 4
  maxReplicas: 20
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 60'''

KUBECTL = '''kubectl apply -f shop.yaml                         # hand in the wish
kubectl get pods -o wide                           # which pods run, and on which machine
kubectl rollout status deployment/tea-shop         # wait until the new version has replaced the old one
kubectl rollout undo deployment/tea-shop           # go back to the version before
kubectl describe pods tea-shop-6c9d                # why does this pod not start (read the events at the end)
kubectl logs tea-shop-6c9d --previous              # the last words of the container that died'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('box', 'It works on my machine', f'''
<h3>The cook who travels with his own kitchen</h3>
<p>A cook makes a wonderful soup at home. A hotel invites him to cook it there, and it tastes wrong. The stove is hotter, the salt is coarser and the pot is made of another metal. The recipe was the same, but a recipe leaves out a lot, because the cook never noticed how much his own kitchen did for him. In the end he travels with a small wagon. In it are his stove, his salt and his pot. Wherever he parks the wagon, the soup tastes as it does at home. The hotel only gives him a place to park, water and electricity.</p>
<p>Programs have the same trouble. A program needs a certain version of its language, forty libraries, some files at certain places and a few settings. On the laptop of the programmer everything is there, partly by accident. On the server something is missing or has another version. The sentence that belongs to this moment is so common that it has become a joke: it works on my machine.</p>
<p>The wagon is a container, and the hotel is any computer with Linux. The place, the water and the electricity are the processor, the memory and the kernel of that computer. The picture is wrong in one respect, and it matters later. The wagon has real walls of wood. A container has walls that the hotel only promises. The cook and the other guests still share the same house.</p>
<h3>What people did before</h3>
<p>The first answer was a list of instructions: install this, copy that, change line 14. Such lists are always a little out of date, and after two years no two servers are quite alike. When one of them dies, nobody can build a second one just like it.</p>
<p>The second answer was the virtual machine, VM for short. A special program pretends to be a whole computer, and inside it a complete operating system starts. It can be copied as one large file, and so the soup tastes the same everywhere. But each VM carries a whole operating system, with its own kernel. The kernel is the core of an operating system, the part that hands out processor time, memory and access to disks. Ten small programs in ten VMs means ten kernels, each with its own memory, each of which needs time to start and has to be kept up to date.</p>
<p>So the question arose whether each program really needs its own operating system, or only the feeling of having one. Linux can give a program its own view of files, of the network and of the other programs, while all of them share one kernel. A program with such a view of its own, started from a packed set of files, is a container. It starts in the time of a normal program, because it is one.</p>
{wwh('A container is a normal process of Linux that has its own view of the system and limits on what it may use. An image is the packed set of files from which a container is started.',
     'The same image runs on the laptop, in the test and in the live system. It starts within a moment, and dozens of containers fit onto one machine because they share its kernel.',
     'You describe the image in a file, build it once, store it in a registry, and every machine fetches it from there. Linux provides the walls with namespaces and the limits with cgroups.')}
<h3>Image and container, recipe and meal</h3>
<p>These two words are mixed up all the time, so let us separate them at the start. An image is a thing that lies on a disk. It contains files and a note that says which program to start. It never changes. A container is something that runs. You can start a hundred containers from one image, as you can cook a hundred meals from one recipe, and what happens in one of them does not reach the others or the image.</p>
<p>From this follows a rule that surprises beginners. Never repair a running container by hand. The repair lives only in that one container and vanishes with it. Change the source, build a new image and start new containers from it. In exchange you know exactly what runs in your system: that image, and nothing else.</p>
<h3>From the source to the live system</h3>
<p>The way of a program looks like this. You write a file called Dockerfile that says how to build the image. A tool such as Docker reads it and makes the image. The image is sent to a registry, a store for images that all your servers can reach. A server fetches the image and starts a container. Here is a Dockerfile for a small Python shop. We show it as a listing, since the machine that built this page has no Docker service.</p>
{cfg('Dockerfile', DOCKERFILE, {1: 'Start from an existing image that already contains Linux tools and Python 3.13.', 2: 'All following steps work in this folder.', 3: 'First only the list of the libraries. The next lesson explains why.', 4: 'Install them while the image is being built, not when it starts.', 5: 'Then the code itself.', 7: 'Run as a normal user and not as the administrator.', 8: 'A note for readers: the program listens on this port.', 9: 'The program that is started. With this form in brackets it receives the stop signal itself.'}, lang='text')}
{cfg('Build it, start it, share it', DOCKERCMD, {1: 'The name has three parts: the registry, the name of the program and a version, called a tag.', 2: 'Port 8080 of your machine leads to port 8080 in the container.', 3: 'The program cannot change its own files. What it must write goes to a volume or a database.'}, lang='bash')}
<p>Read the commands once more from the side of the server. It never installs Python and never runs a list of instructions. It fetches one thing with a version and starts it. If version 1.4.2 is bad, it starts 1.4.1 again, and that is exactly the same as last week. This is a large gain on a bad evening.</p>
<h3>Where the data goes</h3>
<p>The files that a container writes disappear when the container is removed. That is on purpose. A container is a thing you can throw away. Data that must survive goes to a database, into an object store, or onto a volume. A volume is a folder outside the container that is shown inside it. As the chapter on the anatomy of a service explained, a service that keeps nothing important in itself can be stopped, copied and moved without fear. Containers bring that idea to its end.</p>
{versus('Two ways to pack a program', ['', 'Virtual machine', 'Container'], [
    ['Has its own', 'Whole operating system with a kernel', 'Files and view of the system'],
    ['Shares', 'Only the hardware', 'The kernel of the machine'],
    ['Starts', 'Like a computer', 'Like a program'],
    ['Wall', 'Strong, made by the processor', 'Weaker, made by the kernel'],
    ['Fits', 'Programs of strangers, other operating systems', 'Your own services, many on one machine']],
    'Many clouds use both: containers of one customer run inside a virtual machine that belongs to him.')}
<p>To choose, ask whom you have to protect from whom. For your own services, which trust each other to some degree, containers are light and practical. If strangers may bring their own programs, a shared kernel is a risk, because one fault in the kernel opens every door. Then give each stranger a virtual machine, or a container inside a very small one.</p>
<h3>A container is not a small computer</h3>
<p>People like to say that a container is a light virtual machine. The picture leads to wrong actions. They log into it, install tools, start five programs in it and expect it to live for years. There is no machine inside. There is one program that believes it is alone. When this program ends, the container is over, for there is nothing else in it. Lesson three will build such a thing by hand, and then you will see it with your own eyes.</p>
<p>Keep the pair in your head: the image is what you ship, the container is what runs, and between the two there is only the start of a program.</p>
''', kw=['container', 'image', 'Docker', 'Dockerfile', 'registry', 'virtual machine', 'kernel', 'tag', 'volume'])

K.lesson('layers', 'An image is a pile of thin layers', f'''
<h3>Drawings on glass</h3>
<p>An artist draws a town on sheets of glass. The lowest sheet has the river and the hills. The next one has the streets, the next one the houses, and the top one has the people. Laid upon each other, they look like one picture. If tomorrow the people shall wear hats, he paints only a new top sheet. If a friend wants the same town with other people, both can use the same lower sheets. And if a house on a lower sheet shall disappear, he does not scratch it away. He glues a small piece of paper over it on a higher sheet.</p>
<p>An image is built in this way. Each sheet is a layer, a set of files that were added or changed. Seen from above, the layers look like one ordinary folder. The piece of paper that hides a house exists as well, and it is called a whiteout. Unlike a painter, a computer can check in an instant whether a sheet it already owns is the very same one, and this is where the great saving of time comes from.</p>
<h3>What a pile of layers saves</h3>
<p>Say your company has thirty services, all in Python. If each image were one large file of 400 MB, every server would need 12 GB for them, and each new version would send 400 MB through the network. But thirty images can share the lower layers with Linux and Python, perhaps 150 MB. The libraries are in a middle layer, and the code is in the top one, with perhaps 2 MB. A new version of the code means that 2 MB travel. The rest is already there.</p>
<h3>Two containers over one image, for real</h3>
<p>The program below builds a pile with two layers and starts two views on it. It uses overlayfs, the part of Linux that most container tools use for this work. Both layers contain a file called readme. Watch which one you can see. Then container one changes a file and deletes another, and we look at what happened to container two and to the image.</p>
{real('layers', LAYERS, {14: 'The lower layer, like the image of Python.', 17: 'The upper layer has a file of the same name. It covers the lower one.', 22: 'Two layers that nobody can write to, and one empty top layer for each container.', 23: 'Linux shows all of them as one folder.', 30: 'Container one changes a file from the image.', 31: 'And it deletes a file that lies in the lowest layer.', 36: 'We look at what is really in the top layer of container one.'},
       why='It needs the rights of an administrator on Linux, since it mounts file systems: sudo python3 layers.py.', needs=())}
<p>In the first line there is one readme, the one from the app, because the upper layer covers the lower one. After the change, container one sees its coffee and no longer sees the file python. Container two still sees tea and the file python. The image has not changed at all. In the last two lines you find out how this was done. The changed file was copied into the top layer of container one, and the original stayed where it was. For the deleted file there is a marker in the top layer that says: treat this as if it did not exist.</p>
<p>From this follow two things that you should know as an engineer. Starting a container is quick because nothing is copied. An empty top layer is all it needs. And a file that you delete in a later step of the build is still in the image, in the lower layer, where anybody can take it out. So a password that was copied in one step and deleted in the next one has been published. The image does not even become smaller.</p>
<h3>Why the order of the lines decides about minutes</h3>
<p>Each instruction in the Dockerfile makes a layer. The builder is lazy in a good way. If neither the instruction nor the files it copies nor anything below has changed, it takes the old layer from its store, the build cache. But once one layer is new, everything above it must be built again, since it stands on something new. In the animation you can compare two orders of the same four steps. Decide before you press Step which layers will come from the cache.</p>
{viz('sdrlayers')}
<p>In the first order, all files were copied before the libraries were installed. You had changed one line of code. The builder saw that the copied files were different, and so the installation, which stands above, had to run again. The build took 152 seconds. In the second order the list of the libraries was copied alone, the installation came next and the code came last. The same change cost 2 seconds. Only when the list itself changed, the installation had to run, and rightly so.</p>
<h3>The name of a layer is its fingerprint</h3>
<p>How does the builder know that nothing has changed? It computes a fingerprint, a hash, as you know it from the chapters on sharding and storage. The next program does this in a small form. The name of each layer comes from its instruction, from the files it uses and from the name of the layer below. So a change at the bottom changes all names above it.</p>
{run('cache')}
<p>In the first build all four layers are built. After the change in <code>shop.py</code> the first three names are the same as before, so they come from the cache, and only the last name is new. With a new library the second name changes, and this new name flows into the third and the fourth. The installation gets a new name although its instruction is letter for letter the same. If you move the last step before the installation, you can watch the same misfortune as in the animation.</p>
<p>One weakness shows here as well. The instruction with <code>pip install</code> is compared as text. If a library has published a new version since yesterday and your list does not name exact versions, the text is still the same and the old layer is used. The build looks up to date and is not. So write exact versions into the list, and build once a week without the cache.</p>
<h3>Tags move, fingerprints do not</h3>
<p>An image has a name such as <code>tea-shop:1.4.2</code>. The part behind the colon is a tag, and a tag is only a label. Somebody can stick it onto another image tomorrow. The tag <code>latest</code> is the best known case, and it says nothing about age. The true name is the fingerprint of the image, called digest, a long number beginning with <code>sha256:</code>. If the content changes by one letter, the digest changes. For the live system it is safer to note the digest, for then nobody can give you another image under the same name. The last chapter of this part returns to this.</p>
<h3>Small images</h3>
<p>To build a program you often need more than to run it, for example a compiler. With several stages in one Dockerfile you build in the first stage and copy only the finished result into a second, clean image. The compiler stays behind. Small images travel faster, start sooner on a new machine and contain less that can have a security hole. Put a file named <code>.dockerignore</code> beside the Dockerfile, too. It lists what must not come along, such as the history of the source code and files with passwords.</p>
{field('images', [
    ['Each build takes six minutes, though only code changes', 'The code is copied before the installation. Change the order and watch the cache lines in the output'],
    ['An image has grown to 3 GB', 'Look at the size of each layer. Use several stages, and delete temporary files in the same step in which they were made'],
    ['The same tag behaves differently on two servers', 'The tag was moved between two downloads. Use a new tag for each build, or the digest'],
    ['A password was found in an image', 'Change the password at once. Deleting the file in a later layer hides it and does not remove it']])}
<h3>Building again is not automatically the same</h3>
<p>Many believe that the Dockerfile is an exact recipe, so that the same file always gives the same image. It gives a similar one. The base image moves, libraries get new versions, and the clock is another one. That is why you should build once and carry the same finished image from the test into the live system. If you build again for the live system, you have tested one image and ship another.</p>
<p>What remains is a habit: put rare changes below and frequent ones on top, never lay a secret into any layer, and carry one built image through all stations.</p>
''', kw=['layer', 'overlayfs', 'whiteout', 'build cache', 'digest', 'tag', 'multi-stage build', 'dockerignore', 'Dockerfile order'])

K.lesson('walls', 'Walls made of views: namespaces', f'''
<h3>The hotel with the painted doors</h3>
<p>A hotel has one long corridor with a hundred rooms, one kitchen and one reception. The manager has an idea. Each guest gets a pair of glasses. Through them a guest sees only his own room, a sign with his own name above the entrance, and a telephone list on which only he stands, as number 1. He believes that he has rented a small private house. In truth he walks through the same corridor as everybody else, and the manager without glasses sees a hundred guests.</p>
<p>The glasses are called namespaces. The guest is a process, a running program. The manager is the kernel. A namespace changes nothing about the house. It changes what a process gets to see when it asks. The weak side of the picture is the wall. A guest could stumble over somebody he cannot see. In Linux this cannot happen, because every movement goes through the kernel, and the kernel gives no access to what lies outside the view.</p>
<h3>How a process learns anything at all</h3>
<p>A program cannot look around by itself. It must ask the kernel for everything: which files are there, which processes are running, give me port 80. Each of these questions is a system call. This is a wonderful place for a trick. If the kernel gives a different answer to this process, the process has no way to find out. No other computer has to be invented, as a virtual machine does. It is enough to change some answers.</p>
<p>Linux has eight kinds of namespaces, one for each kind of question. The most important ones are easy to name. The PID namespace holds the process numbers, so that the first process in it is number 1. The mount namespace holds the tree of files, and into it one puts the image. The network namespace has its own network cards, addresses and ports. The UTS namespace holds the name of the computer. The user namespace holds the user numbers, so that the administrator inside can be a nobody outside. The others are for messages between processes, for clocks and for the limits of the next lesson.</p>
{table(['Namespace', 'What is private in it', 'What you would notice'], [
    ['PID', 'Process numbers', 'The program sees only itself and its children'],
    ['Mount', 'The tree of files', 'It sees the files of the image'],
    ['Network', 'Cards, addresses, ports, routes', 'Two programs can both use port 80'],
    ['UTS', 'Host name', 'The machine seems to have another name'],
    ['User', 'User and group numbers', 'The administrator inside has no power outside'],
    ['IPC, cgroup, time', 'Messages between processes, limits, clocks', 'Rarely anything']])}
<h3>Four questions, with and without walls</h3>
<p>In the animation a process asks four questions, and you decide which walls exist. First play it with no walls at all, which is how every normal program lives. Then put up all four. Look at the bar at the bottom, which is the same each time.</p>
{viz('sdrwalls')}
<p>All four answers changed, and under them was still the same kernel. The third example shows that the walls are independent of each other. There the process had its own numbers and files and still shared the network, so port 80 was taken. This is no mistake. Kubernetes uses it on purpose, as you will see: some containers that belong together share their network and nothing else.</p>
<h3>Building a container by hand</h3>
<p>Now we do it in earnest. Linux has a small command called <code>unshare</code> that starts a program in new namespaces. The program below runs the same short look around twice, first in the normal way and then behind walls. It asks for the name of the machine, for its own process number, for the other programs and for the network cards. No Docker is involved.</p>
{real('box', BOX, {4: 'The program inside. It only asks and prints.', 6: 'In Linux every process has a folder in /proc, so this lists all that can be seen.', 14: 'We hide the real name of the build machine in the output.', 19: 'New namespaces for the name, the process numbers, the files and the network.', 20: 'Inside we show the new network, give the box a name and then become the real program.', 23: 'Outside, nothing has been renamed.'},
       why='It needs Linux and the rights of an administrator: sudo python3 box.py.', needs=())}
<p>Without walls the program saw the real name, had some large number and saw many other programs, among them everything that runs on the machine. Behind the walls the name was tea-shop, its own number was 1, and the list of all programs in the world had one entry, itself. The four network cards had shrunk to one. The card <code>lo</code> only leads back to the program itself, so this box has no connection to anybody. A container tool would now lay a virtual cable from the box to the machine.</p>
<p>The last line is a small proof. The program had renamed the computer, and outside nobody noticed. If you removed <code>--uts</code> from the list, the command would rename the whole machine, so please do not try that on a computer you need.</p>
<h3>Being number 1 is a duty</h3>
<p>Number 1 is a special number in Linux. The first process is supposed to clean up after dead children, and the signals that stop normal programs do nothing to it unless it has prepared for them. So a shop that runs as number 1 and does not handle the signal to stop will ignore it. After the patience of the tool is over, it is killed hard, in the middle of an order. The chapter on the anatomy of a service showed how to handle the signal and leave in peace. The form with brackets in the Dockerfile helps, too, because the signal goes directly to your program and not to a shell in between.</p>
<h3>How strong the walls are</h3>
<p>All containers of a machine ask the same kernel. If there is a fault in the kernel, a program may be able to look around its glasses. A wall of a virtual machine is made by the processor and is much stronger. So do not treat a container as a prison for programs you fear. Treat it as an orderly house for programs you know, and still close what you do not need.</p>
<p>The usual measures cost little. Run the program as a normal user and not as the administrator. Make its files read only. Take away the special rights that it does not need. Never put the control socket of Docker into a container, because whoever has it can start any container with any view, and that is the same as owning the machine.</p>
<h3>Containers do not contain by themselves</h3>
<p>The word suggests a closed steel box from a ship. Many teams therefore believe that whatever runs in a container is harmless. By default it can usually reach the whole network of the company, it may run as the administrator inside, and it shares the kernel with its neighbours. The namespaces give order. Safety comes from the rules you add on top.</p>
<p>So a container is nothing more than a process to which the kernel tells another story. That is the reason why it starts so quickly, and also the reason why it needs further protection.</p>
''', kw=['namespace', 'PID namespace', 'mount namespace', 'network namespace', 'user namespace', 'unshare', 'system call', 'PID 1', 'non-root', 'container security'])

K.lesson('limits', 'Limits that the kernel enforces: cgroups', f'''
<h3>One water tank for the whole house</h3>
<p>Ten families live in a house with one water tank on the roof. One family leaves the tap in the garden running all night, and in the morning nobody can make tea. Shouting does not help for long. So the owner puts a meter with a valve into each pipe. When a family has used its share for the hour, its water becomes a trickle until the next hour begins. The others do not notice anything.</p>
<p>The walls of the last lesson hide the families from one another. They do nothing about the tank. A process in its own namespaces can still eat all the memory of the machine and all of its processor time. For this Linux has a second tool, the control group, cgroup for short. A cgroup is a group of processes whose use is counted and can be limited. Water and processor time behave alike here, since you can hand them out in portions. Memory is different. You cannot give a program a trickle of memory that it already holds, and so the kernel must be harsher there.</p>
<h3>Two kinds of resources, two kinds of limits</h3>
<p>Processor time can be stretched. If a program has used up its share, the kernel lets it pause and wakes it later. It becomes slower and stays alive. This is called throttling. The kernel counts in short periods, usually of 100 milliseconds. A limit of half a processor means 50 ms of work in each such period.</p>
<p>Memory cannot be stretched. If a program has written 100 MB and may have no more, and wants another 10 MB, there is nothing left to give. The kernel first tries to free something, such as copies of files. If that is not enough, it ends a process of the group. The part of the kernel that does this is the out of memory killer, OOM killer, and in Kubernetes you will read the word OOMKilled. The program gets no chance to save anything.</p>
<h3>Both limits, for real</h3>
<p>The next program makes two cgroups directly through the files that Linux offers for this. Into the first one goes a hungry program that wants 200 MB and may have 100. Into the second one goes a busy one that calculates without a pause for three seconds on the clock. It runs three times, with a whole processor, a half and a fifth. We measure how much work it really got.</p>
{real('limits', LIMITS, {5: 'Newer systems have cgroup version 2 with other file names. The recording was made with version 1.', 9: 'Version 2 must first be told which kinds of limits the groups below may use.', 20: 'The child waits for a line of input, so that it is in the group before it starts to work.', 28: 'The bytes are really written, so that they really occupy memory.', 32: 'The limit is one number in one file.', 43: 'process_time counts only the time in which the program really had a processor.', 46: 'So many thousandths of a second of work in each tenth of a second.', 51: 'The kernel counts how many periods ended with a forced pause.'},
       why='It needs Linux and the rights of an administrator: sudo python3 limits.py.', needs=())}
<p>The hungry program reported 90 MB and was then ended by the signal SIGKILL. It did not reach 100, because the program itself also needs some megabytes before it stores anything, and they count as well. Notice what is missing. There is no error message and no last line in a log. A program that is killed like this simply stops in the middle of a word. If you find a service that has gone without a word, this should be your first suspicion.</p>
<p>The busy program ran for three seconds in each case. With 100 of 100 ms it got about 3.0 seconds of work. With 50 it got about 1.6, a little more than the half that you would calculate, and with 20 about 0.6. It was stopped often in both cases and hardly ever in the first. It was not told about it either. From its own point of view the clock jumped forward ten times per second. If you raise the limit of the hungry program to 300 MB, it will reach 200 and end in peace.</p>
<h3>Why a limited program is slow in jumps</h3>
<p>Let us calculate one unlucky request by hand. A service may use half a processor, 50 ms in each 100 ms. The request needs 60 ms of calculating. The first 50 ms run at full speed. Then the share is used up, and the service sleeps for the other 50 ms. In the next period the last 10 ms are done. The customer waited 110 ms for 60 ms of work.</p>
<p>It gets worse with threads, the lines of work inside a program. With five threads that calculate at the same time, the 50 ms are used up after 10 ms on the clock. Then all five sleep for 90 ms. On the dashboard the average use over a minute may look low, since most seconds are quiet, and still the slowest requests are terrible. That is why you should watch the count of throttled periods and not only the average.</p>
{story('Slow answers at low use', 'December 2019, Indeed', '<p>Indeed, a search engine for jobs, saw its slowest answers become much slower after an update of the kernel, although the services used little processor time. They found that the services were throttled far too often. A change in Linux 4.18 had repaired one fault in the counting and brought in another one: shares of time that were given to a processor core and not used quickly were lost. Together with others they brought a correction into the kernel. In one of their applications the worst answer time fell from over two seconds to 30 milliseconds. The case shows how far down a cause can lie. The code of the service was fine, and the limit was fine as well.</p>', 'https://engineering.indeedblog.com/blog/2019/12/unthrottled-fixing-cpu-limits-in-the-cloud/')}
<h3>Asking for something is not the same as a limit</h3>
<p>Kubernetes, which comes next, knows two numbers for each resource, and mixing them up is one of the most common mistakes. The request says how much a program needs. It is used to find a machine with enough free room, and it is a promise to the program. The limit says how much it may have at most, and this is what the kernel enforces.</p>
<p>For memory it is wise to set both to the same number. Memory that was given away cannot be taken back without killing somebody, so a promise that is smaller than the limit is a bet that not all will want it at once. For processor time many teams set a request and no limit. When the machine is busy, the kernel divides the time in proportion to the requests, so nobody starves. When it is quiet, a program may use what is lying around, and nobody is throttled for nothing. If you sell exact shares or want the same speed every day, set the limit too.</p>
{table(['', 'Processor', 'Memory'], [
    ['Written as', '250m is a quarter of a core', '256Mi is about 268 million bytes'],
    ['Too low a request', 'Slow when the machine is busy', 'Placed on a machine that is too full'],
    ['Limit reached', 'Throttled, slower, alive', 'Killed, started again'],
    ['Good first choice', 'Request from measurement, often no limit', 'Request = limit, with a reserve above the measured peak']])}
<p>To find the numbers, let the service run for a week, look at the highest use of memory and at the normal use of processor time, and add a reserve. Guessing is expensive in both directions. Too much is paid for and lies idle, and too little shows itself on the busiest day.</p>
<h3>Programs that do not know their limit</h3>
<p>Some programs look at the machine and not at their group. They see 64 cores and start 64 threads, though they may use half a core. They see 256 GB of memory and make a large cache. Modern versions of many languages read the cgroup, but not all of them and not in every setting. So look once at what your runtime believes to have, and set it by hand if it is wrong.</p>
<h3>More memory is not always the cure</h3>
<p>When a container is killed for its memory, the quick reaction is to double the limit. Sometimes that is right. But if the program leaks, which means that it forgets to give back memory, a doubled limit only doubles the time until the next death. Look at the curve first. A curve that rises and then stays flat needs a larger limit. A curve that rises all day like a staircase needs a repair.</p>
<p>In short: processor time over the limit makes you slow, memory over the limit makes you dead, and in both cases nobody tells your program.</p>
''', kw=['cgroup', 'CPU throttling', 'cpu.max', 'memory.max', 'OOM killer', 'OOMKilled', 'request', 'limit', 'CFS quota', 'Indeed'])

K.lesson('cluster', 'Many machines, one wish: pods, nodes and the control loop', f'''
<h3>The harbour master</h3>
<p>A small harbour has three ships, and the captain tells each box where to go. Then the harbour grows to two hundred ships and ten thousand boxes. Nobody can call out each box any more. So the harbour gets an office. The merchants write on a sheet what they want: four boxes of tea must always be on the way. The office looks at the ships, sees which one has room and gives the orders. If a ship sinks, the office notices that only three boxes of tea are left and sends a fourth one. The merchant sleeps.</p>
<p>Kubernetes is such an office for containers. The ships are the machines, and they are called nodes. The sheet of paper is a file, and in it stands not what to do but how it should be. The office is the control plane. A real office is made of people who think. This one is made of many small programs, each of which can only compare two numbers and act, and that turns out to be its strength.</p>
<h3>Why a list of commands is not enough</h3>
<p>With ten containers you can write a script: start this one here, start that one there. At night a machine dies. The script has long finished, and nobody runs it again. You could write a second script for this case, and a third one for the case that a container dies on a healthy machine, and a fourth one for a machine that comes back. The number of cases grows faster than you can write.</p>
<p>The other way is to describe the goal and let a loop compare it with the world, again and again. Every few seconds a program asks what should be there and what is there, and closes the gap. It does not need to know why there is a gap. A dead machine, a crash, a new wish or a typing error, all of these look the same to it: a number that is too small. This is called a control loop, and the state you wrote down is the desired state. The thermostat in your living room works like this.</p>
<h3>Watch the loop</h3>
<p>In the animation you wish for three copies. Then copies die, and you change your mind twice. After each event the loop compares. Pay attention to what you have to do when a copy dies.</p>
{viz('sdrloop')}
<p>When a copy died, you did nothing, and nobody was told. The loop saw two instead of three and started one. When you changed the wish, you did not start or stop anything either. You changed a number. Notice that the new copy got a new number and was not the old one brought back to life. In this world copies are not repaired. They are replaced.</p>
<h3>The pod, the smallest thing that is placed</h3>
<p>Kubernetes does not place single containers. It places pods. A pod is one container or a few that belong together so closely that they must be on the same machine. They share the network, so they reach each other at localhost, and they can share folders. In most cases a pod has exactly one container. A second one is a helper beside it, called a sidecar, for example one that sends the logs away or one that encrypts the network traffic.</p>
<p>Each pod gets its own address in the network of the cluster, and every pod can reach every other one by it. That sounds small and is a relief, because no two services have to argue about port 8080. But the address lives only as long as the pod. When a pod is replaced, the new one has a new address. The next lesson shows what follows from that.</p>
<h3>Who does what in the office</h3>
<p>The control plane has a few parts, and each does one job. The API server is the counter where all wishes and all news are handed in. Nobody talks to anybody in any other way. The store behind it is etcd, which you met in the chapter on consensus. It keeps the desired state safely on several machines. The scheduler looks for pods that have no machine yet and finds one for each. The controllers run the loops. On each node there is a kubelet, the foreman of the machine. He sees in the API server which pods were given to his machine, starts their containers and reports how they are.</p>
{steps('What happens after you hand in a wish for four copies', [
    'The API server checks the sheet and stores it in etcd. At this moment nothing runs, only the wish exists.',
    'A controller compares: four wanted, none there. It creates four entries for pods, still without a machine.',
    'The scheduler sees four pods without a machine. For each it finds a node with enough free room and writes the name of the node into the entry.',
    'The kubelet on that node sees a pod with its own name on it. It fetches the image and starts the container with its namespaces and limits.',
    'The kubelet asks the program whether it is ready and reports the answer to the API server.',
    'The controller compares again: four wanted, four there. It goes on comparing for ever.'])}
<h3>Finding a place</h3>
<p>The scheduler packs suitcases. It knows how much each machine has and how much the pods on it have asked for. A new pod fits if its request is not larger than what is free on one single machine. The animation places seven pods on three machines. Keep an eye on the last one, and then on the second example, with the large pod first.</p>
{viz('sdrsched')}
<p>In the first run the last pod wanted 3 cores. The machines had 2, 1.5 and 1.5 free, so 5 in all, and still no place was large enough. The pod stays in the state Pending until room appears. In the second run the large one came first and all seven found a place. The scheduler cannot look into the future, so large pods and full clusters do not go together well. You can also see that it counts requests and not real use. A machine can be full on paper and idle in truth, if everybody has asked for too much.</p>
<p>You can give it more hints. Copies of the same service should not all lie on the same machine or in the same zone, or one power cut takes all of them. Databases may need machines with fast disks. Important pods may push out unimportant ones when there is no room.</p>
<h3>Where the idea comes from</h3>
<p>Google had run its services in this way for many years before Kubernetes appeared. In 2015 it described its system Borg, which ran hundreds of thousands of jobs, reached a high use of its machines by packing them tightly, and took a description of the goal in place of a list of commands. Kubernetes took up these ideas and made them available to everybody.</p>
<h3>What it costs</h3>
<p>Kubernetes solves the problem of many services on many machines. If you have two services on one machine, you do not have this problem. You would get a store, a scheduler, a network layer and a new language of yaml files in exchange for nothing. There are simpler ways to begin: a service of your cloud that runs one container for you and keeps it alive, or a single machine with a small tool that starts your containers again. A good moment to move is when you have a dozen services and a few people who can look after the platform.</p>
<p>The control plane can fail as well. As you learned in the last chapter, a good design goes on when the office is closed. The containers that run keep running, and the network rules stay. But nothing is healed and nothing new is started.</p>
<h3>Kubernetes does not make a program reliable</h3>
<p>It restarts what has died and replaces what is lost. It cannot help a service that keeps its shopping carts in memory, for every replacement loses them. It cannot help a service that needs ten minutes to start, or one that gives wrong answers with a smile. The loop is only as good as the program that it starts again.</p>
<p>The thought to keep is the direction of the work. You no longer say what shall be done. You say how it shall be, and a loop takes care that it stays so.</p>
''', kw=['Kubernetes', 'pod', 'node', 'control plane', 'etcd', 'scheduler', 'kubelet', 'desired state', 'control loop', 'sidecar', 'Borg', 'Pending'])

K.lesson('deploy', 'A fixed address and a change without a pause', f'''
<h3>The information desk</h3>
<p>A bank has six counters. The staff change all day. Mr Rao goes to lunch, and Mrs Weber comes from her break. A customer does not need to know any of this. He goes to the desk at the entrance and says that he wants to pay in some money, and the desk sends him to a counter that is open right now. If a counter closes, the desk stops sending people there. New employees sit down first, log in, arrange their pens and then raise a small green flag. Only then does the desk send the first customer.</p>
<p>The counters are pods, which come and go. The desk is a Service, a fixed name and address in front of a changing group. The green flag is the readiness probe. In the bank the desk sees the flags with its own eyes. In a cluster the news needs a moment to reach every machine, and this small delay causes one of the classic mistakes that you will find below.</p>
<h3>Service: one name for a changing group</h3>
<p>Each new pod has a new address. If the cart service had the addresses of the shop in its settings, they would be wrong after each release. So a Service gets one address that does not change, and a name in the DNS of the cluster, such as tea-shop. It does not have a list of pods either. It has a rule: all pods with the label app = tea-shop belong to me. A label is a small note that you stick on a pod. Whoever has the note is in the group.</p>
<p>Behind it, every machine has rules in its network layer that turn a packet for the address of the Service into a packet for one of the ready pods. In the standard setting no program in the middle handles the packets. The kernel does it. This is a load balancer of layer 4, as you know it from the chapter on load balancing, with all its habits. It chooses a pod for a connection and not for a single request. A client that holds one connection for a day always talks to the same pod.</p>
<h3>Deployment: from one version to the next</h3>
<p>For copies of a service you write a Deployment. It holds the number of copies and the description of a pod. When you change the description, for example the version of the image, it replaces the old pods with new ones, a few at a time. This is a rolling update. Two numbers steer it. The first one, maxSurge, says how many extra pods may exist for a while. The other one, maxUnavailable, says how many may be missing. Both are 25 percent if you say nothing.</p>
<p>In the animation four copies are replaced. First one extra copy is allowed and none may be missing. In the second example the new version is broken. Watch what the loop does then, and what the customers notice.</p>
{viz('sdrroll')}
<p>In the first run there were always four copies that could serve, and for a moment five existed. In the second run the first new copy never became ready. So no old copy was stopped, and the change came to a halt with four old copies in service. The customers noticed nothing. That is the greatest gift of the whole machine, and it hangs on one condition: the readiness probe must tell the truth. A new version that says it is ready and then answers with errors is rolled out to the end without hesitation.</p>
<h3>Three questions that are not the same</h3>
<p>Kubernetes can ask a container three questions, and you met them in the chapter on the anatomy of a service. The startup probe asks whether the program has finished starting. Until it says yes, the other two are not asked. The readiness probe asks whether it can take customers now. If it says no, the pod gets no traffic and is left in peace. The liveness probe asks whether it is stuck in a way that only a restart can cure. If it says no three times in a row, the container is restarted.</p>
<p>The default values are worth knowing: a question every 10 seconds, one second of patience for the answer, and three failures in a row before anything happens. One second is short. A service that is slow under load may fail its liveness probe exactly when it has the most customers. Then it is restarted, and the load falls on the others, who fail next. So keep the liveness probe very simple, never ask the database in it, and give it more patience.</p>
<h3>A small Kubernetes in one file</h3>
<p>The next program is a tiny Deployment and Service made of real web servers. Three copies of version 1 run while customers keep asking. Then they are replaced one by one. A new copy needs 0.6 seconds to warm up and answers 503 until then. In the first pass a new copy gets on the list at once. In the second pass it gets on the list only when its probe says yes.</p>
{real('rollout', ROLLOUT, {14: 'While it warms up, the server answers 503: not now.', 40: 'The readiness probe is an ordinary request, and 200 means ready.', 49: 'The list is the Service. Customers only ever ask copies on this list.', 57: 'The customers go round the list, one copy after another.', 67: 'The new copy starts beside the old one, so for a moment there are four.', 69: 'The only difference between the two passes.', 70: 'The old copy leaves the list first and is stopped a moment later.'},
       why='It starts twelve small web servers and sends requests to them.', needs=('http',))}
<p>Both passes went from version 1 to version 2, and in both of them customers were served by both versions for a while. Without the probe, dozens of requests failed, because a third of the customers was sent to a copy that was still warming up. With the probe not a single one failed. The new version is the same, the speed of the change is nearly the same, and one line of code makes the difference.</p>
<p>The mixture of versions is normal and important. During each rolling update old and new copies answer side by side. So the new version must understand what the old one has written, and the other way round. The chapter on encoding and the one on changing data without a pause deal with this.</p>
<h3>The same as a file for Kubernetes</h3>
<p>Here is the real thing, one Deployment and one Service. After the program above you know each of its parts.</p>
{cfg('shop.yaml', DEPLOY, {6: 'The wish: four copies.', 7: 'The Deployment looks after pods with this label.', 11: 'One extra copy for a while, and none may be missing.', 19: 'After the signal to stop, a pod has 30 seconds to finish.', 22: 'One exact version, never latest.', 26: 'A quarter of a core and 256 MB are promised, and the scheduler counts with them.', 29: 'Memory is also limited to the same number.', 31: 'Up to 24 × 5 = 120 seconds to start.', 35: 'May I send customers now.', 38: 'Do I have to restart you.', 47: 'The Service finds its pods by this label and not by a list.', 50: 'Customers use port 80, and the pods listen on 8080.'})}
{cfg('The six commands for every day', KUBECTL, {1: 'The same command creates and changes. Kubernetes compares the file with what is there.', 3: 'Use it in your release script. It ends with an error if the rollout gets stuck.', 4: 'The old description is still stored, so the way back is quick.', 5: 'Pending, a wrong image name and killed containers are all explained in the events.', 6: 'After a crash the current log is empty. The old one is what you want.'}, lang='bash')}
<h3>The gap when a pod leaves</h3>
<p>When a pod is to go, two things happen at the same time. The pod gets the signal to stop, and the news that it no longer belongs to the group travels to all machines. If the program closes its door at once, some machines still send customers to it, and they find a closed door. So a well behaved program goes on serving for some seconds after the signal, then finishes what is running, then ends. You saw this in the chapter on the anatomy of a service. Kubernetes gives 30 seconds for all of it and then kills.</p>
{field('deployments', [
    ['A pod is Pending for minutes', 'No machine has room for its request. Look at the events, then make the request honest or add a machine'],
    ['CrashLoopBackOff', 'The container ends again and again, and Kubernetes waits longer each time, up to five minutes. Read the log of the previous container'],
    ['A handful of errors at each release', 'The pod closes its door before the news has spread. Let it wait a few seconds first'],
    ['After an incident all pods restart in circles', 'The liveness probe is too strict or asks another service. Make it simple and patient']])}
<h3>Healthy pods do not mean a healthy release</h3>
<p>A rollout that ended without an error proves that the new copies started and said yes. It does not prove that customers can pay. A mistake in the logic passes every probe. That is why real teams send a small share of the customers to the new version first and compare the errors and the orders, as the chapter on safe releases describes. A rolling update is the vehicle. It does not know whether it drives in the right direction.</p>
<p>So the pieces fit together like this. Labels say who belongs to the group, the readiness flag says who may be asked, and the Deployment changes the group so slowly that nobody notices.</p>
{see('system-design', 'sd-backend-anatomy', 'Anatomy of a production service', 'How to write the probes and the orderly farewell inside your own program.')}
''', kw=['Deployment', 'Service', 'label', 'selector', 'rolling update', 'maxSurge', 'maxUnavailable', 'readiness probe', 'liveness probe', 'startup probe', 'CrashLoopBackOff', 'kubectl'])

K.lesson('scale', 'Growing and shrinking by a simple rule', f'''
<h3>Opening another till</h3>
<p>In a supermarket two tills are open. The manager has a rule. There should be about four people in each queue. She sees eight in each, twice as many as she wants, so she opens twice as many tills. Later there are two in each queue, half of what she wants, so she closes half of them. She does not need to know how many customers live in the town. She only compares what she sees with what she wants.</p>
<p>The Horizontal Pod Autoscaler, HPA, does the same with pods. The tills are the pods, and the length of the queue is usually the use of the processor. Horizontal means that it adds copies and does not make a single one larger. There is one difference to the shop. A till opens in ten seconds. A new pod may need a new machine first, then the image, then a warm start, so its help arrives minutes late.</p>
<h3>The rule and its number</h3>
<p>You choose a target, for example 60 percent. It is a share of the processor time that the pod has requested, so without a request there is no percentage, and the autoscaler cannot work. Then it calculates by a rule that fits on one line.</p>
{fx('Copies that the autoscaler wants', '<p>wanted = round up (copies now × measured value ÷ target)</p>', 'If the measured value is within 10 percent of the target, nothing happens.', key=True)}
<p>Take 3 pods with a target of 60 percent, and measure 140 percent. That is possible, since a pod may use more than it asked for. 140 ÷ 60 is 2.33, and 3 × 2.33 is 7. So seven pods are wanted. If the traffic stays the same, each of them will then be at 3 × 140 ÷ 7 = 60 percent, which is the target. The rule finds the right number in one step, as long as the work divides evenly.</p>
<p>Why not a target of 90 percent, which would be cheaper? Because of the delay. While new pods are on their way, the old ones must carry the growth alone. With 60 percent the traffic can grow by two thirds before they are full. With 90 percent it can grow by one ninth. The target is not a wish for thrift. It is the reserve for the minutes in which help is coming.</p>
<h3>Eight minutes of a sale</h3>
<p>The program follows the rule for eight minutes. The traffic is quiet, then a sale begins, then it is over. Each pod uses one percent of its request for one request per second, so the percentages are easy to check.</p>
{run('hpa')}
<p>In the first three minutes the use is between 50 and 63 percent. In the first of them the ratio is 0.83, so fewer pods are thinkable, but 3 × 0.83 = 2.5 is rounded up to 3 again. In the third minute the ratio of 1.06 is within the ten percent, and nothing happens. Then come 420 requests, the pods are at 140 percent, and 7 are wanted. But in the next minute 900 requests arrive, and the seven are at 129 percent again. Only with 16 pods is it calm. For two minutes the pods had more to do than they had asked for. That is the price of a rule that looks back.</p>
<p>At the end it goes down from 16 to 7 and then to 2. The real autoscaler is more careful there. It remembers the last five minutes and takes the highest number from them, so that it does not send pods away which it needs again a moment later. If you change <code>target</code> to 90, the program works with fewer pods from the second minute on, and the peak of the use becomes higher.</p>
{cfg('hpa.yaml', HPAYAML, {6: 'Which Deployment is to be changed.', 10: 'Never fewer than four, so that one lost machine does no harm.', 11: 'Never more than 20. This protects the database behind it, and your bill.', 18: 'Percent of the requested processor time, on average over all pods.'})}
<h3>When the rule cannot help</h3>
<p>More copies help only if the copies are the narrow place. If all of them wait for the same database, sixteen pods wait just as long as three, and together they open five times as many connections to it. Then the autoscaler makes the trouble worse. The processor use is low in such a case, since waiting costs no processor time, and so it may not even react. A queue that is getting longer would be the better signal here. The next chapter deals with the choice of signals and with the money.</p>
<p>The machines are a second limit. If no node has room for the new pods, they stay Pending. A second loop can then order new machines from the cloud and give them back later. A new machine needs a minute or more. Many teams keep a few empty places ready for that reason, held by pods that do nothing and may be pushed out at any time.</p>
<h3>What an upgrade can teach</h3>
{story('314 minutes on Pi Day', '14 March 2023, Reddit', '<p>Reddit upgraded one of its clusters from Kubernetes 1.23 to 1.24, and soon the whole site was down for 314 minutes. The new version had dropped an old label on the machines of the control plane. A setting of the network layer, made years before, chose its most important nodes by exactly this label. After the upgrade it found none, and the pods could no longer reach one another. Nobody in the team knew that this setting existed, since it had been made by hand and was in no file. They went back by restoring a backup of the control plane, with instructions that were out of date and that had never been used on a live cluster. The outage ended, and the lessons they name are to describe everything in files, to make the clusters alike, and to practise the restore.</p>', 'https://www.reddit.com/r/RedditEng/comments/11xx5o0/')}
<p>The story joins this chapter with the last one. A label is a loose coupling, and that is its beauty. But nobody warns you when the last pod or machine with that label disappears. And a cluster is a system with a backup and a restore like any other.</p>
<h3>Do you need it</h3>
{table(['Situation', 'A good first choice'], [
    ['One or two services, one team', 'A service of the cloud that runs containers for you, or one machine and a backup of it'],
    ['A dozen services, steady traffic', 'A managed Kubernetes, where the provider looks after the control plane'],
    ['Hundreds of services, own platform team', 'Several clusters, built from the same files'],
    ['A large database', 'A managed database outside the cluster, as long as you have the choice']])}
<p>Read the table from the top and stop at the first line that fits. Moving from a container on a simple service to Kubernetes later is not hard, because the image stays the same. The way in the other direction is mostly blocked by pride.</p>
{ladder(
    '<p>A container is a program that travels with all it needs. An office for many machines keeps the wished number of them running.</p>',
    '<p>Write a Dockerfile with rare changes first, run as a normal user, set requests, limits and probes, and hand in a wish instead of commands.</p>',
    '<p>Namespaces change what a process sees and cgroups change what it gets. Processor time is throttled and memory is killed. A rollout is only as honest as the readiness probe.</p>',
    '<p>Everything is a loop over a stored desired state. Such loops heal unknown failures, and they also carry out a wrong wish everywhere within seconds, so changes to the state need the same care as code.</p>')}
{setup('A cluster on your own computer', [
    ('Windows', 'Install Docker Desktop with the WSL 2 option. Then install kind and kubectl, for example with <code>winget install Kubernetes.kind Kubernetes.kubectl</code>.'),
    ('macOS', 'Install Docker Desktop, then <code>brew install kind kubectl</code>.'),
    ('Linux', 'Install Docker Engine from the pages of Docker, then download kind and kubectl from their official pages.'),
    ('Start and remove', '<code>kind create cluster</code> makes a small cluster inside Docker. <code>kind delete cluster</code> removes it.')])}
{lab('Break a cluster on purpose', 'Make a cluster with kind and use the image nginx:1.29 with port 80 for a Deployment with four copies and a Service. Remove the probes or point them to the path / first. Then do three things and write down what you see with kubectl get pods. Delete one pod by hand. Change the image to a tag that does not exist and run kubectl rollout status, then undo it. Set the memory limit to 6Mi and read the reason in kubectl describe pods. On Linux you can also run box.py, limits.py and layers.py with sudo and find the same three ideas without any cluster.')}
{grow('Put one of your own small programs into an image and run it with a memory limit.', 'Write the Deployment for it with three honest probes and roll out a broken version on purpose.', 'Measure requests and real use of one cluster for a week and make the requests honest.')}
<h3>Autoscaling is no plan for a sudden crowd</h3>
<p>Many hope that the autoscaler will catch everything, so that nobody has to think about capacity. It follows slow waves well, such as morning and evening. A crowd that arrives within thirty seconds is faster than any new pod. For this you need a reserve that is already running, a queue, or a polite refusal for some of the visitors. And if you know the date of the sale, simply raise the lowest number an hour before.</p>
<p>That closes the circle of this chapter. A file describes the image, a file describes the wish, and a handful of simple loops do the rest, as long as you give them honest numbers.</p>
''', kw=['autoscaling', 'HPA', 'target utilization', 'stabilization window', 'cluster autoscaler', 'minReplicas', 'maxReplicas', 'Reddit Pi Day', 'managed Kubernetes', 'kind'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Image and container</b>: the image is a fixed pack of files, and the container is a process started from it. Replace, never repair.',
    '<b>Layers</b>: each instruction leaves one. After the first changed layer all above are built again, so copy the code last.',
    '<b>Namespaces</b>: they change what a process sees. One kernel serves all, so the wall is weaker than that of a virtual machine.',
    '<b>Cgroups</b>: processor time above the limit makes slow, memory above the limit kills without a word.',
    '<b>Control loop</b>: write down the desired state, and small programs compare and close the gap for ever.',
    '<b>Service and Deployment</b>: labels make the group, readiness gives the green light, and a rolling update changes a few at a time.',
    '<b>Autoscaler</b>: copies now × measured ÷ target, rounded up. The target is the reserve for the time until help arrives.'],
    'Next: what all these machines cost, and how to choose among them.')}
{files('Two tasks: place pods on machines, and work out one step of a rolling update.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the difference between an image and a container?', ['There is none', 'The image is the packed set of files, the container is a process started from it', 'The image runs, the container is stored', 'The container is a small virtual machine made from the image'], 1, 'Recipe and meal.', 'One image can give a hundred containers. The third answer has the two reversed. The last one is a widespread picture, but no second operating system starts.')
K.quiz('e', 'What do all containers on one machine share?', ['The files', 'The kernel', 'The process numbers', 'Nothing'], 1, 'The purple bar at the bottom.', 'Files and process numbers are private through namespaces. The kernel is common to all of them, which makes them light and also makes the wall weaker.')
K.quiz('e', 'A container uses more memory than its limit. What happens usually?', ['It becomes slower', 'The kernel kills it', 'It gets more memory from its neighbour', 'It gets an error message and goes on'], 1, 'You cannot give a trickle of memory.', 'Being slowed down is what happens with processor time. Memory cannot be stretched, so a process is ended with SIGKILL and has no chance to write a message.')
K.quiz('e', 'A pod of a Deployment with four copies is deleted by hand. What follows?', ['Three copies remain', 'The controller sees three instead of four and starts a new one', 'The Deployment is deleted, too', 'An administrator must start it again'], 1, 'The thermostat.', 'The wish still says four. The loop closes the gap without asking why there is one. To have three copies you must change the wish.')
K.quiz('m', 'You change one line of code, and the build installs all libraries again. What is the likely reason?', ['The cache is broken', 'The code is copied before the installation step', 'The base image has changed', 'The registry is slow'], 1, 'After the first new layer everything above is new.', 'The copied files changed, so that layer and all above it are built again. Copy the list of libraries alone, install, and copy the code last. A new base image would have the same effect, but it does not happen with each change of the code.')
K.quiz('m', 'A password was copied into the image in step 4 and deleted in step 5. Is it safe?', ['Yes, step 5 removed it', 'No, it is still in the layer of step 4', 'Yes, if the image is small', 'No, but only until the container starts'], 1, 'Paper glued over a house.', 'A later layer can only hide what is below. Everybody who has the image can open the layer of step 4. Change the password and give secrets to the program when it starts.')
K.quiz('m', 'All machines together have 5 cores free, and a pod asks for 3. Why can it still be Pending?', ['Pending is normal for an hour', 'No single machine has 3 cores free', 'Pods may ask for at most 2 cores', 'The image is too large'], 1, 'The suitcase must fit into one car.', 'A pod is never divided over machines. Free room in small pieces is of no use to a large pod. A smaller request or one more machine would help.')
K.quiz('m', 'What does Kubernetes do when a readiness probe fails?', ['It restarts the container', 'It stops sending traffic to the pod and leaves it running', 'It deletes the Service', 'It moves the pod to another machine'], 1, 'The green flag is taken down.', 'Restarting is the answer to a failed liveness probe. The two are mixed up very often, and then a short overload leads to restarts.')
K.quiz('h', 'A service may use 0.5 cores, counted in periods of 100 ms. A request needs 60 ms of calculating on one thread, starting at the beginning of a period. After how many milliseconds is it done?', ['60', '110', '120', '160'], 1, '50 ms of work, then a pause, then the rest.', 'It works 50 ms, sleeps 50 ms, and works the last 10 ms in the next period: 110 ms. 120 is the result if you think of a processor with half the speed, but the kernel gives full speed in portions.')
K.quiz('h', 'A new version starts, says it is ready and then answers each order with an error. What does a rolling update do?', ['It stops at the first new pod', 'It replaces all pods, since every probe says yes', 'It goes back by itself', 'It keeps half of the old pods'], 1, 'What does the loop know?', 'The loop sees only the probes. Stopping would need a probe that fails. To find wrong answers you need measurements of the errors and a release to a small share of customers first.')
K.quiz('h', '4 pods run at 90 percent of their request, and the target is 60 percent. How many pods does the autoscaler want?', ['5', '6', '7', '8'], 1, '4 × 90 ÷ 60.', '4 × 1.5 = 6. The value 7 comes from adding a safe extra one, and 5 from adding pods one by one. The rule jumps directly to the number that fits.')
K.quiz('x', 'Slow answers, low average use of the processor, and a processor limit is set. What do you look at first?', ['The size of the image', 'The count of throttled periods of the container', 'The number of Services', 'The tag of the image'], 1, 'Averages hide the pauses.', 'Short bursts use up the share of one period, and the program sleeps for the rest of it. The average over a minute stays low. Image and tag have no influence on the speed of a running program.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', '6 pods run at 80 percent, and the target is 50 percent. How many pods does the autoscaler want?', '10', 'Copies × measured ÷ target, rounded up.', ['80 ÷ 50 = 1.6.', '6 × 1.6 = 9.6.', eq('rounded up: 10')], check=10)
K.calc('e', 'A startup probe asks every 5 seconds and may fail 24 times. How many seconds may the program take to start?', '120', 'Tries × pause.', ['24 tries.', 'One every 5 seconds.', eq('24 × 5 = 120 seconds')], check=120)
K.calc('m', 'Thirty images have 150 MB of layers in common and 40 MB of their own each. How many MB are needed on one machine that has all of them?', '1350', 'The common layers are stored once.', ['Common: 150 MB, once.', 'Own: 30 × 40 = 1,200 MB.', eq('150 + 1,200 = 1,350 MB')], check=1350)
K.calc('m', 'A Deployment has 10 copies, maxSurge 25 percent (rounded up) and maxUnavailable 25 percent (rounded down). How many pods can exist at most during the update?', '13', 'Only the surge counts for the highest number.', ['25 percent of 10 = 2.5.', 'Rounded up: 3 extra pods.', eq('10 + 3 = 13')], check=13)
K.calc('m', 'A machine has 8 cores. Pods ask for 0.75 cores each, and 0.5 cores are reserved for the system. How many pods fit by processor?', '10', 'Take off the reserve first.', ['8 − 0.5 = 7.5 cores.', '7.5 ÷ 0.75 = 10.', eq('10 pods')], check=10)
K.calc('h', 'A container may use 200 ms of processor time per 100 ms, so two cores. It has 8 threads that all calculate. How many milliseconds of each 100 does it sleep?', '75', 'How long does the share last?', ['8 threads use 8 ms per millisecond on the clock.', '200 ÷ 8 = 25 ms until the share is gone.', eq('100 − 25 = 75 ms')], check=75)
K.calc('h', 'New pods need 3 minutes to help. Traffic grows by 15 percent of today\u2019s value each minute. What is the highest use in percent at which the pods may run today, so that they reach at most 100 percent before help arrives? (one decimal)', '69.0', 'After three minutes there is 45 percent more.', ['Growth: 3 × 15 = 45 percent, so a factor of 1.45.', 'use × 1.45 ≤ 100.', eq('100 ÷ 1.45 = 69.0 percent')], check=69.0, tol=0.05)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('place', 'm', 'A scheduler in ten lines',
         '<p>Write <code>place(nodes, pods)</code>. nodes is a list with the free cores of each machine, in thousandths of a core. pods is a list of requests in the order of their arrival, in the same unit. Put each pod on the machine with the most free room. If two are equal, take the first one. If it does not fit there, it fits nowhere and stays without a place. Return a list with the number of the machine for each pod, counted from 0, or None for a pod without a place. Do not change the list nodes that you were given.</p>',
         '''
def place(nodes, pods):
    # your code here
    return []
''', [('place([4000, 4000], [1000, 1000, 3000, 3000])', [0, 1, 0, 1]), ('place([4000, 4000, 4000], [1000, 1500, 1000, 1000, 1500, 1000, 3000])', [0, 1, 2, 0, 2, 1, None]), ('place([], [100])', [None]), ('place([500], [500, 1])', [0, None])],
         '''
def place(nodes, pods):
    free = list(nodes)
    result = []
    for need in pods:
        best = max(range(len(free)), key=lambda i: free[i], default=None)
        if best is None or free[best] < need:
            result.append(None)
        else:
            free[best] -= need
            result.append(best)
    return result
''', 'max with a key returns the first of equal machines, and it accepts a default for an empty list.', '<p>The second test is the list of the animation. The last pod stays outside although 5 cores are free in all. The real scheduler looks at much more than free cores, but the core of it is this loop: throw out the machines that do not fit, give points to the rest, take the best.</p>')
K.assign('roll', 'm', 'One step of a rolling update',
         '<p>Write <code>next_step(wanted, surge, missing, old, new_ready, new_starting)</code>. The numbers say how many pods are wanted, how many extra ones are allowed, how many ready ones may be missing, how many old pods run (all of them are ready), and how many new pods are ready or still starting. Return a pair: how many old pods may be stopped now, and how many new ones may be started after that. At least wanted − missing ready pods must remain. All pods together may be at most wanted + surge. There are never more than wanted new pods in all.</p>',
         '''
def next_step(wanted, surge, missing, old, new_ready, new_starting):
    # your code here
    return (0, 0)
''', [('next_step(4, 1, 0, 4, 0, 0)', (0, 1)), ('next_step(4, 1, 0, 4, 0, 1)', (0, 0)), ('next_step(4, 1, 0, 4, 1, 0)', (1, 1)), ('next_step(4, 0, 1, 4, 0, 0)', (1, 1)), ('next_step(4, 1, 0, 1, 4, 0)', (1, 0))],
         '''
def next_step(wanted, surge, missing, old, new_ready, new_starting):
    stop = max(0, min(old, old + new_ready - (wanted - missing)))
    left = old - stop
    start = min(wanted - new_ready - new_starting, wanted + surge - left - new_ready - new_starting)
    return (stop, max(0, start))
''', 'First count how many ready pods are more than you need.', '<p>The second test is the broken release. One new pod is starting, and as long as it is not ready the answer is (0, 0), today and tomorrow. Nothing was programmed for the case of a bad version. The rollout stops all by itself, because the rule about ready pods is never fulfilled.</p>')

K.must('Container', 'A normal process with its own view (namespaces) and limits (cgroups), started from the files of an image. It shares the kernel.')
K.must('Layers', 'Each instruction makes one layer. From the first changed one on, all are built again. Rare changes below, code last. Secrets never.')
K.must('Limits', 'Processor: throttled. Memory: killed (OOMKilled). The scheduler counts requests, the kernel enforces limits.')
K.must('Desired state', 'You write down what should be. Controllers compare with what is and close the gap, again and again.')
K.must('Autoscaler', 'wanted = round up (copies × measured ÷ target), nothing within 10 percent, slow on the way down.')

T = K.topic(
    slug='sd-containers', topic='sd-containers', step=(2, 'Where it runs and how it is protected', 'sd-p2', 'Second regions and tested restores, containers and Kubernetes from zero, what computing really costs, and how data and people are protected.', 'Advanced'),
    title='Containers and Kubernetes from zero', short='Containers and Kubernetes', badge='7.6', minutes=145,
    lead='What a container really is, built by hand with the tools of Linux: a pile of layers, a view of its own, and limits that the kernel enforces. Then from one container to many machines: pods, the scheduler, the loop that keeps your wish true, changes without a pause, honest probes and autoscaling.',
    desc='container, image, Docker, Dockerfile, layer, overlayfs, build cache, digest, namespace, cgroup, CPU throttling, OOM killer, Kubernetes, pod, node, scheduler, control loop, desired state, deployment, service, rolling update, readiness probe, liveness probe, startup probe, horizontal pod autoscaler, kubectl',
    summary='Layers, namespaces and cgroups tried on real Linux, then pods, scheduling, control loops, rolling updates with real servers, probes and the autoscaler rule.',
    keywords=['containers', 'Docker', 'Kubernetes', 'namespaces', 'cgroups', 'deployment', 'probes', 'autoscaling'],
    recap='<p>A container is a process with its own view and limits, and a cluster is a set of loops that keep a written wish true.</p>',
    added='2026-12-25')
