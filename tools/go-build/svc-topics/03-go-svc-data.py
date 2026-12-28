# Go services 2.1: the data layer. Checked against the module sources on proxy.golang.org: pgx v5.14.0 (pgxpool.New,
# ParseConfig, Config.MaxConns, MinConns, MaxConnLifetime, MaxConnIdleTime, HealthCheckPeriod, Pool.Stat with
# AcquireCount and EmptyAcquireCount, Begin, BeginTx, pgx.ErrNoRows, pgconn.PgError with Code, stdlib.OpenDBFromPool),
# goose v3.30.2 (NewProvider, DialectPostgres, Up, Status, GetDBVersion, MigrationResult, one transaction per
# migration file), sqlc v1.32.0 (sqlc.yaml version 2, engine postgresql, sql_package pgx/v5, :one :many :exec, WithTx,
# goose migrations as schema with the down parts ignored), the PostgreSQL 16 docs (SQLSTATE 23505 unique_violation,
# 23503 foreign_key_violation, 23514 check_violation, 40P01 deadlock_detected, row locks taken by UPDATE, the default
# pool limit max_connections = 100). Stories: Sentry's post about 2015-07-20 and GitLab's postmortem of the 2017-01-31
# outage. Every program ran with go run on the build machine against a real PostgreSQL 16 server.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import versus, recap
from pykit import grow
from gakit import setup, lab
from gokit import chapter, task, see
from svckit import goserve, svcmod, SERVE_GO, gomod, fmt_go, story, fill, sol, spread, pg_version

chapter('go-svc-data')
K = Kit()

GIN = 'github.com/gin-gonic/gin v1.12.0'
PGX = 'github.com/jackc/pgx/v5 v5.14.0'
GOOSE = 'github.com/pressly/goose/v3 v3.30.2'
PGV = pg_version()

POOL = """
package main

import (
    "context"
    "fmt"
    "log"
    "os"
    "sync"
    "time"

    "github.com/jackc/pgx/v5/pgxpool"
)

func main() {
    ctx := context.Background()
    cfg, err := pgxpool.ParseConfig(os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    cfg.MaxConns = 3
    cfg.MinConns = 1
    cfg.MaxConnLifetime = 30 * time.Minute
    cfg.MaxConnIdleTime = 5 * time.Minute

    pool, err := pgxpool.NewWithConfig(ctx, cfg)
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    if err := pool.Ping(ctx); err != nil {
        log.Fatal("database not reachable: ", err)
    }

    var version string
    pool.QueryRow(ctx, "SHOW server_version").Scan(&version)
    fmt.Println("connected to PostgreSQL", version)

    start := time.Now()
    var wg sync.WaitGroup
    for i := 1; i <= 9; i++ {
        wg.Add(1)
        go func() {
            defer wg.Done()
            // each query holds a connection for 200 ms
            if _, err := pool.Exec(ctx, "SELECT pg_sleep(0.2)"); err != nil {
                log.Print(err)
            }
        }()
    }
    wg.Wait()
    took := time.Since(start).Round(100 * time.Millisecond)

    s := pool.Stat()
    fmt.Printf("9 queries of 200 ms with MaxConns %d took about %v\\n", s.MaxConns(), took)
    fmt.Println("acquires:", s.AcquireCount(), " had to wait:", s.EmptyAcquireCount(), " open conns:", s.TotalConns())
}
"""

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

M3_BAD = """
-- +goose Up
ALTER TABLE accounts ADD COLUMN email text NOT NULL;
CREATE UNIQUE INDEX accounts_email_idx ON accounts (email);

-- +goose Down
DROP INDEX accounts_email_idx;
ALTER TABLE accounts DROP COLUMN email;
"""

M3_GOOD = """
-- +goose Up
ALTER TABLE accounts ADD COLUMN email text;

-- +goose Down
ALTER TABLE accounts DROP COLUMN email;
"""

MIGRATE = """
package main

import (
    "context"
    "embed"
    "fmt"
    "io/fs"
    "log"
    "os"

    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/jackc/pgx/v5/stdlib"
    "github.com/pressly/goose/v3"
)

//go:embed migrations/*.sql
var good embed.FS

//go:embed broken/*.sql
var broken embed.FS

func migrate(ctx context.Context, pool *pgxpool.Pool, files embed.FS, dir string) {
    sub, _ := fs.Sub(files, dir)
    db := stdlib.OpenDBFromPool(pool)
    defer db.Close()
    p, err := goose.NewProvider(goose.DialectPostgres, db, sub)
    if err != nil {
        log.Fatal(err)
    }
    results, err := p.Up(ctx)
    for _, r := range results {
        fmt.Printf("  up %s\\n", r.Source.Path)
    }
    if err != nil {
        fmt.Println("  error:", err)
    }
    v, _ := p.GetDBVersion(ctx)
    fmt.Println("  database is at version", v)
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()

    fmt.Println("first deploy:")
    migrate(ctx, pool, good, "migrations")

    fmt.Println("second deploy, nothing new:")
    migrate(ctx, pool, good, "migrations")

    pool.Exec(ctx, "INSERT INTO accounts (owner, balance) VALUES ('asha', 100), ('ravi', 50)")

    fmt.Println("third deploy, with a migration that cannot work on existing rows:")
    migrate(ctx, pool, broken, "broken")

    var cols int
    pool.QueryRow(ctx, "SELECT count(*) FROM information_schema.columns WHERE table_name = 'accounts' AND column_name = 'email'").Scan(&cols)
    fmt.Println("email columns after the failed migration:", cols)
}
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

SQLC_MAIN = """
package main

import (
    "context"
    "errors"
    "fmt"
    "log"
    "os"

    "example.com/bank/db"
    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
)

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    pool.Exec(ctx, "CREATE TABLE accounts (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, owner text NOT NULL UNIQUE, balance bigint NOT NULL CHECK (balance >= 0), created_at timestamptz NOT NULL DEFAULT now())")

    q := db.New(pool)
    a, err := q.CreateAccount(ctx, db.CreateAccountParams{Owner: "asha", Balance: 100})
    if err != nil {
        log.Fatal(err)
    }
    fmt.Printf("created %d %s %d\\n", a.ID, a.Owner, a.Balance)

    a, _ = q.AddBalance(ctx, db.AddBalanceParams{ID: a.ID, Amount: 25})
    fmt.Println("after +25:", a.Balance)

    _, err = q.GetAccount(ctx, 99)
    fmt.Println("account 99:", err, "| is ErrNoRows:", errors.Is(err, pgx.ErrNoRows))

    all, _ := q.ListAccounts(ctx)
    fmt.Println("accounts:", len(all))
}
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

BANK = """
package main

import (
    "context"
    "embed"
    "io/fs"
    "log"
    "net/http"
    "os"

    "example.com/bank/db"
    "github.com/gin-gonic/gin"
    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/jackc/pgx/v5/stdlib"
    "github.com/pressly/goose/v3"
)

//go:embed migrations/*.sql
var migrations embed.FS

type Server struct {
    pool *pgxpool.Pool
    q    *db.Queries
}

// Transfer moves money inside one transaction. Any error rolls everything back.
func (s *Server) Transfer(ctx context.Context, from, to, amount int64) (db.Transfer, error) {
    tx, err := s.pool.Begin(ctx)
    if err != nil {
        return db.Transfer{}, err
    }
    defer tx.Rollback(ctx) // does nothing after a successful Commit

    q := s.q.WithTx(tx)
    // update the lower id first, so two opposite transfers never wait for each other in a circle
    first, second := db.AddBalanceParams{ID: from, Amount: -amount}, db.AddBalanceParams{ID: to, Amount: amount}
    if to < from {
        first, second = second, first
    }
    if _, err := q.AddBalance(ctx, first); err != nil {
        return db.Transfer{}, err
    }
    if _, err := q.AddBalance(ctx, second); err != nil {
        return db.Transfer{}, err
    }
    t, err := q.CreateTransfer(ctx, db.CreateTransferParams{FromID: from, ToID: to, Amount: amount})
    if err != nil {
        return db.Transfer{}, err
    }
    return t, tx.Commit(ctx)
}

func fail(c *gin.Context, err error) {
    code, msg := statusOf(err)
    if code == http.StatusInternalServerError {
        log.Printf("db error: %v", err)
    }
    c.JSON(code, gin.H{"error": msg})
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()

    sub, _ := fs.Sub(migrations, "migrations")
    p, err := goose.NewProvider(goose.DialectPostgres, stdlib.OpenDBFromPool(pool), sub)
    if err != nil {
        log.Fatal(err)
    }
    if _, err := p.Up(ctx); err != nil {
        log.Fatal("migrations: ", err)
    }

    s := &Server{pool: pool, q: db.New(pool)}
    r := gin.New()
    r.Use(gin.Recovery())

    r.POST("/accounts", func(c *gin.Context) {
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
        c.JSON(http.StatusCreated, a)
    })
    r.GET("/accounts", func(c *gin.Context) {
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
    })
    r.POST("/transfers", func(c *gin.Context) {
        var in struct {
            From   int64 `json:"from" binding:"required"`
            To     int64 `json:"to" binding:"required,nefield=From"`
            Amount int64 `json:"amount" binding:"required,gt=0"`
        }
        if err := c.ShouldBindJSON(&in); err != nil {
            c.JSON(http.StatusUnprocessableEntity, gin.H{"error": "from, to and a positive amount are required"})
            return
        }
        t, err := s.Transfer(c.Request.Context(), in.From, in.To, in.Amount)
        if err != nil {
            fail(c, err)
            return
        }
        c.JSON(http.StatusCreated, gin.H{"id": t.ID, "from": t.FromID, "to": t.ToID, "amount": t.Amount})
    })
    serve(r)
}
"""

RACE = """
package main

import (
    "context"
    "errors"
    "fmt"
    "log"
    "os"
    "sync"
    "time"

    "github.com/jackc/pgx/v5/pgconn"
    "github.com/jackc/pgx/v5/pgxpool"
)

// move takes money from one account to the other. ordered=true locks the lower id first.
func move(ctx context.Context, pool *pgxpool.Pool, from, to int, ordered bool) error {
    tx, err := pool.Begin(ctx)
    if err != nil {
        return err
    }
    defer tx.Rollback(ctx)
    a, b := from, to
    if ordered && b < a {
        a, b = b, a
    }
    delta := map[int]int{from: -1, to: 1}
    if _, err := tx.Exec(ctx, "UPDATE accounts SET balance = balance + $1 WHERE id = $2", delta[a], a); err != nil {
        return err
    }
    time.Sleep(20 * time.Millisecond) // the other transfer gets time to lock its first row
    if _, err := tx.Exec(ctx, "UPDATE accounts SET balance = balance + $1 WHERE id = $2", delta[b], b); err != nil {
        return err
    }
    return tx.Commit(ctx)
}

func run(ctx context.Context, pool *pgxpool.Pool, ordered bool) {
    pool.Exec(ctx, "UPDATE accounts SET balance = 1000")
    var wg sync.WaitGroup
    var mu sync.Mutex
    deadlocks, ok := 0, 0
    for i := 0; i < 10; i++ {
        for _, dir := range [][2]int{{1, 2}, {2, 1}} {
            wg.Add(1)
            go func() {
                defer wg.Done()
                err := move(ctx, pool, dir[0], dir[1], ordered)
                mu.Lock()
                defer mu.Unlock()
                var pg *pgconn.PgError
                switch {
                case err == nil:
                    ok++
                case errors.As(err, &pg) && pg.Code == "40P01":
                    deadlocks++
                default:
                    log.Print(err)
                }
            }()
        }
    }
    wg.Wait()
    var total int
    pool.QueryRow(ctx, "SELECT sum(balance) FROM accounts").Scan(&total)
    fmt.Printf("ordered=%v: %d committed, %d stopped by deadlock_detected (40P01), total money %d\\n", ordered, ok, deadlocks, total)
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    pool.Exec(ctx, "CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL CHECK (balance >= 0))")
    pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 1000), (2, 1000)")

    run(ctx, pool, false)
    run(ctx, pool, true)
}
"""

BANK_FILES = {'go.mod': gomod('bank', GIN, PGX, GOOSE), 'sqlc.yaml': SQLC_YAML,
              'migrations/00001_accounts.sql': M1, 'migrations/00002_transfers.sql': M2,
              'query/queries.sql': QUERIES, 'errors.go': MAPERR, 'serve.go': SERVE_GO, 'main.go': BANK}

INJECT = """
package main

import (
    "context"
    "fmt"
    "log"
    "os"

    "github.com/jackc/pgx/v5"
)

func main() {
    ctx := context.Background()
    conn, err := pgx.Connect(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer conn.Close(ctx)
    conn.Exec(ctx, "CREATE TABLE accounts (id int, owner text, balance int)")
    conn.Exec(ctx, "INSERT INTO accounts VALUES (1, 'asha', 100), (2, 'ravi', 50), (3, 'O''Brien', 70)")

    count := func(label, sql string, args ...any) {
        var n int
        err := conn.QueryRow(ctx, sql, args...).Scan(&n)
        fmt.Printf("%-28s rows: %d  error: %v\\n", label, n, err)
    }
    for _, name := range []string{"asha", "O'Brien", "x' OR 'a' = 'a"} {
        fmt.Println("owner =", name)
        count("  glued into the text", "SELECT count(*) FROM accounts WHERE owner = '"+name+"'")
        count("  sent as a value", "SELECT count(*) FROM accounts WHERE owner = $1", name)
    }
}
"""

LEAK = """
package main

import (
    "context"
    "fmt"
    "log"
    "os"
    "time"

    "github.com/jackc/pgx/v5/pgxpool"
)

func main() {
    ctx := context.Background()
    cfg, err := pgxpool.ParseConfig(os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    cfg.MaxConns = 2
    pool, err := pgxpool.NewWithConfig(ctx, cfg)
    if err != nil {
        log.Fatal(err)
    }

    for i := 1; i <= 3; i++ {
        wait, cancel := context.WithTimeout(ctx, 300*time.Millisecond)
        rows, err := pool.Query(wait, "SELECT generate_series(1, 3)")
        if err != nil {
            fmt.Printf("query %d: %v\\n", i, err)
        } else {
            rows.Next() // read one row, then forget rows.Close()
            fmt.Printf("query %d: got a row, connections in use: %d\\n", i, pool.Stat().AcquiredConns())
        }
        _ = cancel // kept open on purpose, cancel would hide the leak
    }
}
"""

LOST = """
package main

import (
    "context"
    "fmt"
    "log"
    "os"
    "sync"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
)

// readThenWrite reads the balance into Go, adds 10 and writes the sum back.
func readThenWrite(ctx context.Context, tx pgx.Tx, lock string) error {
    var b int
    if err := tx.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1"+lock).Scan(&b); err != nil {
        return err
    }
    _, err := tx.Exec(ctx, "UPDATE accounts SET balance = $1 WHERE id = 1", b+10)
    return err
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL")+"&pool_max_conns=10")
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    pool.Exec(ctx, "CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL)")
    pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 0)")

    ways := []struct {
        name string
        do   func(tx pgx.Tx) error
    }{
        {"read, add in Go, write", func(tx pgx.Tx) error { return readThenWrite(ctx, tx, "") }},
        {"the same with FOR UPDATE", func(tx pgx.Tx) error { return readThenWrite(ctx, tx, " FOR UPDATE") }},
        {"balance = balance + 10", func(tx pgx.Tx) error {
            _, err := tx.Exec(ctx, "UPDATE accounts SET balance = balance + 10 WHERE id = 1")
            return err
        }},
    }
    for _, w := range ways {
        pool.Exec(ctx, "UPDATE accounts SET balance = 0")
        var wg sync.WaitGroup
        for range 100 {
            wg.Go(func() {
                if err := pgx.BeginFunc(ctx, pool, w.do); err != nil {
                    log.Print(err)
                }
            })
        }
        wg.Wait()
        var b int
        pool.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&b)
        fmt.Printf("%-26s 100 deposits of 10, balance %d\\n", w.name, b)
    }
}
"""

RETRY = """
package main

import (
    "context"
    "errors"
    "fmt"
    "log"
    "math/rand/v2"
    "os"
    "sync"
    "sync/atomic"
    "time"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgconn"
    "github.com/jackc/pgx/v5/pgxpool"
)

// retry runs do in a serializable transaction, and again when Postgres asks for it.
func retry(ctx context.Context, pool *pgxpool.Pool, tries int, do func(pgx.Tx) error) (int, error) {
    for n := 1; ; n++ {
        err := pgx.BeginTxFunc(ctx, pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, do)
        var pg *pgconn.PgError
        again := errors.As(err, &pg) && (pg.Code == "40001" || pg.Code == "40P01")
        if !again || n == tries {
            return n, err
        }
        time.Sleep(time.Duration(rand.IntN(10*n)) * time.Millisecond)
    }
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    pool.Exec(ctx, "CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL)")
    pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 0)")

    for _, tries := range []int{1, 50} {
        pool.Exec(ctx, "UPDATE accounts SET balance = 0")
        var wg sync.WaitGroup
        var failed, extra atomic.Int32
        for range 20 {
            wg.Go(func() {
                n, err := retry(ctx, pool, tries, func(tx pgx.Tx) error {
                    var b int
                    if err := tx.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&b); err != nil {
                        return err
                    }
                    _, err := tx.Exec(ctx, "UPDATE accounts SET balance = $1 WHERE id = 1", b+10)
                    return err
                })
                extra.Add(int32(n - 1))
                if err != nil {
                    failed.Add(1)
                }
            })
        }
        wg.Wait()
        var b int
        pool.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&b)
        ok := 20 - int(failed.Load())
        fmt.Printf("up to %d tries: %d of 20 saved, balance %d (%d x 10), retries needed: %t\\n", tries, ok, b, ok, extra.Load() > 0)
    }
}
"""

HALF = """
package main

import (
    "context"
    "errors"
    "fmt"
    "log"
    "os"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgconn"
    "github.com/jackc/pgx/v5/pgxpool"
)

// execer is the one method that a pool and a transaction have in common here.
type execer interface {
    Exec(ctx context.Context, sql string, args ...any) (pgconn.CommandTag, error)
}

func move(ctx context.Context, db execer, from, to, amount int) error {
    if _, err := db.Exec(ctx, "UPDATE accounts SET balance = balance - $1 WHERE id = $2", amount, from); err != nil {
        return err
    }
    tag, err := db.Exec(ctx, "UPDATE accounts SET balance = balance + $1 WHERE id = $2", amount, to)
    if err != nil {
        return err
    }
    if tag.RowsAffected() == 0 {
        return errors.New("no such account")
    }
    return nil
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    pool.Exec(ctx, "CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL)")

    reset := func() {
        pool.Exec(ctx, "TRUNCATE accounts")
        pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 100), (2, 50)")
    }
    show := func(label string) {
        var total int
        pool.QueryRow(ctx, "SELECT sum(balance) FROM accounts").Scan(&total)
        fmt.Printf("%-28s all money together: %d\\n", label, total)
    }

    reset()
    show("at the start")
    err = move(ctx, pool, 1, 99, 30)
    fmt.Println("without a transaction:", err)
    show("after the failed transfer")

    reset()
    err = pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error { return move(ctx, tx, 1, 99, 30) })
    fmt.Println("with a transaction:", err)
    show("after the failed transfer")

    // who sees what while a transaction is open
    tx, err := pool.Begin(ctx)
    if err != nil {
        log.Fatal(err)
    }
    defer tx.Rollback(ctx)
    move(ctx, tx, 1, 2, 30)
    var in, out int
    tx.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&in)
    pool.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&out)
    fmt.Println("before commit: inside", in, "outside", out)
    tx.Commit(ctx)
    pool.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&out)
    fmt.Println("after commit:  outside", out)
}
"""

SAFEMIG = """
package main

import (
    "context"
    "fmt"
    "log"
    "os"
    "testing/fstest"

    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/jackc/pgx/v5/stdlib"
    "github.com/pressly/goose/v3"
)

var files = fstest.MapFS{
    "00001_accounts.sql": {Data: []byte("-- +goose Up\\nCREATE TABLE accounts (id int PRIMARY KEY, owner text NOT NULL);\\nINSERT INTO accounts VALUES (1, 'asha'), (2, 'ravi');\\n")},
    "00002_expand.sql":   {Data: []byte("-- +goose Up\\nALTER TABLE accounts ADD COLUMN email text;\\n")},
    "00003_fill.sql":     {Data: []byte("-- +goose Up\\nUPDATE accounts SET email = owner || '@example.com' WHERE email IS NULL;\\n")},
    "00004_contract.sql": {Data: []byte("-- +goose Up\\nALTER TABLE accounts ALTER COLUMN email SET NOT NULL;\\n")},
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    p, err := goose.NewProvider(goose.DialectPostgres, stdlib.OpenDBFromPool(pool), files)
    if err != nil {
        log.Fatal(err)
    }

    oldInsert := func(id int64) error { // the old program is still running and knows nothing about email
        _, err := pool.Exec(ctx, "INSERT INTO accounts (id, owner) VALUES ($1, 'new')", id)
        return err
    }
    for v := int64(1); v <= 3; v++ { // one step for each release
        if _, err := p.UpTo(ctx, v); err != nil {
            log.Fatal(err)
        }
        fmt.Printf("version %d: insert by the old program: %v\\n", v, oldInsert(10+v))
    }

    _, err = p.UpTo(ctx, 4)
    fmt.Println("contract too early:", err)

    // now every old program is stopped, so nobody writes empty emails any more
    pool.Exec(ctx, "UPDATE accounts SET email = owner || '@example.com' WHERE email IS NULL")
    _, err = p.UpTo(ctx, 4)
    fmt.Println("contract after a last fill:", err)
    fmt.Println("version 4: insert by the old program:", oldInsert(14))
}
"""

COLLECT = """
package main

import (
    "context"
    "fmt"
    "log"
    "os"
    "time"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
)

type Account struct {
    ID      int64
    Owner   string
    Balance int64
}

func rich(ctx context.Context, pool *pgxpool.Pool, min int64) ([]Account, error) {
    ctx, cancel := context.WithTimeout(ctx, 300*time.Millisecond)
    defer cancel()
    rows, err := pool.Query(ctx, "SELECT id, owner, balance FROM accounts WHERE balance >= $1 ORDER BY id", min)
    if err != nil {
        return nil, err
    }
    return pgx.CollectRows(rows, pgx.RowToStructByName[Account]) // reads all rows and closes them
}

func main() {
    ctx := context.Background()
    cfg, err := pgxpool.ParseConfig(os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    cfg.MaxConns = 1 // one forgotten connection would stop everything
    pool, err := pgxpool.NewWithConfig(ctx, cfg)
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    pool.Exec(ctx, "CREATE TABLE accounts (id bigint, owner text, balance bigint)")
    pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 'asha', 100), (2, 'ravi', 50), (3, 'mina', 70)")

    for i := 1; i <= 3; i++ {
        list, err := rich(ctx, pool, 60)
        fmt.Println("query", i, list, err, "in use:", pool.Stat().AcquiredConns())
    }
}
"""

K.lesson('why', 'One place in the code that speaks SQL', fill('''
<p>In a pharmacy you never walk behind the counter. You hand over a slip of paper, the pharmacist goes to the shelves, and you get a box. She knows that the drawers were sorted anew last week. You do not have to know. If every customer went to the shelves himself, each new order of the drawers would confuse the whole town, and one day somebody would put a box back in the wrong place.</p>
<p>The <b>data layer</b> is this counter. It is the part of a service that talks to the database, and the only part that does. A handler asks it for an account or for a transfer and gets a Go value back. The comparison is weak in one place. A pharmacist thinks for herself and may refuse, while a data layer should stay simple. The rules of the business belong into the code above it, and the rules about the data belong into the database below it.</p>
<h3>What happens without it</h3>
<p>You may have seen a service where the SQL stands inside the handlers. It starts well, because everything is in one place. Then the column <code>name</code> is renamed to <code>owner</code>. Now you search all handlers for queries that use it, and Go does not help you, since for the compiler a query is only text. Two handlers do the same transfer in slightly different ways, and only one of them checks the balance. A test of a handler always needs a database.</p>
<p>So we collect all queries in one package. This chapter builds it from four tools, and each of them removes one kind of pain. You will meet them one after the other, so a short look is enough now.</p>
[[tools]]
<p>PostgreSQL itself is the fifth part, and it does more than store rows. It checks rules such as a balance is never below zero, it keeps two writers apart, and it undoes half finished work. A good data layer uses these powers instead of rebuilding them in Go.</p>
<h3>A driver is a translator</h3>
<p>PostgreSQL listens on a network port and speaks its own language of messages. A <b>driver</b> is the library that speaks it for you. It opens the connection, sends your SQL, reads the rows and turns them into Go types. The driver in this chapter is called <b>pgx</b>. The standard library has a package named <code>database/sql</code> as well, which works with many databases as long as a driver is plugged in below. pgx can be such a driver, or you can use it directly.</p>
[[versus]]
<p>We use pgx directly, since this service will never run on another database, and since sqlc can write code for it. If your team must support MySQL too, <code>database/sql</code> is the honest choice. The ideas of this chapter are the same there.</p>
<h3>Values travel separately</h3>
<p>One habit comes before all others, so we look at it on the first page. A query often contains something that a user typed. The tempting way is to glue the text together with a plus sign. The program below asks the same question in two ways, once glued and once with the value sent apart from the text. It does this for three names.</p>
[[inject]]
<p>For <code>asha</code> both ways find one row, and this is why the mistake survives so long. The second name is O'Brien, an ordinary name with an apostrophe. In SQL the apostrophe ends a text, so the glued query breaks with a syntax error. A real customer cannot open his page. The third name was built on purpose. Glued into the query it closes the text and adds a condition that is always true, and the count is 3, all rows of the table. This is called <b>SQL injection</b>. In a login query it would let a stranger in, and in a delete it could empty a table.</p>
<p>Now look at the lines with <code>$1</code>. O'Brien is found. The strange third name finds nobody, because nobody is called that. The database never reads the value as SQL. pgx sends the text of the query first, with a numbered hole in it. PostgreSQL reads and plans this text. Then the values arrive in a second message, when the meaning of the query is already fixed. There is no quoting to get wrong, because the two never touch.</p>
<h3>Two things a hole cannot do</h3>
<p>A placeholder stands for a value and never for a name. You cannot write <code>ORDER BY $1</code> and send a column name. PostgreSQL would sort by a constant, which means not at all, and would not complain. When a user may choose the sort order, compare his choice with a fixed list in Go and use your own text from that list.</p>
<p>The other limit is lists. For a list of ids, write <code>WHERE id = ANY($1)</code> and pass a Go slice. pgx sends it as a PostgreSQL array. Many people build <code>IN ($1, $2, $3)</code> with a loop instead. This works, but each length is a different query text.</p>
<p>There is a small bonus. pgx remembers the prepared form of each query on each connection, so the second run skips the parsing. With glued text each name would be a new query, and nothing could be remembered.</p>
<h3>What the extra layer costs</h3>
<p>You write a package more, and each new query means a small step through it. For a script of fifty lines that reads one table this is too much, and a query right in <code>main</code> is fine. As soon as two handlers need the same table, the layer pays for itself.</p>
<p>A common wrong belief says that the data layer exists so that you can change the database later. Almost nobody ever does. It exists because you change the tables every month, and because you want one place to look when a query is slow.</p>
<p>To keep in mind: one package speaks SQL, values travel separately from the text of a query, and rules about data live in the database. Next we need a real server to work with.</p>
<h3>Set it up</h3>
<p>You need a PostgreSQL server, and later the sqlc program. Install both once, then every program of this chapter runs on your machine. Each of them reads the address of the database from <code>DATABASE_URL</code>. The programs here ran against PostgreSQL [[pgv]] when this page was built.</p>
[[setup]]
[[see]]
''', pgv=PGV,
 tools=table(['Tool', 'Version here', 'The pain it removes'], [
    ['pgx', 'v5.14.0', 'Speaking the language of PostgreSQL by hand'],
    ['pgxpool', 'part of pgx', 'Opening a new connection for each request'],
    ['goose', 'v3.30.2', 'Databases whose tables differ and nobody knows why'],
    ['sqlc', 'v1.32.0', 'Typing errors in SQL that show up at night']]),
 versus=versus('pgx directly', ['PostgreSQL only', 'All its types and features, such as COPY for mass loading and LISTEN for messages', 'Fewer steps between you and the rows', 'sqlc writes code for it'],
        'database/sql with a driver', ['Any database that has a driver', 'The features that all databases share', 'Many libraries expect its *sql.DB, goose is one of them', 'pgx can provide such a *sql.DB from its own pool']),
 inject=svcmod('inject', {'go.mod': gomod('inject', PGX), 'main.go': INJECT}, pg=True, only=['main.go'],
    notes={'main.go': {'''"SELECT count(*) FROM accounts WHERE owner = '"+name+"'"''': 'Never do this. The name becomes part of the SQL.',
                       'owner = $1", name)': 'The text has a hole, and the value travels in its own message.',
                       "O''Brien": 'In plain SQL an apostrophe inside a text is written twice. With $1 you never need this.'}}, title='inject: the same question, glued and sent as a value'),
 setup=setup('PostgreSQL, sqlc and goose', [
    ('Windows', 'Install PostgreSQL 16 or newer with the installer from postgresql.org/download/windows. Keep port 5432 and note the password you choose. Add its <code>bin</code> folder to PATH to use <code>psql</code>.'),
    ('macOS', '<code>brew install postgresql@16</code>, then <code>brew services start postgresql@16</code>. Postgres.app works too.'),
    ('Linux', 'Debian and Ubuntu: <code>sudo apt install postgresql</code>. Fedora: <code>sudo dnf install postgresql-server</code>, then <code>sudo postgresql-setup --initdb</code>. Start it with <code>sudo systemctl start postgresql</code>.'),
    ('Database', 'Run <code>createdb bank</code>, or <code>CREATE DATABASE bank;</code> in psql. Then <code>export DATABASE_URL="postgres://postgres:yourpassword@localhost:5432/bank?sslmode=disable"</code>. In PowerShell: <code>$env:DATABASE_URL="..."</code>. Turn TLS off like this only for a server on your own machine.'),
    ('sqlc', '<code>go install github.com/sqlc-dev/sqlc/cmd/sqlc@v1.32.0</code>. This needs a C compiler. Without one, download the ready program from the sqlc releases, or use <code>brew install sqlc</code>.'),
    ('goose', 'Nothing to do, our service uses it as a library. For the command line: <code>go install github.com/pressly/goose/v3/cmd/goose@v3.30.2</code>.')]),
 see=see('golang', 'go-db', 'Databases with database/sql', 'Placeholders, Scan, NULL and closing rows, shown with SQLite. Good to read first if Scan is new to you.') + see('sql', 'sql-transactions', 'Transactions and isolation', 'The same ideas in plain SQL. Optional.')),
 kw=['data layer', 'pgx', 'driver', 'SQL injection', 'placeholder', '$1', 'install PostgreSQL', 'ANY($1)'])

K.lesson('pool', 'Few connections for many requests', fill('''
<p>A small bank has three counters. When nine people come in at once, three are served and six sit down on the chairs. Nobody builds six more counters for this moment, since each one needs a desk and an employee, and most of the day they would stand empty. The people on the chairs do not mind much, as long as the ones in front are quick. Things go wrong when somebody at a counter starts to tell his life story.</p>
<p>A <b>connection</b> to PostgreSQL is such a counter. For each one the server starts a process of its own, and this process needs memory even when it has nothing to do. Opening one takes several messages back and forth, for the network, for the encryption and for the password. A <b>pool</b> keeps a few connections open and lends them out. A query borrows one, and when it is done the connection goes back for the next. Unlike the people in the bank, the requests wait inside your program, and the database does not even know that they exist.</p>
<h3>Nine queries, three connections</h3>
<p>The animation shows the pool as a row of counters. Start it as it is. Then make a query slower and watch what the longest allowed wait does.</p>
[[viz]]
<p>The queries came in waves. In the first run nine queries on three connections needed three waves of 200 ms, so the last one was finished after 600 ms. Its own work took 200 ms, and the rest was sitting on a chair. This is the first thing to learn about a slow request: the query may be fast and the waiting long. The second run showed the good side of a limit. The late ones did not wait forever, they got an error that says so.</p>
<p>Here is the same thing in Go. The program sets the size of the pool to 3 and starts nine goroutines. The function <code>pg_sleep(0.2)</code> keeps a connection busy for 200 ms.</p>
[[pool]]
<p>The time agrees with the picture, about 600 ms. The last line comes from <code>pool.Stat()</code>, which counts what the pool does. Of 11 loans, 8 had to wait. That is more than the six you might expect, because at the start the pool had only one connection open and had to open the others first. Open connections at the end: 3, never more.</p>
<p>Look at <code>pool.Ping</code> near the top. The function that makes the pool succeeds even when the database is down, since it does not wait for a connection. A ping at the start turns a wrong password into a clear message in the first second, instead of a strange error in the first request.</p>
<h3>How large the pool should be</h3>
<p>If you set nothing, pgx takes 4 or the number of processor cores, whichever is larger. The right number comes from the other side. PostgreSQL allows 100 connections by default. This limit is shared by all copies of all services, by the person with psql and by the backup.</p>
<p>So calculate backwards. Keep 10 for people and tools, which leaves 90. With six copies of your service, each may have 15. And remember the deploy, when old and new copies run side by side for a minute. If this doubles the number of copies, 15 is too much.</p>
[[table]]
<p>Many people believe that a bigger pool makes a service faster. It helps only while connections are what is missing. A database with eight cores can calculate about eight things at the same time. If you send it two hundred queries at once, they share the same eight cores, wait for the same disk and get in each other's way. All of them become slower, also the important ones. A short queue in your program is healthier than a crowd in the database.</p>
<h3>Somebody forgets to leave the counter</h3>
<p>The most common pool accident is a connection that never comes back. <code>pool.Query</code> lends one, and you keep it until you have read all rows or called <code>rows.Close()</code>. In the program below the pool has two connections. A loop reads one row of each query and then forgets the rest.</p>
[[leak]]
<p>The first query takes a connection, the second takes the other. The third query is perfectly fine, and it fails with <code>context deadline exceeded</code>. This is the cruel part. The error appears at an innocent place, long after the mistake. In a real service it shows up hours after the deploy, when enough requests have passed through the forgotten branch, and a restart makes it vanish until tomorrow.</p>
<p>Two habits prevent it. Write <code>defer rows.Close()</code> right after the check of the error. Or better, do not hold rows at all: <code>pgx.CollectRows</code> reads everything into a slice and closes for you. <code>QueryRow</code> with <code>Scan</code> also gives the connection back by itself. The code that sqlc writes later in this chapter has the closing line built in.</p>
<h3>Every query gets a deadline</h3>
<p>The third query gave up after 300 ms because its context said so. Without a limit it would have waited forever, and so would the user. Every function of pgx takes a <b>context</b> as its first argument, the same thing that you know from requests. In a handler, pass the context of the request with a time limit around it. The limit covers both parts, the wait for a connection and the work of the query.</p>
<p>When the time is over in the middle of a query, pgx does something drastic. It asks the server to cancel the query and throws the connection away, because nobody knows what is still in the pipe. The pool opens a new one later. This is correct, but it is expensive. If you see many new connections in the statistics, look for queries that are cut off again and again.</p>
<p>The cost of a pool is this waiting and one more number to think about. You can leave the pool out in a command line tool that runs one query after the other. There a single <code>pgx.Connect</code> is enough, as in the first program of this chapter. In a server never share a single connection, since it can do only one thing at a time and is not safe for several goroutines.</p>
<p>To keep in mind: one pool for the whole program, its size calculated from the limit of the database, a deadline for every query, and never keep rows open. The number to watch is how many loans had to wait.</p>
[[note]]
''', viz=viz('gsvpool'),
 pool=svcmod('pool', {'go.mod': gomod('pool', PGX), 'main.go': POOL}, pg=True, only=['main.go'],
    notes={'main.go': {'pgxpool.ParseConfig': 'Reads the address first, so that you can change settings before the pool exists.',
                       'cfg.MaxConns = 3': 'Never more than 3 open connections.',
                       'cfg.MaxConnLifetime': 'Connections are replaced after half an hour. After a failover the load spreads again.',
                       'pool.Ping(ctx)': 'Making the pool does not prove that the database answers. This does.',
                       'SELECT pg_sleep(0.2)': 'Keeps its connection busy for 200 ms.',
                       'pool.Stat()': 'Counters for your metrics.'}},
    title='pool: 9 queries share 3 connections'),
 leak=svcmod('leak', {'go.mod': gomod('leak', PGX), 'main.go': LEAK}, pg=True, only=['main.go'],
    notes={'main.go': {'cfg.MaxConns = 2': 'A small pool shows the problem quickly.',
                       'rows.Next()': 'One row is read. The connection stays borrowed until rows.Close() or the last row.',
                       '_ = cancel': 'Normally you write defer cancel(). It would end the query and hide what happens here.'}}, title='leak: rows that nobody closed'),
 table=table(['Setting', 'What it does', 'A good start'], [
    ['<code>MaxConns</code>', 'The most connections of this process', 'Limit of the database minus reserve, divided by the copies'],
    ['<code>MinConns</code>', 'Stay open in quiet times, 0 by default', '1 or 2, then the first request of the morning is quick'],
    ['<code>MaxConnLifetime</code>', 'Close after this age, 1 hour by default', '30 to 60 minutes'],
    ['<code>MaxConnIdleTime</code>', 'Close after so much rest, 30 minutes by default', '5 to 30 minutes'],
    ['<code>EmptyAcquireCount</code>', 'Loans that found no free connection', 'Not a setting. Raise an alarm when it climbs quickly']]),
 note=note('With dozens of copies even small pools add up. Then a program such as PgBouncer stands in front of PostgreSQL and shares a few real connections among all of them. The System Design chapter on databases talks about this in general, if you want to read more.', 'tip')),
 kw=['pgxpool', 'connection pool', 'MaxConns', 'MinConns', 'MaxConnLifetime', 'Pool.Stat', 'rows.Close', 'connection leak', 'context deadline exceeded', 'PgBouncer', 'CollectRows'])

K.lesson('migrate', 'Tables that change without surprises', fill('''
<p>Two cooks share a recipe book. One of them writes into his copy that the soup needs less salt. He forgets to tell the other. For weeks guests complain that the soup tastes different on Tuesdays. Then the restaurant starts a new rule. Nobody changes the book directly. Each change is a numbered card, the cards are read in order, and each cook marks the last card he has done. Now everybody can check in a second whether two books are equal.</p>
<p>The book is the <b>schema</b> of your database, the list of all tables, columns and rules. The cards are <b>migrations</b>, numbered files with SQL. The comparison has one weak point. A cook who does a card twice only wastes salt, while <code>CREATE TABLE</code> fails the second time and <code>UPDATE balance = balance * 100</code> does terrible things. So the mark of the last card must be reliable.</p>
<h3>Before there were cards</h3>
<p>Without migrations somebody opens psql on the server and types <code>ALTER TABLE</code>. It works. The next week the test database lacks the column, a colleague's laptop has it with another type, and the restored backup of last month does not fit to the program at all. Nobody can say which state is the right one.</p>
<p>The tool <b>goose</b> keeps the mark inside the database itself, in a small table named <code>goose_db_version</code>. At each start it compares this table with the files, runs the missing ones in order, and writes down each number. Try it in the animation, first with all files in order, then with the box that makes the last file fail.</p>
[[viz]]
<p>In the good run only the pending files ran, and a second run would do nothing at all. In the bad run the last file failed, and the version stayed where it was. Nothing of that file remained. This is worth a closer look, because it is a gift of PostgreSQL. Each file runs inside a transaction, a bracket around several statements that either all count or not at all. PostgreSQL can put even <code>CREATE TABLE</code> into this bracket. MySQL cannot, and there a failed migration can leave half a table behind.</p>
<h3>The files and the program</h3>
<p>A goose file has two parts, marked by comments. The part after <code>Up</code> makes the change, the part after <code>Down</code> takes it back. In the program below the files are built into the binary with <code>go:embed</code>. So the deploy is still one file, and the program always brings the migrations that fit to it.</p>
[[migrate]]
<p>The first deploy ran two files, the second none. For the third deploy the program added two accounts, and then came a migration with a mistake. It adds a column <code>email</code> that must never be empty. But two rows exist already, and they have no email. PostgreSQL refuses with <code>contains null values</code>. The version is still 2 and the column does not exist. On your laptop the same file would have worked, because the table there was empty. That is the typical failure of a migration, so test them on data that looks like the real one.</p>
<h3>Changing a table while people use it</h3>
<p>Now to a problem that no tool solves for you. During a deploy the old and the new program run at the same time, perhaps for a minute, perhaps for a day. Both use the same table. If the new column is required at once, every insert by the old program fails.</p>
<p>The way out has three steps and is called <b>expand and contract</b>. First expand: add the column and allow it to be empty. The old program does not notice. Then release the program that writes the email, and fill the old rows. Only when no old program is left, contract: demand that the column is never empty. The next program plays the old version that keeps inserting rows while the migrations move on.</p>
[[safe]]
<p>At versions 1, 2 and 3 the old insert works, the word <code>&lt;nil&gt;</code> means no error. Then the contract step is tried too early and fails. The reason is easy to miss. The rows were filled in step 3, but the old program was still running and wrote one more row without an email after that. Only with the old program stopped and a last fill does the step succeed. From version 4 on the old insert is refused, and that is what we wanted.</p>
<p>So the order is: add the column, release the program that writes it, fill the rest, then tighten the rule. Dropping a column goes the other way round. First release a program that no longer reads it, then drop it.</p>
[[good]]
<h3>Locks and large tables</h3>
<p>An <code>ALTER TABLE</code> needs the table for itself for a moment. For an empty new column this moment is very short, even with a billion rows. The danger is the waiting. If a long report is reading the table, your migration waits for it, and all other queries line up behind the migration. Put <code>SET lock_timeout = '2s'</code> at the top of such a file. Then it gives up quickly and you try again later, while the shop stays open.</p>
<p>Building an index the normal way stops all writes to the table until it is done, which can be minutes. <code>CREATE INDEX CONCURRENTLY</code> avoids that, but it cannot run inside a transaction. Tell goose with the line <code>-- +goose NO TRANSACTION</code>, and put nothing else into this file, since the protection of the bracket is gone.</p>
[[table]]
<h3>Several copies start together</h3>
<p>Our service runs the migrations when it starts. If three copies start in the same second, all three see that file 5 is missing and all three begin with it. goose has a lock for this, <code>goose.WithSessionLocker</code>, and then two copies wait for the first. Larger teams run migrations as an own step before the deploy, so that a failure stops the deploy and not the service.</p>
<p>The cost of migrations is discipline. A change that took one line in psql is now a file, a review and perhaps three deploys. You can leave them out for a database that you throw away and build anew each time. As soon as data must survive, you need them.</p>
<p>People often trust the Down part as if it were an undo button. It brings back the column, never the data that was in it. In production most teams write a new migration that repairs the mistake. And they have a backup that somebody has really restored once. The next story shows why this last part matters.</p>
[[story]]
<p>To keep in mind: numbered files, run once and in order, never changed after they ran somewhere. Add first, tighten later, and give the old program time to leave.</p>
''', viz=viz('goosemig'),
 migrate=svcmod('migrate', {'go.mod': gomod('migrate', PGX, GOOSE), 'migrations/00001_accounts.sql': M1, 'migrations/00002_transfers.sql': M2,
                    'broken/00001_accounts.sql': M1, 'broken/00002_transfers.sql': M2, 'broken/00003_add_email.sql': M3_BAD, 'main.go': MIGRATE}, pg=True,
    only=['migrations/00001_accounts.sql', 'migrations/00002_transfers.sql', 'broken/00003_add_email.sql', 'main.go'],
    notes={'migrations/00001_accounts.sql': {'-- +goose Up': 'goose reads these comments to find the two parts.',
                                             'GENERATED ALWAYS AS IDENTITY': 'The database hands out the numbers 1, 2, 3.',
                                             'CHECK (balance >= 0)': 'The database refuses a negative balance, whatever the Go code does.',
                                             '-- +goose Down': 'How to take this file back.'},
           'broken/00003_add_email.sql': {'NOT NULL': 'Fails as soon as the table has rows.'},
           'main.go': {'//go:embed migrations/*.sql': 'The files become part of the program.',
                       'stdlib.OpenDBFromPool(pool)': 'goose wants a *sql.DB. This makes one from the pgx pool.',
                       'p.Up(ctx)': 'Runs all missing files in order.',
                       'p.GetDBVersion(ctx)': 'The number of the last file that ran.'}},
    title='migrate: up, up again, and a file that fails'),
 safe=svcmod('safemig', {'go.mod': gomod('safemig', PGX, GOOSE), 'main.go': SAFEMIG}, pg=True, only=['main.go'],
    notes={'main.go': {'fstest.MapFS': 'Four small files in memory, to keep the example on one page.',
                       'oldInsert := func': 'The old program. It does not know the new column.',
                       'p.UpTo(ctx, v)': 'Runs the files up to this number and stops.',
                       'contract after a last fill': 'The same file as before. Now the data fits to it.'}},
    title='safemig: an old program works while the table changes'),
 good=f'<p>The expand step is only one line, <code>{M3_GOOD.strip().splitlines()[1]}</code>. The missing words NOT NULL are the whole difference to the broken file above.</p>',
 table=table(['Habit', 'Why'], [
    ['Never change a file that already ran somewhere', 'goose has marked it as done there and will not run it again, so databases drift apart'],
    ['One change in one file', 'When it fails, you know what failed'],
    ['Look at the SQL before you merge', 'A migration has the power to delete everything'],
    ['Fill large tables in small portions', 'One UPDATE of ten million rows holds locks for minutes']]),
 story=story('The backups nobody had tested', '31 January 2017, GitLab', '<p>Late in the evening an engineer at GitLab wanted to empty the data folder of the second database, which had fallen behind. He ran the command on the main one. When he stopped it, about 300 GB were gone. The team looked for the backups and found none. The backup job used pg_dump of version 9.2 while the database was version 9.6, so it had failed every night, and the messages about it had never arrived.</p><p>GitLab.com was down for about 18 hours, and about six hours of data were lost. The company wrote all of this down in public, which helped many other teams.</p>', 'https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/')),
 kw=['goose', 'migrations', 'schema', 'goose_db_version', 'Up and Down', 'embed', 'expand and contract', 'NO TRANSACTION', 'lock_timeout', 'CREATE INDEX CONCURRENTLY', 'WithSessionLocker'])

K.lesson('sqlc', 'Write SQL and get typed Go', fill('''
<p>A tailor could sew each shirt by looking at the customer and guessing. The careful one draws a pattern first. From then on cutting is a mechanical job, done by a machine that never slips. When the customer grows, the tailor changes the pattern, and all pieces come out right again. Changing one sleeve by hand and forgetting the other is no longer possible.</p>
<p>SQL is the pattern of your data layer, and the Go code around it is the cutting. <b>sqlc</b> is the machine. It reads the SQL and writes the Go. The picture is only wrong in one respect. A machine for cloth cuts whatever you draw, while sqlc also checks whether the pattern fits to the body, which here means to your tables.</p>
<h3>The boring part is where mistakes live</h3>
<p>Without such a tool every query comes with a piece of handwork. You list the columns in the SQL, then you list the same fields in <code>Scan</code>, in the same order. Imagine a table with the columns owner and email, both text. Somebody swaps the two in the query and forgets the Scan. The program compiles, all queries succeed, and the page shows the email where the name should be. No tool complains, because text fits into text.</p>
<p>The second kind of mistake is older than the program. A column gets a new name in a migration. Ten queries used the old one, and nine were changed. The tenth belongs to the monthly report. It fails on the first of the next month.</p>
<h3>Three inputs, one output</h3>
<p>sqlc needs the tables, the queries and a small settings file. The tables it learns from the migrations of the last lesson. It reads the goose files in order and skips the Down parts, so it knows what the tables look like after the last step. It never asks a running database for this.</p>
<p>The queries stand in a normal SQL file. Above each one there is a comment with two facts, the name of the Go method and how many rows come back.</p>
[[kinds]]
<p>Then one command writes the Go files. The program below runs it, lets <code>go vet</code> look at everything, and uses the new methods. Open the two generated files as well. You will never edit them, but you should have read them once.</p>
[[sqlc]]
<p>Start in <code>db/models.go</code>. Each table became a struct with the name in the singular, and each column became a field with a fitting type. A <code>bigint</code> is an <code>int64</code>. The time became a <code>pgtype.Timestamptz</code>, a type of pgx which can also express that there is no value.</p>
<p>Then look for <code>GetAccount</code> in the second file. It is the code that you would have written by hand: run the query, scan the fields, return the struct. Notice that the star in <code>SELECT *</code> is gone. sqlc has written out all columns by name. This matters in a deploy. When the next migration adds a column, the old program still asks for exactly the columns that it knows. And in <code>ListAccounts</code> you find <code>defer rows.Close()</code>, the line whose absence blocked the pool in the lesson before.</p>
<h3>Reading the output of the program</h3>
<p>Asha starts with 100. After <code>AddBalance</code> with 25 she has 125, and the program learned this without a second query. The word <code>RETURNING</code> at the end of an insert or update makes PostgreSQL send back the changed row. This saves a trip, and it also gives you the values that the database filled in itself, here the id and the time.</p>
<p>The third line shows a search for account 99, which does not exist. A <code>:one</code> query without a row returns the error <code>pgx.ErrNoRows</code>. Compare it with <code>errors.Is</code> and not with the text. For a handler this is a normal case and becomes a 404. For a <code>:many</code> query an empty result is no error at all, you just get no elements.</p>
<h3>What happens when the tables change</h3>
<p>Now play the renamed column again. You write a migration that changes <code>owner</code> to <code>holder</code>, and run <code>sqlc generate</code>. It stops with a message that the column owner does not exist, and names the file and the line of the query. You repair the query and run it again. The struct field now has a new name, so the Go compiler lists each place that used the old one. The mistake of next month has become a list of five lines on your screen today.</p>
<p>This only works if somebody runs the command. Put the generated folder into git, and let the build server run <code>sqlc generate</code> followed by <code>git diff --exit-code</code>. If the files on the server differ from the ones in git, somebody forgot a step and the build fails.</p>
<h3>The limits of a fixed pattern</h3>
<p>sqlc is made for queries whose text is known in advance. A search page with eight optional filters is hard for it. A small trick helps with two or three filters. You write <code>WHERE (sqlc.narg(owner)::text IS NULL OR owner = sqlc.narg(owner))</code>, and an empty value switches the filter off. With eight of them the query becomes ugly and the database plans it badly. For such a page write one function by hand with pgx, which builds the text from fixed pieces and sends the values with placeholders. One such function next to forty generated ones is no shame.</p>
[[versus]]
<p>An <b>ORM</b> goes the other way. You describe Go structs, and the library invents the SQL while the program runs. This feels quick in the beginning. The trouble comes when a page is slow and you want to know which query it sent, or when a loop over fifty orders quietly sends fifty more queries, one for each customer. With sqlc each query stands in a file. You can copy it into psql, ask for its plan with <code>EXPLAIN</code>, and discuss it with somebody who has never seen Go.</p>
<p>Some people think that generated code is slow or heavy. Here the opposite is true. You have seen the file. It is plain Go with one call to pgx, nothing is looked up while the program runs, and the final binary does not contain sqlc at all.</p>
<p>The cost is one more tool in the build and one more step after each change. For three queries that never change you may leave it out and scan by hand. At about ten it starts to repay the effort.</p>
<p>To keep in mind: you write SQL, sqlc writes the Go around it, and wrong names are found before the program starts. It checks the shape of a query. Whether the query answers the right question is still for you to test.</p>
[[note]]
''', kinds=table(['After the name', 'You get', 'Use it for'], [
    ['<code>:one</code>', 'One struct, or pgx.ErrNoRows', 'Search by id, insert or update with RETURNING'],
    ['<code>:many</code>', 'A slice, perhaps empty', 'Lists'],
    ['<code>:exec</code>', 'Only an error', 'Changes whose result you do not need'],
    ['<code>:execrows</code>', 'The number of changed rows', 'To notice that an update hit nothing']]),
 sqlc=svcmod('sqlc', {'go.mod': gomod('bank', PGX), 'sqlc.yaml': SQLC_YAML, 'migrations/00001_accounts.sql': M1, 'migrations/00002_transfers.sql': M2,
                 'query/queries.sql': QUERIES, 'main.go': SQLC_MAIN}, pg=True, only=['sqlc.yaml', 'query/queries.sql', 'main.go'],
    pre=[['sqlc', 'generate']], cmds=[['go', 'vet', './...'], ['go', 'run', '.']], show=['db/models.go', 'db/queries.sql.go'],
    notes={'sqlc.yaml': {'schema: "migrations"': 'The goose files are the source for the tables.',
                         'sql_package: "pgx/v5"': 'Write code for pgx and not for database/sql.',
                         'emit_json_tags: true': 'The structs can go into a JSON reply.'},
           'query/queries.sql': {'-- name: CreateAccount :one': 'The name of the method, and one row comes back.',
                                 'RETURNING *': 'The new row comes back in the same trip.',
                                 'sqlc.arg(amount)': 'Gives the hole a name. $1 would work too, but reads worse.'},
           'main.go': {'db.New(pool)': 'Works with a pool, and with a transaction as well.',
                       'errors.Is(err, pgx.ErrNoRows)': 'No row was found.'}},
    title='sqlc: generate, vet and run'),
 versus=versus('sqlc', ['You write SQL', 'Wrong names fail in the build', 'The query stands in a file, ready for psql', 'Many optional filters are hard'],
        'An ORM such as GORM', ['You write Go calls', 'Many mistakes show up while it runs', 'The query is made at run time, look for it in the log', 'Optional filters are easy']),
 note=note('<code>sqlc vet</code> can go one step further. It connects to a real database and lets rules look at each query, for example to refuse a delete without a WHERE.', 'tip')),
 kw=['sqlc', 'sqlc.yaml', 'sqlc generate', ':one', ':many', ':exec', 'RETURNING', 'pgx.ErrNoRows', 'code generation', 'ORM', 'sqlc.narg'])

K.lesson('tx', 'Transactions: all of it or nothing', fill('''
<p>Asha pays Ravi thirty rupees at the market. She takes the notes out of her purse, and at this moment a dog runs between them. If the notes fall into the river, she has less money and he has not more. In the world of paper the money is gone. A careful merchant would say: the payment counts only when the notes are in Ravi's hand, and if anything goes wrong before that, they jump back into the purse as if nothing had happened.</p>
<p>Paper cannot jump back, but a database can. A <b>transaction</b> is a bracket around several statements. Either all of them count or none. You open it with <code>BEGIN</code>, you close it with <code>COMMIT</code>, and with <code>ROLLBACK</code> you throw away everything since the opening. The comparison leaves out one thing. In the market everybody can watch the notes in the air, while in a database nobody outside sees the state in between.</p>
<h3>Thirty rupees disappear</h3>
<p>The program below has a function <code>move</code> with two updates, one takes and one gives. There are two accounts with 100 and 50. It is asked to send 30 to account 99, which does not exist. The program does it twice, first without and then with a transaction, and counts all the money each time.</p>
[[half]]
<p>Without a transaction the sum fell from 150 to 120. The first update took the money and was final at once, since a single statement outside of a bracket is its own small transaction. Then the second one hit no row. The function returned an error, correctly, and the handler would have told the user that the transfer failed. The money was gone all the same. With the transaction the error was the same and the sum stayed 150.</p>
<p>A missing account is a friendly example, because a check in advance would have found it. A check cannot help when the machine loses power between the two lines, when the network breaks, or when the user closes the browser and the context is cancelled. For the database all of these look alike. A connection ended without a commit, so everything in the bracket is undone.</p>
<p>The last lines show the view from outside. Inside the open transaction Asha has 70 already, while everybody else still reads 100. After the commit all see 70. There is no moment at which somebody can see the money taken and not yet given.</p>
<h3>Step by step</h3>
<p>The animation shows both views next to each other, on the left what everybody sees and on the right what the transaction sees. Let it run once without trouble. Then move more money than there is, and then let the client give up in the middle.</p>
[[viz]]
<p>In all three cases the left table was right at every moment. In the good run both rows changed in one instant. In the bad runs they never changed. Notice also that request 1 kept its connection from the beginning to the end, while others waited. We come back to this cost below.</p>
<h3>The four lines you will always write</h3>
<p>In Go the bracket is a value of the type <code>pgx.Tx</code>. It has the same methods as the pool, <code>Query</code>, <code>QueryRow</code> and <code>Exec</code>, but everything goes over one fixed connection. The pattern is short.</p>
[[four]]
<p>The second line looks wrong at first, as it seems to undo everything at the end. It is the safety belt. If any line below returns early with an error, or even panics, the rollback runs. After a successful commit the transaction is closed, and the rollback does nothing and only returns an error that nobody reads. So you never have to remember it at each <code>return</code>.</p>
<p>Always look at the error of <code>Commit</code>. Some rules are checked only at this moment, and the connection may break exactly here. If you ignore the error, you tell the user that all is well while the database has undone it.</p>
<p>The shorter form is <code>pgx.BeginFunc</code>, used in the program above. You give it a function. If the function returns nil it commits, otherwise it rolls back. Both forms do the same, and the second one cannot be forgotten.</p>
<h3>The mistake that compiles</h3>
<p>Inside the bracket you must use <code>tx</code> for every query. If one line uses <code>pool</code> instead, it goes over another connection and stands outside of the bracket. It stays even when the rest is undone. The compiler cannot see this. In our program the function takes a small interface called <code>execer</code>, so the caller decides, and <code>move</code> itself has no pool that it could use by mistake. With sqlc the call <code>q.WithTx(tx)</code> gives you the same queries bound to the transaction. Give it a new short name and use only this name below.</p>
<h3>How the database can take things back</h3>
<p>PostgreSQL never overwrites a row. An update writes a new version of it and notes which transaction made it. The old version stays. Everybody who reads looks at the notes and picks the version whose transaction was finished when his query started. So a rollback has almost nothing to do. The transaction is marked as failed, and its versions are ignored from then on. A process named <b>vacuum</b> removes the dead versions later.</p>
<p>This design explains why reading never waits for writing in PostgreSQL. It also explains why a long transaction is harmful even when it only reads. As long as it is open, it might need the old versions, so vacuum has to keep them, and the tables grow.</p>
[[story]]
<h3>Keep the bracket short</h3>
<p>An open transaction holds a connection of the pool and the locks of all rows that it has changed. Never wait inside it for something slow. The classic mistake is a call to a payment service between begin and commit. As a rule it takes 80 ms and nobody notices. One day the payment service hangs for thirty seconds, all connections are stuck in open transactions, and your whole service stands still, including the pages that have nothing to do with payments.</p>
<p>Do the slow call before or after. If the database and another system must both change, a transaction cannot cover both. A common solution is an <b>outbox</b>, a table into which you write the message in the same transaction, and a worker sends it later. The chapter about background jobs builds one.</p>
<p>You do not need a bracket around a single statement, because one statement is all or nothing by itself. A widespread belief says that a transaction also protects against two people changing the same row at the same time. It does so only in part, and the next lesson shows how money disappears although every transaction is correct.</p>
<p>To keep in mind: begin, defer the rollback, work only on <code>tx</code>, commit and check the error. Keep it short and never talk to the network inside.</p>
''', half=svcmod('half', {'go.mod': gomod('half', PGX), 'main.go': HALF}, pg=True, only=['main.go'],
    notes={'main.go': {'type execer interface': 'The caller passes the pool or a transaction. The function does not know which.',
                       'tag.RowsAffected() == 0': 'An UPDATE that hits no row is not an error for the database, so we check the number.',
                       'pgx.BeginFunc': 'Commits when the function returns nil, otherwise rolls back.',
                       'before commit: inside': 'The same question on two connections at the same moment.'}}, title='half: a transfer that stops in the middle'),
 four=table(['Line', 'Its job'], [
    ['<code>tx, err := pool.Begin(ctx)</code>', 'Borrows a connection and opens the bracket'],
    ['<code>defer tx.Rollback(ctx)</code>', 'Undoes everything if we leave early'],
    ['<code>q := s.q.WithTx(tx)</code> and the work', 'All queries go through the transaction'],
    ['<code>return tx.Commit(ctx)</code>', 'Makes it final, and its error counts']]),
 viz=viz('pgxtx'),
 story=story('A database that refused to write', '20 July 2015, Sentry', '<p>Each writing transaction in PostgreSQL gets a number from a counter with about four billion values, of which about two billion can be in use. Vacuum has to mark old rows so that numbers can be used again. At Sentry the automatic vacuum was set too carefully for the amount of writing, and it could not keep up. On a Monday PostgreSQL stopped accepting writes to protect the data.</p><p>Sentry was down for most of the working day in the US while the vacuum ran. Afterwards the team changed its settings and wrote about it. For your service this means: keep transactions short, and watch the age of the oldest one.</p>', 'https://blog.sentry.io/transaction-id-wraparound-in-postgres')),
 kw=['transactions', 'BEGIN', 'COMMIT', 'ROLLBACK', 'defer tx.Rollback', 'pgx.BeginFunc', 'WithTx', 'RowsAffected', 'vacuum', 'outbox', 'atomic'])

K.lesson('conc', 'Two people change the same row', fill('''
<p>A family keeps a shopping list on the fridge. The mother photographs it in the morning, adds milk to the photo and prints it. The son does the same five minutes later with bread. He hangs his print over hers. Now there is bread on the list and no milk. Neither of them made a mistake, and nobody notices before breakfast.</p>
<p>In a database this is called a <b>lost update</b>. Two requests read the same value, each calculates a new one, and the second writing covers the first. The picture of the fridge is a little too kind. There you would see the old paper below the new one, while in a table the first change leaves no trace at all.</p>
<h3>Watch one deposit vanish</h3>
<p>Two people pay money into the same account at the same moment. Choose between the three ways, and look at the row in the middle after each step.</p>
[[lost]]
<p>In the first way both requests had read the same old number, and the second write was based on something that was no longer true. No error appeared anywhere. In the other two ways the second request had to wait, and then it started from the fresh number.</p>
<p>Is this really so frequent, you may think, since two clicks in the same millisecond are rare. The next program answers with real numbers. It sends 100 deposits of 10 at once to an account with zero, each inside a correct transaction. The balance should be 1000.</p>
[[lostgo]]
<p>Reading, adding in Go and writing back lost most of the money. Your own run will show another number, and this makes the mistake so hard to find. The other two ways ended at exactly 1000. In a quiet shop it may happen once a month, and then an accountant asks you about ten rupees.</p>
<h3>Why the transaction did not help</h3>
<p>By default PostgreSQL works at a level named <b>read committed</b>. It promises that you never see the unfinished work of others. It does not promise that a value you have read stays the same until you write. Reading takes no lock, as you saw in the last lesson, so between the two lines anybody can change the row.</p>
<p>An update does take a <b>lock</b> on its row, and keeps it until the end of the transaction. A second update of the same row waits. When it gets the row, it looks at the newest version. That is why the third way is safe. In <code>balance = balance + 10</code> the reading and the writing are one step, done by the database under the lock. Use this form whenever the new value can be calculated in SQL. It is the shortest and also the fastest.</p>
<p>Sometimes Go has to decide in between, with a rule that is too complicated for SQL. Then read with <code>SELECT ... FOR UPDATE</code>. These two words take the lock already while reading. Everyone else who wants to change the row, or to read it with the same words, waits until you commit. Normal readers are not stopped.</p>
<h3>Two locks and a circle</h3>
<p>A transfer changes two rows, so it needs two locks, one after the other. Now let one transfer go from account 1 to 2, and another from 2 to 1 at the same time.</p>
[[lock]]
<p>With the payer first each held what the other needed. This is a <b>deadlock</b>, a circle of waiting that would never end by itself. PostgreSQL notices it. When a transaction has waited for one second, it checks whether there is a circle, and if so it ends one of the transactions with the code 40P01. With the lower number first the second transfer waited at the very beginning, when it held nothing. No circle can form if all walk through the rows in the same direction.</p>
[[race]]
<p>The program sends ten transfers in each direction at once. Without an order, many of them were stopped. With an order all twenty went through. In both runs the total is 2000, so even the deadlock lost no money, because a stopped transaction is undone completely. The users only saw errors, after waiting for a second or longer.</p>
<p>The fix costs three lines, a comparison and a swap. It works only if every piece of code keeps to it. One forgotten report that locks the rows in another order brings the circle back.</p>
<h3>Let the database watch, and try again</h3>
<p>There is a more general way. At the level <b>serializable</b> PostgreSQL promises that the result is the same as if all transactions had run one after the other, in some order. You write simple code with a read and a write, and need no locks of your own. When the database sees that the promise would break, it ends one transaction with the code 40001. This code means, nothing is wrong with you, please try again.</p>
[[retry]]
<p>With one attempt only a part of the 20 deposits was saved, but look at the balance. It fits exactly to the number of saved ones. Nothing was lost in silence, the others got an error. With retries all 20 arrived and the balance is 200. The whole function must run again, including the reading, since the old value is worthless. And there is a short random pause, so that all of them do not collide again at the same moment.</p>
<p>The function may therefore run several times. Do not send an email inside it, or somebody gets three.</p>
[[table]]
<h3>Which one to take</h3>
<p>Start with the first row of the table and go down only when you must. For most services one line of SQL and a fixed order are enough. Serializable is good when the rules are complicated and spread over several tables, for example at least one doctor must be on duty. Its cost is the retry code and more work when many requests want the same rows.</p>
<p>You can ignore the whole subject for data that only one process writes, or where the last writer may win, such as the colour of a profile page. People often say that a mutex in Go solves it. A mutex works inside one process. As soon as two copies of the service run, each has its own mutex, and both feel safe. The lock has to be where the data is.</p>
<p>To keep in mind: never write back a number that somebody else may have changed. Let SQL do the calculation, or lock while reading. Take several locks in one fixed order, and repeat what fails with 40001 or 40P01.</p>
''', lost=viz('gsvlost'), lock=viz('gsvlock'),
 lostgo=svcmod('lost', {'go.mod': gomod('lost', PGX), 'main.go': LOST}, pg=True, only=['main.go'],
    notes={'main.go': {'b+10)': 'b may be old by now. Somebody else can have changed the row since the SELECT.',
                       '" FOR UPDATE"': 'The same code, but the reading takes the lock.',
                       'balance = balance + 10 WHERE': 'One statement. The database adds under the lock.'}}, title='lost: 100 deposits at once, three ways'),
 race=svcmod('race', {'go.mod': gomod('race', PGX), 'main.go': RACE}, pg=True, only=['main.go'],
    notes={'main.go': {'if ordered && b < a {': 'Both directions lock account 1 first and then account 2.',
                       'time.Sleep(20 * time.Millisecond)': 'Holds the first lock a little, as a slow request would.',
                       'pg.Code == "40P01"': 'PostgreSQL found the circle and ended this transaction.',
                       'SELECT sum(balance)': 'The sum shows that no half transfer remains.'}},
    title='race: 20 transfers at once, without and with an order'),
 retry=svcmod('retry', {'go.mod': gomod('retry', PGX), 'main.go': RETRY}, pg=True, only=['main.go'],
    notes={'main.go': {'IsoLevel: pgx.Serializable': 'The strictest level.',
                       'pg.Code == "40001"': 'serialization_failure. Try the whole transaction again.',
                       'time.Sleep': 'A random pause that grows a little with each attempt.'}}, title='retry: serializable, with and without another attempt'),
 table=table(['Way', 'Good for', 'Price'], [
    ['<code>SET x = x + $1</code>', 'Counters, balances, stock', 'None worth naming'],
    ['<code>UPDATE ... WHERE x &gt;= $1</code>, then count the rows', 'Take only if enough is there', 'You must look at RowsAffected'],
    ['<code>SELECT ... FOR UPDATE</code>', 'Go has to decide between reading and writing', 'Others wait, and the order matters'],
    ['A version column, <code>WHERE version = $2</code>', 'A person edits a form for minutes', 'The second person has to look again'],
    ['Serializable with retries', 'Rules over several rows or tables', 'Retry code, and more work under load']])),
 kw=['lost update', 'FOR UPDATE', 'row lock', 'read committed', 'deadlock 40P01', 'lock order', 'serializable', '40001', 'retry', 'optimistic locking', 'version column'])

K.lesson('service', 'The whole bank behind HTTP', fill('''
<p>A good receptionist at a clinic knows two languages. The doctor tells her that the patient has a contraindication for the planned medication. She turns to the waiting person and says that the doctor would like to try another tablet. She does not repeat the Latin word, and she does not say that something went wrong. When a pipe bursts in the laboratory, she says that there is a problem in the house and calls the technician. The patient does not need to hear about the pipe.</p>
<p>In our service this translation happens between the database and HTTP. PostgreSQL reports its problems with short codes, and the client understands status numbers. One small function stands in between. The comparison stops at one point. A receptionist can ask back when she does not know a word, while our function needs a fixed answer for everything that it does not know.</p>
<h3>A refusal is not a failure</h3>
<p>Many services treat every error from the database in the same way, as a 500. Then somebody chooses a user name that is taken, and gets the message internal error. He tries again five times. The alarm of the team rings, because the number of 500 replies climbs, and an engineer gets up at night to find out that somebody wants to be called asha.</p>
<p>The database had said precisely what was wrong. Each error of PostgreSQL carries a <b>SQLSTATE</b>, a code of five characters which is the same in every version and in every language of the messages. In pgx you get it with <code>errors.As</code> from a <code>*pgconn.PgError</code>. Never search in the text of a message. The text can be in German on another server.</p>
[[codes]]
<h3>Let the database check</h3>
<p>You may ask why the service does not look first whether the name is free. Because between the looking and the inserting there is a gap, the same gap that swallowed the deposits. Two requests look, both find the name free, both insert. Only the <code>UNIQUE</code> rule in the table can decide this without a gap. So simply insert, and translate the refusal. The same holds for the balance. <code>CHECK (balance >= 0)</code> refuses the update that would go below zero, however many transfers run at once.</p>
<p>This does not make the checks in Go useless. An amount of minus five or a missing owner is found by the binding, without any trip to the database, and with a better message. Go checks the form of the request, and the database guards the truth about the data.</p>
<h3>The service</h3>
<p>Now everything from this chapter comes together. The program opens a pool, brings the tables up to date with goose, and answers three routes with Gin. sqlc has written the queries. The transfer runs in a transaction, with the lower id first. Read <code>errors.go</code> first, then <code>Transfer</code> in <code>main.go</code>, and then the requests below it.</p>
[[bank]]
<h3>Reading the seven requests</h3>
<p>The first two requests make the accounts of Asha with 100 and of Ravi with 50. The third wants a second account for asha. The database refused with 23505 and the client got 409 Conflict with a sentence that a person can use.</p>
<p>Then 30 go from Asha to Ravi, and the reply is 201 with the number of the transfer. The next one wants to move 500. Follow it inside. The first update would bring Asha to minus 430, the check in the table says no, the function returns the error, the deferred rollback closes the transaction, and <code>fail</code> turns 23514 into 422.</p>
<p>The sixth request sends 10 to account 99. Here the first update worked, since account 1 has enough money. The second one asked for a row that does not exist. sqlc made this query a <code>:one</code>, so pgx returned <code>ErrNoRows</code>, and the client got 404. The ten rupees had been taken inside the transaction already. The last request proves that they came back. Asha has 70 and Ravi has 80, together 150, the same as at the start.</p>
<p>In the log at the bottom there is no line about these refusals. That is on purpose. They are normal answers. Only an unknown error is written into the log, with all its details, and the client then gets no more than the words internal error. The text of a database error can name tables and columns, and a stranger has no business with them.</p>
<h3>Which way a request takes</h3>
<p>Look once more at the path of a transfer. The binding checks the form. The handler calls <code>s.Transfer</code> and knows nothing about SQL. <code>Transfer</code> knows the order of the steps and nothing about HTTP. The generated queries know the tables. The rules in the tables guard the data. If you want to offer the same transfer through a command line tool tomorrow, you call the same method, and all of its safety comes along.</p>
<p>The handler passes <code>c.Request.Context()</code> down to the queries. When the client leaves, this context ends, the query is cancelled and the transaction is undone. Do not pass <code>c</code> itself. It fits as a context for the compiler, but without a special setting of the engine it never ends when the client leaves. In your own service put a time limit around it as well.</p>
<h3>A small thing in the reply</h3>
<p>Compare the reply of the first request with the last one. The new account shows its <code>created_at</code>, and the list does not. The first handler returned the generated struct as it is, the other one built its own answer. Returning the struct is quick, and one day a migration adds a column with the phone number, and the API publishes it without anybody deciding so. For a public API use a small struct for the reply, as in the first chapter.</p>
<h3>What is still missing</h3>
<p>Before real money moves through this service it needs three more things. A client that gets no answer will send the transfer again, and now it runs twice. The cure is an idempotency key, a number chosen by the client and stored with a UNIQUE rule, which the later chapter about jobs uses. The routes need the login from the last chapter, with the check whose account it is. And all of this needs tests, which come next.</p>
<p>The cost of this structure is a certain length. A transfer takes about thirty lines instead of ten. For an internal tool with one user you may leave out the mapping and accept 500 for everything. A wrong belief to leave behind is that rules in the database are old fashioned because the logic should live in the code. The code has many versions, many copies and many authors. The table exists once.</p>
<p>To keep in mind: insert first and translate the refusal, use the code and never the text, show the expected cases and hide the unknown ones. Every layer knows only its neighbour.</p>
''', codes=table(['SQLSTATE', 'Name', 'In our bank', 'Status'], [
    ['23505', 'unique_violation', 'The owner has an account already', '409'],
    ['23503', 'foreign_key_violation', 'A transfer names an account that does not exist', '404'],
    ['23514', 'check_violation', 'The balance would go below zero', '422'],
    ['none, <code>pgx.ErrNoRows</code>', 'made by pgx, not by the server', 'The account was not found', '404'],
    ['40001, 40P01', 'serialization, deadlock', 'Try again, the client need not know', 'after some attempts 503'],
    ['anything else', '', 'Write it to the log', '500']]),
 bank=goserve('bank', BANK_FILES, [
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner": "asha", "balance": 100}'},
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner": "ravi", "balance": 50}'},
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner": "asha", "balance": 5}', 'note': 'owner is UNIQUE. 23505 became 409.'},
    {'m': 'POST', 'path': '/transfers', 'body': '{"from": 1, "to": 2, "amount": 30}', 'note': 'Two updates and the transfer row, committed together.'},
    {'m': 'POST', 'path': '/transfers', 'body': '{"from": 1, "to": 2, "amount": 500}', 'note': 'CHECK (balance >= 0) refused it. 23514 became 422.'},
    {'m': 'POST', 'path': '/transfers', 'body': '{"from": 1, "to": 99, "amount": 10}', 'note': 'Account 1 was changed first, then account 99 was missing. The rollback undid the first change.'},
    {'path': '/accounts', 'note': '70 and 80, together 150. The refused transfers left no trace.'}],
    setup=[['sqlc', 'generate']], pg=True, only=['errors.go', 'main.go'],
    notes={'errors.go': {'errors.Is(err, pgx.ErrNoRows)': 'No row was found.',
                         'errors.As(err, &pg)': 'Every error that the server sends is a *pgconn.PgError with a code.',
                         'case checkViolation:': 'The rule in the table protects the data even when the Go code has a mistake.',
                         'http.StatusInternalServerError, "internal error"': 'Everything unknown. The details go to the log only.'},
           'main.go': {'s.pool.Begin(ctx)': 'Borrows one connection until commit or rollback.',
                       'defer tx.Rollback(ctx)': 'Undoes everything on an early return.',
                       's.q.WithTx(tx)': 'The generated queries, bound to the transaction.',
                       'if to < from {': 'The lower id first, always.',
                       'return t, tx.Commit(ctx)': 'The commit can fail too.',
                       'binding:"required,nefield=From"': 'A transfer to yourself is refused before it reaches the database.',
                       'p.Up(ctx)': 'Brings the tables up to date at the start.'}},
    env={'GIN_MODE': 'release'}, title='bank: Gin, pgx, sqlc and goose together')),
 kw=['SQLSTATE', 'pgconn.PgError', 'errors.As', '23505', '23503', '23514', 'unique_violation', 'check_violation', 'error mapping', '409', '422', 'layers'])

K.lesson('levels', 'Practice: from one query to a safe bank', f'''
<p>The ladder shows the same subject at four depths. The two tasks after it train the ideas in plain Go, without a database: a change that happens completely or not at all, and a fixed order of locks. The lab then puts a real database behind your books API.</p>
{ladder('<p>Connect with pgxpool, run a query with QueryRow and Scan, and add a table with a goose migration.</p>',
        '<p>Generate typed queries with sqlc, map ErrNoRows and SQLSTATE codes to HTTP statuses, and wrap multi step writes in a transaction with defer Rollback.</p>',
        '<p>Size the pool from max_connections, lock rows in one order, use expand and contract for schema changes, pick isolation levels and retry 40001 and 40P01.</p>',
        '<p>Run zero downtime migrations on big tables, add PgBouncer, read replicas and partitioning, and watch pool waits, slow queries and transaction age in production.</p>')}
{grow('Queries and migrations.', 'A safe data layer for one service.', 'A database that many services and copies share.')}
{task('rollback', 'e', 'All or nothing', '<p>A transfer applies two changes to a map of balances. Complete <code>transfer</code> so that it changes nothing when the result would be negative (return false), and applies both changes otherwise. It must print <code>true 70 80</code> then <code>false 70 80</code>.</p>', fmt_go("""
package main

import "fmt"

func transfer(bal map[string]int, from, to string, amount int) bool {
    bal[from] -= amount
    bal[to] += amount
    return true
}

func main() {
    bal := map[string]int{"asha": 100, "ravi": 50}
    ok := transfer(bal, "asha", "ravi", 30)
    fmt.Println(ok, bal["asha"], bal["ravi"])
    ok = transfer(bal, "asha", "ravi", 500)
    fmt.Println(ok, bal["asha"], bal["ravi"])
}
"""), fmt_go("""
package main

import "fmt"

func transfer(bal map[string]int, from, to string, amount int) bool {
    if bal[from]-amount < 0 {
        return false
    }
    bal[from] -= amount
    bal[to] += amount
    return true
}

func main() {
    bal := map[string]int{"asha": 100, "ravi": 50}
    ok := transfer(bal, "asha", "ravi", 30)
    fmt.Println(ok, bal["asha"], bal["ravi"])
    ok = transfer(bal, "asha", "ravi", 500)
    fmt.Println(ok, bal["asha"], bal["ravi"])
}
"""), 'true 70 80\nfalse 70 80\n', 'Check before you change anything. A database does this with a CHECK constraint and a rollback.')}
{task('order', 'm', 'A fixed lock order', '<p>Complete <code>lockOrder</code> so it returns the two account ids with the smaller one first, whatever the direction of the transfer. It must print <code>[1 2] [1 2] [3 7]</code>.</p>', fmt_go("""
package main

import "fmt"

func lockOrder(from, to int) [2]int {
    return [2]int{from, to}
}

func main() {
    fmt.Println(lockOrder(1, 2), lockOrder(2, 1), lockOrder(7, 3))
}
"""), fmt_go("""
package main

import "fmt"

func lockOrder(from, to int) [2]int {
    if to < from {
        return [2]int{to, from}
    }
    return [2]int{from, to}
}

func main() {
    fmt.Println(lockOrder(1, 2), lockOrder(2, 1), lockOrder(7, 3))
}
"""), '[1 2] [1 2] [3 7]\n', 'Compare the two ids and swap when needed.')}
{lab('a books API on PostgreSQL', '<ol><li>Install PostgreSQL with the setup box and create a database <code>books</code>.</li><li>Write goose migrations for <code>authors</code> and <code>books</code> (title, year with a CHECK, author_id with a foreign key).</li><li>Write queries for sqlc: create, get by id, list by author with a limit, and delete. Run <code>sqlc generate</code>.</li><li>Wire them into the Gin service from the earlier labs. Map ErrNoRows to 404, 23505 to 409, 23503 and 23514 to 422.</li><li>Add <code>POST /authors/:id/books/bulk</code> that inserts many books in one transaction. Send one bad book in the list and prove with a GET that none were saved.</li></ol>')}
<h3>Assignments</h3>
<ol class="go-assign">
<li><b>Easy.</b> Write a function that returns all accounts with at least a given balance. It has a time limit of its own and can never leak a connection. Prove it with a pool that has only one connection and three calls in a row. A model solution is below.</li>
<li><b>Medium.</b> Add a required column <code>email</code> to the accounts of the bank with expand and contract. You need three migrations and one release in between. Send requests in a loop during all steps and show that none fails.</li>
<li><b>Hard.</b> Run the transfers at the serializable level without the lock order. Repeat after 40001 and 40P01 up to 3 times with a random pause, and count how many of 200 transfers at once succeed. Then raise the 3 until all succeed, and write down what this costs in time.</li>
</ol>
{sol('Show the model solution for the easy task', '<p>The function owns the rows from the start to the end, so the caller cannot forget to close them. The pool has a single connection. With a leak the second call would already fail.</p>' + svcmod('collect', {'go.mod': gomod('collect', PGX), 'main.go': COLLECT}, pg=True, only=['main.go'], notes={'main.go': {'defer cancel()': 'Ends the time limit when the function returns.', 'pgx.CollectRows': 'Reads every row into the slice, closes the rows and reports an error from the middle.', 'pgx.RowToStructByName[Account]': 'Matches columns and fields by name, so their order does not matter.', 'cfg.MaxConns = 1': 'Makes the test strict.'}}, title='collect: rows that close themselves') + '<p>After each call no connection is in use, and all three calls return the same two accounts.</p>')}
''', kw=['beginner', 'expert', 'lab', 'assignments', 'rollback task', 'lock order task'])

K.lesson('recap', 'Chapter summary', f'''
<p>The service grew from one query to a small bank. Few connections serve many requests, numbered files keep the tables in step with the program, and the Go code around the SQL is written by a machine. The important promises come from the database itself: all or nothing, no balance below zero, no owner twice. Your part is to ask for them correctly and to translate the answers.</p>
{recap([
    '<b>Data layer</b>: one package speaks SQL. Values travel as <code>$1</code> and are never glued into the text.',
    '<b>Pool</b>: one for the program, sized from the limit of the database. Close rows, and give each query a deadline.',
    '<b>Migrations</b>: numbered, run once, never changed afterwards. Add first, tighten when the old program is gone.',
    '<b>sqlc</b>: you write SQL and get typed Go. Generate in the build and compare with git.',
    '<b>Transactions</b>: begin, <code>defer tx.Rollback(ctx)</code>, work only on tx, check the error of the commit. Short, and no network inside.',
    '<b>Same row twice</b>: calculate in SQL or read with FOR UPDATE. Locks in one fixed order. Repeat after 40001 and 40P01.',
    '<b>Errors</b>: no row 404, 23505 409, 23514 422, unknown 500 and into the log.'],
    'Testing the service: handlers, fakes and a real database.')}
''', kw=['summary'])

K.quiz('e', 'What does a connection pool do?', ['It lends a few open connections to many requests', 'It copies the database into memory', 'It opens a new connection for each query', 'It stores the results of queries'], 0, 'Counters in a bank.', 'Opening a connection is slow and each one costs the server a process. The pool keeps some open and lends them out. It does not remember any results, that would be a cache.')
K.quiz('e', 'What does goose write into goose_db_version?', ['Which migration files have run', 'The rows before each change', 'The passwords of the database', 'The SQL of each query'], 0, 'The mark of the last card.', 'With these numbers goose knows which files are missing. It keeps no old data, so it is not a backup, and a Down file cannot bring back dropped values.')
K.quiz('e', 'What do you write by hand when you use sqlc?', ['The SQL queries and the migrations', 'The Go structs', 'The calls to Scan', 'The Go methods for each query'], 0, 'Pattern and cutting.', 'SQL goes in, Go comes out. The structs, the Scan calls and the methods are generated, and editing them by hand is lost at the next run.')
K.quiz('e', 'Which line belongs directly after a successful pool.Begin(ctx)?', ['defer tx.Rollback(ctx)', 'defer tx.Commit(ctx)', 'defer pool.Close()', 'tx.Rollback(ctx) without defer'], 0, 'The safety belt.', 'The deferred rollback undoes the work on each early return and does nothing after a commit. A deferred commit would also save half finished work after an error.')
K.quiz('m', 'pool.Query works in the morning, and in the evening every query ends with context deadline exceeded. A restart helps until the next day. What is the first suspect?', ['A branch that does not close its rows', 'A slow network', 'A wrong password', 'Too many indexes'], 0, 'Connections that never come back.', 'Each run of the forgotten branch keeps one connection. When the last one is gone, every query waits in vain, also the innocent ones. A wrong password would fail from the first minute.')
K.quiz('m', 'A user is called O\u2019Brien and his page fails with a syntax error in SQL. What is wrong?', ['The name is glued into the text of the query', 'PostgreSQL does not allow apostrophes in values', 'The column has the wrong type', 'The pool is empty'], 0, 'Read the third name in the first program again.', 'The apostrophe ended the text inside the SQL. The same hole lets an attacker add conditions. Forbidding apostrophes would lock out real people, while $1 solves both.')
K.quiz('m', 'A migration file fails in its second statement. What is left of the first one?', ['Nothing, the file runs in one transaction', 'The change stays and goose repairs it later', 'The change stays and the version goes up', 'The whole database is reset'], 0, 'A bracket around the file.', 'PostgreSQL can undo even CREATE TABLE. The version stays at the old number. Only files marked with NO TRANSACTION lose this protection.')
K.quiz('m', 'Two transactions each read balance 100, add 10 in Go and write 110. Both commit. What went wrong?', ['One deposit was lost, although both transactions were correct', 'Nothing, a transaction prevents this', 'PostgreSQL reports an error to the second', 'The balance becomes 120 after vacuum'], 0, 'The list on the fridge.', 'At the default level reading takes no lock. The second write covers the first without an error. SET balance = balance + 10 or FOR UPDATE closes the gap.')
K.quiz('h', 'Transfers in opposite directions fail with 40P01 now and then. Which change removes the cause?', ['Always change the row with the lower id first', 'A larger pool', 'A longer deadline', 'A transaction for each update'], 0, 'No circle without two directions.', 'If all walk in the same direction, the second one waits before it holds anything. A larger pool only lets more of them collide. Two separate transactions would remove the deadlock and also the promise of all or nothing.')
K.quiz('h', 'You want a new column that must not be empty. When may you add NOT NULL?', ['When no old program is running and all rows are filled', 'In the same migration that adds the column', 'Directly after the old rows were filled', 'Never'], 0, 'Who still writes rows without it.', 'Filling is not enough while the old program still inserts. In our run it had added one more empty row after the fill, and the step failed.')
K.quiz('h', 'Why should the service insert first, and not ask first whether the owner exists?', ['Between asking and inserting another request can take the name', 'Asking is not allowed in a transaction', 'SELECT is slower than INSERT', 'sqlc cannot write such a query'], 0, 'Look for the gap.', 'Only the UNIQUE rule decides without a gap. Asking first is fine for a friendly hint in a form, but the insert must still be ready for 23505.')
K.quiz('x', 'Interview: a handler opens a transaction, calls a payment service, then commits. What happens on the day when the payment service hangs?', ['All connections get stuck in open transactions, and pages without payments stop too', 'Only the payment page is slow', 'PostgreSQL commits by itself after a second', 'The pool opens more connections than MaxConns'], 0, 'What an open transaction holds.', 'Each waiting request keeps a connection and its row locks. When the pool is empty, everybody waits. Do the call outside of the transaction, or write the job into an outbox table and let a worker do it.')
spread(K)

K.calc('e', '9 queries of 200 ms share a pool of 3 connections. How many waves of queries are there?', '3', '9 / 3.', ['3 run at once.', '9 queries in total.', eq('9 / 3 = 3 waves')], check=3)
K.calc('e', 'Each wave takes 200 ms. How long do the 3 waves take in total, in ms?', '600', 'Waves times time.', ['3 waves.', '200 ms each.', eq('3 &times; 200 = 600 ms')], check=600)
K.calc('m', 'max_connections is 100, 10 are kept for admin tools, and 6 copies of the service run. Largest whole MaxConns per copy?', '15', '(100 - 10) / 6.', ['90 connections for the app.', '6 copies share them.', eq('90 / 6 = 15')], check=15)
K.calc('m', 'Asha has 100 and Ravi 50. Transfers: 30 to Ravi (ok), 500 to Ravi (refused), 10 to account 99 (refused). What is Asha\u2019s balance?', '70', 'Only the first one counts.', ['100 - 30 = 70.', 'The refused ones rolled back.', eq('70')], check=70)
K.calc('h', 'A migration folder has files 1 to 7. The database is at version 4. How many files does goose up run?', '3', 'Only newer files.', ['Versions 5, 6 and 7 are pending.', 'Versions 1 to 4 are skipped.', eq('7 - 4 = 3')], check=3)
K.calc('h', 'A deadlock is found after deadlock_timeout = 1 s. 4 deadlocks happen one after another in a burst. At least how many seconds are spent waiting?', '4', 'One timeout each.', ['Each deadlock waits 1 s before it is found.', 'They happen one after another.', eq('4 &times; 1 = 4 s')], check=4)

K.must('Pool', 'pgxpool.ParseConfig, MaxConns, MinConns, MaxConnLifetime, NewWithConfig, Ping, defer Close, Stat().EmptyAcquireCount().')
K.must('Migrations', 'goose -- +goose Up and Down, //go:embed, goose.NewProvider(goose.DialectPostgres, stdlib.OpenDBFromPool(pool), fsys).Up(ctx). Never edit applied files. Expand and contract.')
K.must('sqlc', 'sqlc.yaml v2, engine postgresql, schema = migrations, sql_package pgx/v5. -- name: X :one/:many/:exec. db.New(pool), q.WithTx(tx).')
K.must('Transactions', 'tx, err := pool.Begin(ctx), defer tx.Rollback(ctx), work, return tx.Commit(ctx). Keep them short. Lock rows in one order.')
K.must('Errors', 'errors.Is(err, pgx.ErrNoRows) 404. errors.As(err, &pgErr) and pgErr.Code: 23505 409, 23503 and 23514 422, 40P01 and 40001 retry. Hide the rest.')

T = K.topic(
    slug='go-svc-data', topic='go-svc-data', step=(2, 'Data and tests', 'go-s2', 'A real Postgres data layer, then tests you can trust.', 'Advanced'),
    title='The data layer: pgx pool, sqlc, goose migrations and transactions', short='Data layer', badge='2.1', minutes=95,
    lead='Build the data layer of a Go service on a real PostgreSQL server: a pgx connection pool sized on purpose, goose migrations that run once and in order, typed queries generated by sqlc, and transactions that commit or roll back as one, with database errors mapped to the right HTTP status.',
    desc='Go PostgreSQL data layer tutorial: pgx v5 pgxpool MaxConns Stat, goose v3 migrations NewProvider embed up down goose_db_version, sqlc v1.32 sqlc.yaml pgx/v5 :one :many WithTx, transactions Begin defer Rollback Commit, pgconn.PgError SQLSTATE 23505 23503 23514 40P01 deadlock lock order, expand and contract, Gin bank transfer service',
    summary='pgx pool, goose migrations, sqlc and transactions on real PostgreSQL, wired into a Gin service.',
    keywords=['pgx', 'pgxpool', 'sqlc', 'goose', 'PostgreSQL', 'transactions', 'migrations'],
    recap='<p>One pool, numbered migrations, typed queries and short transactions with defer Rollback. Let the database enforce the rules, and turn its error codes into clear statuses.</p>',
    added='2026-12-25')
