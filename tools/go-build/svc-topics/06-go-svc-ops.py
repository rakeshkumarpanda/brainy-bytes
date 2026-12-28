# Go services 3.2: operating a service. Checked against the module sources on proxy.golang.org: client_golang v1.25.0
# (NewRegistry, CounterVec, HistogramVec, NewGaugeFunc, collectors.NewGoCollector, promhttp.HandlerFor, DefBuckets), OpenTelemetry
# Go v1.48.0 (sdktrace.NewTracerProvider, WithBatcher, SpanExporter, propagation.TraceContext, MapCarrier, default sampler
# ParentBased(AlwaysSample)), otelgin v0.73.0, otelpgx v0.14.0, the Go 1.27.5 standard library (log/slog, net/http/pprof,
# runtime/pprof with 100 samples a second and the goroutineleak profile), the Prometheus docs (histogram_quantile
# estimates inside a bucket), the Kubernetes docs (probe defaults: every 10 s, 3 failures, grace period 30 s). Story: Slack
# Engineering, "Slack's Outage on January 4th 2021", 2021-02-01. Every program ran on the build machine.
from cvkit import Kit, ladder, note, table, viz, eq
from coreaikit import versus, recap
from pykit import grow
from gakit import setup, lab
from gokit import chapter, task, see
from svckit import goserve, svcmod, SERVE_GO, gomod, fmt_go, story, fill, sol, spread
from svcbank import GIN, PROM, SQLC, CONFIG, ops_files

chapter('go-svc-ops')
K = Kit()

CONFIG_MAIN = """
package main

import (
    "fmt"
    "log/slog"
    "os"
)

func main() {
    cfg, err := loadConfig(os.Getenv)
    if err != nil {
        fmt.Fprintln(os.Stderr, "the settings are not usable:")
        fmt.Fprintln(os.Stderr, err)
        os.Exit(1)
    }
    log := slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: cfg.LogLevel, ReplaceAttr: noTime}))
    log.Info("starting", "port", cfg.Port, "admin_port", cfg.AdminPort, "workers", cfg.Workers,
        "drain_delay", cfg.DrainDelay, "level", cfg.LogLevel, "database", cfg.DatabaseURL)
    log.Debug("this line only appears with LOG_LEVEL=debug")
}

// noTime drops the time, so that the output is the same in every run of this page.
func noTime(groups []string, a slog.Attr) slog.Attr {
    if a.Key == slog.TimeKey && len(groups) == 0 {
        return slog.Attr{}
    }
    return a
}
"""

LOGS = """
package main

import (
    "context"
    "crypto/rand"
    "errors"
    "log/slog"
    "net/http"
    "os"
    "time"

    "github.com/gin-gonic/gin"
)

type ctxKey struct{}

// logger gives the logger of this request, which already knows the request id.
func logger(ctx context.Context) *slog.Logger {
    if l, ok := ctx.Value(ctxKey{}).(*slog.Logger); ok {
        return l
    }
    return slog.Default()
}

// Log writes one line for each request, when it is over.
func Log(base *slog.Logger) gin.HandlerFunc {
    return func(c *gin.Context) {
        start := time.Now()
        id := c.GetHeader("X-Request-ID")
        if id == "" || len(id) > 64 {
            id = rand.Text()
        }
        c.Header("X-Request-ID", id)
        l := base.With("request_id", id)
        c.Request = c.Request.WithContext(context.WithValue(c.Request.Context(), ctxKey{}, l))

        c.Next()

        level := slog.LevelInfo
        if c.Writer.Status() >= 500 {
            level = slog.LevelError
        }
        l.Log(c.Request.Context(), level, "request",
            "method", c.Request.Method, "route", c.FullPath(), "status", c.Writer.Status(),
            "ms", time.Since(start).Milliseconds(), "bytes", c.Writer.Size())
    }
}

func transfer(ctx context.Context, from, to string) error {
    if to == "nobody" {
        logger(ctx).Warn("transfer refused", "from", from, "to", to, "reason", "no such account")
        return errors.New("account not found")
    }
    return nil
}

func main() {
    base := slog.New(slog.NewJSONHandler(os.Stdout, nil))
    r := gin.New()
    r.Use(Log(base), gin.Recovery())
    r.POST("/transfers/:to", func(c *gin.Context) {
        if err := transfer(c.Request.Context(), "asha", c.Param("to")); err != nil {
            c.JSON(http.StatusNotFound, gin.H{"error": err.Error()})
            return
        }
        c.JSON(http.StatusCreated, gin.H{"ok": true})
    })
    serve(r)
}
"""

METRICS = """
package main

import (
    "net/http"
    "strconv"
    "time"

    "github.com/gin-gonic/gin"
    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/client_golang/prometheus/promhttp"
)

type metrics struct {
    reg      *prometheus.Registry
    requests *prometheus.CounterVec
    seconds  *prometheus.HistogramVec
    open     prometheus.Gauge
    moved    prometheus.Counter
}

func newMetrics() *metrics {
    m := &metrics{
        reg: prometheus.NewRegistry(),
        requests: prometheus.NewCounterVec(prometheus.CounterOpts{
            Name: "http_requests_total", Help: "Requests that were answered.",
        }, []string{"method", "route", "status"}),
        seconds: prometheus.NewHistogramVec(prometheus.HistogramOpts{
            Name: "http_request_duration_seconds", Help: "Time to answer a request.",
            Buckets: []float64{0.01, 0.05, 0.1, 0.5, 1},
        }, []string{"route"}),
        open: prometheus.NewGauge(prometheus.GaugeOpts{
            Name: "http_requests_open", Help: "Requests in work right now.",
        }),
        moved: prometheus.NewCounter(prometheus.CounterOpts{
            Name: "bank_rupees_moved_total", Help: "Money moved by transfers.",
        }),
    }
    m.reg.MustRegister(m.requests, m.seconds, m.open, m.moved)
    return m
}

// Measure counts and times every request.
func (m *metrics) Measure(c *gin.Context) {
    start := time.Now()
    m.open.Inc()
    defer m.open.Dec()
    c.Next()
    route := c.FullPath() // the pattern /accounts/:id and never the path with the number
    if route == "" {
        route = "unknown"
    }
    m.requests.WithLabelValues(c.Request.Method, route, strconv.Itoa(c.Writer.Status())).Inc()
    m.seconds.WithLabelValues(route).Observe(time.Since(start).Seconds())
}

func main() {
    m := newMetrics()
    r := gin.New()
    r.GET("/metrics", gin.WrapH(promhttp.HandlerFor(m.reg, promhttp.HandlerOpts{})))
    r.Use(m.Measure, gin.Recovery()) // the routes below are measured, /metrics is not
    r.GET("/accounts/:id", func(c *gin.Context) {
        if c.Param("id") == "7" { // a slow one
            time.Sleep(200 * time.Millisecond)
        }
        c.JSON(http.StatusOK, gin.H{"id": c.Param("id")})
    })
    r.POST("/transfers", func(c *gin.Context) {
        time.Sleep(20 * time.Millisecond)
        m.moved.Add(30)
        c.JSON(http.StatusCreated, gin.H{"ok": true})
    })
    r.NoRoute(func(c *gin.Context) { c.JSON(http.StatusNotFound, gin.H{"error": "not found"}) })
    serve(r)
}
"""

PROF = """
package main

import (
    "fmt"
    "io"
    "log"
    "net/http"
    "net/http/httptest"
    _ "net/http/pprof"
    "os"
    "regexp"
    "runtime"
    "sync"
    "sync/atomic"
    "time"

    "github.com/gin-gonic/gin"
)

const pattern = `^[A-Z]{2}[0-9]{2}(?: ?[0-9A-Z]{4}){3,7}$` // the form of an account number

var compiled = regexp.MustCompile(pattern)

func slow(c *gin.Context) {
    re := regexp.MustCompile(pattern) // compiled again for every request
    c.JSON(http.StatusOK, gin.H{"valid": re.MatchString(c.Query("iban"))})
}

func fast(c *gin.Context) {
    c.JSON(http.StatusOK, gin.H{"valid": compiled.MatchString(c.Query("iban"))})
}

// load sends requests from 8 clients for d and returns how many were answered.
func load(url string, d time.Duration) int64 {
    var n atomic.Int64
    var wg sync.WaitGroup
    client := &http.Client{Transport: &http.Transport{MaxIdleConnsPerHost: 8}}
    end := time.Now().Add(d)
    for range 8 {
        wg.Go(func() {
            for time.Now().Before(end) {
                res, err := client.Get(url)
                if err != nil {
                    log.Print(err)
                    return
                }
                io.Copy(io.Discard, res.Body)
                res.Body.Close()
                n.Add(1)
            }
        })
    }
    wg.Wait()
    return n.Load()
}

func main() {
    runtime.GOMAXPROCS(2)
    r := gin.New()
    r.GET("/slow", slow)
    r.GET("/fast", fast)
    api := httptest.NewServer(r)
    admin := httptest.NewServer(http.DefaultServeMux) // net/http/pprof put its pages there

    for _, name := range []string{"slow", "fast"} {
        done := make(chan int64)
        go func() { done <- load(api.URL+"/"+name+"?iban=DE89370400440532013000", 4*time.Second) }()
        time.Sleep(500 * time.Millisecond) // the load has begun

        // the same address that go tool pprof would ask
        res, err := http.Get(admin.URL + "/debug/pprof/profile?seconds=3")
        if err != nil {
            log.Fatal(err)
        }
        f, err := os.Create(name + ".prof")
        if err != nil {
            log.Fatal(err)
        }
        io.Copy(f, res.Body)
        f.Close()
        res.Body.Close()
        fmt.Printf("%s: about %d requests in each second\\n", name, <-done/4)
    }
}
"""

READY = """
package main

import (
    "context"
    "fmt"
    "net"
    "net/http"
    "sync"
    "sync/atomic"
    "time"
)

// server is one copy of a service. Its readiness can be switched off.
type server struct {
    http  *http.Server
    url   string
    ready atomic.Bool
}

func start() *server {
    s := &server{}
    s.ready.Store(true)
    mux := http.NewServeMux()
    mux.HandleFunc("GET /readyz", func(w http.ResponseWriter, r *http.Request) {
        if !s.ready.Load() {
            http.Error(w, "closing", http.StatusServiceUnavailable)
        }
    })
    mux.HandleFunc("GET /work", func(w http.ResponseWriter, r *http.Request) { time.Sleep(20 * time.Millisecond) })
    ln, err := net.Listen("tcp", "127.0.0.1:0")
    if err != nil {
        panic(err)
    }
    s.http = &http.Server{Handler: mux}
    s.url = "http://" + ln.Addr().String()
    go s.http.Serve(ln)
    return s
}

// stop closes the server. With a delay it first says that it is not ready and goes on working.
func (s *server) stop(delay time.Duration) {
    s.ready.Store(false)
    time.Sleep(delay)
    s.http.Shutdown(context.Background())
}

func run(name string, delay time.Duration) {
    servers := []*server{start(), start()}
    client := &http.Client{Transport: &http.Transport{DisableKeepAlives: true}, Timeout: time.Second}
    ok := func(url string) bool {
        res, err := client.Get(url)
        if err != nil {
            return false
        }
        res.Body.Close()
        return res.StatusCode == http.StatusOK
    }

    // the load balancer asks each server for its readiness every 200 ms and remembers the answer
    var up [2]atomic.Bool
    for i := range servers {
        up[i].Store(true)
        go func() {
            for range time.Tick(200 * time.Millisecond) {
                up[i].Store(ok(servers[i].url + "/readyz"))
            }
        }()
    }

    var good, failed atomic.Int64
    var wg sync.WaitGroup
    begin, next := time.Now(), 0
    var once sync.Once
    for time.Since(begin) < 1500*time.Millisecond {
        if time.Since(begin) > 450*time.Millisecond {
            once.Do(func() { go servers[0].stop(delay) }) // the deploy takes server 0 away
        }
        for next++; !up[next%2].Load(); next++ {
        }
        s := servers[next%2]
        wg.Go(func() {
            if ok(s.url + "/work") {
                good.Add(1)
            } else {
                failed.Add(1)
            }
        })
        time.Sleep(5 * time.Millisecond)
    }
    wg.Wait()
    fmt.Printf("%-28s requests failed: %t\\n", name, failed.Load() > 0)
    if failed.Load() > 0 {
        fmt.Printf("  %d of %d in this run\\n", failed.Load(), failed.Load()+good.Load())
    }
    servers[1].stop(0)
}

func main() {
    run("Shutdown at once", 0)
    run("not ready, wait, Shutdown", 500*time.Millisecond)
}
"""

HEALTH_TEST = """
package main

import (
    "context"
    "net/http"
    "net/http/httptest"
    "testing"

    "github.com/jackc/pgx/v5/pgxpool"
)

// Nobody listens on port 1, so this is a database that is down.
func TestHealthWithoutDatabase(t *testing.T) {
    pool, err := pgxpool.New(context.Background(), "postgres://bank@127.0.0.1:1/bank?connect_timeout=1")
    if err != nil {
        t.Fatal(err)
    }
    t.Cleanup(pool.Close)
    h := &health{pool: pool}
    ask := func(f http.HandlerFunc) int {
        rec := httptest.NewRecorder()
        f(rec, httptest.NewRequest("GET", "/", nil))
        return rec.Code
    }
    if got := ask(h.livez); got != http.StatusOK {
        t.Errorf("livez = %d, want 200: a restart would not repair the database", got)
    }
    if got := ask(h.readyz); got != http.StatusServiceUnavailable {
        t.Errorf("readyz = %d, want 503", got)
    }
    t.Log("livez", ask(h.livez), "readyz", ask(h.readyz))
}
"""

OPS_CALLS = [
    {'path': '/readyz', 'note': 'The database answers, so this copy may get requests.'},
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner":"asha","balance":100}'},
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner":"ravi","balance":50}'},
    {'m': 'POST', 'path': '/transfers', 'h': {'Idempotency-Key': '8f14e45f'}, 'body': '{"from":1,"to":2,"amount":30}'},
    {'sleep': 1.5},
    {'path': '/metrics', 'admin': True, 'note': 'The inner port. The lines about the Go runtime are cut here.'},
    {'path': '/metrics', 'note': 'The port of the customers knows nothing about it.'}]
OPS_ENV = {'GIN_MODE': 'release', 'ADMIN_PORT': '{PORT2}', 'DRAIN_DELAY': '1s'}
NO_GO_LINES = [(r'^(# (HELP|TYPE) )?(go_).*\n', '')]


def ops(show, notes, title):
    """The same run of the whole bank, shown with other files."""
    return goserve('ops', ops_files(), OPS_CALLS, pg=True, setup=SQLC, env=OPS_ENV, sub=NO_GO_LINES, only=show, notes=notes, title=title)


K.lesson('why', 'What you want to know at three in the morning', fill('''
<p>You drive a car at night. In front of you there is a small panel with the speed, the fuel and one red lamp. You do not need to open the hood to know that all is well. When the red lamp goes on, the mechanic connects a device and reads what the engine wrote down. And if the car is slow on one particular hill, he drives that hill with you and watches each part. Three different tools for three different questions.</p>
<p>A service in production is a car that drives day and night without you. The panel is called <b>metrics</b>, which are numbers over time. What the engine wrote down is called <b>logs</b>, one line for each event. The drive on the hill is a <b>trace</b>, the path of one single request through all parts. The comparison is weak in one point. A car has one engine, while your service runs in several copies on machines that you never see, and a copy that dies takes its memory along. So everything must leave the process while it is alive.</p>
<h3>Flying without a panel</h3>
<p>So far our bank knows almost nothing about itself. Imagine that a customer writes: transfers were slow last night. Which ones were slow, and since when. Was it our code, the database or the mail service. Did it happen on one copy or on all. Without records every answer is a guess, and the usual reaction is to restart everything and hope. The restart may even help, and then you will never learn what it was.</p>
<p>The word for the ability to answer such questions from outside is <b>observability</b>. It costs something, so we do not collect everything. We begin with the questions.</p>
[[table]]
<p>The order in an incident follows the table from top to bottom. A metric wakes you, because it is cheap to watch all the time. The trace of a slow request shows the part that takes the time. The logs of this request tell what happened there. And when the time goes into your own code, a <b>profile</b> shows the function.</p>
<h3>Four numbers to begin with</h3>
<p>For a service that answers requests, four kinds of numbers find most troubles. How many requests come in. How many of them fail. How long they take. And how full the things are that can run out, such as connections in the pool or workers for the jobs. If you have only one afternoon, build these four and stop.</p>
<p>The last kind is often forgotten. A processor that is half idle looks healthy. Yet all connections of the pool may be lent out, and every guest is waiting for one. The next story is about exactly this trap, and about a second one.</p>
[[story]]
<h3>A night with the four numbers</h3>
<p>Let us walk through one alarm on paper, so that you see how the tools hand over to each other. At 3:10 the alarm says that more than one percent of the transfers fail. The panel shows that the number of requests is as usual, so nobody is flooding you. The time of the slowest five percent went from 40 ms to 5 seconds at 3:02. The connections in use stand at the maximum since 3:02 as well.</p>
<p>So the requests wait for a connection, and somebody holds them. You open the trace of one slow request and see a long bar in front of the first statement, the wait for the pool. You open a second trace, of a report that began at 3:01, and find one query that has been running for eight minutes. The log line of this report has the number of the user who started it. You end the query, and the curves go down. This took ten minutes and no restart. Each tool answered one question and told you where to look next.</p>
<h3>What this chapter builds</h3>
<p>We take the bank with its jobs from the last chapter and give it six things: settings that are checked at the start, logs with a request number, metrics, traces that reach into the jobs, a profile when it is needed, and an end that loses nobody. In the last lesson all of it runs together.</p>
<p>Two libraries appear. <b>Prometheus</b> is a program that collects numbers, and its Go library keeps them inside your process. <b>OpenTelemetry</b>, often written OTel, is a common standard for traces, metrics and logs that many tools understand. It can do metrics too. We use the Prometheus library for the numbers, because it is simple and very common, and OpenTelemetry for the traces. Everything else is in the standard library.</p>
<h3>The cost of looking</h3>
<p>Every record needs time in your process, a network and a disk somewhere, and in the end a bill. A small tool for five colleagues needs a log and one check that it is alive, and nothing more. Add the rest when somebody would really be woken by it.</p>
<p>It is a common belief that more data means more knowledge. A wall with two hundred curves helps nobody at three in the morning. The question must come first, and one good curve answers it.</p>
<p>To keep in mind: metrics tell you that something is wrong, traces show where, logs tell what happened, and profiles show why your own code is slow.</p>
[[setup]]
[[see]]
''',
 table=table(['The question', 'The tool', 'Its price'], [
    ['Is something wrong, and since when', 'Metrics', 'Small. The same size for ten or for a million requests'],
    ['Where does this request lose its time', 'Traces', 'Medium. Often only a part of all requests is kept'],
    ['What exactly happened to this customer', 'Logs', 'Grows with every request'],
    ['Which function burns the processor', 'Profiles', 'Small, and only while you look']]),
 story=story('The numbers said idle, and the threads were waiting', '4 January 2021, Slack', '<p>On the first working Monday of the year a part of the network of Slack was overloaded. The web servers waited longer for their answers. Waiting needs no processor, so the processor numbers went down, and the automatic control removed servers. Then it looked at the busy threads, which were all stuck in waiting, and tried to add 1,200 servers within a quarter of an hour. The helper that prepares new servers broke down under this.</p><p>And the panel was dark. The service for dashboards and alarms had its database behind the same overloaded network, so it failed early. The engineers had to work with logs and direct queries. Two lessons remain: measure how long people wait and not only how hard the processor works, and do not let your panel depend on the thing that it watches.</p>', 'https://slack.engineering/slacks-outage-on-january-4th-2021/'),
 setup=setup('what you need for this chapter', [
    ('Windows', 'Go 1.27 and PostgreSQL from the earlier chapters. For pictures of profiles, install Graphviz from graphviz.org and add its <code>bin</code> folder to PATH.'),
    ('macOS', '<code>brew install graphviz prometheus</code>. Prometheus is optional.'),
    ('Linux', '<code>sudo apt install graphviz prometheus</code> on Debian and Ubuntu. Prometheus is optional.'),
    ('Libraries', '<code>go get github.com/prometheus/client_golang@v1.25.0 go.opentelemetry.io/otel/sdk@v1.48.0 github.com/exaring/otelpgx@v0.14.0</code> and <code>go get go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin@v0.73.0</code>'),
    ('A small Prometheus', 'Write a file prometheus.yml with <code>scrape_configs: [{job_name: bank, static_configs: [{targets: ["localhost:6060"]}]}]</code>, start <code>prometheus --config.file=prometheus.yml</code> and open localhost:9090.')]),
 see=see('golang', 'go-svc-jobs', 'Background jobs', 'The bank with its outbox and its workers, which this chapter watches.') + see('golang', 'go-slog', 'Structured logging with log/slog', 'Handlers, groups and levels in detail. Optional.') + see('golang', 'go-perf', 'Performance: measure, then optimise', 'Benchmarks and memory. Optional, for after the profile lesson.')),
 kw=['observability', 'metrics', 'logs', 'traces', 'profiles', 'golden signals', 'Prometheus', 'OpenTelemetry', 'saturation'])

K.lesson('config', 'Settings that are checked before the door opens', fill('''
<p>A pilot goes through a list before the plane moves. Fuel, flaps, doors. If the fuel is missing he learns it at the gate, where a truck can bring some, and not above the sea. The list does not make the plane better. It moves the discovery of a problem to a moment when the problem is cheap.</p>
<p>The settings of a service are such a list: the port, the address of the database, the number of workers. They differ between your laptop, the test system and production, while the program is the same file everywhere. So they come from outside. The usual way is the <b>environment</b>, a set of names with values that every process receives when it starts. The pilot can look out of the window as well. Your program knows only what the list says, so it should read it carefully.</p>
<h3>How settings fail in the night</h3>
<p>A first version of a service often calls <code>os.Getenv("WORKERS")</code> somewhere deep in the code. If the name is missing, the call returns an empty text and no error. <code>strconv.Atoi</code> of an empty text gives 0 and an error, and somebody writes an underscore in place of the error. The service starts with zero workers. All pages look fine, and no mail is ever sent. You find out after two days.</p>
<p>Three rules prevent this. Read all settings in one place, at the start. Check them there. And if something is wrong, do not start. A program that refuses to start is noticed within a minute, since the platform reports the failed deploy and the old copies go on working.</p>
<h3>One struct, one function</h3>
<p>The program has a struct <code>Config</code> and a function that fills it. The rest of the code receives a finished struct and never asks the environment again. We run it three times, with good settings, with a different log level, and with four mistakes at once.</p>
[[config]]
<p>In the first run only two names were given. The port is 9000 as asked, and the rest are the standard values from the code, for example 10 workers. The second run changed the level, so the line with DEBUG appears. The third run had an impossible port, too many workers, no database and a time without a unit.</p>
<p>Look at how the third run ended. It lists all four problems together. A function that stops at the first mistake makes you deploy four times. The trick is <code>errors.Join</code>, which ties several errors into one, and returns nil when there were none. The program ended with status 1, and every platform understands this as a failed start.</p>
<p>Why is <code>DRAIN_DELAY=5</code> refused. Five could mean seconds, minutes or milliseconds. Go wants the unit, as in <code>5s</code>, and a refusal is better than a guess. The error text names an example of the right form, and this small kindness saves a search.</p>
<h3>The password that must not appear</h3>
<p>The address of the database contains a password. In the first run the log line says <code>database=(hidden)</code>, although we passed the setting like all others. The type <code>Secret</code> does this. It is a string with a method <code>LogValue</code>, and slog calls this method before it writes. The method <code>String</code> does the same for <code>fmt</code>. When you need the real text, you must write <code>string(cfg.DatabaseURL)</code>, and such a conversion is easy to find in a review.</p>
<p>Secrets escape on other ways too. An error from a library may contain the address that it could not read. So in our bank the error text of this one step is replaced by our own. And whoever may look at the environment of a process can read all of its values. Many platforms can mount secrets as files instead. Then the setting holds the path of the file, and the program reads the content once.</p>
<h3>Passing getenv as a parameter</h3>
<p>The function does not call <code>os.Getenv</code>. It receives a function that behaves like it. In <code>main</code> we pass the real one. In a test you pass a small function that reads from a map, and you can check twenty cases in a table without touching the real environment. This is the same idea as the store behind an interface in the chapter about tests.</p>
<h3>Where the values come from</h3>
<p>On your laptop you set a name in front of the command, as in the runs above, or you keep a file named <code>.env</code> with one name in each line and load it in your shell. This file must stand in <code>.gitignore</code>, because it will contain a password sooner or later. In a container the values are part of the description of the deploy. In all cases the program sees the same thing, a name with a text.</p>
<p>The program reads the values once. If somebody changes one, nothing happens until the next start. That is a feature. A change of settings then goes the same way as a change of code, copy by copy, and it can be taken back in the same way. Programs that read their settings again and again while they run can be in two states at once, and such a fault is very hard to find.</p>
<p>Write the final settings into the log at the start, as our program does. When somebody asks next week which number of workers was active on Tuesday, the answer is one search away.</p>
[[table]]
<h3>The price and the limits</h3>
<p>The function is about sixty lines and grows with each setting. Above twenty settings a library such as <code>caarlos0/env</code> fills the struct from tags and saves typing. For six settings your own code is easier to read. And keep the number small. Every setting is a question that somebody must answer correctly at night. If nobody ever changes a value, make it a constant.</p>
<p>People often think that a service should keep running with whatever settings it gets, because this seems robust. It is the opposite. A service that runs with a wrong value does damage quietly. One that stops at the start does none, as long as the old copies are still there.</p>
<p>To keep in mind: read once, check everything, report all mistakes together, refuse to start, and give secrets a type that hides itself.</p>
''',
 config=svcmod('config', {'go.mod': gomod('config'), 'config.go': CONFIG, 'main.go': CONFIG_MAIN}, cmds=[
    'DATABASE_URL=postgres://bank:geheim@db/bank PORT=9000 go run .',
    'DATABASE_URL=postgres://bank:geheim@db/bank LOG_LEVEL=debug go run . | tail -1',
    'PORT=80a WORKERS=5000 DRAIN_DELAY=5 go run . || true'],
    notes={'config.go': {'func (Secret) LogValue()': 'slog asks this method what it may write.',
                         'func loadConfig(getenv': 'main passes os.Getenv, a test passes its own function.',
                         'bad := func': 'Collects a problem and goes on.',
                         'errors.Join(errs...)': 'All problems as one error, or nil when the list is empty.'},
           'main.go': {'os.Exit(1)': 'A status other than 0 tells the platform that the start failed.'}},
    title='config: three starts, one refused'),
 table=table(['Setting', 'Place', 'Reason'], [
    ['Port, number of workers, log level', 'Environment, with a standard value', 'Differs between systems, not secret'],
    ['Password, key for tokens', 'A secret store or a mounted file, no standard value', 'Must never have a default that works'],
    ['A rule of the business, such as the highest amount', 'Code, or a table if others may change it', 'A change needs a review'],
    ['The list of routes', 'Code', 'It is the program itself']])),
 kw=['configuration', 'environment variables', 'os.Getenv', 'errors.Join', 'fail fast', 'secrets', 'LogValue', 'twelve factor', 'LOG_LEVEL'])

K.lesson('logs', 'Logs that can be searched', fill('''
<p>A hospital does not keep one long book in which every nurse writes sentences. Each patient has a number, and each note has fixed fields: the number, the time, who, what, which value. If you want to know what happened to patient 4711 last night, you pull all notes with this number and read them in order. In a book with free sentences you would read the whole night.</p>
<p>For a service the patient is a request and the number is the <b>request ID</b> from the middleware chapter. A note with fixed fields is a <b>structured log</b>. Each line is a small JSON object, and a log system can search in every field. Unlike the nurse, your program writes thousands of notes in a minute, so it also matters what you leave out.</p>
<h3>Sentences are for people, fields are for machines</h3>
<p>Compare two lines. The first one is <code>transfer from asha to nobody failed after 3 ms, no such account</code>. A person understands it. To count such failures by reason you need a pattern that fits this sentence, and it breaks when somebody improves the wording. The second one has the message <code>transfer refused</code>, always the same, and the changing parts stand in fields: from, to, reason. Now the question <i>how many refusals for each reason</i> is a simple grouping.</p>
<p>The package <code>log/slog</code> of the standard library writes such lines. You choose a <b>handler</b> once, JSON for production or plain text for your terminal, and the calls in the code stay the same.</p>
<h3>One line for each request, and the number everywhere</h3>
<p>The middleware below does two things. It makes a logger that already knows the request ID and puts it into the context. And when the request is over, it writes one line with everything that you usually want to know. Deeper code takes the logger out of the context, so its lines carry the same ID without any effort.</p>
[[logs]]
<p>Look at the server log. There are three JSON lines for two requests. The first request was fine, so it left only its closing line. The second one left two, and both have <code>"request_id":"shop-2"</code>. Search for this value and you have the whole story: a transfer was refused because there is no such account, and the client got a 404. The client knows the ID too, since it stands in the header of the reply. If the support team asks for this number, the search takes a minute.</p>
<p>The field <code>route</code> says <code>/transfers/:to</code> and not the real path. With the pattern you can group all transfers. The person who asked for it, the money and the free text of the client are not in the line. We come back to this.</p>
<p>One closing line per request is sometimes called a <b>canonical log line</b>. It replaces the habit to write a line at the beginning, one in each function and one at the end. With 500 requests in a second and six lines each you store 3,000 lines in a second, which is 260 million in a day. With one line it is a sixth of that, and it is easier to read as well.</p>
<h3>Four levels, and what each should do</h3>
<p>A level is a promise about what happens next. <b>Error</b> means that a person should look at it, today. <b>Warn</b> means that something was odd and the service handled it. <b>Info</b> is the normal life. <b>Debug</b> is for a developer and is switched off in production. The 404 above is Info in the closing line, because nothing is wrong with our service when a client asks for something that does not exist. If every 404 were an error, nobody would read the errors after a week.</p>
[[table]]
<p>Write each problem once. A common pattern is to log an error and return it, and then the caller logs it and returns it too. In the end five lines describe one problem, and it looks like five. Add words on the way up with <code>fmt.Errorf("move: %w", err)</code>, and log at the top.</p>
<h3>What must never be in a log</h3>
<p>Logs are copied to other systems, kept for months and read by many people. So treat them like a postcard. No passwords, no tokens, no complete card numbers, no content of a request body. Even a name or an address brings duties under privacy laws, so prefer the number of the user. Our <code>Secret</code> type protects one setting, but nothing protects you from <code>logger.Info("request", "body", body)</code> except a review.</p>
<p>Text from outside is safe in one respect with a JSON handler. A client could send a request ID with a line break in it, to forge a second log line. JSON writes the break as two harmless characters. Our middleware also limits the length to 64, because otherwise somebody could fill your disk with long headers.</p>
<h3>Where the lines go</h3>
<p>The program writes to standard output and nothing else. It does not open files, rotate them or send them anywhere. The platform collects the output of all copies. This keeps the program simple, and it still works when the log system is down. Writing a line does take time, though, some microseconds each. In a loop over a million rows, count and write one line at the end.</p>
<p>Many people believe that they need a log line for everything because it might be useful later. For counting, a metric is far cheaper. For timing, a trace is better. A log is for the event itself, with the details that belong to this one case.</p>
<p>To keep in mind: fixed message, changing fields, the request ID on every line, one closing line, and no secrets.</p>
''',
 logs=goserve('logs', {'go.mod': gomod('logs', GIN), 'serve.go': SERVE_GO, 'main.go': LOGS}, [
    {'m': 'POST', 'path': '/transfers/ravi', 'h': {'X-Request-ID': 'shop-1'}},
    {'m': 'POST', 'path': '/transfers/nobody', 'h': {'X-Request-ID': 'shop-2'}, 'note': 'The client can quote the ID when it complains.'}], env={'GIN_MODE': 'release'}, only=['main.go'],
    notes={'main.go': {'func logger(ctx': 'Deeper code asks for the logger of this request.',
                       'id = rand.Text()': 'A random text from crypto/rand, when the client sent none.',
                       'l := base.With(': 'Every line of l carries this field.',
                       'c.FullPath(), "status"': 'The pattern of the route, not the path.',
                       'logger(ctx).Warn(': 'No request ID is written here, and still it is in the line.'}}, title='logs: one ID through all lines'),
 table=table(['Level', 'Example in the bank', 'Who reads it'], [
    ['Error', 'A transfer failed with a 500, a job was discarded', 'The person on duty'],
    ['Warn', 'A second try was needed, a transfer was refused', 'You, once a week'],
    ['Info', 'The closing line, start and end of the program', 'Anybody who searches for a request'],
    ['Debug', 'The SQL of each query', 'You, on your laptop']])),
 kw=['structured logging', 'slog', 'request ID', 'canonical log line', 'log levels', 'JSON logs', 'context logger', 'log injection', 'privacy'])

K.lesson('metrics', 'Metrics: counting instead of writing', fill('''
<p>A lighthouse keeper could write a letter about every ship that passes. Or he keeps a board with small rows of beads. For each ship he moves one bead, and for ships that were late he moves one on another row. In the evening the board tells him how many there were and what part was late, and it is the same small board after ten ships and after ten thousand. He has lost the names of the ships. For the question whether the harbour runs well, he does not need them.</p>
<p>This board is a <b>metric</b>, a number in the memory of your process that only costs some bytes. Every 15 seconds or so a program called Prometheus visits all copies, reads the boards and stores the values with the time. This visit is a <b>scrape</b>. From the stored values it can draw curves and raise alarms. In one respect a real board is better. When a copy restarts, its board begins at zero, and Prometheus must notice that and calculate around it.</p>
<h3>Three kinds of numbers</h3>
<p>A <b>counter</b> only goes up, like the kilometres of a car. You are rarely interested in its value. You look at how fast it grows, for example 40 requests in a second. A <b>gauge</b> goes up and down, like the fuel: requests in work, connections in use. A <b>histogram</b> is for times and sizes. It has several counters with borders, and each measurement falls into one of them.</p>
<p>Why not simply keep the average time. Suppose 92 requests take 20 ms and 8 take 800 ms. The average is 82 ms, a time that nobody experienced. It hides that eight of a hundred people waited almost a second. So we ask another question: below which time are 95 of 100 requests. This value is called the <b>p95</b>. The animation calculates both from the same requests.</p>
[[hist]]
<p>In the first run the average was 82 ms and the p95 about 688 ms. Every slow request really took 800 ms, so 688 is an estimate and not the truth. A histogram has no single times, it only knows how many fell between two borders, and it draws a straight line in between. In the last run the requests took 3 seconds, above the highest border, and nothing useful could be said. So put borders close to the times that matter to you. If you promise an answer within 300 ms, there must be a border at 0.3.</p>
<h3>Measuring all routes in one place</h3>
<p>One middleware is enough. It notes the time, lets the handler work, and then adds one to a counter and one measurement to a histogram. A fourth metric counts rupees. Numbers about the business belong on the board as well. If the requests go on but no money moves, something is broken that no technical number shows.</p>
[[metrics]]
<p>The reply of <code>/metrics</code> is plain text. Take the lines for <code>/accounts/:id</code>. Three requests came, two quick ones and account 7, which sleeps for 200 ms. The counter with <code>le="0.1"</code> says 2, and <code>le="0.5"</code> says 3. The letters mean less or equal, and each border includes everything below it. So the difference between two neighbours, here 1, is the number between 100 and 500 ms. The last border <code>+Inf</code> holds all.</p>
<p>At the end stands the counter by status. The unknown path <code>/wp-login.php</code>, which strangers on the internet try all day, was counted under the route <code>unknown</code>. The scrape itself does not appear, because <code>/metrics</code> was registered before the middleware.</p>
<h3>Labels, and how they explode</h3>
<p>The words in braces are <b>labels</b>. Each combination of label values is stored as its own series. This is what makes them useful, and it is also the most expensive mistake in this field. Try the label with the user in the animation.</p>
[[card]]
<p>With 20 routes and 5 status codes one histogram made 800 series, which is fine. With the number of the user as a label it became 8 million. This is not a rounding problem, it takes down the program that should watch over you. The same happens by accident when somebody uses <code>c.Request.URL.Path</code> as the route. Each account number is then a new value, and each stranger with an invented address adds one more. This is why our middleware uses <code>c.FullPath()</code> and one fixed word for all unknown paths.</p>
<p>A simple test: could you write down all values of a label on a piece of paper. If yes, use it. If not, the detail belongs into a log or a trace.</p>
<h3>From numbers to an alarm</h3>
<p>Prometheus has its own language for questions. Three queries cover most of what a service needs.</p>
[[promql]]
<p>Raise an alarm for something that a user feels. More than one percent of the requests fail for five minutes. The p95 is above your promise for ten minutes. The oldest job has waited for five minutes. A processor at 90 percent is no reason to wake anybody if all guests are served quickly. An alarm that nobody has to act on teaches people to ignore alarms.</p>
<h3>Numbers that you do not have to count</h3>
<p>Some values exist already, and you only need to ask for them. <code>pool.Stat()</code> knows the connections in use. The table <code>river_job</code> knows the age of the oldest waiting job. For these a <code>GaugeFunc</code> is right, a gauge with a function that is called at each scrape. The bank in the last lesson has three of them. Such a function must be quick and needs a time limit, because the scrape waits for it.</p>
<p>The price of metrics is small and fixed. What you give up are the single cases. When the curve of errors rises, the metric cannot tell you which customer it was. It is wrong to try to teach it that with more labels. Take the time from the curve and go to the traces and logs of these minutes.</p>
<p>To keep in mind: count, do not write. Use the p95 and not the average, borders near your promise, and only labels whose values you could list.</p>
''', hist=viz('gsvhist'), card=viz('gsvcard'),
 metrics=goserve('metrics', {'go.mod': gomod('metrics', GIN, PROM), 'serve.go': SERVE_GO, 'main.go': METRICS}, [
    {'path': '/accounts/1'}, {'path': '/accounts/2'}, {'path': '/accounts/7', 'note': 'This one sleeps for 200 ms.'},
    {'m': 'POST', 'path': '/transfers', 'body': '{}'}, {'path': '/wp-login.php', 'note': 'A stranger tries a door that we do not have.'}, {'path': '/metrics', 'note': 'What Prometheus reads at each visit.'}],
    env={'GIN_MODE': 'release'}, log=False, only=['main.go'],
    notes={'main.go': {'prometheus.NewRegistry()': 'A board of our own. Without it the library uses a global one.',
                       'Buckets: []float64{': 'The borders in seconds. Put them around your promise.',
                       'defer m.open.Dec()': 'Runs after a panic too, so the gauge never gets stuck.',
                       'route := c.FullPath()': 'The pattern of the route.',
                       'gin.WrapH(promhttp': 'Registered before Use, so it is not measured.'}}, title='metrics: a board with four rows'),
 promql=table(['Question', 'Query'], [
    ['Requests in a second', '<code>sum(rate(http_requests_total[5m]))</code>'],
    ['Share of failed requests', '<code>sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))</code>'],
    ['p95 for each route', '<code>histogram_quantile(0.95, sum by (route, le) (rate(http_request_duration_seconds_bucket[5m])))</code>']])),
 kw=['Prometheus', 'counter', 'gauge', 'histogram', 'p95', 'percentile', 'buckets', 'labels', 'cardinality', 'scrape', 'PromQL', 'histogram_quantile', 'GaugeFunc', 'alert'])

K.lesson('traces', 'Traces: following one request through everything', fill('''
<p>You send a parcel, and it carries a number. At each station somebody scans it: accepted at 9:10, in the van at 11:40, in the hall at 13:05, there until 21:30. The parcel took two days, and nobody is surprised any more, because you can see that it lay in one hall for eight hours. No single station did anything wrong in its own eyes. Only the list of all scans shows the hall.</p>
<p>A <b>trace</b> is this list for one request. Each piece of work with a beginning and an end is a <b>span</b>: the whole request, one query, one call to a mail service. All spans of a request carry the same <b>trace ID</b>, and each span knows its parent, so they form a tree. The parcel is only ever in one place, though. A request can do several things at once, and then spans lie next to each other.</p>
<h3>Why logs are not enough here</h3>
<p>You could log the time of every step. For one request on one machine this works. In our bank a transfer sends seven statements to the database, and then a job runs in a worker, perhaps on another machine and seconds later. To put the lines together by hand you need the same number in all of them, the parents and the exact times. A trace is exactly this, with a common format, so that finished tools can draw it. The drawing is called a <b>waterfall</b>.</p>
[[viz]]
<p>In the first run the fraud check took 120 of 154 ms. No work on our SQL would have helped. In the second run the read and the check ran side by side, and only the longer one counted. This is the greatest gift of a waterfall. You see at once which parts wait for each other without need.</p>
<h3>How the parent travels</h3>
<p>Inside a program the current span lives in the <b>context</b>. A new span looks into the context, finds its parent and puts itself in. This is why every function in this course passes <code>ctx</code> along. If one function passes <code>context.Background()</code> instead, the chain breaks there, and the spans below it appear as a trace of their own.</p>
<p>Between programs the context cannot travel, so the two IDs are written into a short text. The standard form is a header named <code>traceparent</code>, with a version, the trace ID, the span ID and a flag. The next service reads it and continues the same trace.</p>
<p>Our job needs the same trick. The handler is long gone when the worker starts. So we store the text in the arguments of the job. In <code>transfer.go</code> it is one more field, <code>Trace: traceOf(ctx)</code>, and the worker begins with <code>withTrace(ctx, job.Args.Trace)</code>.</p>
<h3>The bank with tracing</h3>
<p>Two libraries do most of the work. <code>otelgin</code> is a middleware that makes a span for each request. <code>otelpgx</code> is a listener for pgx that makes a span for each query. We add two spans by hand, for the job and for the mail. Finished spans normally go to a <b>collector</b> over the network. Here a small <b>exporter</b> of our own prints them as a tree when the program ends, so that you can read them on this page. The mail service is played by a pause of 30 ms.</p>
[[ops]]
<p>Read the tree at the end of the log. The first line is the whole request, a few milliseconds. Below it stand the statements in the order in which they ran: <code>BEGIN</code>, the insert that claims the key, two updates for the balances, the insert of the job, and <code>COMMIT</code>. The two lines named <code>WITH</code> belong to River. The first stores the job and the second rings the bell.</p>
<p>Some statements have a second span with the same name inside. This is the preparing step from the data chapter. PostgreSQL reads and plans the text once for each connection. The second <code>UPDATE</code> has no inner span, because the text was known by then. You see here with your own eyes what pgx does for you.</p>
<p>The job is the last child. It began after the commit and took a bit more than 30 ms, almost all of it in <code>send mail</code>. It is longer than its parent, the request. This looks strange only at first. The guest had his answer long before, and the job went on alone. In lesson 1 of the last chapter we calculated what it would mean if he had to wait for it.</p>
<h3>Not every request needs to be kept</h3>
<p>One transfer made about 20 spans. At 500 requests in a second that is 10,000 spans in a second, and storing all of them is expensive. So you keep a sample, for example every tenth trace. This is <b>sampling</b>. The decision is made once at the first span and travels with the flag in <code>traceparent</code>, so a trace is kept whole or not at all. In Go you set it with <code>sdktrace.ParentBased(sdktrace.TraceIDRatioBased(0.1))</code>.</p>
<p>The weak side is clear. The one slow request that you look for may be among the nine that were thrown away. A collector can wait until a trace is finished and then keep all slow and all failed ones. This is called tail sampling, and it is a job for the collector and not for your program.</p>
[[table]]
<h3>The price, and what not to put in</h3>
<p>A span is cheap and not free, so do not make one for each round of a loop. Make them where your program waits for somebody else. A span can have <b>attributes</b>, for example the number of the transfer. Here a value with millions of possibilities is allowed, since each span is stored alone anyway. Secrets are as forbidden as in a log. <code>otelpgx</code> stores the text of the queries, but by default not the values.</p>
<p>The last line of <code>main</code> matters. Spans are sent in groups, some seconds later. If the program ends without calling the shutdown function, the last group is lost, and that is the one you want after a crash. In our bank it is the first <code>defer</code>, so it runs last.</p>
<p>It is a common belief that tracing is only for large systems with many services. Our bank is one single program, and the tree above has already shown where its time goes.</p>
<p>To keep in mind: a span is a piece of work with a parent, the context carries it inside a program, and a short text carries it across every border, even into a job.</p>
''', viz=viz('gsvtrace'),
 ops=ops(['trace.go', 'jobs.go'], {'trace.go': {'ExportSpans(': 'The SDK hands over finished spans in groups.',
                         'sdktrace.WithBatcher(': 'Collects spans and exports them in the background.',
                         'propagation.TraceContext{}': 'The standard form with the name traceparent.',
                         'func traceOf(': 'From the context into a text, for the job.',
                         'func withTrace(': 'From the text back into a context.'},
            'jobs.go': {'Trace      string': 'The ticket that connects the job with its request.',
                        'Start(withTrace(ctx, job.Args.Trace)': 'The span of the job becomes a child of the request.'}},
    'ops: one transfer from the request to the mail'),
 table=table(['You want to send spans to', 'Then use'], [
    ['Your own terminal while you learn', '<code>stdouttrace</code>, or the small printer from above'],
    ['A collector, Jaeger or Grafana Tempo', '<code>otlptracehttp.New(ctx)</code> as the exporter, with the address in <code>OTEL_EXPORTER_OTLP_ENDPOINT</code>'],
    ['A paid service', 'Mostly the same, because nearly all of them accept the OTLP format']])),
 kw=['tracing', 'span', 'trace ID', 'traceparent', 'OpenTelemetry', 'otelgin', 'otelpgx', 'waterfall', 'sampling', 'exporter', 'OTLP', 'context propagation'])

K.lesson('pprof', 'Profiles: which function burns the time', fill('''
<p>A school wants to know how its caretaker spends the day. Somebody could follow him with a stopwatch, and he would work differently. A better way is to look out of the window a hundred times at random moments and note what he does. If he sweeps leaves in 40 of 100 looks, he spends about 40 percent of his day with leaves. Nobody disturbed him, and the more often you look, the better the number.</p>
<p>A <b>CPU profile</b> works like this. While it runs, the Go runtime interrupts the program 100 times for each second of processor time and notes which function is running and who called it. These notes are <b>samples</b>. The picture fails in one respect. If the caretaker sleeps, you see him sleep. If your program waits for a database, there is no sample at all, because a CPU profile looks only at work.</p>
[[viz]]
<p>In the first run 120 of 210 samples lay in <code>regexp.Compile</code>, more than half of the work. Without it the same processor could do a bit more than twice as much, and no more than that, whatever else you do. In the second run the program mostly waited, and one second gave only 50 samples. From so few you cannot trust small differences.</p>
<h3>The door for the profiler</h3>
<p>The package <code>net/http/pprof</code> adds pages to a server. The page <code>/debug/pprof/profile?seconds=30</code> listens for 30 seconds and sends the notes as a file. The tool <code>go tool pprof</code> can fetch and read it. So you can look into the running program in production, under real load, without a new deploy.</p>
<p>These pages must never be reachable for customers. They show function names and the command line, and anybody could keep your processor busy with them. If you import the package with an underscore, it adds itself to the <b>default mux</b> of <code>net/http</code>. Gin does not use that mux, but some other code may serve it one day. So the bank has a second server on its own port, which only the inner network can reach. The metrics are there too.</p>
<h3>Finding a mistake under load</h3>
<p>The program below has two routes that check the form of an account number. The slow one compiles the pattern in every request. This is easy to write, and it looks innocent in a review. Eight clients send requests as fast as they can. In the middle of it we fetch a profile of three seconds from the inner port, for each route.</p>
[[prof]]
<p>Start with the first two lines. In our run the fast route answered almost twice as many requests as the slow one, with one line moved. Now read the first table. The column <b>flat</b> counts the samples in the function itself, and <b>cum</b>, short for cumulative, counts the function together with everything that it calls. We sorted by cum, so the callers stand at the top. You can walk down like a detective: the server, Gin, <code>main.slow</code>, and below it <code>regexp.MustCompile</code> with almost all of the time of its caller.</p>
<p>In the second table we asked only for samples below <code>main.fast</code>. The pattern is gone from the top, and most of the rest is the writing of the JSON.</p>
<p>One thing does not add up at first sight. Compiling had about a quarter of the samples, and yet its removal nearly doubled the speed. Look at <code>runtime.mallocgc</code>, the function that hands out memory. Each compiled pattern is a lot of small objects, and the garbage collector must clean them up later. This work appears in other places of the profile and still belongs to the same mistake. A profile shows where the time is spent, and you must find out who caused it.</p>
<h3>Other profiles behind the same door</h3>
[[table]]
<p>The one for goroutines is the best friend in a mysterious standstill. Ask for <code>/debug/pprof/goroutine?debug=1</code>, and you get a list of all goroutines, grouped by the place where they stand. If 900 of them stand at the same line and wait for a connection of the pool, you have your answer. This is what the CPU profile cannot show.</p>
<p>Newer Go versions add a profile named <code>goroutineleak</code>. It lists goroutines that wait for something that can never happen, for example for a channel that nobody else knows any more. Such goroutines stay until the program ends, and each one keeps its memory. Before this you had to compare two lists by hand and guess.</p>
<p>The heap profile has a trap in its name. By default it shows what is alive now. If you want to know who creates the most garbage, ask for everything that was ever made, with <code>go tool pprof -sample_index=alloc_space</code>. In our example with the pattern the living memory was small all the time, and only this second view would have pointed to the compiler of the pattern.</p>
<h3>A habit instead of a rescue</h3>
<p>The best profile is the one from yesterday, when all was well. Save one for each release. When the new version is slower, <code>go tool pprof -diff_base old.prof new.prof</code> shows only what changed. And with <code>go tool pprof -http=:0 slow.prof</code> a browser opens with a picture called a <b>flame graph</b>, where the width of a bar is its share.</p>
<p>The cost while a CPU profile runs is small, because the program is interrupted only 100 times in a second, and it is zero when nobody looks. The real cost is your time. Do not begin with a profile when the trace says that the database takes 95 percent of the time.</p>
<p>Many people optimise what they think is slow. They replace a loop by a clever one and win nothing, because this loop had one percent of the samples. Experienced people are wrong about this as often as others. They only measure earlier.</p>
<p>To keep in mind: profile the real program under real load, sort by cum to find the culprit, keep the pages on an inner port, and remember that waiting is invisible in a CPU profile.</p>
''', viz=viz('gsvprof'),
 prof=svcmod('prof', {'go.mod': gomod('prof', GIN), 'main.go': PROF}, env={'GIN_MODE': 'release'},
    cmds=['go build -o prof . && ./prof', 'go tool pprof -top -cum -nodecount=14 prof slow.prof 2>/dev/null', 'go tool pprof -top -cum -focus=main.fast -nodecount=8 prof fast.prof 2>/dev/null'], only=['main.go'],
    sub=[(r'^(Build ID|Time):.*\n', '')],
    notes={'main.go': {'_ "net/http/pprof"': 'Adds the pages to http.DefaultServeMux, which only our inner server uses.',
                       'compiled again for every request': 'The mistake.',
                       'var compiled = regexp.MustCompile': 'Compiled once, when the program starts.',
                       'runtime.GOMAXPROCS(2)': 'Two cores, so that the numbers are easier to repeat.',
                       '/debug/pprof/profile?seconds=3': 'Three seconds are short. Take 30 in real life.'}}, title='prof: a profile while 8 clients are asking'),
 table=table(['Profile', 'Shows', 'Ask it when'], [
    ['<code>profile</code>', 'Processor time', 'The processor is busy'],
    ['<code>heap</code>', 'Objects that are alive, and all that were ever made', 'The memory grows, or the collector works a lot'],
    ['<code>goroutine</code>', 'Where every goroutine stands', 'The number of goroutines grows, or everything hangs'],
    ['<code>block</code> and <code>mutex</code>', 'Waiting for channels and locks, must be switched on first', 'The processor is idle and the service is slow'],
    ['<code>trace</code>', 'Every switch between goroutines, for the tool <code>go tool trace</code>', 'You need the exact order of events']])),
 kw=['pprof', 'CPU profile', 'flat', 'cum', 'flame graph', 'net/http/pprof', 'goroutine profile', 'heap profile', 'admin port', 'mallocgc', 'sampling profiler'])

K.lesson('health', 'Alive, ready, and a quiet goodbye', fill('''
<p>A doctor's practice has two signs. One is the light in the window, and it says that somebody is inside. The other hangs on the door and says <i>please come in</i> or <i>please wait</i>. When the doctor is in the middle of an emergency, the light is on and the sign says wait. It would be foolish to conclude from the sign that the practice has died, and to tear the house down and build a new one.</p>
<p>A platform such as Kubernetes asks your service both questions, over HTTP. <b>Liveness</b> means: is this process able to do anything at all. If the answer fails several times, the process is killed and started again. <b>Readiness</b> means: should it get requests now. If the answer fails, the process lives on, and the <b>load balancer</b>, which spreads the requests over all copies, leaves it out. In a practice a person reads the sign with common sense. A platform does exactly what the answer says, so the wrong answer can hurt.</p>
<h3>The check that kills everybody</h3>
<p>It sounds careful to ask the database in the liveness check. Think it through. The database has a short trouble of one minute. All ten copies answer that they are not alive. The platform kills all ten. They start again, find no database, and are killed again. When the database is back, ten cold copies open all their connections in the same second. A trouble of one minute has become one of ten minutes, and the restarts helped nobody, because a restart of your process does not repair a database.</p>
<p>So <code>/livez</code> asks nobody. It answers, and this proves that the process can still answer. <code>/readyz</code> may look at the database, with a short time limit. There is a catch with this one too. If the database is down for everybody, all copies become not ready, and the guests get an error from the balancer instead of one from you. For a service that is useless without its database this is acceptable. If half of your pages work without it, stay ready and let the other half fail.</p>
[[table]]
<h3>The sign must turn before the door closes</h3>
<p>In the last chapter we stopped the web server first and then the workers. One gap is left. The balancer asks for readiness only now and then. If the server closes its door at once, the balancer still believes the last answer and sends people to a closed door. Watch how many.</p>
[[viz]]
<p>With 20 requests in a second, a question every 5 seconds and no pause, up to 100 requests were lost. With a pause that is longer than the balancer needs, none was. In the third run the balancer wanted three bad answers before it believed them, as Kubernetes does by default with its probes, and then 6 seconds were too short.</p>
<p>The next program does not calculate this, it tries it out. Two real servers run behind a small balancer that asks each of them every 200 ms. In the middle of the traffic one server is stopped, first at once and then with a pause of 500 ms.</p>
[[ready]]
<p>When the server closed at once, some requests failed. In our run it was a small number out of a few hundred. This is what a deploy looks like for some of your guests, several times a day, and it never appears in your own error log, since the server that could log it is gone. With the pause no request failed. Nothing else in the program was changed.</p>
<h3>The whole bank</h3>
<p>Here is the program with everything from this chapter. The function <code>run</code> returns an error instead of calling <code>log.Fatal</code>, so that all the lines with <code>defer</code> are executed on every way out. The run is the same one as in the lesson about traces.</p>
[[ops]]
<p>Read the last lines of the log. The program says that it is not ready any more, waits one second, which is our setting for this page, and then closes. The error is null. After that the spans are printed, because sending them is the very last step.</p>
<p>Look at the two calls for <code>/metrics</code>. On the inner port, shown as 6060, the numbers appear: no connection is in use, the pool may have four, and no job waits. On the port of the customers there is only a 404.</p>
<p>Three lines deserve a second look. <code>jobs.Start(context.WithoutCancel(ctx))</code> cuts the workers off from the signal. Otherwise SIGTERM would cancel all running jobs at once, and we want them to finish. The <code>select</code> waits for the signal or for an error of a server. Without it a port that is already taken would leave you with a program that runs and serves nobody. And one common limit of 15 seconds holds for the web server and the workers together.</p>
<h3>Adding up the seconds</h3>
<p>Kubernetes waits 30 seconds by default before it kills. The bank needs its pause of 5 seconds and up to 15 seconds to close, so 20 at most. That leaves room for sending the last spans. If your balancer needs 30 seconds to notice, the pause must be longer, and then you must also raise <code>terminationGracePeriodSeconds</code>. Always change both numbers together.</p>
<p>The price of the pause is that each copy lives a few seconds longer in a deploy. On your laptop it is only annoying, so set <code>DRAIN_DELAY=0s</code> there.</p>
<p>It is often said that a modern platform takes care of all this. It sends the signal and it asks the questions. The answers are yours.</p>
<p>To keep in mind: liveness asks nobody, readiness may ask the database, and the goodbye has a fixed order. Say no, wait, close the door, let the jobs end, send the last spans.</p>
''', viz=viz('gsvready'),
 ready=svcmod('ready', {'go.mod': gomod('ready'), 'main.go': READY}, only=['main.go'],
    notes={'main.go': {'s.ready.Store(false)': 'From now on /readyz answers 503.',
                       'time.Sleep(delay)': 'The server still works for everybody who comes.',
                       'time.Tick(200 * time.Millisecond)': 'The balancer asks now and then, and in between it believes the last answer.',
                       'go servers[0].stop(delay)': 'The deploy.'}}, title='ready: two servers, one balancer, one deploy'),
 ops=ops(['main.go', 'admin.go'], {'main.go': {'if err := run(); err != nil': 'The only place that ends the program with an error.',
                       'defer stopTracing(': 'The first defer runs last.',
                       'the text of err could hold': 'A failed parse may repeat the address with its password.',
                       'context.WithoutCancel(ctx)': 'The signal must not cancel running jobs.',
                       'case err := <-failed:': 'For example when the port is taken.',
                       'h.closing.Store(true)': 'Step 1: say no.',
                       'time.Sleep(cfg.DrainDelay)': 'Step 2: wait until the balancer has noticed.',
                       'errors.Join(api.Shutdown': 'Steps 3 and 4: the door, then the jobs. Each argument is worked out before the next.'},
           'admin.go': {'func (h *health) livez': 'Asks nobody. It only proves that the process answers.',
                        'h.pool.Ping(ctx)': 'At most one second, because of the context.',
                        'jobs_oldest_wait_seconds': 'The alarm for the back room, from the last chapter.'}},
    'ops: the whole bank, from start to end'),
 table=table(['', 'Liveness', 'Readiness'], [
    ['The question', 'Can this process still answer', 'Should it get requests now'],
    ['When the answer fails', 'Kill and start again', 'Leave it out, let it live'],
    ['May it ask the database', 'No', 'Yes, with a short limit'],
    ['During the goodbye', 'Still yes', 'No, from the first moment']])),
 kw=['liveness', 'readiness', 'livez', 'readyz', 'health check', 'graceful shutdown', 'load balancer', 'drain delay', 'terminationGracePeriodSeconds', 'WithoutCancel', 'Kubernetes probes'])

K.lesson('levels', 'Practice: look into your own service', f'''
<p>The ladder shows the subject at four depths. The two small tasks run in the browser. In the first you find a percentile, in the second you write the check of the settings. The lab puts a panel into your own service.</p>
{ladder('<p>Write JSON logs with a request ID and answer /livez.</p>',
        '<p>Count requests and times in one middleware, check the settings at the start, and close in the right order.</p>',
        '<p>Trace requests into the jobs, profile under load, and raise alarms only for what users feel.</p>',
        '<p>Agree on a promise such as 99.9 percent of transfers below 300 ms, spend the rest of the failures on faster releases, and keep the bill for watching below its use.</p>')}
{grow('A log on your screen.', 'Metrics, traces and a clean end for one service.', 'A promise for many services, with alarms that mean something.')}
{task('p95', 'e', 'Average and p95', '<p>Write <code>p95</code>. It sorts a copy of the times and returns the value at place 95 of 100, counted from 1. The program must print <code>82 800</code>.</p>', fmt_go("""
package main

import "fmt"

func average(ms []int) int {
    sum := 0
    for _, m := range ms {
        sum += m
    }
    return sum / len(ms)
}

func p95(ms []int) int { return average(ms) }

func main() {
    var ms []int
    for i := 0; i < 100; i++ {
        if i%13 == 0 { // 8 slow requests
            ms = append(ms, 800)
        } else {
            ms = append(ms, 20)
        }
    }
    fmt.Println(average(ms), p95(ms))
}
"""), fmt_go("""
package main

import (
    "fmt"
    "sort"
)

func average(ms []int) int {
    sum := 0
    for _, m := range ms {
        sum += m
    }
    return sum / len(ms)
}

func p95(ms []int) int {
    s := append([]int(nil), ms...)
    sort.Ints(s)
    return s[len(s)*95/100-1]
}

func main() {
    var ms []int
    for i := 0; i < 100; i++ {
        if i%13 == 0 { // 8 slow requests
            ms = append(ms, 800)
        } else {
            ms = append(ms, 20)
        }
    }
    fmt.Println(average(ms), p95(ms))
}
"""), '82 800\n', 'Place 95 of 100 has the index 94. The histogram of the lesson said 688, because it can only estimate.')}
{task('config', 'm', 'All mistakes at once', '<p>Complete <code>check</code> so that it reports every problem and not only the first. The program must print <code>2 problems: PORT is not a number, DB is required</code> and then <code>0 problems: </code>.</p>', fmt_go("""
package main

import (
    "fmt"
    "strconv"
    "strings"
)

func check(env map[string]string) []string {
    var bad []string
    if _, err := strconv.Atoi(env["PORT"]); err != nil {
        return append(bad, "PORT is not a number")
    }
    return bad
}

func main() {
    for _, env := range []map[string]string{{"PORT": "80a"}, {"PORT": "80", "DB": "bank"}} {
        bad := check(env)
        fmt.Printf("%d problems: %s\\n", len(bad), strings.Join(bad, ", "))
    }
}
"""), fmt_go("""
package main

import (
    "fmt"
    "strconv"
    "strings"
)

func check(env map[string]string) []string {
    var bad []string
    if _, err := strconv.Atoi(env["PORT"]); err != nil {
        bad = append(bad, "PORT is not a number")
    }
    if env["DB"] == "" {
        bad = append(bad, "DB is required")
    }
    return bad
}

func main() {
    for _, env := range []map[string]string{{"PORT": "80a"}, {"PORT": "80", "DB": "bank"}} {
        bad := check(env)
        fmt.Printf("%d problems: %s\\n", len(bad), strings.Join(bad, ", "))
    }
}
"""), '2 problems: PORT is not a number, DB is required\n0 problems: \n', 'Do not return at the first problem. Add it to the list and go on.')}
{lab('a panel for your bank', '<ol><li>Download the files of the bank from this chapter, run <code>sqlc generate</code> and <code>go mod tidy</code>, and start it.</li><li>Send some transfers and open <code>localhost:6060/metrics</code>. Find the three numbers of the bank between those of the Go runtime.</li><li>Add the <code>Measure</code> middleware from the lesson about metrics to it, with the registry of the bank.</li><li>Start Prometheus with the small file from the setup box. Draw the p95 of each route.</li><li>Run <code>go tool pprof -http=:0 "http://localhost:6060/debug/pprof/profile?seconds=10"</code> while a loop in another terminal sends requests.</li><li>Stop PostgreSQL. Ask <code>/livez</code> and <code>/readyz</code>. Start it again and ask once more, without a restart of the bank.</li><li>Press Ctrl+C while requests are running and read the log from the word closing on.</li></ol>')}
<h3>Assignments</h3>
<ol class="go-assign">
<li><b>Easy.</b> Prove with a test that <code>/livez</code> answers 200 and <code>/readyz</code> answers 503 when the database is gone. No PostgreSQL may be needed for it. A model solution is below.</li>
<li><b>Medium.</b> Count the jobs. Use <code>client.Subscribe</code> and a counter with the labels kind and result, which is completed, failed, cancelled or discarded. Then write down the condition for an alarm in one sentence.</li>
<li><b>Hard.</b> Put the trace ID into every log line. Write a slog handler that wraps another one, reads the span from the context with <code>trace.SpanContextFromContext</code> and adds the field <code>trace_id</code>. Check with a test that a line without a span has no such field.</li>
</ol>
{sol('Show the model solution for the easy task', '<p>A pool can be made for an address where nobody listens, because it connects only when it is used. Port 1 on your own machine is such an address. The handlers are plain functions, so a recorder is enough.</p>' + svcmod('healthtest', dict(ops_files(), **{'health_test.go': HEALTH_TEST}), pre=SQLC, cmds=['go test -v -count=1 -run TestHealth .'], only=['health_test.go'], title='healthtest: a database that is not there', sub=[(r'^.*WARN not ready.*\n', '')]) + '<p>The process is alive and not ready. The warnings that the handler writes are cut here. A platform would leave this copy out and not kill it, and as soon as the database is back, the next question is answered with 200.</p>')}
''', kw=['beginner', 'expert', 'lab', 'assignments', 'p95 task', 'config task', 'SLO'])

K.lesson('recap', 'Chapter summary', f'''
<p>The bank can speak now. It refuses to start with wrong settings, it counts what happens, it can show the path of a single transfer into the back room and out to the mail service, and it leaves without slamming the door. None of this changed what it does for its customers. It changes how long you search when something is wrong.</p>
{recap([
    '<b>Questions first</b>: metrics say that, traces say where, logs say what, profiles say why.',
    '<b>Settings</b>: one struct, read once, all mistakes together with <code>errors.Join</code>, secrets that hide themselves.',
    '<b>Logs</b>: JSON with fixed messages, the request ID on every line, one closing line for each request.',
    '<b>Metrics</b>: counter, gauge, histogram. Use the p95, borders near your promise, labels with few values.',
    '<b>Traces</b>: the context carries the span, <code>traceparent</code> carries it over borders and into a job.',
    '<b>Profiles</b>: <code>/debug/pprof</code> on an inner port, under real load, sorted by cum.',
    '<b>Health and goodbye</b>: liveness asks nobody. Say no, wait, close, let the jobs end, send the last spans.'],
    'The same service in chi and in Echo, and how to choose.')}
''', kw=['summary'])

K.quiz('e', 'Which tool tells you first that something is wrong with a service?', ['Metrics with an alarm', 'A CPU profile', 'The source code', 'A trace of one request'], 0, 'The panel in the car.', 'Metrics are cheap enough to be watched all the time. A trace and a profile help afterwards, when you know that there is a problem and when it began.')
K.quiz('e', 'A setting is wrong. What should the service do?', ['Refuse to start and name all problems', 'Use zero and go on', 'Write a warning and go on', 'Ask again after a minute'], 0, 'The list of the pilot.', 'A failed start is noticed at once, and the old copies keep working. A service with zero workers looks healthy and sends no mail.')
K.quiz('e', 'What is a gauge?', ['A number that can go up and down', 'A number that only goes up', 'A list of all requests', 'A picture of a trace'], 0, 'The fuel.', 'Connections in use is a gauge. A number that only grows, such as all requests so far, is a counter.')
K.quiz('e', 'What does a failed liveness check lead to?', ['The process is killed and started again', 'The process gets no requests but lives on', 'Nothing, it is only for people', 'The database is restarted'], 0, 'The light in the window.', 'Leaving a copy out without killing it is what readiness does. Mixing up the two is a classic mistake.')
K.quiz('m', '92 requests take 20 ms and 8 take 800 ms. Why is the average of 82 ms a bad number to watch?', ['It hides that 8 percent of the guests wait almost a second', 'It is calculated wrongly', 'Averages need more than 1000 requests', 'It is too expensive to calculate'], 0, 'A time that nobody experienced.', 'The calculation is right and cheap. The trouble is that it mixes two groups. The p95 lies in the slow group and shows it.')
K.quiz('m', 'Which label is dangerous for a metric?', ['The number of the account', 'The pattern of the route', 'The status code', 'The method'], 0, 'Could you list all values.', 'Each value makes new series, and there is no end to account numbers. Routes, codes and methods have a few fixed values.')
K.quiz('m', 'A CPU profile of a slow service shows almost nothing. What is likely?', ['The service waits, for example for the database', 'The profiler is broken', 'The service has no bug', 'The profile ran under too much load'], 0, 'The caretaker sleeps.', 'Waiting makes no samples. Look at a trace or at the goroutine profile, which shows where everybody stands.')
K.quiz('m', 'Why is the trace text stored in the arguments of a job?', ['The worker runs later, perhaps elsewhere, and has no context from the request', 'River demands it', 'To make the job unique', 'To encrypt the arguments'], 0, 'The number on the parcel.', 'A context lives in the memory of one process. The text traceparent can be stored and turned back into a context. For uniqueness it would even be harmful, because it differs in each request.')
K.quiz('h', 'All copies check the database in their liveness probe, and the database is down for a minute. What happens?', ['All copies are killed again and again, and the trouble lasts longer than the minute', 'Only the slow copies are killed', 'The guests notice nothing', 'The balancer sends everything to one copy'], 0, 'A restart does not repair a database.', 'The probes fail everywhere at once. After the restarts all copies open their connections at the same time. Put the database into readiness.')
K.quiz('h', 'The balancer asks every 10 s and needs 3 bad answers. The service waits 5 s before Shutdown. What will you see in a deploy?', ['Some requests fail, because the balancer notices only after about 30 s', 'Nothing, 5 s are enough for everybody', 'All requests fail', 'The jobs are lost'], 0, 'Three times ten.', 'For about 25 seconds the balancer still sends requests to a closed door. Make the pause longer or let the balancer ask more often. The jobs are in the table and safe.')
K.quiz('h', 'regexp.Compile had a quarter of the samples. After its removal the service was almost twice as fast. Why more than a quarter?', ['It also caused work of the garbage collector, which is counted elsewhere', 'The profile was too short to be true', 'Compiling twice takes four times as long', 'Gin became faster'], 0, 'mallocgc.', 'Each pattern makes many small objects. Handing out and cleaning up memory appears under other names in the profile. A profile shows the place and not always the cause.')
K.quiz('x', 'Interview: users say that the service is slow since yesterday. Describe your path.', ['Check p95 and errors over time, find the route and the moment, open traces of slow requests, then logs or a profile for the part that takes the time', 'Restart all copies and wait for new complaints', 'Take a CPU profile and optimise the top function', 'Read all logs since yesterday'], 0, 'From the panel to the hill.', 'Each step makes the search smaller. A restart destroys the evidence. A profile helps only if the time goes into your own code. Reading all logs takes days, while the ID from a trace leads to a few lines.')
spread(K)

K.calc('e', 'A service gets 200 requests in a second and writes 3 log lines for each. How many lines are written in one minute?', '36000', 'First one second.', ['200 &times; 3 = 600 lines in a second.', 'A minute has 60 seconds.', eq('600 &times; 60 = 36,000')], check=36000)
K.calc('e', 'A counter shows 12,000 at 10:00 and 15,000 at 10:05. How many requests per second is that?', '10', 'Difference over time.', ['15,000 - 12,000 = 3,000 requests.', '5 minutes are 300 seconds.', eq('3,000 / 300 = 10')], check=10)
K.calc('m', 'A histogram with 5 borders has the labels route (12 values) and status (4 values). How many series does it make? (Each combination has 8.)', '384', 'Multiply all.', ['12 &times; 4 = 48 combinations.', 'Each has 5 borders, +Inf, a sum and a count, so 8.', eq('48 &times; 8 = 384')], check=384)
K.calc('m', '90 of 100 requests are below 100 ms and 10 lie between 100 and 500 ms. Estimate the p95 in ms with a straight line inside the counter.', '300', '95 is 5 more than 90.', ['The counter begins at 100 and is 400 wide.', '5 of its 10 requests are needed, that is half.', eq('100 + 400 &times; 5 / 10 = 300 ms')], check=300)
K.calc('h', 'A balancer asks every 5 s and believes after 2 bad answers. The server gets 40 requests per second and waits 4 s before it closes. How many requests may fail at most?', '240', 'When does it know.', ['It knows after 2 &times; 5 = 10 s.', 'The door closes after 4 s, so 6 s are open to trouble.', eq('6 &times; 40 = 240')], check=240)
K.calc('h', 'A function has 60 percent of the CPU samples, and you remove it completely. How many times as many requests can the same processor handle at best?', '2.5', 'What is left.', ['40 percent of the work remains.', '100 / 40 is the gain.', eq('100 / 40 = 2.5')], check=2.5)

K.must('Settings', 'loadConfig(getenv) (Config, error): defaults, ranges, errors.Join. main exits with 1. type Secret string with LogValue and String.')
K.must('Log line', 'slog.NewJSONHandler(os.Stdout, opts), base.With("request_id", id) in the context, one line at the end: method, route pattern, status, ms.')
K.must('Metrics', 'CounterVec{method, route, status}, HistogramVec{route} in seconds, GaugeFunc for the pool and the oldest job. c.FullPath(), never the path. /metrics on the inner port.')
K.must('Tracing', 'otelgin.Middleware(name), pgx ConnConfig.Tracer = otelpgx.NewTracer(), tracer.Start(ctx, name) + defer span.End(), traceparent for jobs, provider.Shutdown at the very end.')
K.must('pprof', 'go tool pprof -top -cum http://host:6060/debug/pprof/profile?seconds=30. flat = here, cum = with callees. goroutine?debug=1 when it hangs. -http=:0 for the flame graph.')
K.must('Goodbye', 'readyz 503, sleep longer than period &times; failures, api.Shutdown, jobs.Stop, pool.Close, tracer shutdown. The sum stays below the grace period.')

T = K.topic(
    slug='go-svc-ops', topic='go-svc-ops', step=(3, 'Jobs and operation', 'go-s3v', 'Background work that survives a crash, and a service you can look into.', 'Advanced'),
    title='Operating a Go service: config, slog, Prometheus, OpenTelemetry, pprof and shutdown', short='Operate a service', badge='3.2', minutes=100,
    lead='Make the bank observable and safe to deploy: settings that are checked at the start, JSON logs with a request ID, Prometheus metrics with a p95 that means something, OpenTelemetry traces that follow a transfer into its job, a CPU profile under load, health checks that do not kill healthy copies, and a shutdown that loses no request.',
    desc='Go service observability tutorial: configuration environment variables validation errors.Join secrets, log/slog JSON request id, Prometheus client_golang counter gauge histogram p95 buckets label cardinality, OpenTelemetry tracing otelgin otelpgx traceparent context propagation, pprof CPU profile under load flat cum, liveness readiness probes, graceful shutdown drain delay Kubernetes SIGTERM',
    summary='Checked settings, logs, metrics, traces, profiles, health checks and a clean goodbye for a Go service.',
    keywords=['observability', 'slog', 'Prometheus', 'OpenTelemetry', 'pprof', 'readiness', 'graceful shutdown'],
    recap='<p>Check settings at the start, log one searchable line per request, watch the p95 and the errors, trace into the jobs, profile under load, and say no before you close the door.</p>',
    added='2026-12-26')
