"""The bank of the Go services part, shared by the chapters go-svc-jobs, go-svc-ops and go-chi-echo.

It is the bank of chapter 3 (accounts, transfers, sqlc, goose) with what chapter 5 adds: an idempotency key for each
transfer and a River job that is written in the same transaction (the outbox). bank_files(...) gives all its files, and
keyword arguments replace or add files. Go code is indented with spaces here, svckit formats it.
"""
from svckit import SERVE_GO, gomod

GIN = 'github.com/gin-gonic/gin v1.12.0'
PGX = 'github.com/jackc/pgx/v5 v5.14.0'
GOOSE = 'github.com/pressly/goose/v3 v3.30.2'
RIVER = 'github.com/riverqueue/river v0.51.3'
RIVERPG = 'github.com/riverqueue/river/riverdriver/riverpgxv5 v0.51.3'

M1 = """
-- +goose Up
CREATE TABLE accounts (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner      text NOT NULL UNIQUE,
    balance    bigint NOT NULL CHECK (balance >= 0),
    created_at timestamptz NOT NULL DEFAULT now()
);

-- +goose Down
DROP TABLE accounts;
"""

M2 = """
-- +goose Up
CREATE TABLE transfers (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    from_id    bigint NOT NULL REFERENCES accounts (id),
    to_id      bigint NOT NULL REFERENCES accounts (id),
    amount     bigint NOT NULL CHECK (amount > 0),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX transfers_from_idx ON transfers (from_id);

-- +goose Down
DROP TABLE transfers;
"""

SQLC_YAML = """
version: "2"
sql:
  - engine: "postgresql"
    schema: "migrations"
    queries: "query"
    gen:
      go:
        package: "db"
        out: "db"
        sql_package: "pgx/v5"
        emit_json_tags: true
"""

QUERIES = """
-- name: CreateAccount :one
INSERT INTO accounts (owner, balance)
VALUES ($1, $2)
RETURNING *;

-- name: GetAccount :one
SELECT * FROM accounts
WHERE id = $1;

-- name: ListAccounts :many
SELECT * FROM accounts
ORDER BY id;

-- name: AddBalance :one
UPDATE accounts
SET balance = balance + sqlc.arg(amount)
WHERE id = sqlc.arg(id)
RETURNING *;

-- name: CreateTransfer :one
INSERT INTO transfers (from_id, to_id, amount)
VALUES ($1, $2, $3)
RETURNING *;
"""

MAPERR = """
package main

import (
    "errors"
    "net/http"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgconn"
)

// SQLSTATE codes from the PostgreSQL docs, appendix A
const (
    uniqueViolation     = "23505"
    foreignKeyViolation = "23503"
    checkViolation      = "23514"
)

// statusOf turns a database error into an HTTP status and a message that is safe to show.
func statusOf(err error) (int, string) {
    if errors.Is(err, pgx.ErrNoRows) {
        return http.StatusNotFound, "account not found"
    }
    var pg *pgconn.PgError
    if errors.As(err, &pg) {
        switch pg.Code {
        case uniqueViolation:
            return http.StatusConflict, "that owner already has an account"
        case foreignKeyViolation:
            return http.StatusNotFound, "account not found"
        case checkViolation:
            return http.StatusUnprocessableEntity, "insufficient funds or bad amount"
        }
    }
    return http.StatusInternalServerError, "internal error"
}
"""

M3 = """
-- +goose Up
ALTER TABLE transfers ADD COLUMN idem_key text UNIQUE;

-- +goose Down
ALTER TABLE transfers DROP COLUMN idem_key;
"""

BANK_QUERIES = QUERIES.replace("""-- name: CreateTransfer :one
INSERT INTO transfers (from_id, to_id, amount)
VALUES ($1, $2, $3)
RETURNING *;
""", """-- name: ClaimTransfer :one
INSERT INTO transfers (from_id, to_id, amount, idem_key)
VALUES (sqlc.arg(from_id), sqlc.arg(to_id), sqlc.arg(amount), sqlc.arg(idem_key)::text)
ON CONFLICT (idem_key) DO NOTHING
RETURNING *;

-- name: GetTransferByKey :one
SELECT * FROM transfers
WHERE idem_key = sqlc.arg(idem_key)::text;

-- name: GetReceipt :one
SELECT t.id, t.amount, f.owner AS from_owner, r.owner AS to_owner
FROM transfers t
JOIN accounts f ON f.id = t.from_id
JOIN accounts r ON r.id = t.to_id
WHERE t.id = $1;
""")

TRANSFER = """
package main

import (
    "context"
    "errors"

    "example.com/bank/db"
    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/riverqueue/river"
)

var errKeyReused = errors.New("this key was used for another transfer")

type Server struct {
    pool *pgxpool.Pool
    q    *db.Queries
    jobs *river.Client[pgx.Tx]
}

// Transfer moves money once for each key. The bool says that the transfer had already happened before.
func (s *Server) Transfer(ctx context.Context, key string, from, to, amount int64) (db.Transfer, bool, error) {
    var t db.Transfer
    replay := false
    err := pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
        q := s.q.WithTx(tx)

        // 1. claim the key. A second request with the same key waits here until the first one has ended.
        var err error
        t, err = q.ClaimTransfer(ctx, db.ClaimTransferParams{FromID: from, ToID: to, Amount: amount, IdemKey: key})
        if errors.Is(err, pgx.ErrNoRows) {
            replay = true
            if t, err = q.GetTransferByKey(ctx, key); err != nil {
                return err
            }
            if t.FromID != from || t.ToID != to || t.Amount != amount {
                return errKeyReused
            }
            return nil
        }
        if err != nil {
            return err
        }

        // 2. move the money, lower id first, as in the chapter about the data layer
        first, second := db.AddBalanceParams{ID: from, Amount: -amount}, db.AddBalanceParams{ID: to, Amount: amount}
        if to < from {
            first, second = second, first
        }
        if _, err := q.AddBalance(ctx, first); err != nil {
            return err
        }
        if _, err := q.AddBalance(ctx, second); err != nil {
            return err
        }

        // 3. write down the job. It counts only if the money moved.
        _, err = s.jobs.InsertTx(ctx, tx, ReceiptArgs{TransferID: t.ID}, nil)
        return err
    })
    return t, replay, err
}
"""

JOBS = """
package main

import (
    "context"
    "fmt"
    "log"
    "time"

    "example.com/bank/db"
    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/riverqueue/river"
    "github.com/riverqueue/river/riverdriver/riverpgxv5"
    "github.com/riverqueue/river/rivermigrate"
)

type ReceiptArgs struct {
    TransferID int64 `json:"transfer_id"`
}

func (ReceiptArgs) Kind() string { return "receipt" }

type ReceiptWorker struct {
    river.WorkerDefaults[ReceiptArgs]
    q    *db.Queries
    send func(ctx context.Context, key, text string) error // the mail service
}

func (w *ReceiptWorker) Work(ctx context.Context, job *river.Job[ReceiptArgs]) error {
    r, err := w.q.GetReceipt(ctx, job.Args.TransferID)
    if err != nil {
        return err
    }
    key := fmt.Sprintf("receipt-%d", r.ID) // the same in every try
    return w.send(ctx, key, fmt.Sprintf("%s sent %d to %s", r.FromOwner, r.Amount, r.ToOwner))
}

// newJobs makes the tables of River and a client with its workers.
func newJobs(ctx context.Context, pool *pgxpool.Pool, w *ReceiptWorker) (*river.Client[pgx.Tx], error) {
    driver := riverpgxv5.New(pool)
    m, err := rivermigrate.New(driver, nil)
    if err != nil {
        return nil, err
    }
    if _, err := m.Migrate(ctx, rivermigrate.DirectionUp, nil); err != nil {
        return nil, err
    }
    workers := river.NewWorkers()
    river.AddWorker(workers, w)
    return river.NewClient(driver, &river.Config{
        Queues:          map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 10}},
        Workers:         workers,
        JobTimeout:      10 * time.Second,
        SoftStopTimeout: 5 * time.Second,
    })
}

// logMail stands for a real mail service. A real one gets the key as well, and drops repeats.
func logMail(_ context.Context, key, text string) error {
    log.Printf("mail %s: %s", key, text)
    return nil
}
"""

BANK_MAIN = """
package main

import (
    "context"
    "embed"
    "errors"
    "io/fs"
    "log"
    "net/http"
    "os"
    "time"

    "example.com/bank/db"
    "github.com/gin-gonic/gin"
    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/jackc/pgx/v5/stdlib"
    "github.com/pressly/goose/v3"
)

//go:embed migrations/*.sql
var migrations embed.FS

func migrate(ctx context.Context, pool *pgxpool.Pool) error {
    sub, err := fs.Sub(migrations, "migrations")
    if err != nil {
        return err
    }
    p, err := goose.NewProvider(goose.DialectPostgres, stdlib.OpenDBFromPool(pool), sub)
    if err != nil {
        return err
    }
    _, err = p.Up(ctx)
    return err
}

func fail(c *gin.Context, err error) {
    if errors.Is(err, errKeyReused) {
        c.JSON(http.StatusUnprocessableEntity, gin.H{"error": err.Error()})
        return
    }
    code, msg := statusOf(err)
    if code == http.StatusInternalServerError {
        log.Printf("db error: %v", err)
    }
    c.JSON(code, gin.H{"error": msg})
}

func (s *Server) postAccount(c *gin.Context) {
    var in struct {
        Owner   string `json:"owner" binding:"required"`
        Balance int64  `json:"balance" binding:"gte=0"`
    }
    if err := c.ShouldBindJSON(&in); err != nil {
        c.JSON(http.StatusUnprocessableEntity, gin.H{"error": "owner is required, balance must be 0 or more"})
        return
    }
    a, err := s.q.CreateAccount(c.Request.Context(), db.CreateAccountParams{Owner: in.Owner, Balance: in.Balance})
    if err != nil {
        fail(c, err)
        return
    }
    c.JSON(http.StatusCreated, gin.H{"id": a.ID, "owner": a.Owner, "balance": a.Balance})
}

func (s *Server) getAccounts(c *gin.Context) {
    all, err := s.q.ListAccounts(c.Request.Context())
    if err != nil {
        fail(c, err)
        return
    }
    out := make([]gin.H, 0, len(all))
    for _, a := range all {
        out = append(out, gin.H{"id": a.ID, "owner": a.Owner, "balance": a.Balance})
    }
    c.JSON(http.StatusOK, out)
}

func (s *Server) postTransfer(c *gin.Context) {
    key := c.GetHeader("Idempotency-Key")
    if key == "" || len(key) > 255 {
        c.JSON(http.StatusBadRequest, gin.H{"error": "send an Idempotency-Key header with 1 to 255 characters"})
        return
    }
    var in struct {
        From   int64 `json:"from" binding:"required"`
        To     int64 `json:"to" binding:"required,nefield=From"`
        Amount int64 `json:"amount" binding:"required,gt=0"`
    }
    if err := c.ShouldBindJSON(&in); err != nil {
        c.JSON(http.StatusUnprocessableEntity, gin.H{"error": "from, to and a positive amount are required"})
        return
    }
    t, replay, err := s.Transfer(c.Request.Context(), key, in.From, in.To, in.Amount)
    if err != nil {
        fail(c, err)
        return
    }
    if replay {
        c.Header("Idempotent-Replayed", "true")
    }
    c.JSON(http.StatusCreated, gin.H{"id": t.ID, "from": t.FromID, "to": t.ToID, "amount": t.Amount})
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    if err := migrate(ctx, pool); err != nil {
        log.Fatal("migrations: ", err)
    }
    q := db.New(pool)
    jobs, err := newJobs(ctx, pool, &ReceiptWorker{q: q, send: logMail})
    if err != nil {
        log.Fatal("jobs: ", err)
    }
    s := &Server{pool: pool, q: q, jobs: jobs}

    r := gin.New()
    r.Use(gin.Recovery())
    r.POST("/accounts", s.postAccount)
    r.GET("/accounts", s.getAccounts)
    r.POST("/transfers", s.postTransfer)

    if err := jobs.Start(ctx); err != nil {
        log.Fatal("jobs: ", err)
    }
    serve(r) // comes back after Ctrl+C or SIGTERM, when the open requests are done

    stop, cancel := context.WithTimeout(context.Background(), 10*time.Second)
    defer cancel()
    if err := jobs.Stop(stop); err != nil {
        log.Print("jobs: ", err)
    }
    log.Print("workers stopped")
}
"""

SQLC = [['sqlc', 'generate']]


def bank_files(*more, **files):
    """All files of the bank. more = extra go.mod lines. files: name with _go instead of .go, for example main_go=..."""
    out = {'go.mod': gomod('bank', GIN, PGX, GOOSE, RIVER, RIVERPG, *more), 'sqlc.yaml': SQLC_YAML,
           'migrations/00001_accounts.sql': M1, 'migrations/00002_transfers.sql': M2, 'migrations/00003_idempotency.sql': M3,
           'query/queries.sql': BANK_QUERIES, 'errors.go': MAPERR, 'transfer.go': TRANSFER, 'jobs.go': JOBS, 'serve.go': SERVE_GO,
           'main.go': BANK_MAIN}
    out.update({k.replace('_go', '.go'): v for k, v in files.items()})
    return out


# ---------- what the chapter about operating the service adds ----------
PROM = 'github.com/prometheus/client_golang v1.25.0'
OTEL = 'go.opentelemetry.io/otel v1.48.0'
OTELSDK = 'go.opentelemetry.io/otel/sdk v1.48.0'
OTELGIN = 'go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin v0.73.0'
OTELPGX = 'github.com/exaring/otelpgx v0.14.0'

CONFIG = """
package main

import (
    "errors"
    "fmt"
    "log/slog"
    "strconv"
    "time"
)

// Secret is a text that never shows itself in a log.
type Secret string

func (Secret) LogValue() slog.Value { return slog.StringValue("(hidden)") }
func (Secret) String() string       { return "(hidden)" }

type Config struct {
    Port        int
    AdminPort   int
    DatabaseURL Secret
    Workers     int
    DrainDelay  time.Duration
    LogLevel    slog.Level
}

// loadConfig reads the environment once and reports every problem together.
func loadConfig(getenv func(string) string) (Config, error) {
    var errs []error
    bad := func(name string, err error) { errs = append(errs, fmt.Errorf("%s: %w", name, err)) }

    number := func(name string, def, min, max int) int {
        s := getenv(name)
        if s == "" {
            return def
        }
        n, err := strconv.Atoi(s)
        if err != nil {
            bad(name, fmt.Errorf("%q is not a whole number", s))
        } else if n < min || n > max {
            bad(name, fmt.Errorf("%d is outside of %d to %d", n, min, max))
        }
        return n
    }

    c := Config{
        Port:        number("PORT", 8080, 1, 65535),
        AdminPort:   number("ADMIN_PORT", 6060, 1, 65535),
        DatabaseURL: Secret(getenv("DATABASE_URL")),
        Workers:     number("WORKERS", 10, 1, 1000),
        DrainDelay:  5 * time.Second,
    }
    if c.DatabaseURL == "" {
        bad("DATABASE_URL", errors.New("is required"))
    }
    if s := getenv("DRAIN_DELAY"); s != "" {
        d, err := time.ParseDuration(s)
        if err != nil {
            bad("DRAIN_DELAY", fmt.Errorf("%q is not a duration such as 5s", s))
        }
        c.DrainDelay = d
    }
    if s := getenv("LOG_LEVEL"); s != "" {
        if err := c.LogLevel.UnmarshalText([]byte(s)); err != nil {
            bad("LOG_LEVEL", fmt.Errorf("%q is not debug, info, warn or error", s))
        }
    }
    return c, errors.Join(errs...)
}
"""

TRACE = """
package main

import (
    "context"
    "fmt"
    "os"
    "slices"
    "strings"
    "sync"

    "go.opentelemetry.io/otel"
    "go.opentelemetry.io/otel/propagation"
    sdktrace "go.opentelemetry.io/otel/sdk/trace"
    "go.opentelemetry.io/otel/trace"
)

// printer is a small exporter. It collects the finished spans and prints them as a tree at the end.
// A real service sends them to a collector with otlptracehttp.
type printer struct {
    mu    sync.Mutex
    spans []sdktrace.ReadOnlySpan
}

func (p *printer) ExportSpans(_ context.Context, s []sdktrace.ReadOnlySpan) error {
    p.mu.Lock()
    defer p.mu.Unlock()
    p.spans = append(p.spans, s...)
    return nil
}

func (p *printer) Shutdown(context.Context) error {
    slices.SortFunc(p.spans, func(a, b sdktrace.ReadOnlySpan) int { return a.StartTime().Compare(b.StartTime()) })
    var show func(parent trace.SpanID, id trace.TraceID, depth int)
    show = func(parent trace.SpanID, id trace.TraceID, depth int) {
        for _, s := range p.spans {
            if s.Parent().SpanID() == parent && s.SpanContext().TraceID() == id {
                ms := float64(s.EndTime().Sub(s.StartTime()).Microseconds()) / 1000
                name := strings.Repeat("  ", depth) + s.Name()
                fmt.Fprintf(os.Stdout, "  %-50.50s %6.1f ms\\n", name, ms)
                show(s.SpanContext().SpanID(), id, depth+1)
            }
        }
    }
    n := 0
    for _, s := range p.spans {
        if !s.Parent().IsValid() && strings.HasPrefix(s.Name(), "POST /transfers") {
            n++
            fmt.Println("trace", n)
            show(trace.SpanID{}, s.SpanContext().TraceID(), 0)
        }
    }
    return nil
}

// startTracing sets the global tracer. Call the returned function at the very end of main.
func startTracing() func(context.Context) error {
    tp := sdktrace.NewTracerProvider(sdktrace.WithBatcher(&printer{}))
    otel.SetTracerProvider(tp)
    otel.SetTextMapPropagator(propagation.TraceContext{})
    return tp.Shutdown
}

// traceOf writes the trace of ctx into a text such as 00-<trace id>-<span id>-01.
func traceOf(ctx context.Context) string {
    c := propagation.MapCarrier{}
    otel.GetTextMapPropagator().Inject(ctx, c)
    return c["traceparent"]
}

// withTrace goes the other way: ctx belongs to that trace from now on.
func withTrace(ctx context.Context, parent string) context.Context {
    return otel.GetTextMapPropagator().Extract(ctx, propagation.MapCarrier{"traceparent": parent})
}
"""

ADMIN = """
package main

import (
    "context"
    "log/slog"
    "net/http"
    "net/http/pprof"
    "sync/atomic"
    "time"

    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/client_golang/prometheus/collectors"
    "github.com/prometheus/client_golang/prometheus/promhttp"
)

// health answers the two questions of the platform.
type health struct {
    pool    *pgxpool.Pool
    closing atomic.Bool
}

// livez: is this process able to do anything at all. It asks nobody else.
func (h *health) livez(w http.ResponseWriter, _ *http.Request) { w.Write([]byte("alive\\n")) }

// readyz: should this copy get requests now.
func (h *health) readyz(w http.ResponseWriter, r *http.Request) {
    if h.closing.Load() {
        http.Error(w, "closing", http.StatusServiceUnavailable)
        return
    }
    ctx, cancel := context.WithTimeout(r.Context(), time.Second)
    defer cancel()
    if err := h.pool.Ping(ctx); err != nil {
        slog.Warn("not ready", "err", err)
        http.Error(w, "database not reachable", http.StatusServiceUnavailable)
        return
    }
    w.Write([]byte("ready\\n"))
}

// newRegistry holds the numbers of the Go runtime, of the pool and of the queue.
func newRegistry(pool *pgxpool.Pool) *prometheus.Registry {
    reg := prometheus.NewRegistry()
    gauge := func(name, help string, f func() float64) {
        reg.MustRegister(prometheus.NewGaugeFunc(prometheus.GaugeOpts{Name: name, Help: help}, f))
    }
    gauge("db_pool_in_use", "Connections that are lent out.", func() float64 { return float64(pool.Stat().AcquiredConns()) })
    gauge("db_pool_max", "The most connections of this process.", func() float64 { return float64(pool.Stat().MaxConns()) })
    gauge("jobs_oldest_wait_seconds", "Age of the oldest job that is ready and still waits.", func() float64 {
        ctx, cancel := context.WithTimeout(context.Background(), time.Second)
        defer cancel()
        var s float64
        err := pool.QueryRow(ctx, "SELECT coalesce(extract(epoch FROM now() - min(scheduled_at)), 0)::float8 FROM river_job WHERE state = 'available'").Scan(&s)
        if err != nil {
            return -1
        }
        return s
    })
    reg.MustRegister(collectors.NewGoCollector())
    return reg
}

// adminServer has the pages that no customer may see. Keep its port closed to the outside.
func adminServer(addr string, reg *prometheus.Registry) *http.Server {
    mux := http.NewServeMux()
    mux.Handle("GET /metrics", promhttp.HandlerFor(reg, promhttp.HandlerOpts{}))
    mux.HandleFunc("GET /debug/pprof/", pprof.Index)
    mux.HandleFunc("GET /debug/pprof/profile", pprof.Profile)
    mux.HandleFunc("GET /debug/pprof/trace", pprof.Trace)
    return &http.Server{Addr: addr, Handler: mux, ReadHeaderTimeout: 5 * time.Second}
}
"""

OPS_MAIN = """
package main

import (
    "context"
    "embed"
    "errors"
    "fmt"
    "io/fs"
    "log/slog"
    "net/http"
    "os"
    "os/signal"
    "syscall"
    "time"

    "example.com/bank/db"
    "github.com/exaring/otelpgx"
    "github.com/gin-gonic/gin"
    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/jackc/pgx/v5/stdlib"
    "github.com/pressly/goose/v3"
    "go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin"
)

//go:embed migrations/*.sql
var migrations embed.FS

func main() {
    if err := run(); err != nil {
        slog.Error("stopped", "err", err)
        os.Exit(1)
    }
}

func run() error {
    cfg, err := loadConfig(os.Getenv)
    if err != nil {
        return err
    }
    slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: cfg.LogLevel})))
    ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
    defer stop()
    stopTracing := startTracing()
    defer stopTracing(context.Background()) // last of all, so that the final spans are sent

    pc, err := pgxpool.ParseConfig(string(cfg.DatabaseURL))
    if err != nil {
        return errors.New("DATABASE_URL cannot be read") // the text of err could hold the password
    }
    pc.ConnConfig.Tracer = otelpgx.NewTracer() // a span for each query
    pool, err := pgxpool.NewWithConfig(ctx, pc)
    if err != nil {
        return err
    }
    defer pool.Close()
    if err := migrate(ctx, pool); err != nil {
        return fmt.Errorf("migrations: %w", err)
    }
    q := db.New(pool)
    jobs, err := newJobs(ctx, pool, &ReceiptWorker{q: q, send: logMail})
    if err != nil {
        return fmt.Errorf("jobs: %w", err)
    }
    // the workers must not end with ctx, they are stopped below
    if err := jobs.Start(context.WithoutCancel(ctx)); err != nil {
        return fmt.Errorf("jobs: %w", err)
    }

    s, h := &Server{pool: pool, q: q, jobs: jobs}, &health{pool: pool}
    r := gin.New()
    r.GET("/livez", gin.WrapF(h.livez))
    r.GET("/readyz", gin.WrapF(h.readyz))
    r.Use(otelgin.Middleware("bank"), gin.Recovery())
    r.POST("/accounts", s.postAccount)
    r.GET("/accounts", s.getAccounts)
    r.POST("/transfers", s.postTransfer)

    api := &http.Server{Addr: fmt.Sprintf(":%d", cfg.Port), Handler: r, ReadHeaderTimeout: 5 * time.Second}
    admin := adminServer(fmt.Sprintf(":%d", cfg.AdminPort), newRegistry(pool))
    failed := make(chan error, 2)
    go func() { failed <- api.ListenAndServe() }()
    go func() { failed <- admin.ListenAndServe() }()
    slog.Info("started", "port", cfg.Port, "admin_port", cfg.AdminPort, "database", cfg.DatabaseURL)

    select {
    case err := <-failed: // for example, the port is taken
        return err
    case <-ctx.Done():
    }

    h.closing.Store(true)
    slog.Info("closing: not ready any more", "wait", cfg.DrainDelay.String())
    time.Sleep(cfg.DrainDelay) // the load balancer notices and sends no new requests

    end, cancel := context.WithTimeout(context.Background(), 15*time.Second)
    defer cancel()
    err = errors.Join(api.Shutdown(end), jobs.Stop(end), admin.Shutdown(end))
    slog.Info("closed", "err", err)
    return err
}
"""

OPS_HANDLERS = BANK_MAIN.replace("""    "embed"
""", "").replace("""    "os"
    "time"
""", "").replace("""
    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/jackc/pgx/v5/stdlib"
    "github.com/pressly/goose/v3"
""", "").replace("""//go:embed migrations/*.sql
var migrations embed.FS

""", "")
OPS_HANDLERS = OPS_HANDLERS[:OPS_HANDLERS.index('func main() {')]
_MIG = OPS_HANDLERS[OPS_HANDLERS.index('func migrate('):OPS_HANDLERS.index('func fail(')]
OPS_HANDLERS = OPS_HANDLERS.replace(_MIG, '').replace('    "context"\n', '').replace('    "io/fs"\n', '')
OPS_MAIN = OPS_MAIN.replace('func main() {', _MIG + 'func main() {', 1)

OPS_JOBS = JOBS.replace("""    TransferID int64 `json:"transfer_id"`
}""", """    TransferID int64  `json:"transfer_id"`
    Trace      string `json:"trace"` // the trace of the request that made this job
}""", 1).replace("""    r, err := w.q.GetReceipt(""", """    ctx, span := otel.Tracer("bank").Start(withTrace(ctx, job.Args.Trace), "job receipt")
    defer span.End()
    r, err := w.q.GetReceipt(""").replace("""func logMail(_ context.Context, key, text string) error {
""", """func logMail(ctx context.Context, key, text string) error {
    _, span := otel.Tracer("bank").Start(ctx, "send mail")
    defer span.End()
    time.Sleep(30 * time.Millisecond) // a mail service is slow
""").replace("""    "github.com/riverqueue/river/rivermigrate"
""", """    "github.com/riverqueue/river/rivermigrate"
    "go.opentelemetry.io/otel"
""")
OPS_TRANSFER = TRANSFER.replace('ReceiptArgs{TransferID: t.ID}', 'ReceiptArgs{TransferID: t.ID, Trace: traceOf(ctx)}')


def ops_files(**files):
    """The bank with settings, health, metrics, traces and a careful end. serve.go is gone, main.go does its work."""
    out = bank_files(PROM, OTEL, OTELSDK, OTELGIN, OTELPGX)
    del out['serve.go']
    out.update({'config.go': CONFIG, 'trace.go': TRACE, 'admin.go': ADMIN, 'handlers.go': OPS_HANDLERS, 'jobs.go': OPS_JOBS,
                'transfer.go': OPS_TRANSFER, 'main.go': OPS_MAIN})
    out.update({k.replace('_go', '.go'): v for k, v in files.items()})
    return out
