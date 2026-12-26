# Go services 3.1: background jobs. Checked against the module sources on proxy.golang.org: River v0.51.3 of 2026-12-17
# (client.go: Config with MaxAttempts 25, JobTimeout 1 minute, RescueStuckJobsAfter 1 hour, SoftStopTimeout, FetchPollInterval
# 1 s, retention of completed jobs 24 hours and discarded jobs 7 days, Start, Stop, StopAndCancel, Subscribe, InsertTx,
# retry_policy.go: attempt^4 seconds with 10 percent jitter, insert_opts.go: UniqueOpts, Priority 1 to 4, ScheduledAt,
# JobCancel, JobSnooze, JobCompleteTx, periodic_job.go, rivermigrate), pgx v5.14.0, and the PostgreSQL 16 docs (SELECT ... FOR UPDATE
# SKIP LOCKED, INSERT ... ON CONFLICT DO NOTHING, unique checks wait for open transactions). Story: Slack Engineering,
# "Scaling Slack's Job Queue", 2017-12-06. Key rules: Stripe API docs, idempotent requests, read 2026-12-25. Every
# program ran on the build machine against a real PostgreSQL 16 server.
from cvkit import Kit, ladder, note, table, viz, eq
from coreaikit import versus, recap
from pykit import grow
from gakit import setup, lab
from gokit import chapter, task, see, gorun
from svckit import goserve, svcmod, gomod, fmt_go, story, fill, sol, spread
from svcbank import PGX, RIVER, RIVERPG, SQLC, TRANSFER, bank_files

chapter('go-svc-jobs')
K = Kit()

JOBMOD = (PGX, RIVER, RIVERPG)

LOST = """
package main

import (
    "fmt"
    "time"
)

// sendReceipt stands for a call to a mail service. Each one takes a little longer here, so that the order is clear.
func sendReceipt(order int) {
    time.Sleep(time.Duration(order) * 300 * time.Millisecond)
    fmt.Println("receipt for order", order, "sent")
}

func main() {
    for order := 1; order <= 5; order++ {
        go sendReceipt(order) // the handler does not wait
        fmt.Println("order", order, "answered: 201 Created")
    }
    time.Sleep(time.Hour) // the server would now wait for the next requests
}
"""

DUAL = """
package main

import (
    "context"
    "errors"
    "fmt"
    "log"
    "os"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
)

var errCrash = errors.New("the machine lost power")

var sent []string // what the mail service has received

func send(text string) { sent = append(sent, text) }

// Each way saves a transfer and announces it. With crash=true the program dies between the two steps.
func mailFirst(ctx context.Context, pool *pgxpool.Pool, crash bool) error {
    return pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
        if _, err := tx.Exec(ctx, "INSERT INTO transfers (amount) VALUES (30)"); err != nil {
            return err
        }
        send("30 rupees moved")
        if crash {
            return errCrash // no commit any more
        }
        return nil
    })
}

func commitFirst(ctx context.Context, pool *pgxpool.Pool, crash bool) error {
    if _, err := pool.Exec(ctx, "INSERT INTO transfers (amount) VALUES (30)"); err != nil {
        return err
    }
    if crash {
        return errCrash // nobody remembers the mail
    }
    send("30 rupees moved")
    return nil
}

func withOutbox(ctx context.Context, pool *pgxpool.Pool, crash bool) error {
    return pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
        if _, err := tx.Exec(ctx, "INSERT INTO transfers (amount) VALUES (30)"); err != nil {
            return err
        }
        if crash {
            return errCrash
        }
        _, err := tx.Exec(ctx, "INSERT INTO outbox (body) VALUES ('30 rupees moved')")
        return err
    })
}

// relay sends what waits in the outbox, oldest first, and marks it.
func relay(ctx context.Context, pool *pgxpool.Pool) error {
    rows, err := pool.Query(ctx, "SELECT id, body FROM outbox WHERE sent_at IS NULL ORDER BY id")
    if err != nil {
        return err
    }
    type message struct {
        ID   int64
        Body string
    }
    list, err := pgx.CollectRows(rows, pgx.RowToStructByName[message])
    if err != nil {
        return err
    }
    for _, m := range list {
        send(m.Body)
        if _, err := pool.Exec(ctx, "UPDATE outbox SET sent_at = now() WHERE id = $1", m.ID); err != nil {
            return err
        }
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
    pool.Exec(ctx, "CREATE TABLE transfers (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, amount bigint NOT NULL)")
    pool.Exec(ctx, "CREATE TABLE outbox (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, body text NOT NULL, sent_at timestamptz)")

    ways := []struct {
        name string
        do   func(context.Context, *pgxpool.Pool, bool) error
    }{{"mail, then commit", mailFirst}, {"commit, then mail", commitFirst}, {"outbox", withOutbox}}

    fmt.Println("way                 crash   transfers  mails")
    for _, w := range ways {
        for _, crash := range []bool{false, true} {
            pool.Exec(ctx, "TRUNCATE transfers, outbox")
            sent = nil
            w.do(ctx, pool, crash)
            if err := relay(ctx, pool); err != nil { // the relay runs after every restart
                log.Fatal(err)
            }
            var n int
            pool.QueryRow(ctx, "SELECT count(*) FROM transfers").Scan(&n)
            verdict := "ok"
            if n != len(sent) {
                verdict = "WRONG"
            }
            fmt.Printf("%-19s %-7v %-10d %-6d %s\\n", w.name, crash, n, len(sent), verdict)
        }
    }
}
"""

QUEUE = """
package main

import (
    "context"
    "errors"
    "fmt"
    "log"
    "os"
    "sync"
    "time"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
)

// next takes one message, works on it for 50 ms and marks it. It reports false when nothing is left.
func next(ctx context.Context, pool *pgxpool.Pool, lock string, work func(id int64)) (bool, error) {
    var id int64
    err := pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
        err := tx.QueryRow(ctx, "SELECT id FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 1 "+lock).Scan(&id)
        if err != nil {
            return err
        }
        work(id)
        _, err = tx.Exec(ctx, "UPDATE outbox SET sent_at = now() WHERE id = $1", id)
        return err
    })
    if errors.Is(err, pgx.ErrNoRows) {
        return false, nil
    }
    return err == nil, err
}

func run(ctx context.Context, pool *pgxpool.Pool, name, lock string) {
    pool.Exec(ctx, "TRUNCATE outbox RESTART IDENTITY")
    pool.Exec(ctx, "INSERT INTO outbox (body) SELECT 'message ' || n FROM generate_series(1, 12) n")
    times := map[int64]int{} // how often each message was sent
    var mu sync.Mutex
    work := func(id int64) {
        time.Sleep(50 * time.Millisecond) // the mail service answers
        mu.Lock()
        times[id]++
        mu.Unlock()
    }
    start := time.Now()
    var wg sync.WaitGroup
    for range 3 {
        wg.Go(func() {
            for {
                more, err := next(ctx, pool, lock, work)
                if err != nil {
                    log.Print(err)
                }
                if !more {
                    return
                }
            }
        })
    }
    wg.Wait()
    took := time.Since(start)
    twice := 0
    for _, n := range times {
        if n > 1 {
            twice++
        }
    }
    fmt.Printf("%-24s %2d messages, %2d of them sent more than once, about %.1f s\\n", name, len(times), twice, took.Seconds())
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    pool.Exec(ctx, "CREATE TABLE outbox (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, body text NOT NULL, sent_at timestamptz)")

    run(ctx, pool, "no lock", "")
    run(ctx, pool, "FOR UPDATE", "FOR UPDATE")
    run(ctx, pool, "FOR UPDATE SKIP LOCKED", "FOR UPDATE SKIP LOCKED")

    // a worker dies in the middle of its message
    pool.Exec(ctx, "TRUNCATE outbox RESTART IDENTITY")
    pool.Exec(ctx, "INSERT INTO outbox (body) VALUES ('message 1'), ('message 2')")
    take := func(tx pgx.Tx) (id int64) {
        tx.QueryRow(ctx, "SELECT id FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED").Scan(&id)
        return id
    }
    conn, err := pgx.Connect(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    a, _ := conn.Begin(ctx)
    fmt.Println("worker A takes message", take(a))
    b, _ := pool.Begin(ctx)
    fmt.Println("worker B takes message", take(b))
    b.Rollback(ctx)
    conn.Close(ctx) // the process of worker A is gone, it never said a word about it
    time.Sleep(50 * time.Millisecond)
    c, _ := pool.Begin(ctx)
    fmt.Println("A is dead, worker C takes message", take(c))
    c.Rollback(ctx)
}
"""

RIVER1 = """
package main

import (
    "context"
    "fmt"
    "log"
    "os"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/riverqueue/river"
    "github.com/riverqueue/river/riverdriver/riverpgxv5"
    "github.com/riverqueue/river/rivermigrate"
)

// ReceiptArgs is what the job must know. It is stored as JSON.
type ReceiptArgs struct {
    TransferID int64 `json:"transfer_id"`
}

func (ReceiptArgs) Kind() string { return "receipt" }

type ReceiptWorker struct {
    river.WorkerDefaults[ReceiptArgs]
}

func (w *ReceiptWorker) Work(ctx context.Context, job *river.Job[ReceiptArgs]) error {
    fmt.Println("  worker: receipt for transfer", job.Args.TransferID)
    return nil
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()

    // River brings its own tables
    m, err := rivermigrate.New(riverpgxv5.New(pool), nil)
    if err != nil {
        log.Fatal(err)
    }
    res, err := m.Migrate(ctx, rivermigrate.DirectionUp, nil)
    if err != nil {
        log.Fatal(err)
    }
    fmt.Println("river migrations applied:", len(res.Versions))
    pool.Exec(ctx, "CREATE TABLE transfers (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, amount bigint NOT NULL)")

    workers := river.NewWorkers()
    river.AddWorker(workers, &ReceiptWorker{})
    client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
        Queues:  map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 1}},
        Workers: workers,
    })
    if err != nil {
        log.Fatal(err)
    }

    // the transfer and its job, in one transaction
    pay := func(amount int64) error {
        return pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
            var id int64
            if err := tx.QueryRow(ctx, "INSERT INTO transfers (amount) VALUES ($1) RETURNING id", amount).Scan(&id); err != nil {
                return err
            }
            if _, err := client.InsertTx(ctx, tx, ReceiptArgs{TransferID: id}, nil); err != nil {
                return err
            }
            if amount > 100 {
                return fmt.Errorf("%d is over the limit", amount)
            }
            return nil
        })
    }
    show := func(when string) {
        rows, _ := pool.Query(ctx, "SELECT id || ' ' || kind || ' ' || args::text || ' ' || state FROM river_job ORDER BY id")
        list, _ := pgx.CollectRows(rows, pgx.RowTo[string])
        fmt.Println(when)
        for _, s := range list {
            fmt.Println("  job", s)
        }
    }
    fmt.Println("pay 30: ", pay(30))
    fmt.Println("pay 500:", pay(500))
    fmt.Println("pay 40: ", pay(40))
    show("before any worker runs:")

    done, cancel := client.Subscribe(river.EventKindJobCompleted)
    defer cancel()
    if err := client.Start(ctx); err != nil {
        log.Fatal(err)
    }
    <-done
    <-done
    if err := client.Stop(ctx); err != nil {
        log.Fatal(err)
    }
    show("after the workers ran:")
}
"""

BACKOFF = """
package main

import (
    "fmt"
    "time"
)

func main() {
    total := time.Duration(0)
    for n := 1; n <= 24; n++ {
        wait := time.Duration(n*n*n*n) * time.Second
        total += wait
        if n <= 6 || n == 10 || n == 24 {
            fmt.Printf("after failure %2d wait %-10v all together %v\\n", n, wait, total)
        }
    }
    fmt.Printf("25 tries end after %.1f days\\n", total.Hours()/24)
}
"""

RETRY = """
package main

import (
    "context"
    "errors"
    "fmt"
    "log"
    "os"
    "time"

    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/riverqueue/river"
    "github.com/riverqueue/river/riverdriver/riverpgxv5"
    "github.com/riverqueue/river/rivermigrate"
)

type MailArgs struct {
    To string `json:"to"`
}

func (MailArgs) Kind() string { return "mail" }

type MailWorker struct {
    river.WorkerDefaults[MailArgs]
}

// NextRetry replaces the long default pauses, so that this page does not have to wait for minutes.
func (w *MailWorker) NextRetry(job *river.Job[MailArgs]) time.Time {
    return time.Now().Add(time.Duration(job.Attempt) * 200 * time.Millisecond)
}

func (w *MailWorker) Timeout(job *river.Job[MailArgs]) time.Duration { return 300 * time.Millisecond }

func (w *MailWorker) Work(ctx context.Context, job *river.Job[MailArgs]) error {
    switch {
    case job.Args.To == "asha" && job.Attempt < 3:
        return errors.New("mail service: 503 busy") // a passing trouble
    case job.Args.To == "nobody":
        return river.JobCancel(errors.New("this address does not exist")) // will never work
    case job.Args.To == "ravi":
        panic("nil map in the template") // a bug of ours
    case job.Args.To == "slow":
        select { // a call that hangs, but listens to the context
        case <-time.After(time.Hour):
        case <-ctx.Done():
            return ctx.Err()
        }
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
    m, err := rivermigrate.New(riverpgxv5.New(pool), nil)
    if err != nil {
        log.Fatal(err)
    }
    if _, err := m.Migrate(ctx, rivermigrate.DirectionUp, nil); err != nil {
        log.Fatal(err)
    }

    workers := river.NewWorkers()
    river.AddWorker(workers, &MailWorker{})
    client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
        Queues:      map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 5}},
        Workers:     workers,
        MaxAttempts: 3,
        Logger:      quiet,
    })
    if err != nil {
        log.Fatal(err)
    }
    for _, to := range []string{"mina", "asha", "nobody", "ravi", "slow"} {
        if _, err := client.Insert(ctx, MailArgs{To: to}, nil); err != nil {
            log.Fatal(err)
        }
    }
    events, cancel := client.Subscribe(river.EventKindJobCompleted, river.EventKindJobCancelled, river.EventKindJobFailed)
    defer cancel()
    if err := client.Start(ctx); err != nil {
        log.Fatal(err)
    }
    for left := 5; left > 0; {
        if e := <-events; e.Job.FinalizedAt != nil { // no further try will follow
            left--
        }
    }
    client.Stop(ctx)

    rows, err := pool.Query(ctx, `SELECT args->>'to', state::text, attempt, coalesce(errors[array_length(errors, 1)]->>'error', '')
        FROM river_job ORDER BY id`)
    if err != nil {
        log.Fatal(err)
    }
    defer rows.Close()
    for rows.Next() {
        var to, state, last string
        var tries int
        rows.Scan(&to, &state, &tries, &last)
        fmt.Printf("%-7s %-10s tries: %d  %s\\n", to, state, tries, last)
    }
}
"""
QUIET = """
package main

import "log/slog"

// quiet throws the log of River away. In a real service pass your own slog.Logger.
var quiet = slog.New(slog.DiscardHandler)
"""

TWICE = """
package main

import (
    "context"
    "errors"
    "fmt"
    "log"
    "os"
    "time"

    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/riverqueue/river"
    "github.com/riverqueue/river/riverdriver/riverpgxv5"
    "github.com/riverqueue/river/rivermigrate"
)

// mailService is somebody else's server. It remembers the keys that it has seen.
type mailService struct {
    delivered int
    seen      map[string]bool
}

func (m *mailService) send(key, text string) {
    if key != "" && m.seen[key] {
        return // the same letter again, so do nothing and say yes
    }
    m.seen[key] = true
    m.delivered++
}

type ReceiptArgs struct {
    TransferID int64 `json:"transfer_id"`
}

func (ReceiptArgs) Kind() string { return "receipt" }

type ReceiptWorker struct {
    river.WorkerDefaults[ReceiptArgs]
    mail   *mailService
    useKey bool
}

func (w *ReceiptWorker) NextRetry(*river.Job[ReceiptArgs]) time.Time { return time.Now() }

func (w *ReceiptWorker) Work(ctx context.Context, job *river.Job[ReceiptArgs]) error {
    key := ""
    if w.useKey {
        key = fmt.Sprintf("receipt-%d", job.Args.TransferID)
    }
    w.mail.send(key, "30 rupees moved")
    if job.Attempt == 1 {
        return errors.New("connection reset by peer") // the mail went out, only the answer got lost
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
    m, err := rivermigrate.New(riverpgxv5.New(pool), nil)
    if err != nil {
        log.Fatal(err)
    }
    if _, err := m.Migrate(ctx, rivermigrate.DirectionUp, nil); err != nil {
        log.Fatal(err)
    }
    for _, useKey := range []bool{false, true} {
        mail := &mailService{seen: map[string]bool{}}
        workers := river.NewWorkers()
        river.AddWorker(workers, &ReceiptWorker{mail: mail, useKey: useKey})
        client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
            Queues:  map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 1}},
            Workers: workers,
            Logger:  quiet,
        })
        if err != nil {
            log.Fatal(err)
        }
        done, cancel := client.Subscribe(river.EventKindJobCompleted)
        client.Insert(ctx, ReceiptArgs{TransferID: 7}, nil)
        if err := client.Start(ctx); err != nil {
            log.Fatal(err)
        }
        e := <-done
        cancel()
        client.Stop(ctx)
        fmt.Printf("with a key: %-5v job tries: %d, mails delivered: %d\\n", useKey, e.Job.Attempt, mail.delivered)
    }
}
"""

DRAIN = """
package main

import (
    "context"
    "errors"
    "fmt"
    "log"
    "os"
    "time"

    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/riverqueue/river"
    "github.com/riverqueue/river/riverdriver/riverpgxv5"
    "github.com/riverqueue/river/rivermigrate"
)

type ReportArgs struct {
    Name string        `json:"name"`
    Need time.Duration `json:"need"`
}

func (ReportArgs) Kind() string { return "report" }

type ReportWorker struct {
    river.WorkerDefaults[ReportArgs]
    begun chan string
}

func (w *ReportWorker) Work(ctx context.Context, job *river.Job[ReportArgs]) error {
    w.begun <- job.Args.Name
    select {
    case <-time.After(job.Args.Need):
        fmt.Println("  ", job.Args.Name, "finished")
        return nil
    case <-ctx.Done():
        fmt.Println("  ", job.Args.Name, "was told to stop")
        return errors.New("stopped before the end")
    }
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    m, err := rivermigrate.New(riverpgxv5.New(pool), nil)
    if err != nil {
        log.Fatal(err)
    }
    if _, err := m.Migrate(ctx, rivermigrate.DirectionUp, nil); err != nil {
        log.Fatal(err)
    }
    w := &ReportWorker{begun: make(chan string, 9)}
    workers := river.NewWorkers()
    river.AddWorker(workers, w)
    client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
        Queues:          map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 2}},
        Workers:         workers,
        SoftStopTimeout: time.Second,
        Logger:          quiet,
    })
    if err != nil {
        log.Fatal(err)
    }
    for _, a := range []ReportArgs{{"short", 400 * time.Millisecond}, {"long", time.Minute}, {"waiting", 100 * time.Millisecond}} {
        client.Insert(ctx, a, nil)
    }
    if err := client.Start(ctx); err != nil {
        log.Fatal(err)
    }
    <-w.begun
    <-w.begun // two workers are busy, the third job waits in the table

    fmt.Println("the deploy begins, Stop is called")
    start := time.Now()
    err = client.Stop(ctx)
    fmt.Printf("Stop returned after about %.1f s, error: %v\\n", time.Since(start).Seconds(), err)

    rows, err := pool.Query(ctx, "SELECT args->>'name', state::text FROM river_job ORDER BY id")
    if err != nil {
        log.Fatal(err)
    }
    defer rows.Close()
    for rows.Next() {
        var name, state string
        rows.Scan(&name, &state)
        fmt.Printf("%-8s %s\\n", name, state)
    }
}
"""

OPTS = """
package main

import (
    "context"
    "fmt"
    "log"
    "os"
    "time"

    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/riverqueue/river"
    "github.com/riverqueue/river/riverdriver/riverpgxv5"
    "github.com/riverqueue/river/rivermigrate"
)

type StatementArgs struct {
    Owner string `json:"owner"`
}

func (StatementArgs) Kind() string { return "statement" }

// InsertOpts are the settings of every statement job, wherever it is inserted.
func (StatementArgs) InsertOpts() river.InsertOpts {
    return river.InsertOpts{
        Queue:      "slow",
        UniqueOpts: river.UniqueOpts{ByArgs: true, ByPeriod: 24 * time.Hour},
    }
}

type ReceiptArgs struct {
    TransferID int64 `json:"transfer_id"`
}

func (ReceiptArgs) Kind() string { return "receipt" }

type StatementWorker struct{ river.WorkerDefaults[StatementArgs] }

func (*StatementWorker) Work(ctx context.Context, job *river.Job[StatementArgs]) error {
    time.Sleep(300 * time.Millisecond) // a statement is slow work
    return nil
}

type ReceiptWorker struct{ river.WorkerDefaults[ReceiptArgs] }

func (*ReceiptWorker) Work(ctx context.Context, job *river.Job[ReceiptArgs]) error { return nil }

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    m, err := rivermigrate.New(riverpgxv5.New(pool), nil)
    if err != nil {
        log.Fatal(err)
    }
    if _, err := m.Migrate(ctx, rivermigrate.DirectionUp, nil); err != nil {
        log.Fatal(err)
    }
    workers := river.NewWorkers()
    river.AddWorker(workers, &StatementWorker{})
    river.AddWorker(workers, &ReceiptWorker{})
    client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
        Queues: map[string]river.QueueConfig{
            river.QueueDefault: {MaxWorkers: 5}, // quick mails
            "slow":             {MaxWorkers: 1}, // statements never take more than one worker
        },
        Workers: workers,
    })
    if err != nil {
        log.Fatal(err)
    }
    for _, owner := range []string{"asha", "asha", "ravi", "mina"} {
        res, err := client.Insert(ctx, StatementArgs{Owner: owner}, nil)
        if err != nil {
            log.Fatal(err)
        }
        fmt.Printf("statement for %s: skipped as a duplicate: %t\\n", owner, res.UniqueSkippedAsDuplicate)
    }
    client.Insert(ctx, ReceiptArgs{TransferID: 1}, nil) // inserted last

    done, cancel := client.Subscribe(river.EventKindJobCompleted)
    defer cancel()
    if err := client.Start(ctx); err != nil {
        log.Fatal(err)
    }
    for range 4 {
        e := <-done
        fmt.Println("done:", e.Job.Kind, "from queue", e.Job.Queue)
    }
    client.Stop(ctx)
}
"""

KEYTEST = """
package main

import (
    "context"
    "os"
    "sync"
    "testing"

    "example.com/bank/db"
    "github.com/jackc/pgx/v5/pgxpool"
)

func TestTenRequestsWithOneKey(t *testing.T) {
    url := os.Getenv("DATABASE_URL")
    if url == "" {
        t.Skip("DATABASE_URL is not set")
    }
    ctx := t.Context()
    pool, err := pgxpool.New(ctx, url)
    if err != nil {
        t.Fatal(err)
    }
    t.Cleanup(pool.Close)
    if err := migrate(ctx, pool); err != nil {
        t.Fatal(err)
    }
    q := db.New(pool)
    jobs, err := newJobs(ctx, pool, &ReceiptWorker{q: q, send: logMail}) // not started, so the jobs stay in the table
    if err != nil {
        t.Fatal(err)
    }
    s := &Server{pool: pool, q: q, jobs: jobs}
    a, err := q.CreateAccount(ctx, db.CreateAccountParams{Owner: "asha", Balance: 100})
    if err != nil {
        t.Fatal(err)
    }
    b, err := q.CreateAccount(ctx, db.CreateAccountParams{Owner: "ravi", Balance: 0})
    if err != nil {
        t.Fatal(err)
    }

    var wg sync.WaitGroup
    var mu sync.Mutex
    first, repeats := 0, 0
    for range 10 {
        wg.Go(func() {
            _, replay, err := s.Transfer(ctx, "key-1", a.ID, b.ID, 30)
            mu.Lock()
            defer mu.Unlock()
            switch {
            case err != nil:
                t.Error(err)
            case replay:
                repeats++
            default:
                first++
            }
        })
    }
    wg.Wait()

    got, _ := q.GetAccount(ctx, a.ID)
    n := count(ctx, pool)
    t.Logf("really moved: %d, repeated answers: %d, asha has %d, jobs in the table: %d", first, repeats, got.Balance, n)
    if first != 1 || repeats != 9 || got.Balance != 70 || n != 1 {
        t.Fatal("want 1 transfer, 9 repeats, 70 left and 1 job")
    }
}

func count(ctx context.Context, pool *pgxpool.Pool) (n int) {
    pool.QueryRow(ctx, "SELECT count(*) FROM river_job").Scan(&n)
    return n
}
"""

B30 = '{"from":1,"to":2,"amount":30}'
KEY1 = {'Idempotency-Key': '8f14e45f'}
BANK_CALLS = [
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner":"asha","balance":100}'},
    {'m': 'POST', 'path': '/accounts', 'body': '{"owner":"ravi","balance":50}'},
    {'m': 'POST', 'path': '/transfers', 'h': KEY1, 'body': B30, 'note': 'A new key, so the money moves.'},
    {'m': 'POST', 'path': '/transfers', 'h': KEY1, 'body': B30, 'show': ['Idempotent-Replayed'], 'note': 'The same key and the same content: the old answer.'},
    {'m': 'POST', 'path': '/transfers', 'h': KEY1, 'body': '{"from":1,"to":2,"amount":99}', 'note': 'The same key with another amount is a mistake of the client.'},
    {'m': 'POST', 'path': '/transfers', 'body': B30, 'note': 'Without a key nothing happens.'},
    {'m': 'POST', 'path': '/transfers', 'h': {'Idempotency-Key': 'c9f0f895'}, 'body': '{"from":1,"to":2,"amount":500}', 'note': 'The rollback also frees this key.'},
    {'sleep': 1.5},
    {'path': '/accounts', 'note': '30 moved once.'}]

K.lesson('why', 'Work that the guest should not wait for', fill('''
<p>You bring a coat to the cleaner. The woman at the counter writes a slip, tears it in two, gives you one half and pins the other half to the coat. This takes one minute. The cleaning takes a day, and nobody expects you to stand at the counter for a day. You leave, the coat hangs in a row with others, and in the back room somebody takes one coat after the other. If a machine breaks, the coat waits a little longer. You do not even hear about it.</p>
<p>A web service has a counter and a back room as well. The counter is the handler. It should do the part that the guest needs now, and hand over the rest on a slip. The slip is called a <b>job</b>, the row of coats is a <b>queue</b>, and the person in the back room is a <b>worker</b>, which in Go is a goroutine that takes jobs in a loop. The picture is wrong in one respect. A coat exists only once, so it cannot be cleaned twice by mistake. A job is a piece of data, and it can very well be done twice. Lesson 6 is about that.</p>
<h3>What a slow handler costs</h3>
<p>Think of the bank from the data chapter. After each transfer it should send a mail with the receipt. Suppose the transfer takes 5 ms in the database and the mail service answers after 300 ms. If the handler does both, the guest waits 305 ms, and almost all of this is the mail. A server that can handle 100 requests at the same moment manages 100 divided by 0.305, which is about 330 transfers in a second. Without the mail the same places would be enough for 20,000.</p>
<p>The bigger trouble is not the speed. On some afternoon the mail service is down. Now every transfer waits for it, runs into a time limit and gives the guest an error, although his money has moved. A small helper has stopped the whole bank. The rule that follows is simple. The answer to the guest may depend only on things that the answer is about.</p>
<h3>The tempting two letters</h3>
<p>Go makes it very easy to push work aside. You write <code>go</code> in front of the call, and the handler returns at once. The program below does it for five orders. Each receipt needs 300 ms more than the one before, so that you can see the order. After 0.75 seconds somebody stops the program, just like a deploy does several times a day.</p>
[[lost]]
<p>All five guests read 201 Created. The receipts of order 1 and order 2 went out, after 300 and 600 ms. Receipt 3 was due at 900 ms, and at this time the program no longer existed. Three receipts are missing, and look at what is not there either: no error, no line in a log, no row in a table. The only place that knew about these receipts was the memory of the process. With the process the knowledge disappeared.</p>
<p>A goroutine has other weak points as a back room. If the mail service answers with an error, nobody tries again. If a thousand orders arrive in one minute, a thousand goroutines call the mail service at the same time, and it may shut the door on you. And a panic in a goroutine ends the whole server, because the recovery middleware of Gin only guards the goroutine of the request.</p>
<h3>What a real back room needs</h3>
<p>So we can write down what we are looking for, and each point answers one of the troubles above.</p>
<ul><li>A job must survive the end of the program. It has to be stored outside of the memory before the guest gets his answer.</li><li>A failed job must be tried again, later and not forever.</li><li>The number of workers must be limited, whatever the number of guests.</li><li>Somebody must be able to look: how many jobs wait, how old the oldest is, which ones failed.</li></ul>
<p>For the storage you could use a separate system such as Redis, RabbitMQ or Kafka. Our service has a PostgreSQL already, with backups and with transactions, and PostgreSQL can play the queue too. That turns out to be more than a way to save one server. In the next lesson you will see that a queue inside the same database solves a problem which two separate systems cannot solve.</p>
[[table]]
<h3>When go is good enough</h3>
<p>Not every task needs a slip. If you count page views and lose ten of them in a deploy, nobody is hurt. For such work a goroutine is fine, as long as you limit how many run and catch panics inside. The question to ask is what happens when this work silently does not take place. If the answer is that a person will miss something, the work belongs into a queue.</p>
<p>A second common belief is that a queue makes things faster. The mail still needs its 300 ms. Only the waiting moved from the guest to the back room. If jobs arrive faster than the workers can finish them, day after day, the row of coats grows without end. A queue helps with a rush at noon. It does not help when the workers are too few all day long.</p>
<p>The next story shows how a row of waiting jobs can bring down a well known company.</p>
[[story]]
<p>To keep in mind: answer the guest with what he needs now, write everything else down in a safe place before you answer, and let workers do it. The memory of a process is not a safe place.</p>
[[setup]]
[[see]]
''',
 lost=svcmod('lost', {'go.mod': gomod('lost'), 'main.go': LOST}, cmds=['go build -o shop . && timeout -s TERM 0.75 ./shop || echo "(the program was stopped after 0.75 s)"'], only=['main.go'],
    notes={'main.go': {'go sendReceipt(order)': 'The handler goes on at once. Nobody holds the end of this goroutine.',
                       'time.Sleep(time.Hour)': 'Stands for the server that waits for requests.'}}, title='lost: receipts in goroutines, and a deploy'),
 table=table(['Place for the job', 'Survives a restart', 'Good for'], [
    ['A goroutine', 'No', 'Work that may get lost, such as counting views'],
    ['A table in your own database', 'Yes', 'Most services, up to thousands of jobs in a second'],
    ['Redis with a library', 'Yes, if Redis saves to disk', 'Very many tiny jobs, when Redis is there anyway'],
    ['A broker such as RabbitMQ or Kafka', 'Yes', 'Many services that listen to the same messages']]),
 story=story('When the queue had no room to empty itself', 'December 2017, Slack Engineering', '<p>Slack wrote that about a year earlier it had a significant outage because of its job queue. The database had become slow, so the jobs took longer, and more and more of them piled up in Redis, until Redis reached its memory limit. Now no new job could be added. The bitter part came next. Taking a job out needed a little free memory in Redis too. So the queue stayed locked even after the database was well again, and people had to repair it by hand.</p><p>At that time the system handled more than 1.4 billion jobs on its busiest days. The lesson fits small systems as well: watch the length of the queue, and know what happens when it is full.</p>', 'https://slack.engineering/scaling-slacks-job-queue/'),
 setup=setup('what you need for this chapter', [
    ('Windows', 'Go 1.27 and the PostgreSQL from the data chapter. In PowerShell set the address with <code>$env:DATABASE_URL="postgres://postgres:yourpassword@localhost:5432/bank?sslmode=disable"</code>.'),
    ('macOS', 'The same. <code>brew services start postgresql@16</code>, then <code>export DATABASE_URL="postgres://localhost:5432/bank?sslmode=disable"</code>.'),
    ('Linux', 'The same. <code>sudo systemctl start postgresql</code>, then <code>export DATABASE_URL=...</code> as on macOS.'),
    ('River', '<code>go get github.com/riverqueue/river@v0.51.3 github.com/riverqueue/river/riverdriver/riverpgxv5@v0.51.3</code>. River is a library, so there is no server to install.'),
    ('sqlc', 'The bank of the last lessons needs the sqlc program from the data chapter. Run <code>sqlc generate</code> before <code>go run .</code>')]),
 see=see('golang', 'go-svc-data', 'The data layer', 'The bank, its transactions and its migrations. This chapter builds on it.') + '<p>The general theory of queues and of delivery is told in the System Design course, in the chapters about message queues and about delivery guarantees. You can read them later. Everything needed here is explained here.</p>'),
 kw=['background jobs', 'worker', 'queue', 'goroutine lost', 'deploy', 'job queue', 'Redis', 'River install'])

K.lesson('outbox', 'The outbox: one commit for the fact and the message', fill('''
<p>An old rule in a law office says that no letter leaves the house directly. The clerk who closes a case puts two things into the same folder, the signed decision and the finished letter, and then the folder goes into the cabinet. Twice a day the messenger opens the cabinet, takes the letters that are not stamped yet, brings them to the post and stamps the copies. If the clerk faints before the folder is in the cabinet, there is neither a decision nor a letter. If the messenger is ill, the letters wait. No case is ever closed without its letter.</p>
<p>The cabinet is your database, putting the folder into it is the <b>commit</b>, and the tray with the letters is a table named <b>outbox</b>. The messenger is a worker, often called a <b>relay</b>. The comparison is weak where the messenger is concerned. A human remembers that he was at the post already, even if he forgot the stamp. A program that crashes remembers nothing.</p>
<h3>Two steps, and a gap between them</h3>
<p>A transfer now has two effects. A row must appear in our database, and a message must reach a mail service that belongs to somebody else. One transaction covers one database. It cannot include a foreign server. So there are two steps, and one of them comes first. This is known as the <b>dual write</b> problem.</p>
<p>Whichever order you choose, there is a gap in the middle, perhaps one millisecond wide. The machine can lose power in this gap, the process can be killed, or the network can break. A millisecond sounds like nothing. With 100,000 transfers a day the gaps add up to 100 seconds a day, and deploys do not look at the clock. Try both orders in the animation, then the outbox with the same crash.</p>
[[viz]]
<p>With the mail first, Ravi read about money that never came. With the commit first, the money came and nobody told him. The outbox was calm in both cases, because there was only one step that counted. The two rows became visible together. After that moment a crash could delay the mail and no longer lose it. In the last tip you also saw the price: the mail went out and the machine died before the row was marked, so it went out again.</p>
<h3>The same three ways in Go</h3>
<p>The program plays all three ways, each once without and once with a crash. The crash is played by a <code>return</code> between the steps, which has the same effect, since nothing after it runs. After each round the relay starts, as it would after a restart, and then we count.</p>
[[dual]]
<p>Read the column with the mails next to the one with the transfers. They should always be equal. In the rows without a crash all three ways are right, and this is why a test on your laptop will never complain. The two rows marked WRONG are the gap. For the mail first it is 0 transfers and 1 mail, for the commit first 1 transfer and 0 mails. The outbox shows 0 and 0 after its crash. That is a correct result. The guest got an error, nothing happened, and he can try again.</p>
<p>Look at <code>withOutbox</code> once more. There is nothing clever in it. It is the ordinary transaction from the data chapter with one more insert. The whole trick is that the message became a row, and rows are something that a transaction can protect.</p>
<h3>What to write into the message</h3>
<p>Our toy stores a finished text. In real life store a small set of facts, such as the kind of the message and the number of the transfer. The worker reads the rest fresh when it runs. This keeps private data out of a second table. It has one catch that you should decide on purpose. If somebody changes his address between the transfer and the mail, a fresh read finds the new address. For a mail that is good. For a message such as <i>the price was 30</i> it would be wrong, so there the value itself belongs into the message.</p>
<h3>How the relay finds its work</h3>
<p>The simplest relay asks the table once a second. This is called <b>polling</b>. It is boring and it cannot miss anything. PostgreSQL can also ring a bell. With <code>NOTIFY</code> in the transaction and <code>LISTEN</code> in the worker, the worker wakes up a moment after the commit. The bell does not store anything, though. If the worker is just restarting, it does not hear it. So good relays do both, they listen to the bell and still look into the table now and then.</p>
<p>A partial index keeps the search quick when the table is large, <code>CREATE INDEX ON outbox (id) WHERE sent_at IS NULL</code>. It contains only the rows that still wait. And sent rows must be deleted at some time, for example after a week, otherwise the outbox becomes the largest table of your database.</p>
<h3>The price, and a wrong hope</h3>
<p>You pay with one more insert in each transaction and with a delay of some milliseconds. In return the message is bound to the fact. If a lost message does not matter, leave the outbox out.</p>
<p>Many people hope that somewhere there is a setting for exactly once. They search for it in the queue product. But the gap between sending and marking exists in every system that talks to somebody else. You can only choose on which side you want to fall. If you mark first and send afterwards, a message may get lost, and this is called <b>at most once</b>. If you send first and mark afterwards, a message may come twice, <b>at least once</b>. The outbox chooses the second. Lesson 6 makes the second copy harmless.</p>
<p>To keep in mind: when a change in your database must be told to somebody, write the message into the same transaction, and let a worker deliver it later. The message can come twice, and it cannot vanish.</p>
''', viz=viz('gsvout'),
 dual=svcmod('dual', {'go.mod': gomod('dual', PGX), 'main.go': DUAL}, pg=True, only=['main.go'],
    notes={'main.go': {'return errCrash // no commit any more': 'BeginFunc sees the error and rolls back. The mail is already on its way.',
                       'return errCrash // nobody remembers': 'The transfer is final. The next line would have been the mail.',
                       'INSERT INTO outbox (body) VALUES': 'The message is a row, in the same transaction as the transfer.',
                       'WHERE sent_at IS NULL ORDER BY id': 'Everything that is not stamped yet.',
                       'UPDATE outbox SET sent_at': 'The stamp. A crash just before this line sends the message again.'}}, title='dual: three ways, with and without a crash')),
 kw=['outbox', 'dual write', 'relay', 'at least once', 'at most once', 'exactly once', 'NOTIFY', 'LISTEN', 'polling', 'partial index'])

K.lesson('skip', 'Many workers, and no message taken twice', fill('''
<p>In the kitchen of a busy canteen the orders hang on a rail. Three cooks work there. The easy rule would be that each cook makes the oldest order. But all three look up at the same second, see the same slip, and three plates of the same soup arrive at one table. A better rule has two halves. Take the slip off the rail and put it in front of you, so that nobody else can take it. And if a slip is in somebody's hand, do not wait for him, take the next one.</p>
<p>Each cook is a worker, the rail is the outbox table, and holding a slip means to hold a <b>row lock</b>. You know row locks from the data chapter, where two transfers changed the same account. The difference to the canteen is what happens when a cook drops dead. In the kitchen his slip lies on the floor. In PostgreSQL the lock belongs to his connection, and when the connection ends, the slip is back on the rail by itself.</p>
<h3>Why more than one worker</h3>
<p>Our relay from the last lesson sent one message after the other. If a mail takes 50 ms, it manages 20 in a second. When 60 transfers arrive in a second, 40 more are waiting after each second. So we need several workers, perhaps on several machines, because the service runs in several copies anyway. All of them look into the same table.</p>
<p>The animation shows three rules. Begin with no lock, then <code>FOR UPDATE</code>, then the full rule.</p>
[[viz]]
<p>Without a lock the workers were busy and useless at the same time, since all of them had the same message. With <code>FOR UPDATE</code> the result was right, but two of three workers stood still. Only the last rule was right and quick. Notice that the workers never talked to each other. The lock in the table was all the agreement they needed.</p>
<h3>The words at the end of the query</h3>
<p>A plain <code>SELECT</code> takes no row lock. With <code>FOR UPDATE</code> at its end the query says: I am going to change these rows, so hold them for me until my transaction ends. A second transaction that wants the same row waits. This is right for a bank account, where the second one really needs this one row.</p>
<p>A worker is different. He does not need this message, any message will do. <code>SKIP LOCKED</code> tells PostgreSQL to act as if locked rows were not there. The query below runs in three versions with three workers and twelve messages. Sending is played by a sleep of 50 ms.</p>
[[queue]]
<p>Take the times first. Twelve messages of 50 ms are 600 ms of work. With three workers side by side that is 200 ms, and the last version reaches it, about 0.2 seconds. The version with <code>FOR UPDATE</code> also had three workers and needed 0.6 seconds, exactly as long as one worker alone. You could start fifty workers there, and nothing would change.</p>
<p>The version without a lock is the worst of all. It took just as long, and in our run all 12 messages were sent more than once. A colleague who sees that the queue is slow may add workers, and then every customer gets even more copies of the same mail.</p>
<h3>A worker dies in the middle</h3>
<p>The last three lines of the output show the scene that makes this design so pleasant. Worker A takes message 1 and has not finished. Worker B asks and gets message 2, because message 1 is locked. Then the connection of A ends without a commit. Nobody had to notice this and nobody had to clean up. PostgreSQL rolled the transaction back, the lock was gone, and worker C received message 1.</p>
<p>Under the surface a row lock is a small mark inside the row itself, with the number of the transaction that holds it. Whoever meets the mark checks if this transaction is still running. If it is not, the mark means nothing any more. So there is no list of locks that could be left over after a crash.</p>
<h3>The price of holding a lock while you work</h3>
<p>Our little queue has a flaw that you should find by yourself if you remember the data chapter. There we said that nobody should wait for a slow service inside an open transaction. Here the worker does exactly this, it keeps the transaction open while the mail service answers. For 50 ms and three workers this is acceptable. For a video that takes ten minutes it is not. Each worker occupies a connection all the time, and the database cannot clean up old row versions as long as the transaction is open.</p>
<p>Large queues therefore take the slip in a short transaction. They lock the row, write <i>running</i> into it, commit, and work without any lock. After the work a second short transaction writes <i>completed</i>. Now the connection is free in between. The price moves to another place. If the worker dies, the row says running forever, and somebody has to notice that. So such a queue needs a helper that looks for jobs which have been running for too long. River from the next lesson works like this, and now you know why.</p>
[[table]]
<h3>The order is no longer fixed</h3>
<p>With several workers message 2 can be finished before message 1. For receipts this is harmless. For the messages <i>account opened</i> and <i>account closed</i> it is not. If the order matters, let one single worker do all messages of the same account, or put a number into each message, so that the receiver can ignore an old one.</p>
<p>It is a common belief that a database is the wrong tool for a queue. Twenty years ago this was good advice, because <code>FOR UPDATE</code> was all we had, and you have just seen how it behaves. <code>SKIP LOCKED</code> came with PostgreSQL 9.5 and was made for this use.</p>
<p>To keep in mind: <code>SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1</code> gives each worker its own row without waiting. When a worker dies, the lock dies with it.</p>
''', viz=viz('gsvskip'),
 queue=svcmod('queue', {'go.mod': gomod('queue', PGX), 'main.go': QUEUE}, pg=True, only=['main.go'],
    notes={'main.go': {'LIMIT 1 "+lock': 'The three versions differ only in these last words.',
                       'errors.Is(err, pgx.ErrNoRows)': 'Nothing is left that this worker could take.',
                       'for range 3': 'Three workers. They could just as well stand on three machines.',
                       'conn.Close(ctx) // the process': 'No commit and no rollback. The connection simply ends.'}}, title='queue: three workers and twelve messages'),
 table=table(['', 'Lock held while working', 'State written, then work'], [
    ['Connection during the work', 'Occupied', 'Free'],
    ['A worker dies', 'The row is free at once', 'The row says running until a helper finds it'],
    ['Good for', 'Jobs of milliseconds, a table of your own', 'Jobs of any length'],
    ['Example', 'The program above', 'River']])),
 kw=['SKIP LOCKED', 'FOR UPDATE', 'row lock', 'worker pool', 'competing consumers', 'ordering', 'PostgreSQL queue'])

K.lesson('river', 'River: the same idea as a finished library', fill('''
<p>You can build a shelf from boards, and after the last lesson you could. For one row of books that is fine. When the whole library needs shelves, with ladders, labels and a rule about how much each board may carry, you buy a system, and you choose it well because you have built one yourself. You know what to look for.</p>
<p>Our own queue lacks many things. It has no second try, no pause between tries, no jobs for tomorrow, no time limit and no list of failed jobs. <b>River</b> is a Go library that has them. It stores its jobs in your PostgreSQL and is made for pgx. The comparison with a shelf ends at one point. A bought shelf hides nothing from you, while a library can do surprising things under the surface, so this lesson also looks into the table behind it.</p>
<h3>Three pieces of a job</h3>
<p>A job in River has three parts. The first is a struct with the facts that the worker needs, the <b>arguments</b>. It is stored as JSON. The second is a method <code>Kind</code>, which gives the job a fixed name. The third is a <b>worker</b>, a type with a method <code>Work</code>. A <b>client</b> connects everything. The same client inserts jobs and runs the workers.</p>
<p>The name from <code>Kind</code> is stored in the table, not the name of your Go type. So you may rename the struct as often as you like. If you change the text in <code>Kind</code>, the jobs that already wait carry the old name, and no worker feels responsible for them.</p>
<h3>The first program</h3>
<p>The program creates the tables of River, then pays three times. Each payment is one transaction with two inserts, the transfer and the job. The second payment is over a limit and returns an error after the job was inserted. Try to say in advance how many jobs will be in the table.</p>
[[river]]
<p>There are two jobs, number 1 and number 3. The second payment was rolled back, and its job went with it. This is the outbox from lesson 2. The table <code>river_job</code> is the outbox, and <code>InsertTx</code> writes into it with your transaction. The number 2 is missing in the list. Numbers from an identity column are handed out once and never go back, even after a rollback, so a gap is normal.</p>
<p>Before the client started, both jobs said <code>available</code>. No worker existed at that time, and still nothing was lost. That is the difference to the goroutines from lesson 1. Then <code>client.Start</code> began to fetch. The worker ran for transfer 1 and transfer 3, and at the end both say <code>completed</code>.</p>
<h3>A deliberate choice: Insert or InsertTx</h3>
<p>The client has a method <code>Insert</code> too. It uses the pool, which means its own connection and its own small transaction. If you write <code>Insert</code> inside a transaction by mistake, two things can go wrong. The job stays although the transfer is rolled back. Or the worker is so quick that it starts before your commit, looks for the transfer and does not find it. This second mistake is nasty, because it happens only now and then. As a rule, use <code>InsertTx</code> whenever the job belongs to a change in the database. Use <code>Insert</code> when there is no such change.</p>
<h3>What happens inside</h3>
<p>River takes jobs with the query from the last lesson. In its source you find <code>FOR UPDATE SKIP LOCKED</code>, and in the same statement the state becomes <code>running</code> and the number of tries goes up by one. Then the lock is gone and your worker runs without an open transaction.</p>
<p>When a job is inserted, River rings the bell with <code>NOTIFY</code>, so a waiting client usually starts within milliseconds. As a safety net it also looks into the table once a second. Finished jobs stay for 24 hours, so that you can look at them, and are then deleted. Failed ones that were given up stay for seven days.</p>
<p>Some duties must be done by one program only, such as deleting old jobs or starting the daily ones. If your service runs in five copies, the five clients choose a leader through a row in the database. When the leader leaves, another one takes over. You do not have to set this up.</p>
[[config]]
<h3>How many workers</h3>
<p><code>MaxWorkers</code> is the number of jobs that this process does at the same moment. For jobs that mostly wait for a network, such as mails, 50 or 100 is fine. For jobs that calculate, such as resizing pictures, more workers than processor cores only fight for the cores.</p>
<p>A small calculation tells you the need. If 20 jobs arrive in a second and each takes 0.3 seconds, then 20 × 0.3 = 6 workers are busy all the time. Plan for more, since the arrivals come in waves. And remember the pool. Workers that use the database borrow from the same connections as your handlers. If 100 workers share a pool of 15 with the web requests, the guests wait. Give the workers a pool of their own when that begins to hurt.</p>
<h3>When River is the wrong tool</h3>
<p>River is for Go and mainly for PostgreSQL. If a service in another language must do the work, a broker that both can speak to is the better bridge. If you need hundreds of thousands of tiny jobs in a second, each of them costs several writes in your main database, and a system made for streams will be cheaper. And before you start with a library, ask whether a small outbox table with one worker is all you need. For a single kind of message it often is.</p>
<p>People sometimes think that such a client must run as a separate program. It can, and for heavy work this is wise, because then the workers cannot take the processor away from the web requests. You start the same binary with another setting. For our bank one process does both, which is the easiest start.</p>
<p>To keep in mind: arguments, a kind and a worker make a job. <code>InsertTx</code> puts it into your transaction. The row in <code>river_job</code> is the truth, and you can always read it with SQL.</p>
''',
 river=svcmod('river', {'go.mod': gomod('river', *JOBMOD), 'main.go': RIVER1}, pg=True, only=['main.go'],
    notes={'main.go': {'type ReceiptArgs struct': 'Only the number. The worker can read the rest from the database.',
                       'return "receipt" }': 'The name in the table. Never change it while jobs wait.',
                       'river.WorkerDefaults[ReceiptArgs]': 'Gives you standard answers for the time limit and the pauses. Only Work is left to write.',
                       'rivermigrate.New': 'River has its own numbered migrations, like goose for your tables.',
                       '{MaxWorkers: 1}': 'One job at a time here, so that the output has a fixed order.',
                       'client.InsertTx(ctx, tx,': 'The job is part of your transaction.',
                       'return fmt.Errorf("%d is over': 'The job was inserted already. The rollback removes it.',
                       'client.Subscribe': 'A channel with news about finished jobs, used here to wait for two of them.'}},
    title='river: two inserts, one commit'),
 config=table(['Setting', 'Without it River takes', 'Think about it when'], [
    ['<code>Queues</code> with <code>MaxWorkers</code>', 'nothing, the client only inserts', 'always'],
    ['<code>MaxAttempts</code>', '25', 'a late job is useless, such as a login code'],
    ['<code>JobTimeout</code>', '1 minute', 'a job is a long calculation'],
    ['<code>RescueStuckJobsAfter</code>', '1 hour', 'a dead worker must be noticed sooner'],
    ['<code>SoftStopTimeout</code>', 'no limit', 'always, see lesson 7'],
    ['<code>Logger</code>', 'warnings on standard output', 'your service logs with slog']])),
 kw=['River', 'riverqueue', 'JobArgs', 'Kind', 'Worker', 'InsertTx', 'river_job', 'rivermigrate', 'MaxWorkers', 'leader', 'Subscribe'])

K.lesson('retry', 'Failing well: pauses, limits and giving up', fill('''
<p>The postman has a parcel for you and nobody opens. A bad postman would ring every second for an hour. The next bad one would throw the parcel away after the first ring. A sensible one comes back tomorrow, then in three days, and at last he leaves the parcel at the post office with a note. And if the house was torn down last year, he does not come back at all, he writes <i>address unknown</i> on it right away.</p>
<p>Your worker is the postman, each visit is a <b>try</b>, and the parcel at the post office is a job in the state <code>discarded</code>. It is not deleted. It waits for a person. The comparison holds very well in one more point: a postman who comes back does not know whether you got the first note. The worker does not know this either, and we return to it in the next lesson.</p>
<h3>Why the pause must grow</h3>
<p>Suppose the mail service is overloaded and answers <i>busy</i> to everybody. A thousand jobs fail. If each of them tries again after one second, the service gets the same thousand requests again, and new ones on top. It stays on the floor because everybody keeps kicking. If the pause grows after each failure, the crowd becomes thinner and the service can stand up. This growing pause is called <b>backoff</b>.</p>
<p>River waits n × n × n × n seconds after failure number n. It also adds or removes up to ten percent by chance, which is called <b>jitter</b>. Without it a thousand jobs that failed together would also come back together. The program prints the pauses without the jitter.</p>
[[backoff]]
<p>The first pause is one second. A short hiccup costs almost nothing. After five failures about 16 minutes have passed, after ten failures seven hours. With the standard 25 tries the job lives for more than 20 days. This surprises many people. For a receipt this is generous. A login code that arrives after three hours is worse than none, so such a job should have perhaps 4 tries.</p>
[[viz]]
<p>In the first run the mail service was broken for 60 seconds, and the fourth try after 98 seconds worked. In the second one the trouble lasted 15 minutes. Five tries end after about 6 minutes, so the job was given up although the service would have come back. The third run cancelled after a single try, because an address that does not exist will not exist tomorrow either.</p>
<h3>Four ways to end a try</h3>
<p>All this is steered by what <code>Work</code> returns. A nil means done. An error means try again later. The special error <code>river.JobCancel</code> means stop for good. And <code>river.JobSnooze</code> means that nothing went wrong, but it is too early, for example because a report is not ready yet. A snooze does not count as a failed try.</p>
<p>The next program sends five mails, and each has another fate. The limit is three tries. So that the page does not take minutes, the worker has its own <code>NextRetry</code> with short pauses.</p>
[[retry]]
<p>Mina needed one try. Asha was unlucky twice and her third try worked. The old error is still in the table, which is useful, because the job tells its own history. The address <i>nobody</i> was cancelled after one try. For Ravi the worker had a bug and panicked. Look at what did not happen: the program did not end. River catches a panic in a worker and treats it as an error, so one bad job cannot take down the others. After three tries it was discarded.</p>
<p>The job <i>slow</i> shows the time limit. Its call would have hung for an hour. The context ended after 300 ms, and the worker gave up with <code>context deadline exceeded</code>. This works only because the worker listens to <code>ctx.Done()</code>. Go cannot stop a goroutine from outside. A worker that ignores its context stays forever, keeps its place among the workers, and one day all places are taken. So give the <code>ctx</code> of the job to every query and to every HTTP call.</p>
<h3>Which errors deserve a second try</h3>
<p>Ask whether time alone could repair the problem. A timeout, a broken connection, the status 503 or 429: yes. A status 400, a missing address, a transfer that does not exist: no. Many workers return every error as it is, and then a wrong address is tried 25 times during 20 days. This does no visible harm at first. After a year half of your queue consists of hopeless jobs.</p>
[[errs]]
<h3>Somebody must look at the discarded ones</h3>
<p>A discarded job is a promise that you broke. River deletes it after seven days, so within this time a person should see it. Two numbers are worth an alarm. The first is the count of discarded jobs. The second is the age of the oldest job that is ready to run and still waits. The length of the queue alone says little, since a thousand quick jobs may be gone in ten seconds. An age of ten minutes says clearly that the workers do not keep up.</p>
[[sql]]
<p>When the bug is repaired, call <code>client.JobRetry(ctx, id)</code>. The job becomes available again with its old arguments, and this even works for discarded and cancelled ones.</p>
<p>A widespread belief says that more tries make a system safer. Tries help against short troubles of others. Against your own bugs they do nothing, and against a service that is overloaded they can be part of the problem. Few tries with growing pauses, a clear end and a person who looks are safer than a hundred tries.</p>
<p>To keep in mind: return an error when time can help, cancel when it cannot, listen to the context, and watch the age of the oldest waiting job.</p>
''', viz=viz('gsvretry'),
 backoff=gorun('backoff', fmt_go(BACKOFF), {}, title='backoff.go: how long 25 tries take'),
 retry=svcmod('retry', {'go.mod': gomod('retry', *JOBMOD), 'quiet.go': QUIET, 'main.go': RETRY}, pg=True, only=['main.go'],
    notes={'main.go': {') NextRetry(': 'Your own pauses for this kind of job: 200 ms, then 400 ms.',
                       ') Timeout(': 'Your own time limit for this kind of job.',
                       'river.JobCancel(': 'Do not try again, whatever the limit says.',
                       'panic("nil map': 'A bug. River catches it.',
                       'case <-ctx.Done():': 'The only way in which the time limit can reach your code.',
                       'e.Job.FinalizedAt != nil': 'The job is completed, cancelled or discarded.',
                       'MaxAttempts: 3': 'For all jobs of this client. A single job can have its own number.'}},
    title='retry: five mails with five fates'),
 errs=table(['The worker met', 'Return', 'Reason'], [
    ['A timeout, a 503, a broken connection', 'the error itself', 'Time can repair it'],
    ['A 429 with Retry-After: 60', '<code>river.JobSnooze(60 * time.Second)</code>', 'The service told you when to come back'],
    ['A 400, a wrong address', '<code>river.JobCancel(err)</code>', 'It will fail in the same way forever'],
    ['The row was deleted in the meantime', '<code>nil</code>', 'There is nothing left to do']]),
 sql='<p>Both numbers come from one query, and you can run it from any tool that speaks SQL.</p><pre class="go-src go-plain" data-no-try="1">SELECT count(*) FILTER (WHERE state = \'discarded\')                          AS discarded,\n       now() - min(scheduled_at) FILTER (WHERE state = \'available\') AS oldest_wait\nFROM river_job;</pre>'),
 kw=['retry', 'backoff', 'jitter', 'MaxAttempts', 'JobCancel', 'JobSnooze', 'NextRetry', 'Timeout', 'discarded', 'panic in a job', 'JobRetry', 'dead letter'])

K.lesson('key', 'Doing it twice without doing harm', fill('''
<p>You press the button of a lift, nothing seems to happen, and you press again. The lift comes once. Now you stand at a ticket machine, press <i>buy</i>, nothing seems to happen, and you press again. Perhaps you now own two tickets. The two buttons look alike, but the first one says <i>I want the lift to be here</i> and the second one says <i>one more ticket, please</i>.</p>
<p>An action that has the same result when it is done once or several times is called <b>idempotent</b>. The lift button is idempotent, the ticket button is not. In our bank, setting an address is like the lift, and moving 30 rupees is like the ticket. The comparison helps with one more thing. Nobody could make people press only once. So we must build buttons that forgive.</p>
<h3>The answer that got lost</h3>
<p>A phone sends a transfer of 30 rupees. The bank moves the money and answers. At this moment the train enters a tunnel, and the answer never arrives. The phone now knows nothing. Perhaps the request got lost on the way there, then it must send again. Perhaps only the answer got lost, then it must not. From the outside both look exactly the same. If it sends again, Asha may pay 60.</p>
<p>The server cannot decide this either. Two equal requests may be a mistake, or Asha may really want to send 30 twice. The only one who knows is the phone, when the person presses the button. So the phone makes up a random name for this one wish and sends the name along each time. This is the <b>idempotency key</b>. Same key, same wish. New key, new wish.</p>
<p>By custom it travels in a header named <code>Idempotency-Key</code>. The payment company Stripe, for example, accepts it for all POST requests, keeps the keys for at least 24 hours, and refuses a known key that comes with different content. We follow these rules in our bank, except that we keep the keys as long as the transfers.</p>
[[viz]]
<p>In the first run the second request found its key in the table and only got the old answer. In the second run both arrived together, and PostgreSQL let the second one wait until the first was finished. Without a key the money moved twice, and with a new key as well, because a new key means a new wish. In the last run the first transfer failed. Its key vanished with the rollback, so a later try is a real try.</p>
<h3>The key is a column with a UNIQUE rule</h3>
<p>The simple idea would be to look first whether the key exists, and to insert if not. You know from the data chapter why this breaks. Two requests can look at the same moment, both find nothing, and both go on. The rule must be in the database. One migration adds the column.</p>
[[mig]]
<p>The query that uses it is <code>INSERT ... ON CONFLICT (idem_key) DO NOTHING RETURNING *</code>. If the key is free, the row goes in and comes back. If the key is taken, nothing is inserted and no row comes back, and there is no error. If another open transaction has just inserted the same key, PostgreSQL waits to see how that one ends. So this single statement answers the question and claims the key in one step.</p>
<p>Here is the new <code>Transfer</code> of the bank. The order of its three parts matters. The key is claimed before any money moves.</p>
[[bank]]
<p>Follow the answers. The first transfer gets status 201 and the number 1. The second request is equal, has the same key and gets the same answer, once more with number 1. The header <code>Idempotent-Replayed</code> is only a friendly hint. The third request uses the key for another amount, and this is refused with 422. It would be wrong to answer it with the old transfer, since the client would believe that 99 had been moved. Without a key we answer 400, so that no client can forget it. The last transfer is larger than the balance.</p>
<p>At the end Asha has 70 and Ravi 80. Of five requests one moved money. In the log you find exactly one mail, <code>receipt-1</code>, for exactly one transfer.</p>
<h3>Ten at the same moment</h3>
<p>One request after the other proves little. The test below starts ten goroutines with the same key against a real PostgreSQL. This is the kind of test from the last chapter.</p>
[[onekey]]
<p>One really moved the money, nine got the repeated answer, and Asha has 70. The table holds one job. The nine others did not even come to the line that inserts a job.</p>
<h3>The other side: a job that runs twice</h3>
<p>The same thing happens at the back door. The worker sends the mail, the mail service accepts it, and then the connection breaks before the answer. For the worker this is an error, so River runs the job again. The next program plays this with and without a key.</p>
[[twice]]
<p>In both cases the job had two tries. Without a key two mails were delivered. With the key the mail service recognised the second one. The key is built from the job itself, <code>receipt-7</code>, so it is the same in every try. A random key made inside <code>Work</code> would be a new one each time and would protect nothing. This is the most frequent mistake with keys.</p>
<p>If the other side does not know keys, you have three choices. You can ask it first whether the thing exists already. You can accept a second mail now and then, which is often the honest answer. Or, if the work of the job is only a change in your own database, you do not need the other side at all. Do the change and the end of the job in one transaction with <code>river.JobCompleteTx</code>. Then both count or none.</p>
[[table]]
<h3>Details that hurt later</h3>
<p>A key belongs to a user. In our small bank nobody logs in. In a real one the rule must be <code>UNIQUE (user_id, idem_key)</code>, otherwise a stranger who sends the same key would read the transfer of somebody else. Keep the keys for longer than the longest time a client keeps trying. And do not store a failed try as an answer when a new try could succeed.</p>
<p>It is a common belief that this problem belongs to banks only. Every form that a nervous person sends twice has it, and so has every client library that repeats requests by itself.</p>
<p>To keep in mind: the one who has the wish makes the key, the database keeps it unique, and the work happens behind the claimed key. For jobs, build the key from the arguments.</p>
''', viz=viz('gsvkey'),
 mig=table(['File', 'What it adds'], [['<code>migrations/00003_idempotency.sql</code>', '<code>ALTER TABLE transfers ADD COLUMN idem_key text UNIQUE</code>. Old transfers keep an empty key, and a UNIQUE rule allows many empty ones.']]),
 bank=goserve('bank', bank_files(), BANK_CALLS, pg=True, setup=SQLC, env={'GIN_MODE': 'release'}, only=['transfer.go'],
    notes={'transfer.go': {'q.ClaimTransfer(': 'INSERT ... ON CONFLICT (idem_key) DO NOTHING RETURNING *. No row back means that the key is taken.',
                           'q.GetTransferByKey(': 'The first request has ended by now, so its row is visible.',
                           'return errKeyReused': 'The same key with other content is a mistake of the client.',
                           's.jobs.InsertTx(': 'The outbox: the receipt is part of the transfer.',
                           'return t, replay, err': 'After BeginFunc has committed. With an error everything is undone, the key too.'}},
    title='bank: a transfer with a key and a job'),
 onekey=svcmod('onekey', dict(bank_files(), **{'transfer_test.go': KEYTEST}), pg=True, pre=SQLC, cmds=['go test -race -v -count=1 -run TestTenRequests .'], only=['transfer_test.go'],
    notes={'transfer_test.go': {'not started, so the jobs stay': 'No worker runs in this test, so we can count the jobs.',
                                '"key-1", a.ID, b.ID, 30': 'All ten use the same key.'}}, title='onekey: ten equal requests at once'),
 twice=svcmod('twice', {'go.mod': gomod('twice', *JOBMOD), 'quiet.go': QUIET, 'main.go': TWICE}, pg=True, only=['main.go'],
    notes={'main.go': {'if key != "" && m.seen[key]': 'What a mail or payment service does with a known key.',
                       'fmt.Sprintf("receipt-%d"': 'Made from the arguments, so it is equal in every try.',
                       'connection reset by peer': 'The mail is out. Only the answer got lost.'}}, title='twice: one job, two tries'),
 table=table(['The job', 'How to make a second run harmless'], [
    ['Calls a service that knows keys', 'Send a key made from the arguments'],
    ['Changes only your own database', '<code>river.JobCompleteTx</code> in the same transaction'],
    ['Sets a value', 'Nothing to do, setting it twice is the same'],
    ['Adds to a value', 'Note the job in a table with a UNIQUE rule, in the same transaction']])),
 kw=['idempotency key', 'Idempotency-Key', 'idempotent', 'ON CONFLICT DO NOTHING', 'UNIQUE', 'retry safe', 'JobCompleteTx', 'Stripe', 'duplicate request'])

K.lesson('drain', 'Closing time: stop without dropping anything', fill('''
<p>A bakery closes at six. At half past five the door is still open, and two cakes are in the oven. The baker does not tear them out at six sharp. First he locks the door, so that nobody brings new orders. Then he waits for the cakes. If one of them needs three more hours, he takes it out, puts the dough into the fridge and leaves a note for tomorrow. He is home at seven and no order was lost.</p>
<p>Your program closes several times a day, because every deploy ends the old program and starts a new one. The locked door is the web server that accepts nothing new. The cakes are the running jobs, the fridge is the table <code>river_job</code>. Letting the running work end while no new work starts is called <b>draining</b>. The comparison has one gap. The baker decides when he goes home. A program gets a time limit from outside, and after it somebody switches the light off.</p>
<h3>The signal and the limit</h3>
<p>When a platform such as Kubernetes wants to stop a program, it sends the signal <b>SIGTERM</b>. This is a polite request that the program can hear. If the program is still there after a time, by default 30 seconds in Kubernetes, it sends <b>SIGKILL</b>. The program cannot hear that one. It simply stops to exist in the middle of a line.</p>
<p>So there is a budget of 30 seconds, and we divide it. In the animation job A and job B are running, and job C waits in the table. Try a job that is too long, and then a patience that is longer than the one of the platform.</p>
[[viz]]
<p>In the first run job A finished. Job B was told to stop after 10 seconds and went back to the table. Job C had never left it. In the last run we were more patient than the platform. The plug was pulled, and job B stayed in the table as <code>running</code>, although no program was running it any more. River finds such jobs, but by default only after an hour, because it cannot know whether the job is dead or merely long.</p>
<h3>Three ways to stop River</h3>
<p><code>client.Stop</code> fetches nothing new and waits for the running jobs. If a job takes an hour, it waits an hour. <code>client.StopAndCancel</code> cancels the context of all running jobs at once. Between the two lies the setting <code>SoftStopTimeout</code>. With it <code>Stop</code> waits politely for this time and then cancels what is left. This is the one to use.</p>
<p>The program has two workers and three jobs. One needs 400 ms, one needs a minute, the third waits. The patience is one second.</p>
[[drain]]
<p>The short job finished during the wait. After one second the long one was told to stop. It listened to its context and returned an error, so River put it back, and <code>Stop</code> returned without an error. At the end one job is completed and two are available. The next program will take both. Nothing depends on the program that has just ended.</p>
<p>A cancelled job has used up one of its tries, since it returned an error. Usually that is fine. If a job is long and deploys are frequent, it may never reach its end, because it starts from the beginning each time. Cut such work into small jobs. One job for a thousand customers becomes a thousand jobs for one customer each. Then each of them is short, a failure concerns one customer only, and you can see the progress in the table.</p>
<h3>The order in main</h3>
<p>Now we can read the end of the <code>main</code> function of our bank. The order of the lines is the order of the bakery.</p>
[[main]]
<p>First <code>serve</code> returns. It has stopped to accept requests and given the open ones up to five seconds. Only then the workers stop. If it were the other way round, a last request could still insert a job. That would not even be a disaster, since the job would wait in the table. But a handler that needs a stopped helper is a strange thing to debug. The pool is closed last, by the <code>defer</code> at the top, because both the handlers and the workers need it.</p>
<p>Add up the times: 5 seconds for the requests, 5 for the jobs, and a little for the rest. The worst case is far below 30. Check this sum whenever somebody changes one of the numbers.</p>
<h3>Slow and quick work side by side</h3>
<p>One more thing can block the back room, and it has nothing to do with stopping. Suppose 500 yearly statements arrive at once and each takes ten seconds. With ten workers all of them are busy for more than eight minutes. The receipt of a small transfer waits behind all of it, although it needs only a moment.</p>
<p>The cure is a second queue. River lets you give a kind of job its own queue with its own number of workers, for example ten for the quick jobs and two for the slow ones. The statements take longer then, and nobody minds. Inside one queue a job can have a priority from 1 to 4, where 1 goes first. Prefer separate queues, because with priorities a long job still occupies the worker once it has started.</p>
<p>Repeated work, such as a report each morning, is a list named <code>PeriodicJobs</code> in the settings. The leader inserts the job when the time has come, so five copies of your service do not send five reports. Its clock lives in the memory of the leader. After a restart it begins to count anew, so for a daily job use a schedule with a fixed hour and not an interval of 24 hours.</p>
[[table]]
<h3>The cost of being polite</h3>
<p>Draining makes each deploy some seconds longer, and it needs workers that listen. It cannot protect you from a power failure. For that you have everything else from this chapter: the row in the table, the second try and the key. A clean stop is a kindness to your numbers, and the safety comes from the table. A program that is safe only when it is stopped politely is not safe.</p>
<p>To keep in mind: close the door, let the work end, cancel what is too long, close the pool. The sum of all limits must be smaller than the patience of the platform.</p>
''', viz=viz('gsvdrain'),
 drain=svcmod('drain', {'go.mod': gomod('drain', *JOBMOD), 'quiet.go': QUIET, 'main.go': DRAIN}, pg=True, only=['main.go'],
    notes={'main.go': {'case <-ctx.Done():': 'The worker hears that it should stop.',
                       'SoftStopTimeout: time.Second': 'Wait one second, then cancel the rest.',
                       '<-w.begun // two workers': 'Go on only when both workers are busy.',
                       'client.Stop(ctx)': 'Returns when no job is running any more.'}}, title='drain: three jobs and a deploy'),
 main='<pre class="go-src go-plain" data-no-try="1">if err := jobs.Start(ctx); err != nil {\n\tlog.Fatal("jobs: ", err)\n}\nserve(r) // comes back after Ctrl+C or SIGTERM, when the open requests are done\n\nstop, cancel := context.WithTimeout(context.Background(), 10*time.Second)\ndefer cancel()\nif err := jobs.Stop(stop); err != nil {\n\tlog.Print("jobs: ", err)\n}\nlog.Print("workers stopped")</pre><p>You saw its effect in the last lesson. The log of the bank ended with <i>stopped cleanly</i> from the web server, followed by <i>workers stopped</i>.</p>',
 table=table(['You want', 'In River'], [
    ['Slow jobs that do not block quick ones', 'A queue of its own with few workers'],
    ['A job for later', '<code>ScheduledAt</code> in <code>InsertOpts</code>'],
    ['The same job at most once in a time', '<code>UniqueOpts</code> with <code>ByArgs</code> and <code>ByPeriod</code>'],
    ['A job each morning', '<code>PeriodicJobs</code> with a schedule'],
    ['Look at jobs in a browser', 'River UI, a separate program from the same authors']])),
 kw=['graceful shutdown', 'drain', 'SIGTERM', 'SIGKILL', 'SoftStopTimeout', 'StopAndCancel', 'RescueStuckJobsAfter', 'queues', 'priority', 'periodic jobs', 'cron'])

K.lesson('levels', 'Practice: a back room for your service', f'''
<p>The ladder shows the subject at four depths. The two small tasks run in the browser and train the pause and the key. The lab gives your own service a back room.</p>
{ladder('<p>Move one slow call out of a handler and into a job.</p>',
        '<p>Insert the job with InsertTx in the same transaction, set the tries and the time limit, and cancel hopeless jobs.</p>',
        '<p>Add idempotency keys on both sides, prove them with a parallel test, drain on SIGTERM, and raise an alarm for the age of the oldest job.</p>',
        '<p>Separate queues and pools by kind of work, plan the number of workers from arrivals and duration, and write down what happens to waiting jobs when their arguments change in a release.</p>')}
{grow('One goroutine that may get lost.', 'Jobs in a table, with tries and a clean stop.', 'Several queues, keys everywhere, and alarms on their age.')}
{task('pause', 'e', 'How long until the third try', '<p>Write <code>pause</code>. It returns n × n × n × n seconds. The program must print <code>1 16 81</code> and then <code>98</code>, the seconds that pass before the fourth try.</p>', fmt_go("""
package main

import "fmt"

func pause(n int) int { return 1 }

func main() {
    total := 0
    for n := 1; n <= 3; n++ {
        total += pause(n)
    }
    fmt.Println(pause(1), pause(2), pause(3))
    fmt.Println(total)
}
"""), fmt_go("""
package main

import "fmt"

func pause(n int) int { return n * n * n * n }

func main() {
    total := 0
    for n := 1; n <= 3; n++ {
        total += pause(n)
    }
    fmt.Println(pause(1), pause(2), pause(3))
    fmt.Println(total)
}
"""), '1 16 81\n98\n', 'Go has no operator for powers. Multiply four times.')}
{task('key', 'm', 'A bank that forgives', '<p>Make <code>move</code> safe for repeated requests. A known key must change nothing and return the old number. The same key with another amount returns 0. The program must print <code>1 1 2 0 40</code>.</p>', fmt_go("""
package main

import "fmt"

type transfer struct{ id, amount int }

type bank struct {
    balance int
    next    int
    byKey   map[string]transfer
}

func (b *bank) move(key string, amount int) int {
    b.balance -= amount
    b.next++
    return b.next
}

func main() {
    b := &bank{balance: 100, byKey: map[string]transfer{}}
    fmt.Println(b.move("k1", 30), b.move("k1", 30), b.move("k2", 30), b.move("k1", 99), b.balance)
}
"""), fmt_go("""
package main

import "fmt"

type transfer struct{ id, amount int }

type bank struct {
    balance int
    next    int
    byKey   map[string]transfer
}

func (b *bank) move(key string, amount int) int {
    if old, ok := b.byKey[key]; ok {
        if old.amount != amount {
            return 0
        }
        return old.id
    }
    b.balance -= amount
    b.next++
    b.byKey[key] = transfer{b.next, amount}
    return b.next
}

func main() {
    b := &bank{balance: 100, byKey: map[string]transfer{}}
    fmt.Println(b.move("k1", 30), b.move("k1", 30), b.move("k2", 30), b.move("k1", 99), b.balance)
}
"""), '1 1 2 0 40\n', 'Look into byKey first. Store the transfer after the money has moved. A map is enough here because only one goroutine runs.')}
{lab('a back room for your bank', '<ol><li>Download the files of the bank from this chapter, run <code>sqlc generate</code>, set <code>DATABASE_URL</code> and start it with <code>go run .</code></li><li>Send a transfer with a key, then the same one again. Look at both answers and at the balances.</li><li>Open psql and read the table: <code>SELECT id, kind, args, state, attempt FROM river_job;</code></li><li>Let <code>logMail</code> return an error for amounts over 50. Send such a transfer and watch <code>attempt</code> and <code>scheduled_at</code> grow.</li><li>Let the worker sleep for 3 seconds, send a transfer and press Ctrl+C at once. Read the log and the state of the job.</li><li>Do it again with <code>kill -9</code>. Now the job says running. Set <code>RescueStuckJobsAfter</code> to 1 minute and <code>JobTimeout</code> to 10 seconds, start again and wait until it is rescued.</li></ol>')}
<h3>Assignments</h3>
<ol class="go-assign">
<li><b>Easy.</b> Add a second kind of job, a statement. It may exist only once a day for each owner, however often the button is pressed, and it runs in a queue of its own with a single worker. Prove that a receipt which was inserted last is still finished first. A model solution is below.</li>
<li><b>Medium.</b> Write the relay of lesson 2 with <code>SKIP LOCKED</code> and a column <code>attempts</code>. A failed message gets a time <code>next_try</code> in the future, and after 5 failures it is left alone. Test it with a fake mail service that fails twice.</li>
<li><b>Hard.</b> Change the arguments of a job in a release. <code>ReceiptArgs</code> gets a field <code>Language</code>. Jobs of the old program still wait in the table when the new program starts, and for some minutes both programs run. Write down in which order you release what, and prove with a test that a worker accepts a job without the new field.</li>
</ol>
{sol('Show the model solution for the easy task', '<p>The settings stand in a method <code>InsertOpts</code> of the arguments, so every place that inserts a statement gets them. <code>UniqueOpts</code> with <code>ByArgs</code> and <code>ByPeriod</code> stores a fingerprint of kind, arguments and day in the table, with a UNIQUE rule. This is the idempotency key again, made by the library.</p>' + svcmod('opts', {'go.mod': gomod('opts', *JOBMOD), 'main.go': OPTS}, pg=True, only=['main.go'], title='opts: unique jobs and a slow queue') + '<p>The second statement for Asha was skipped, and the program learned it from <code>UniqueSkippedAsDuplicate</code>. The receipt was inserted last and finished first, because the slow queue has a worker of its own. With one queue and one worker it would have waited for three statements of 300 ms.</p>')}
''', kw=['beginner', 'expert', 'lab', 'assignments', 'UniqueOpts', 'pause task', 'key task'])

K.lesson('recap', 'Chapter summary', f'''
<p>One thought runs through the whole chapter. Every process can end at any line, so whatever must not be forgotten has to be a row in the database before the line is reached. The transfer, the wish of the client and the letter to be sent became rows, and one commit binds them together. The rest is patience: try again with growing pauses, accept that things happen twice, and make the second time harmless.</p>
{recap([
    '<b>Goroutines forget</b>: with the process the work is gone. Store a job before you answer.',
    '<b>Outbox</b>: the message is a row in the same transaction as the fact. A worker sends it later, at least once.',
    '<b>SKIP LOCKED</b>: each worker takes its own row and nobody waits. When a worker dies, its lock is gone.',
    '<b>River</b>: arguments, <code>Kind</code>, <code>Work</code>, and <code>InsertTx</code> inside your transaction.',
    '<b>Failing</b>: an error tries again after n<sup>4</sup> seconds, <code>JobCancel</code> ends it, and a person looks at the discarded ones.',
    '<b>Keys</b>: the client makes one for each wish, a UNIQUE rule guards it, and jobs build theirs from the arguments.',
    '<b>Draining</b>: web server first, then <code>Stop</code> with <code>SoftStopTimeout</code>, then the pool.'],
    'Operating the service: settings, metrics, traces, profiles and health checks.')}
''', kw=['summary'])

K.quiz('e', 'A handler starts go sendMail() and answers 201. Then the program is stopped by a deploy. What happens to the mail?', ['It is lost, and nothing tells you', 'The next program sends it', 'Go finishes all goroutines before the end', 'The client gets an error'], 0, 'Receipts 3, 4 and 5.', 'The work lived only in the memory of the process. Go does not wait for goroutines when main ends, and the client has had its 201 for a long time.')
K.quiz('e', 'What does an outbox table hold?', ['Messages that were saved together with the change they tell about', 'Mails that came in', 'Copies of all SQL queries', 'Sessions of users'], 0, 'The folder in the cabinet.', 'The row is written in the same transaction as the fact. A worker reads it later and sends the message.')
K.quiz('e', 'Which River method puts a job into your own transaction?', ['InsertTx', 'Insert', 'Start', 'Subscribe'], 0, 'Two letters more.', 'Insert uses the pool, so the job stays even when your transaction is rolled back, and it may start before your commit.')
K.quiz('e', 'What does SKIP LOCKED do in a query?', ['It ignores rows that another transaction holds', 'It breaks the locks of others', 'It waits until all locks are gone', 'It turns locking off for the table'], 0, 'The next slip on the rail.', 'The own rows are still locked by FOR UPDATE. Waiting is what plain FOR UPDATE does, and nobody can break the lock of another transaction.')
K.quiz('m', 'Three workers use FOR UPDATE without SKIP LOCKED. Each message takes 50 ms. How long do 12 messages take?', ['About 600 ms, as with one worker', 'About 200 ms', 'About 50 ms', 'They are all sent three times'], 0, 'Everybody wants the oldest row.', 'All workers wait for the same first row, so only one of them works at a time. Sending things several times is the danger without any lock.')
K.quiz('m', 'A worker gets the status 400 with the text invalid address. What should Work return?', ['river.JobCancel(err)', 'The error as it is', 'nil', 'river.JobSnooze(time.Hour)'], 0, 'The house was torn down.', 'The address stays wrong, so further tries are wasted. A nil would mark the job as completed, and nobody would learn that the mail never went out.')
K.quiz('m', 'A client repeats a transfer because the answer got lost. Which key must it send?', ['The same key as the first time', 'A new random key', 'The number of the transfer', 'No key, because it is a repeat'], 0, 'One key for one wish.', 'A new key means a new wish, and the money would move twice. The number of the transfer is not known to the client, since the answer got lost.')
K.quiz('m', 'Why is the key claimed with INSERT before the balances change?', ['A second request with the same key then waits or stops before it can move money', 'Inserts are faster than updates', 'goose demands this order', 'The balance would be negative otherwise'], 0, 'Step 1 in Transfer.', 'If the money moved first, two parallel requests could both change balances. One would fail at the end and be undone, but it would have held locks for nothing, and with a check instead of a claim both could succeed.')
K.quiz('h', 'A worker creates its key with uuid.New() inside Work. What is wrong?', ['Each try gets a new key, so the other side cannot see that it is a repeat', 'UUIDs are too long for a header', 'Two jobs could get the same key', 'River forbids random values'], 0, 'receipt-7 in every try.', 'The key must be equal in all tries of one job, so build it from the arguments or from the id of the job. Two equal random UUIDs are not a realistic danger.')
K.quiz('h', 'After a kill -9 a job stands in the table as running, and no worker has it. What happens with River?', ['It is rescued after RescueStuckJobsAfter, by default one hour', 'It is free at once, because the lock is gone', 'It is deleted', 'It runs until MaxAttempts is reached'], 0, 'The plug was pulled.', 'River writes the state and holds no lock during the work, so the end of the connection changes nothing. The rescuer finds it later. Set the time shorter if your jobs are short, but always longer than JobTimeout.')
K.quiz('h', 'The queue holds 5,000 jobs. Which number tells you best whether that is a problem?', ['The age of the oldest job that is ready to run', 'The number of workers', 'The size of the table on disk', 'The number of completed jobs of the last month'], 0, 'Ten seconds or ten minutes.', '5,000 quick jobs can be gone in seconds. If the oldest one has waited for 20 minutes, the workers do not keep up, and somebody is waiting for a mail.')
K.quiz('x', 'Interview: your service must charge a card and save the order. How do you build it so that a crash at any line does no harm?', ['Save the order and a charge job in one transaction, and let the job call the payment service with a key made from the order', 'Charge first and save the order afterwards', 'Do both inside one database transaction, with the payment call in the middle', 'Save first and charge in a goroutine'], 0, 'Outbox and key together.', 'After the commit the charge cannot be forgotten, and with the key a second try does not charge twice. Charging first can take money without an order. A call inside the transaction holds locks and still leaves a gap before the commit. A goroutine forgets.')
spread(K)

K.calc('e', '10 workers send mails, and each mail takes 200 ms. How many mails do they send in one second?', '50', 'One worker first.', ['One worker: 1000 / 200 = 5 in a second.', '10 workers.', eq('10 &times; 5 = 50')], check=50)
K.calc('e', 'A job failed twice. River waits n<sup>4</sup> seconds after failure n. How many seconds is the pause after the second failure?', '16', 'Two, four times.', ['n = 2.', '2 &times; 2 = 4, and 4 &times; 2 = 8.', eq('2 &times; 2 &times; 2 &times; 2 = 16')], check=16)
K.calc('m', '20 jobs arrive in each second and each takes 0.5 s. How many workers are busy on average?', '10', 'Arrivals times duration.', ['In one second 20 jobs arrive.', 'Each keeps a worker busy for 0.5 s.', eq('20 &times; 0.5 = 10 workers')], check=10)
K.calc('m', 'For 10 minutes 50 jobs arrive per second, and the workers finish 40 per second. How many jobs wait at the end?', '6000', 'The queue grows by the difference.', ['50 - 40 = 10 more in each second.', '10 minutes are 600 seconds.', eq('10 &times; 600 = 6000')], check=6000)
K.calc('h', 'Then the rush is over and only 25 jobs arrive per second. The workers still finish 40. How many seconds until the 6000 waiting jobs are gone?', '400', 'Again the difference counts.', ['40 - 25 = 15 fewer in each second.', '6000 jobs wait.', eq('6000 / 15 = 400 s')], check=400)
K.calc('h', 'The platform kills after 30 s. The web server may take 8 s to close, and you keep 4 s for the rest. What is the longest SoftStopTimeout in seconds?', '18', 'A budget.', ['30 s in all.', '8 s and 4 s are taken.', eq('30 - 8 - 4 = 18 s')], check=18)

K.must('Outbox', 'pgx.BeginFunc(ctx, pool, func(tx){ change, then client.InsertTx(ctx, tx, args, nil) }). Fact and message share one commit. Delivery is at least once.')
K.must('Own queue', 'SELECT id FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED, work, UPDATE, commit. Short jobs only.')
K.must('River job', 'type XArgs struct + Kind() string, type XWorker struct{ river.WorkerDefaults[XArgs] } + Work(ctx, job) error, river.AddWorker, river.NewClient(riverpgxv5.New(pool), &river.Config{Queues, Workers}), Start, Stop.')
K.must('Ends of a try', 'nil: completed. error: again after attempt^4 s, 25 tries, then discarded. river.JobCancel(err): never again. river.JobSnooze(d): later, not a failure.')
K.must('Idempotency key', 'Column idem_key UNIQUE. INSERT ... ON CONFLICT (idem_key) DO NOTHING RETURNING *. No row: read the old one, compare, answer again. Key per user. Jobs: key from the arguments.')
K.must('Stop', 'serve(r) returns, jobs.Stop(ctx) with SoftStopTimeout, pool.Close(). The sum stays below the grace period (30 s in Kubernetes by default).')

T = K.topic(
    slug='go-svc-jobs', topic='go-svc-jobs', step=(3, 'Jobs and operation', 'go-s3v', 'Background work that survives a crash, and a service you can look into.', 'Advanced'),
    title='Background jobs in Go: outbox, SKIP LOCKED, River, idempotency keys and draining', short='Background jobs', badge='3.1', minutes=95,
    lead='Move slow work out of your handlers without losing any of it: an outbox in the same transaction, a queue on PostgreSQL with SKIP LOCKED, River with retries and limits, idempotency keys that make a second request and a second try harmless, and a clean stop on every deploy.',
    desc='Go background jobs tutorial: River queue PostgreSQL riverqueue InsertTx, transactional outbox pattern, SELECT FOR UPDATE SKIP LOCKED worker pool, retries exponential backoff jitter JobCancel JobSnooze MaxAttempts, idempotency key ON CONFLICT DO NOTHING unique constraint, at least once delivery, graceful shutdown drain workers SIGTERM SoftStopTimeout, periodic unique jobs',
    summary='An outbox, River workers, retries, idempotency keys and a clean stop for a Go service on PostgreSQL.',
    keywords=['River', 'background jobs', 'outbox', 'SKIP LOCKED', 'idempotency key', 'retry', 'graceful shutdown'],
    recap='<p>Store the job in the same transaction as the change, let workers take rows with SKIP LOCKED, retry with growing pauses, make repeats harmless with keys, and drain on SIGTERM.</p>',
    added='2026-12-26')
