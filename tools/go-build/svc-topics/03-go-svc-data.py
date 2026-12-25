# Go services 2.1: the data layer. Checked against the module sources on proxy.golang.org: pgx v5.13.0 (pgxpool.New,
# ParseConfig, Config.MaxConns, MinConns, MaxConnLifetime, MaxConnIdleTime, HealthCheckPeriod, Pool.Stat with
# AcquireCount and EmptyAcquireCount, Begin, BeginTx, pgx.ErrNoRows, pgconn.PgError with Code, stdlib.OpenDBFromPool),
# goose v3.30.2 (NewProvider, DialectPostgres, Up, Status, GetDBVersion, MigrationResult, one transaction per
# migration file), sqlc v1.32.0 (sqlc.yaml version 2, engine postgresql, sql_package pgx/v5, :one :many :exec, WithTx,
# goose migrations as schema with the down parts ignored), the PostgreSQL 16 docs (SQLSTATE 23505 unique_violation,
# 23503 foreign_key_violation, 23514 check_violation, 40P01 deadlock_detected, row locks taken by UPDATE, the default
# pool limit max_connections = 100). Stories: Sentry's post of 2015-07-23 and GitLab's postmortem of the 2017-01-31
# outage. Every program ran with go run on the build machine against a real PostgreSQL 16 server.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import versus, recap
from pykit import grow
from cykit import talk
from gakit import setup, lab
from gokit import chapter, task, see
from svckit import goserve, svcmod, SERVE_GO, gomod, fmt_go, story, pg_version

chapter('go-svc-data')
K = Kit()

GIN = 'github.com/gin-gonic/gin v1.12.0'
PGX = 'github.com/jackc/pgx/v5 v5.13.0'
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
        a, err := s.q.CreateAccount(c, db.CreateAccountParams{Owner: in.Owner, Balance: in.Balance})
        if err != nil {
            fail(c, err)
            return
        }
        c.JSON(http.StatusCreated, a)
    })
    r.GET("/accounts", func(c *gin.Context) {
        all, err := s.q.ListAccounts(c)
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
        t, err := s.Transfer(c, in.From, in.To, in.Amount)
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

K.lesson('why', 'The data layer of a Go service', f'''
{talk('A library has a front desk and a store room. Readers never walk into the store room. They ask the desk, and the desk knows where each book sits. The data layer is the desk of your service. Handlers ask it for accounts and transfers, and only the data layer speaks SQL. In this chapter it has four parts. pgx is the PostgreSQL driver, the fastest and most complete one for Go. pgxpool keeps a pool of open connections. goose applies numbered migration files so every database has the same tables. sqlc reads your SQL and writes typed Go functions, so a typo in a column name fails at build time, not at three in the morning. Every program here ran against a real PostgreSQL {PGV} server when this page was built.')}
{see('golang', 'go-db', 'Databases with database/sql', 'Placeholders, Scan, rows.Close, NULLs and the database/sql pool, shown with SQLite. This chapter moves to PostgreSQL with pgx.')}
{see('sql', 'sql-transactions', 'Transactions and isolation', 'ACID, isolation levels and locks in plain SQL. Here you drive them from Go.')}
{table(['Tool', 'Version used', 'Its job'], [
    ['pgx', 'v5.13.0', 'PostgreSQL driver and toolkit: connections, types, COPY, LISTEN, errors with SQLSTATE codes'],
    ['pgxpool', 'part of pgx', 'A pool of connections that many goroutines share'],
    ['goose', 'v3.30.2', 'Runs numbered SQL migrations, up and down, and records the version'],
    ['sqlc', 'v1.32.0', 'Turns SQL queries into typed Go code at build time. No reflection at run time'],
    ['PostgreSQL', PGV, 'The database. Any 13 or newer works for this chapter']])}
{versus('pgx directly (pgxpool)', ['PostgreSQL only', 'Every Postgres type, COPY, LISTEN and NOTIFY, batch queries', 'Faster, with fewer allocations', 'What sqlc targets with sql_package pgx/v5'],
        'database/sql with a driver', ['Any database with a driver', 'The common subset of features', 'Many libraries expect *sql.DB, such as goose', 'stdlib.OpenDBFromPool gives one on top of a pgx pool'])}
{setup('PostgreSQL, sqlc and goose', [
    ('Windows', 'Install PostgreSQL 16 or newer with the EDB installer from postgresql.org/download/windows, keep port 5432, and remember the postgres password. Add its bin folder to PATH to use psql.'),
    ('macOS', '<code>brew install postgresql@16</code>, then <code>brew services start postgresql@16</code>. Or use Postgres.app.'),
    ('Linux', 'Debian and Ubuntu: <code>sudo apt install postgresql</code>. Fedora: <code>sudo dnf install postgresql-server</code> and <code>sudo postgresql-setup --initdb</code>. Then <code>sudo systemctl start postgresql</code>.'),
    ('Database', '<code>createdb bank</code> (or in psql: <code>CREATE DATABASE bank;</code>). Then <code>export DATABASE_URL=postgres://postgres:yourpassword@localhost:5432/bank?sslmode=disable</code>. In PowerShell: <code>$env:DATABASE_URL="..."</code>.'),
    ('sqlc', '<code>go install github.com/sqlc-dev/sqlc/cmd/sqlc@v1.32.0</code>. It needs a C compiler (cgo) for its PostgreSQL parser. On Windows without one, download the sqlc release binary or use the Docker image. Homebrew has <code>brew install sqlc</code>.'),
    ('goose', 'The services here run goose as a library, so nothing else is needed. For the command line: <code>go install github.com/pressly/goose/v3/cmd/goose@v3.30.2</code>.')])}
''', kw=['data layer', 'pgx', 'pgxpool', 'goose', 'sqlc', 'PostgreSQL', 'install PostgreSQL'])

K.lesson('pool', 'pgxpool: a pool of connections', f'''
{talk('A bank opens only a few counters, because each one costs a member of staff. A PostgreSQL connection is like a counter: the server starts a whole process for each one, so a few hundred is a lot. pgxpool opens connections when they are needed, up to MaxConns, lends one to each query, and takes it back when the query is done. When all are busy, the next request waits inside Acquire. In the program below, 9 queries of 200 milliseconds share 3 connections, so they run in three waves, and the pool statistics show how many requests had to wait. In the animation you can change the pool size and the number of requests, and follow one transaction from BEGIN to COMMIT or ROLLBACK.')}
{viz('pgxtx')}
{svcmod('pool', {'go.mod': gomod('pool', PGX), 'main.go': POOL}, pg=True,
    notes={'main.go': {'pgxpool.ParseConfig': 'Read the URL, then change settings before the pool is made.',
                       'cfg.MaxConns = 3': 'At most 3 connections. The default is the larger of 4 and the number of CPUs.',
                       'cfg.MaxConnLifetime': 'Replace old connections, so load spreads after a database failover.',
                       'pool.Ping(ctx)': 'pgxpool.New does not connect at once. Ping proves the database is there.',
                       'SELECT pg_sleep(0.2)': 'A query that holds its connection for 200 ms.',
                       'pool.Stat()': 'Counters for metrics: total, idle, acquired, waits.'}},
    title='pool: 9 queries share 3 connections')}
{table(['Setting', 'Meaning', 'Start with'], [
    ['<code>MaxConns</code>', 'Most connections this process opens', 'Postgres max_connections (100 by default) divided by the number of app copies, minus room for admin tools'],
    ['<code>MinConns</code>', 'Kept open even when idle', '1 or 2, so the first request after a quiet time is quick'],
    ['<code>MaxConnLifetime</code>', 'Close a connection after this age', '30 to 60 minutes'],
    ['<code>MaxConnIdleTime</code>', 'Close a connection idle this long', '5 minutes'],
    ['<code>HealthCheckPeriod</code>', 'How often idle connections are checked', 'Default 1 minute'],
    ['<code>pool.Stat().EmptyAcquireCount()</code>', 'Acquires that found no free connection', 'Alert when it climbs: the pool is too small or queries are too slow']])}
{note('More connections are not always faster. Past a point the database spends its time switching between them. With many app copies, a connection pooler such as PgBouncer in front of Postgres keeps the total low.', 'tip')}
''', kw=['pgxpool', 'connection pool', 'MaxConns', 'MinConns', 'MaxConnLifetime', 'Acquire', 'Pool.Stat', 'PgBouncer'])

K.lesson('migrate', 'goose: migrations that run once, in order', f'''
{talk('A house is built from numbered plans: first the foundation, then the walls, then the roof, and nobody builds the roof twice. Migrations are the numbered plans of your database. Each SQL file has an Up part and a Down part. goose remembers in a table called goose underscore db underscore version which files already ran, so running it again does nothing. Each file runs inside its own transaction, which PostgreSQL allows even for CREATE TABLE. That is why the broken third file below leaves no half done change behind: the column was not added, and the version stays at 2.')}
{viz('goosemig')}
{svcmod('migrate', {'go.mod': gomod('migrate', PGX, GOOSE), 'migrations/00001_accounts.sql': M1, 'migrations/00002_transfers.sql': M2,
                    'broken/00001_accounts.sql': M1, 'broken/00002_transfers.sql': M2, 'broken/00003_add_email.sql': M3_BAD, 'main.go': MIGRATE}, pg=True,
    notes={'migrations/00001_accounts.sql': {'-- +goose Up': 'goose reads these comments to split the file.',
                                             'GENERATED ALWAYS AS IDENTITY': 'The modern form of serial for ids.',
                                             'CHECK (balance >= 0)': 'The database itself refuses a negative balance, whatever the Go code does.',
                                             '-- +goose Down': 'How to undo this file.'},
           'broken/00003_add_email.sql': {'NOT NULL': 'Fails when the table already has rows, because their email would be NULL.'},
           'main.go': {'//go:embed migrations/*.sql': 'The SQL files are built into the binary, so the deploy needs no extra files.',
                       'stdlib.OpenDBFromPool(pool)': 'goose wants a *sql.DB. This wraps the pgx pool as one.',
                       'goose.NewProvider': 'The provider API of goose v3: no global state.',
                       'p.Up(ctx)': 'Apply every pending file in order. Already applied files are skipped.',
                       'p.GetDBVersion(ctx)': 'The highest applied version.'}},
    title='migrate: up, up again, and a migration that fails')}
<p>The safe way to add a required column to a table that has rows takes three steps, each its own migration and deploy: add the column as nullable (like <code>{M3_GOOD.strip().splitlines()[1]}</code>), fill it for old rows, then add <code>NOT NULL</code>. This is called expand and contract.</p>
{table(['Habit', 'Why'], [
    ['Never edit a migration that ran anywhere else', 'Other databases will not run it again, so they drift apart'],
    ['One change per file', 'A failure is easy to understand and to fix forward'],
    ['Run migrations on start or as a deploy step, not by hand', 'Every environment gets the same steps'],
    ['Big tables: <code>CREATE INDEX CONCURRENTLY</code> with <code>-- +goose NO TRANSACTION</code>', 'A normal CREATE INDEX blocks writes for the whole build'],
    ['Test Down on a copy, prefer fixing forward in production', 'A Down that drops a column also drops its data']])}
{story('The backups nobody had tested', '31 January 2017, GitLab', '<p>While fighting heavy database load late at night, a GitLab engineer meant to wipe the data directory of the secondary database and ran the command on the primary. About 300 GB was removed before it was stopped. Then the team found that the backups did not work: the backup job used an older pg_dump than the database and had been failing quietly. About six hours of data was lost, and GitLab.com was down for about 18 hours.</p><p>Migrations and Down files change real data too. Before a risky migration, take a backup and prove that you can restore it, on a copy, with a stopwatch.</p>', 'https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/')}
''', kw=['goose', 'migrations', 'goose_db_version', 'Up and Down', 'embed', 'expand and contract', 'NO TRANSACTION'])

K.lesson('sqlc', 'sqlc: write SQL, get typed Go', f'''
{talk('Writing Scan calls by hand is like copying a phone book by hand: slow, and one slip gives the wrong number. sqlc reads your migration files to learn the tables, then reads your queries, each with a name and a kind. One means exactly one row, many means a slice, exec means no rows. sqlc generate writes Go structs for the tables and one method per query, with typed parameters. If you rename a column in a migration and forget a query, sqlc generate fails before anything ships. The generated files below are exactly what sqlc wrote on the build machine.')}
{svcmod('sqlc', {'go.mod': gomod('bank', PGX), 'sqlc.yaml': SQLC_YAML, 'migrations/00001_accounts.sql': M1, 'migrations/00002_transfers.sql': M2,
                 'query/queries.sql': QUERIES, 'main.go': SQLC_MAIN}, pg=True,
    pre=[['sqlc', 'generate']], cmds=[['go', 'vet', './...'], ['go', 'run', '.']], show=['db/models.go', 'db/queries.sql.go'],
    notes={'sqlc.yaml': {'schema: "migrations"': 'sqlc reads the goose files and skips their Down parts.',
                         'sql_package: "pgx/v5"': 'Generate code for pgx, not database/sql.',
                         'emit_json_tags: true': 'Add json tags to the structs.'},
           'query/queries.sql': {'-- name: CreateAccount :one': 'Name of the Go method and how many rows come back.',
                                 'RETURNING *': 'Postgres returns the new row, so no second query is needed.',
                                 'sqlc.arg(amount)': 'Name a parameter yourself instead of $1.',
                                 ':many': 'Returns a slice.'},
           'main.go': {'db.New(pool)': 'Queries works with a pool, a connection or a transaction.',
                       'errors.Is(err, pgx.ErrNoRows)': 'A :one query that finds nothing returns pgx.ErrNoRows.'}},
    title='sqlc: generate, vet and run')}
{note('Commit the generated db folder, and run <code>sqlc generate</code> plus <code>git diff --exit-code</code> in CI. Then a query that no longer matches the schema fails the build. <code>sqlc vet</code> can also check queries against a live database.', 'tip')}
{versus('sqlc', ['You write plain SQL', 'Checked at build time', 'No reflection, fast', 'Dynamic filters need care (sqlc.narg or several queries)'],
        'An ORM such as GORM, or a builder such as squirrel', ['You write Go calls', 'Mistakes show up at run time', 'Reflection costs some speed', 'Dynamic queries are easy'])}
''', kw=['sqlc', 'sqlc.yaml', 'sqlc generate', ':one', ':many', 'typed queries', 'pgx.ErrNoRows', 'code generation'])

K.lesson('tx', 'Transactions: all or nothing', f'''
{talk('Moving money is two changes: take from one account, add to the other. If the program stops between them, money has vanished. A transaction makes both changes count as one. pool dot Begin starts it, every query on tx sees the changes so far, Commit makes them visible to everyone at once, and Rollback throws them away. Write defer tx dot Rollback right after Begin. If any line returns an error, the deferred call undoes everything, and after a successful Commit it does nothing. sqlc helps with WithTx, which runs the same typed queries inside the transaction. Read the requests below: a transfer to an account that does not exist took the money from Asha first, then failed, and the rollback gave it back.')}
{goserve('bank', BANK_FILES, [
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner": "asha", "balance": 100}'},
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner": "ravi", "balance": 50}'},
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner": "asha", "balance": 5}', 'note': 'owner is UNIQUE. SQLSTATE 23505 became 409.'},
    {'m': 'POST', 'path': '/transfers', 'body': '{"from": 1, "to": 2, "amount": 30}', 'note': 'Both updates and the transfer row committed together.'},
    {'m': 'POST', 'path': '/transfers', 'body': '{"from": 1, "to": 2, "amount": 500}', 'note': 'CHECK (balance >= 0) refused it: 23514 became 422.'},
    {'m': 'POST', 'path': '/transfers', 'body': '{"from": 1, "to": 99, "amount": 10}', 'note': 'Account 1 was updated first (lower id), then account 99 was missing. The rollback undid the first update.'},
    {'path': '/accounts', 'note': 'Asha has 70 and Ravi 80. The failed transfers left no trace, and the total is still 150.'}],
    setup=[['sqlc', 'generate']], pg=True,
    notes={'errors.go': {'errors.Is(err, pgx.ErrNoRows)': 'No row: 404.',
                         'errors.As(err, &pg)': 'Every server error from Postgres is a *pgconn.PgError with a SQLSTATE code.',
                         'case checkViolation:': 'The CHECK constraint protects the data even if the Go code has a bug.',
                         'http.StatusInternalServerError, "internal error"': 'Unknown errors are logged, never shown.'},
           'main.go': {'s.pool.Begin(ctx)': 'BEGIN on one connection from the pool. That connection is kept until Commit or Rollback.',
                       'defer tx.Rollback(ctx)': 'Undo on every early return. A no op after Commit.',
                       's.q.WithTx(tx)': 'The same sqlc queries, run inside the transaction.',
                       'if to < from {': 'Always lock rows in the same order. The next program shows why.',
                       'return t, tx.Commit(ctx)': 'Commit can fail too, so its error is returned.',
                       'binding:"required,nefield=From"': 'A transfer to yourself is refused before it reaches the database.',
                       'p.Up(ctx)': 'The service migrates its own database at start.'}},
    env={'GIN_MODE': 'release'}, title='bank: Gin, pgx, sqlc and goose with transfers in a transaction')}
{svcmod('race', {'go.mod': gomod('race', PGX), 'main.go': RACE}, pg=True,
    notes={'main.go': {'if ordered && b < a {': 'Ordered: both directions lock account 1 first, then account 2.',
                       'time.Sleep(20 * time.Millisecond)': 'Hold the first row lock a little, as a slow request would.',
                       'pg.Code == "40P01"': 'Postgres found a circle of waits and stopped one transaction to break it.',
                       'SELECT sum(balance)': 'Whatever happened, the total is unchanged, because each transfer is all or nothing.'}},
    title='race: 20 transfers at once, without and with a lock order')}
<p>In the unordered run, a transfer from 1 to 2 locks row 1 and waits for row 2, while a transfer from 2 to 1 holds row 2 and waits for row 1. PostgreSQL notices the circle after <code>deadlock_timeout</code> (1 second by default) and stops one of them with SQLSTATE 40P01. No money is lost, because the stopped transaction rolls back, but the request fails. Locking in one fixed order removes the circle.</p>
{story('Writes stopped by an old transaction counter', '20 July 2015, Sentry', '<p>Sentry\u2019s main database reached PostgreSQL\u2019s transaction ID wraparound protection. Every transaction gets an id from a counter of about 2 billion values, and VACUUM must freeze old rows so ids can be reused. Autovacuum had been tuned down for a write heavy load, so it fell behind, and Postgres stopped accepting writes to protect the data. Sentry was down for most of a US working day. Afterwards it changed its autovacuum settings, including a lower autovacuum_freeze_max_age.</p><p>For a Go service, the lessons are to keep transactions short, never leave one open while waiting for a person or a network call, and watch the age of the oldest transaction in your metrics.</p>', 'https://blog.sentry.io/transaction-id-wraparound-in-postgres')}
{deep('isolation levels and retries', '<p>pgx starts transactions at the database default, READ COMMITTED. With <code>pool.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.Serializable})</code> Postgres guarantees that concurrent transactions give the same result as some order of running them one by one. The price is that some transactions fail with SQLSTATE 40001 (serialization_failure) and must be retried from the start. Write the transaction as a function and retry it a few times with a short random wait when it returns 40001 or 40P01. <code>pgx.BeginFunc</code> helps by committing when your function returns nil and rolling back otherwise.</p>')}
''', kw=['transactions', 'pool.Begin', 'defer tx.Rollback', 'Commit', 'WithTx', 'pgconn.PgError', 'SQLSTATE', 'deadlock 40P01', 'lock order', 'isolation'])

K.lesson('levels', 'From beginner to expert', f'''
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
<li><b>Easy.</b> Print <code>pool.Stat()</code> every 10 seconds in the bank service and explain IdleConns, AcquiredConns and EmptyAcquireCount after sending 50 requests at once.</li>
<li><b>Medium.</b> Add a required <code>email</code> column to <code>accounts</code> with expand and contract: three migrations, and a backfill in the middle. Show that the service keeps answering during each step.</li>
<li><b>Hard.</b> Run the transfers at the Serializable level without the lock order, retry 40001 and 40P01 up to 3 times with a random wait, and measure how many transfers succeed out of 200 concurrent ones.</li>
</ol>
''', kw=['beginner', 'expert', 'lab', 'assignments', 'rollback task', 'lock order task'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>pgxpool</b>: one pool per process, MaxConns from the database limit, Ping at start, Stat for metrics.',
    '<b>goose</b>: numbered Up and Down files, embedded, one transaction each, goose_db_version remembers. Never edit applied files. Expand and contract.',
    '<b>sqlc</b>: SQL in, typed Go out. :one, :many, :exec. WithTx for transactions. Generate and diff in CI.',
    '<b>Transactions</b>: Begin, <code>defer tx.Rollback(ctx)</code>, work on tx, Commit and check its error. Short, and never waiting on people.',
    '<b>Errors</b>: pgx.ErrNoRows 404, 23505 409, 23503 and 23514 422, unknown 500 and logged.',
    '<b>Concurrency</b>: lock rows in one order to avoid 40P01. Retry 40001 at Serializable.'],
    'Go services 2.2: testing services.')}
''', kw=['summary'])

K.quiz('e', 'What does pgxpool give a Go service?', ['A web server', 'A pool of database connections shared by many goroutines', 'Migrations', 'JSON'], 1, 'Shared connections.', 'Make one pool when the program starts.')
K.quiz('e', 'What does goose store in goose_db_version?', ['Passwords', 'Which migrations have been applied', 'Query plans', 'Backups'], 1, 'The version.', 'That is why running it twice is safe.')
K.quiz('e', 'What does sqlc generate?', ['SQL from Go', 'Typed Go functions and structs from SQL queries', 'Migrations', 'A web UI'], 1, 'SQL in, Go out.', 'Mistakes show up at build time.')
K.quiz('e', 'Which line should come right after pool.Begin(ctx) succeeds?', ['tx.Commit(ctx)', 'defer tx.Rollback(ctx)', 'pool.Close()', 'log.Fatal'], 1, 'Undo on early return.', 'After Commit it does nothing.')
K.quiz('m', 'A :one query finds no row. What error does pgx return?', ['nil', 'pgx.ErrNoRows', 'sql.ErrConnDone', 'a panic'], 1, 'No rows.', 'Map it to 404.')
K.quiz('m', 'Which SQLSTATE code means a UNIQUE constraint was broken?', ['23514', '23505', '40P01', '42P01'], 1, 'Unique violation.', '23514 is check_violation, 40P01 deadlock.')
K.quiz('m', 'Why does a failing migration file leave the schema unchanged in Postgres with goose?', ['goose undoes it by hand', 'Each file runs in its own transaction, and Postgres DDL is transactional', 'Postgres ignores errors', 'It does not'], 1, 'Transactional DDL.', 'Except files marked NO TRANSACTION.')
K.quiz('m', 'Why not add a NOT NULL column without a default to a table with rows in one step?', ['It is slow', 'Existing rows would have NULL, so the migration fails', 'Postgres forbids new columns', 'sqlc breaks'], 1, 'Old rows.', 'Expand, backfill, then contract.')
K.quiz('h', 'Two transfers run at once in opposite directions and fail with 40P01. What fixes it?', ['A bigger pool', 'Lock or update the rows in one fixed order, such as lower id first', 'Remove the transaction', 'Use SELECT *'], 1, 'Break the circle.', 'Retry is a second line of defence.')
K.quiz('h', 'Four copies of a service each have MaxConns 30. Postgres has max_connections = 100. What can go wrong?', ['Nothing', 'At peak they ask for 120 connections and some fail to connect', 'Queries get faster', 'The pool shrinks itself'], 1, 'Add them up.', 'Lower MaxConns or put PgBouncer in front.')
K.quiz('h', 'Why commit the generated sqlc code and diff it in CI?', ['To make the repo larger', 'So a query that no longer matches the schema fails the build', 'sqlc needs it', 'For speed'], 1, 'Catch drift.', 'Run sqlc generate then git diff --exit-code.')
K.quiz('x', 'Interview: why should a transaction never wait for a slow HTTP call?', ['It costs money', 'It holds locks and a pool connection the whole time, blocking others and delaying VACUUM', 'HTTP is not allowed', 'It is fine'], 1, 'Short transactions.', 'Do the call before or after, or use an outbox.')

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
    title='The data layer: pgx pool, sqlc, goose migrations and transactions', short='Data layer', badge='2.1', minutes=80,
    lead='Build the data layer of a Go service on a real PostgreSQL server: a pgx connection pool sized on purpose, goose migrations that run once and in order, typed queries generated by sqlc, and transactions that commit or roll back as one, with database errors mapped to the right HTTP status.',
    desc='Go PostgreSQL data layer tutorial: pgx v5 pgxpool MaxConns Stat, goose v3 migrations NewProvider embed up down goose_db_version, sqlc v1.32 sqlc.yaml pgx/v5 :one :many WithTx, transactions Begin defer Rollback Commit, pgconn.PgError SQLSTATE 23505 23503 23514 40P01 deadlock lock order, expand and contract, Gin bank transfer service',
    summary='pgx pool, goose migrations, sqlc and transactions on real PostgreSQL, wired into a Gin service.',
    keywords=['pgx', 'pgxpool', 'sqlc', 'goose', 'PostgreSQL', 'transactions', 'migrations'],
    recap='<p>One pool, numbered migrations, typed queries and short transactions with defer Rollback. Let the database enforce the rules, and turn its error codes into clear statuses.</p>',
    added='2026-12-25')
