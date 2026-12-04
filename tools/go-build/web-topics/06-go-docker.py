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
{talk('A container is like a lunch box that holds a program together with everything it needs, so it runs the same on your laptop, on a test server and in the cloud. Docker itself and Kubernetes are written in Go, and Go programs are perfect passengers. A Go build makes one static file with no interpreter, so the final image can be almost empty: just your binary and a few certificates. Smaller images download faster, start faster and give attackers fewer tools to play with.')}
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
{sh(['$ docker build -t shop-api:1.0 .',
     '$ docker run --rm -p 8080:8080 -e DB_URL=postgres://... shop-api:1.0',
     '$ curl localhost:8080/healthz',
     'ok'], 'Build and run the image')}
''', kw=['Docker', 'container', 'multi stage build', 'distroless', 'scratch', 'CGO_ENABLED=0'])

K.lesson('size', 'Small, static binaries', f'''
{talk('Here is a real measurement. The same tiny health server is built twice, once normally and once with minus s minus w, which removes the symbol table and debug information. That saves a noticeable chunk of the file. Setting CGO_ENABLED to 0 makes sure nothing links to the C library of the build machine, so the binary runs even in an image with no libc at all, such as scratch or distroless static.')}
{gomodule('size', {'go.mod': 'module example.com/api\n\ngo 1.27\n', 'main.go': APP},
    cmd=(('env', 'CGO_ENABLED=0', 'go', 'build', '-o', 'api', '.'),
         ('env', 'CGO_ENABLED=0', 'go', 'build', '-ldflags=-s -w', '-o', 'api-small', '.'),
         ('stat', '-c', '%n %s bytes', 'api', 'api-small'),
         ('file', 'api-small')),
    title='Binary size with and without -s -w (real build, linux amd64)')}
{table(['Base image', 'Has a shell', 'Good for'], [
    ['<code>scratch</code>', 'No', 'The smallest possible image. Add CA certificates yourself.'],
    ['<code>gcr.io/distroless/static-debian12</code>', 'No', 'Static Go binaries, includes CA certs, time zones and a nonroot user'],
    ['<code>alpine</code>', 'Yes', 'When you need a shell for debugging'],
    ['<code>golang:1.27</code>', 'Yes', 'Build stage only, it holds the whole toolchain']])}
''', kw=['binary size', 'ldflags -s -w', 'static binary', 'scratch', 'distroless', 'alpine'])

K.lesson('cloud', 'Cloud ready habits', f'''
{talk('Platforms like Kubernetes, Cloud Run and ECS expect a few habits, often called the twelve factor rules. Read settings from environment variables, not from files baked into the image. Write logs to standard output as JSON lines so the platform can collect and search them. Offer health endpoints: liveness says the process is alive, readiness says it can take traffic right now. Respect the container limits: since Go 1.25 GOMAXPROCS follows the CPU limit of the container automatically, and GOMEMLIMIT tells the garbage collector how much memory it may use.')}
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
{table(['Setting', 'What it controls'], [
    ['<code>GOMAXPROCS</code>', 'How many threads run Go code at once. Follows the container CPU limit since Go 1.25.'],
    ['<code>GOMEMLIMIT</code>', 'A soft memory limit for the GC (Go 1.19). Set it a little below the container memory limit.'],
    ['<code>GOGC</code>', 'How much the heap may grow before the next collection, 100 by default.'],
    ['Liveness probe', 'Restart the container if this fails.'],
    ['Readiness probe', 'Stop sending traffic while this fails, for example during startup or shutdown.']])}
''', kw=['twelve factor', 'environment variables', 'log/slog', 'JSON logs', 'health checks', 'GOMAXPROCS', 'GOMEMLIMIT'])

K.lesson('deploy', 'Deploys without dropped requests', f'''
{talk('During a rolling deploy, Kubernetes starts new pods and stops old ones. Stopping means a SIGTERM signal, then a grace period, 30 seconds by default, then a hard kill. If your program ignores SIGTERM, every request in flight fails at once. If it calls Shutdown with a timeout inside the grace period, requests finish and customers never notice. Try the animation with different request lengths and timeouts.')}
{viz('goshutdown')}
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
''', kw=['Kubernetes', 'rolling deploy', 'SIGTERM', 'grace period', 'probes', 'resources'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Write a Dockerfile, build and run a Go image.</p>',
        '<p>Multi stage builds, CGO_ENABLED=0, distroless, nonroot, env config, JSON logs.</p>',
        '<p>Health probes, graceful shutdown, GOMEMLIMIT, cache mounts, image scanning in CI.</p>',
        '<p>ko or Buildpacks, multi arch images, SBOMs and signing, autoscaling and observability with OpenTelemetry.</p>')}
{grow('Containerise a service.', 'Make it cloud ready.', 'Run fleets of services.')}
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
