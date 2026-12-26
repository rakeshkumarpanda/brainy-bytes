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
