# Building real systems 3.2: Docker and the cloud. Checked against the Docker docs on multi stage builds and build
# cache mounts, the official golang image tags, distroless (gcr.io/distroless/static-debian12 with a nonroot user),
# the Go docs on CGO_ENABLED and static binaries, GOMEMLIMIT (Go 1.19), the Go 1.25 release notes (GOMAXPROCS follows
# the cgroup CPU limit on Linux), log/slog (Go 1.21), the Kubernetes docs (liveness and readiness probes,
# terminationGracePeriodSeconds default 30) and the twelve factor app guidance on config in environment variables.
# The size and slog runs are real runs with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-docker')
K = Kit()

APP = """
package main

import (
	"fmt"
	"net/http"
)

func main() {
	http.HandleFunc("GET /healthz", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprint(w, "ok")
	})
	http.ListenAndServe(":8080", nil)
}
"""

K.lesson('why', 'Why Go and containers fit so well', f'''
<h3>Moving with a tiny house</h3>
<p>If you move from one flat to another, the lamp does not fit, the kitchen is too short, and the power sockets are somewhere else. If you live in a tiny house on wheels, then you move the entire house. Inside everything is where it was. All that the new place has to have is a flat patch of ground.</p>
<p>A program also moves. From your laptop to a test server, from there into the cloud. In the past something was missing at each stop, a library, a file, the right version of something. &ldquo;It works on my computer&rdquo; was a sentence that one heard each week. A container is the tiny house. The program and everything that it needs are inside, and it looks the same everywhere.</p>
<p>Docker and Kubernetes are themselves written in Go. And Go programs are the best passengers there are, because they need nearly nothing. No interpreter, no folder with libraries. One file.</p>
{gofile('Dockerfile', """
# syntax=docker/dockerfile:1
FROM golang:1.27 AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 GOOS=linux go build -ldflags="-s -w" -o /out/api ./cmd/api

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/api /api
USER nonroot:nonroot
EXPOSE 8080
ENTRYPOINT ["/api"]
""", {2: 'Stage 1 has the full Go toolchain, only for building.',
      4: 'Copy go.mod and go.sum first, so this layer is cached until dependencies change.',
      7: 'CGO off gives a static binary that needs no C library.',
      9: 'Stage 2 is tiny: no shell, no package manager.',
      10: 'Only the binary is copied from the build stage.',
      11: 'Never run as root inside the container.'}, title='A multi stage Dockerfile for a Go service', lang='Dockerfile')}
<h3>Two kitchens</h3>
<p>In the recipe for the container there is <code>FROM</code> twice. This is the most important idea in it. In the first stage there is a large kitchen, with the complete Go, compiler, tools, over 800 megabytes. There the program is built. Then a second stage begins, and it is almost empty. <code>COPY --from=build</code> fetches only the finished dish out of the first. The kitchen stays behind and is not delivered.</p>
<p>Why is it good if the container is nearly empty? It is loaded more quickly. And if somebody does get in one day, then they find nothing. No shell, no download tool, no editor. A burglar in an empty room.</p>
<p><code>USER nonroot</code>. If you leave this out, the program runs as administrator in the container. This works, for this reason one forgets it. Should there be a hole somewhere, it makes a great difference what somebody can do with it.</p>
<h3>The order of the lines</h3>
<p>First <code>go.mod</code> and <code>go.sum</code> are copied in, then the packages are downloaded, and only then comes your code. This looks inconvenient. But Docker remembers each step and only repeats from the point at which something has changed. Your code changes 20 times a day, your packages once a month. In this order each build takes 10 seconds. With <code>COPY . .</code> right at the top all the packages would be downloaded anew after each comma. Then it takes two minutes, 20 times a day.</p>
{sh(['$ docker build -t shop-api:1.0 .',
     '$ docker run --rm -p 8080:8080 -e DB_URL=postgres://... shop-api:1.0',
     '$ curl localhost:8080/healthz',
     'ok'], 'Build and run the image')}
<h3>Image and container</h3>
<p>Two words that are often confused. The image is the baking tin, the container is the cake. You build an image once, and you can start 1, 3 or 100 containers from it. When a container is gone, whatever it has written inside itself is gone too. So files that customers upload do not belong in it, and a database only with a disk that lies outside.</p>
<h3>Opening the box layer by layer</h3>
<p>An image consists of layers, like a stack of transparent sheets. On the bottom one there are the certificates and time zones. On the next one your program. Whoever fetches the image only fetches the sheets that they do not yet have. If you release a new version, then the bottom sheet is the same, and only the 6 megabytes with your program travel over the line.</p>
<p>With <code>docker history</code> you see each sheet and how heavy it is. When an image is surprisingly large, look there. Nearly always somebody has copied something in that they did not need, the folder <code>.git</code> with 400 megabytes for instance. The file <code>.dockerignore</code> keeps this out, and with it also the <code>.env</code> with the passwords, which has no business being in there at all.</p>
''', kw=['Docker', 'container', 'multi stage build', 'distroless', 'scratch', 'CGO_ENABLED=0'])

K.lesson('size', 'Small, static binaries', f'''
<h3>Weighing it once</h3>
<p>People often say, &ldquo;small binaries&rdquo;. Here the thing is put on the scales.</p>
{gomodule('size', {'go.mod': 'module example.com/api\n\ngo 1.27\n', 'main.go': APP},
    cmd=(('env', 'CGO_ENABLED=0', 'go', 'build', '-o', 'api', '.'),
         ('env', 'CGO_ENABLED=0', 'go', 'build', '-ldflags=-s -w', '-o', 'api-small', '.'),
         ('stat', '-c', '%n %s bytes', 'api', 'api-small'),
         ('file', 'api-small')),
    title='Binary size with and without -s -w (real build, linux amd64)')}
<h3>Comparing two numbers</h3>
<p><code>api 8650311 bytes</code>, so 8.7 million. <code>api-small 5882016</code>, 5.9 million. The same program, the same behaviour, 2.8 million bytes less. This is 32 percent.</p>
<p>What has been taken away? <code>-s</code> and <code>-w</code> remove two lists that only help when one takes the program apart with a debugger. In real operation nobody does this. The names in the traces of a panic stay, by the way. You still see in which line it happened. This is asked every time.</p>
<p><code>statically linked</code> in the last line is the word for the penknife. Nothing has to be there from outside. This is what <code>CGO_ENABLED=0</code> is for. Without it, the program may want to have the C library of the system. On your laptop there is one. In the empty container there is none, and then a strange message comes: &ldquo;no such file or directory&rdquo;, although the file is clearly there. What is missing is not your file, but the library it is asking for.</p>
{table(['Base image', 'Has a shell', 'Good for'], [
    ['<code>scratch</code>', 'No', 'The smallest possible image. Add CA certificates yourself.'],
    ['<code>gcr.io/distroless/static-debian12</code>', 'No', 'Static Go binaries, includes CA certs, time zones and a nonroot user'],
    ['<code>alpine</code>', 'Yes', 'When you need a shell for debugging'],
    ['<code>golang:1.27</code>', 'Yes', 'Build stage only, it holds the whole toolchain']])}
<h3>Which foundation</h3>
<p><code>scratch</code> is really nothing at all. Not even the list of the certificates by which one recognises that a bank is a bank. Your program starts, and with the first call over https it says, &ldquo;certificate signed by unknown authority&rdquo;. <code>distroless/static</code> brings along precisely these small things: certificates, time zones, a user without rights. For Go this is nearly always the right choice, and it is only about 2 megabytes.</p>
<p><code>alpine</code> has a shell. This is handy when one wants to have a look inside. But you do not have to have it permanently in the house for that. With <code>kubectl debug</code> one can put a second container with tools beside a running one, and take it away again afterwards.</p>
<p>And the number that somebody will ask you for: the image is about 8 megabytes with all of this. A comparable one with Node or Python lies between 150 and 900.</p>
<h3>What it is worth in real life</h3>
<p>At night there is suddenly a rush, and 20 more containers are to start. Each machine first has to fetch the image. With 8 megabytes this takes a fraction of a second. With 900 it is ten seconds or more, and the Go program itself then needs another few thousandths to start, others several seconds.</p>
<p>This is the difference between a system that reacts to a rush and one that is always ten steps behind. So the size is not a matter of tidiness. It decides on how quickly you can help when it matters. But do not go overboard. From 900 to 8 is worth it. From 8 to 6 nobody will ever notice.</p>
''', kw=['binary size', 'ldflags -s -w', 'static binary', 'scratch', 'distroless', 'alpine'])

K.lesson('cloud', 'Cloud ready habits', f'''
<h3>What a good tenant does</h3>
<p>Whoever lives in a house with 200 flats keeps to a few rules. The name is on the letter box. The rubbish goes where it is collected. If somebody rings, one answers. Nobody comes into the flat to look for things.</p>
<p>A platform such as Kubernetes looks after thousands of containers. It does not know your program. It only knows a few agreements.</p>
<p>Settings come from outside, through environment variables. The same image runs in the test and in real life, only the variables differ. If the address of the database is baked in, then you need two images, and one day the wrong one is running.</p>
<p>Logs go to standard output, one line per event, as JSON. Not into a file. A file in the container disappears with the container, and precisely when it crashed you would have liked to read it.</p>
{gorun('slog', """
package main

import (
	"log/slog"
	"os"
)

func main() {
	opts := &slog.HandlerOptions{
		Level: slog.LevelInfo,
		ReplaceAttr: func(groups []string, a slog.Attr) slog.Attr {
			if a.Key == slog.TimeKey {
				return slog.Attr{}
			}
			return a
		},
	}
	log := slog.New(slog.NewJSONHandler(os.Stdout, opts))

	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	log.Info("server starting", "port", port, "version", "1.4.2")
	log.Debug("hidden because the level is Info")
	log.Warn("slow query", slog.Int("ms", 850), slog.String("table", "orders"))
	log.Error("payment failed", "order", 1042, "err", "card declined")
}
""", {9: 'Options for the structured logger from Go 1.21.',
      12: 'Drop the time field only so this page shows the same output every run.',
      18: 'JSON lines on stdout: easy for log systems to search.',
      20: 'Settings come from environment variables.',
      24: 'Key and value pairs become JSON fields.',
      25: 'Below the level, so it is skipped.',
      26: 'Typed attributes avoid mistakes.'}, title='Structured JSON logs with log/slog')}
<h3>Reading the output</h3>
<p>Three lines, although four are written in the code. <code>Debug</code> lies below the level, so it does not appear. The port is 8080, since no <code>PORT</code> was set. Each line is a piece of JSON that a machine can search. &ldquo;Show me all with ms over 500 and table orders.&rdquo; With a sentence such as &ldquo;slow query on orders took 850 ms&rdquo; somebody would have to write a search pattern for it, and as soon as the wording changes, it finds nothing any more.</p>
<p>The time is left out here only so that the page always shows the same. In real life you leave it in, of course.</p>
{table(['Setting', 'What it controls'], [
    ['<code>GOMAXPROCS</code>', 'How many threads run Go code at once. Follows the container CPU limit since Go 1.25.'],
    ['<code>GOMEMLIMIT</code>', 'A soft memory limit for the GC (Go 1.19). Set it a little below the container memory limit.'],
    ['<code>GOGC</code>', 'How much the heap may grow before the next collection, 100 by default.'],
    ['Liveness probe', 'Restart the container if this fails.'],
    ['Readiness probe', 'Stop sending traffic while this fails, for example during startup or shutdown.']])}
<h3>Two questions at the door</h3>
<p>&ldquo;Are you alive?&rdquo; and &ldquo;Can you work at the moment?&rdquo; are different questions, and here most mistakes are made.</p>
<p>If the first is answered with no, then the container is thrown away and a new one is started. If the second is answered with no, then it only gets no visitors for a while.</p>
<p>Now somebody writes a check of the database into the first. In the night the database is gone for a minute. All 20 containers say, &ldquo;I am not alive.&rdquo; All 20 are thrown away and started again, all at the same time, and all of them storm the database, which was just getting back on its feet. A small fault has become a large one. So into the first question goes only: is the program answering at all? The database belongs at most in the second.</p>
<h3>Where the secrets go</h3>
<p>The address of the database with the password also comes from outside. But an environment variable can be seen by anybody who may look at the settings of the container, and it likes to turn up in error reports. So for passwords the platforms have a compartment of their own, Secret in Kubernetes, Secret Manager in the clouds. They hand it to your program only at the start.</p>
<p>In your code this is a line that reads a file or a variable. Two rules go with it. Never print the settings as a whole when starting, since then the password is in the log. And if one is missing, stop at once and say its name. &ldquo;DB_PASSWORD is not set&rdquo; after one second is a gift. The same mistake after three hours, with the first customer, is not.</p>
''', kw=['twelve factor', 'environment variables', 'log/slog', 'JSON logs', 'health checks', 'GOMAXPROCS', 'GOMEMLIMIT'])

K.lesson('deploy', 'Deploys without dropped requests', f'''
<h3>The end of the shift in the bakery</h3>
<p>It is two o&rsquo;clock and the shift changes. The new ones are already standing behind the counter. The old ones are still serving the customers they have begun with, take no new ones, and then hang up their aprons. Nobody at the counter notices that there was a change.</p>
<p>With each new version Kubernetes starts new containers and stops old ones. It first says, &ldquo;Please stop&rdquo;, this is the signal SIGTERM. Then it waits for 30 seconds. After that it pulls the plug.</p>
{viz('goshutdown')}
<h3>Four customers at the change of shift</h3>
<p>In the animation there are four requests on the way when the signal comes. They still need 2, 8, 14 and 40 seconds. The program calls <code>Shutdown</code> with 25 seconds of patience. The first three finish, everything is normal. The fourth is cut off after 25 seconds. The customer sees a broken connection.</p>
<p>Set the timeout to 5. Now only the first makes it. Set it to 40. Then your program would be willing to wait, but Kubernetes is not. After 30 seconds everything is over, and in addition your program did not get round to closing anything properly. So always stay a little below what the platform gives you.</p>
<p>The last step says the most important thing. Something that takes 40 seconds does not belong in a request at all. Take the order, say &ldquo;I am dealing with it, here is your number&rdquo;, and do the work from a queue.</p>
{gofile('deployment.yaml', """
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop-api
spec:
  replicas: 3
  selector:
    matchLabels: {app: shop-api}
  template:
    metadata:
      labels: {app: shop-api}
    spec:
      terminationGracePeriodSeconds: 30
      containers:
        - name: api
          image: registry.example.com/shop-api:1.4.2
          ports: [{containerPort: 8080}]
          env:
            - {name: GOMEMLIMIT, value: "450MiB"}
          resources:
            limits: {cpu: "1", memory: 512Mi}
          readinessProbe:
            httpGet: {path: /readyz, port: 8080}
          livenessProbe:
            httpGet: {path: /healthz, port: 8080}
""", {6: 'Three copies share the traffic.',
      13: 'SIGTERM, then 30 s, then SIGKILL.',
      19: 'GC aims to stay under 450 MiB, inside the 512 Mi limit.',
      21: 'Go 1.25 sets GOMAXPROCS from this CPU limit.',
      22: 'Traffic only goes to pods that report ready.'}, title='A Kubernetes Deployment for the Go service', lang='YAML')}
<h3>Reading the file</h3>
<p><code>replicas: 3</code>, three containers. If one falls over, there are still two.</p>
<p><code>limits: memory: 512Mi</code>. If the program needs more, it is ended without a word. In the history it says <code>OOMKilled</code>, 137. Go does not know about this limit by itself. It lets the rubbish lie until it has doubled, and with 300 in use this makes 600. This is what <code>GOMEMLIMIT</code> of 450 is for. &ldquo;When you are getting near this, tidy up more often.&rdquo; The gap to 512 is for what Go does not count itself.</p>
<p>The processor limit, on the other hand, Go has known by itself since 1.25. Before that a container that was only allowed to use one core, on a machine with 64, started 64 threads and got in its own way. If you find instructions with a package called <code>automaxprocs</code>, they are from that time.</p>
<p>The two probes at the end are the two questions at the door.</p>
<h3>Five seconds of not yet closing</h3>
<p>There is a small gap that nearly everybody overlooks. When Kubernetes stops a container, two things happen at the same time. It sends the signal, and it tells all the distributors, &ldquo;Do not send anybody there any more.&rdquo; The second takes a moment, sometimes a second, sometimes three. If your program locks the door immediately, then a few customers are still sent there in this time and find it closed.</p>
<p>So wait for about five seconds after the signal, with the door open, and only then call <code>Shutdown</code>. In the animation of the shift change this would be: the old one still smiles for a moment at everybody who comes, although the new one is already standing there. If you have 10 releases per day with 100 requests per second, then without these five seconds there are perhaps 1,000 broken requests per day, and nobody finds the reason, because in your log there is nothing about it.</p>
''', kw=['Kubernetes', 'rolling deploy', 'SIGTERM', 'grace period', 'probes', 'resources'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Write a Dockerfile, build and run a Go image.</p>',
        '<p>Multi stage builds, CGO_ENABLED=0, distroless, nonroot, env config, JSON logs.</p>',
        '<p>Health probes, graceful shutdown, GOMEMLIMIT, cache mounts, image scanning in CI.</p>',
        '<p>ko or Buildpacks, multi arch images, SBOMs and signing, autoscaling and observability with OpenTelemetry.</p>')}
{grow('Containerise a service.', 'Make it cloud ready.', 'Run fleets of services.')}
<h3>Do you need Kubernetes at all</h3>
<p>You have an API and a database, and 5 requests per second. A small virtual machine costs about 5 dollars per month. You copy one file there and have it started by systemd, eight lines of settings. A Go program on it can manage several thousand requests per second. This is a thousand times more than you need.</p>
<p>Kubernetes begins to be worth it when you have many services, many people who are releasing at the same time, and when a machine may fail without anybody noticing. Before that you are looking after a ship in order to transport a bicycle. In between there are services such as Cloud Run. You give them the image, and they do the rest. If nobody comes, it costs nothing.</p>
<p>Take the container in any case. It is the one thing that fits everywhere, and with it you can change your mind later.</p>
<h3>A second example: the travelling library of Isabel Quispe</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Around Cusco Isabel Quispe drives a library to the villages. At first she carried the books into the school of each place and arranged them there. In one there were no shelves. In the next there were some, but they were damp. In the third the lamp was missing. After four hours of setting up there was one hour of reading.</p>
<p>Now she has a van with everything in it. Shelves, lamp, benches, the box with the slips. All the village has to offer is a flat place. In Ollantaytambo and in Pisac it looks the same inside. The children know with their eyes closed where the comics are.</p>
<p>In the beginning she also had the workshop with her, in which the books were repaired. Glue, press, sewing machine, 200 kilos. &ldquo;In case something tears.&rdquo; The van crawled up the pass. In Chinchero somebody took the sewing machine at night. Since then books have been repaired in Cusco, and only finished ones come into the van. &ldquo;What I do not have with me nobody can take from me,&rdquo; she says.</p>
<p>On the door of the van there is a sheet that is changed each week. Which village, which key for which school, whom to call. In the first year she painted the name of the village on the van. In the second village they thought she had got lost.</p>
<p>Everything that happens she calls out over the radio to the office in Cusco. &ldquo;14 books lent. A tyre is losing air.&rdquo; In the past she wrote it in a notebook that lay in the van. When the van once slid into a ditch, the notebook was in the river, and precisely the last page would have been interesting.</p>
<p>The office asks twice a day. &ldquo;Isabel, are you there?&rdquo; If nothing comes at all, they send somebody. &ldquo;Can you take visitors?&rdquo; If she says, &ldquo;Not at the moment, the road is blocked,&rdquo; then they only tell the school to wait. One day a new man in the office mixed the two up. Because of the blocked road she said &ldquo;no&rdquo;, and he sent out the replacement van, the tow truck and the doctor. All three then stood in front of the same landslide.</p>
<p>In June she got a second van. On changeover day both stood in the square. The new one opened its door, the old one closed its own, but whoever was already sitting inside could finish reading their page. The driver gave them 25 minutes, since after half an hour the market needed the space and somebody would come with the tow truck. Only Don Eusebio had just begun a novel of 600 pages. &ldquo;That is not something for the bench,&rdquo; said Isabel, &ldquo;that is something for taking home.&rdquo; She wrote him a slip.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A container is a small virtual computer.&rdquo; A virtual machine has its own operating system and takes half a minute to start. A container is an ordinary program on the same Linux, which has been given blinkers. It sees only its own files and its own neighbours. For this reason it starts in fractions of a second. For this reason too, the wall between two containers is thinner than the one between two machines. Whoever lets foreign code run should know this difference.</p>
{task('env', 'e', 'Read config from the environment', '<p>Write <code>getenv</code> so it returns the value of a variable or a default when it is empty. The program must print <code>port=8080 mode=debug</code>.</p>', """
package main

import (
	"fmt"
	"os"
)

func getenv(key, def string) string {
	return ""
}

func main() {
	os.Setenv("MODE", "debug")
	fmt.Printf("port=%s mode=%s\\n", getenv("PORT", "8080"), getenv("MODE", "release"))
}
""", """
package main

import (
	"fmt"
	"os"
)

func getenv(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}

func main() {
	os.Setenv("MODE", "debug")
	fmt.Printf("port=%s mode=%s\\n", getenv("PORT", "8080"), getenv("MODE", "release"))
}
""", 'port=8080 mode=debug\n', 'os.Getenv returns "" when the variable is not set. Return def then.')}
''', kw=['beginner', 'expert', 'env config'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through your last project with the list of the good tenant. Do all the settings come from outside? Do the logs go to standard output? Is there an answer to &ldquo;are you alive&rdquo;, and one to &ldquo;can you work at the moment&rdquo;? What happens with the customer who is just paying when you release a new version?</p>
<p>And explain to somebody the difference between the two questions with Isabel&rsquo;s van. If they laugh at the doctor in front of the landslide, they have understood it.</p>
{recap([
    '<b>Multi stage</b>: build in golang:1.27, ship only the binary in distroless or scratch, run as nonroot.',
    '<b>Static</b>: CGO_ENABLED=0, -ldflags "-s -w" for smaller files.',
    '<b>Twelve factor</b>: env config, JSON logs to stdout with log/slog, health endpoints.',
    '<b>Limits</b>: GOMAXPROCS follows the CPU limit (Go 1.25), set GOMEMLIMIT below the memory limit.',
    '<b>Deploys</b>: SIGTERM, Shutdown inside the 30 s grace period, readiness probes.'],
    'Under the hood 1.1: the runtime and garbage collector.')}
''', kw=['summary'])

K.quiz('e', 'Why are Go images often tiny?', ['Go is small', 'One static binary needs almost nothing else in the image', 'Docker compresses Go', 'No reason'], 1, 'Static binary.', 'distroless or scratch.')
K.quiz('e', 'What does a multi stage build do?', ['Runs twice', 'Builds in a big image and copies only the result into a small one', 'Uses two machines', 'Tests'], 1, 'Two stages.', 'COPY --from=build.')
K.quiz('e', 'Where should a container write logs?', ['A file in /var', 'stdout', 'A database', 'Nowhere'], 1, 'stdout.', 'The platform collects them.')
K.quiz('e', 'Where should settings like DB_URL come from?', ['Hard coded', 'Environment variables', 'The image', 'A comment'], 1, 'Env.', 'Twelve factor config.')
K.quiz('m', 'What does CGO_ENABLED=0 give you?', ['Speed', 'A static binary with no libc dependency', 'Smaller code only', 'Debug info'], 1, 'Static.', 'Runs on scratch.')
K.quiz('m', 'What does -ldflags "-s -w" remove?', ['Code', 'Symbol table and DWARF debug info', 'Tests', 'Comments'], 1, 'Debug data.', 'Smaller file.')
K.quiz('m', 'Readiness probe failing means?', ['Restart', 'Stop sending traffic to this pod for now', 'Delete the image', 'Nothing'], 1, 'Not ready.', 'Liveness restarts.')
K.quiz('m', 'Default Kubernetes grace period?', ['5 s', '30 s', '60 s', '0 s'], 1, '30 seconds.', 'terminationGracePeriodSeconds.')
K.quiz('h', 'What changed for GOMAXPROCS in Go 1.25?', ['Removed', 'It follows the container CPU limit on Linux', 'Fixed at 1', 'Must be set by hand'], 1, 'cgroup aware.', 'Fewer throttling surprises.')
K.quiz('h', 'Memory limit 512Mi. Sensible GOMEMLIMIT?', ['1GiB', 'A bit below, like 450MiB', '512MiB exactly', '0'], 1, 'Headroom.', 'Leave room for non heap memory.')
K.quiz('x', 'Interview: how do you make a Go service production ready in Kubernetes?', ['Just docker run', 'Small nonroot image, env config, JSON logs, probes, graceful shutdown, resource limits with GOMEMLIMIT', 'Run as root', 'Disable GC'], 1, 'Checklist.', 'Each item avoids a real outage.')

K.calc('e', 'A Dockerfile has 2 FROM lines. How many stages?', '2', 'One per FROM.', ['build stage.', 'final stage.', eq('2')], check=2)
K.calc('e', 'Memory limit 512 MiB, GOMEMLIMIT 450 MiB. Headroom in MiB?', '62', 'Subtract.', ['512 &minus; 450.', 'For stacks and non Go memory.', eq('62 MiB')], check=62)
K.calc('m', '3 replicas each with a CPU limit of 1. Total CPUs the service may use?', '3', 'Multiply.', ['3 &times; 1.', 'GOMAXPROCS is 1 in each pod.', eq('3')], check=3)
K.calc('m', 'Requests need 2, 8, 14 and 40 s, Shutdown timeout 25 s. How many finish?', '3', 'Compare with 25.', ['2, 8, 14 are below 25.', '40 is cut.', eq('3 of 4')], check=3)
K.calc('h', 'An image of 20 MB is pulled by 50 nodes. MB transferred?', '1000', 'Size times nodes.', ['20 &times; 50.', 'A 1 GB image would move 50 GB.', eq('1000 MB')], check=1000)
K.calc('h', 'Shutdown timeout 40 s but grace period 30 s. When does SIGKILL arrive?', '30', 'The smaller one wins.', ['Kubernetes does not wait for your timeout.', 'min(40, 30).', eq('30 s')], check=30)

K.must('Dockerfile', 'FROM golang:1.27 AS build, copy go.mod and go.sum, go mod download, CGO_ENABLED=0 go build, FROM distroless static nonroot, COPY --from=build.')
K.must('Binary', 'CGO_ENABLED=0, -ldflags="-s -w", -trimpath. Static, small, runs on scratch.')
K.must('Cloud habits', 'Env config, slog JSON logs to stdout, /healthz and /readyz, nonroot user.')
K.must('Limits', 'GOMAXPROCS follows the CPU limit (1.25). GOMEMLIMIT a bit below the memory limit. GOGC=100 default.')
K.must('Deploy', 'SIGTERM, NotifyContext, Shutdown below terminationGracePeriodSeconds (30 s default), readiness probe.')

T = K.topic(
    slug='go-docker', topic='go-docker', step=(2, 'Services and tools', 'go-w2', 'gRPC, command line tools and containers.', 'Advanced'),
    title='Docker, Kubernetes and the cloud', short='Docker and cloud', badge='2.3', minutes=45,
    lead='Package Go services into tiny, safe container images with multi stage builds, make them cloud ready with env config, JSON logs and health checks, and deploy them on Kubernetes without dropping requests.',
    desc='Go Docker multi stage build, distroless scratch, CGO_ENABLED=0 static binary, ldflags -s -w, nonroot, twelve factor env config, log/slog JSON logs, liveness readiness probes, GOMAXPROCS container aware Go 1.25, GOMEMLIMIT, Kubernetes rolling deploy SIGTERM grace period',
    summary='Containers, cloud habits and safe Kubernetes deploys for Go services.',
    keywords=['Docker', 'Kubernetes', 'distroless', 'slog', 'GOMEMLIMIT'],
    recap='<p>Build static, ship tiny nonroot images, log JSON to stdout, expose health checks, and shut down gracefully.</p>',
    added='2026-12-04')
