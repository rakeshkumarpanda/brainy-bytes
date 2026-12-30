// 8.9 Design a web crawler and a job scheduler
// Program "jobs" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run jobs.go.

// An alarm clock for many machines: two schedulers, workers that borrow a job, and one worker that wakes up too late.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"sync"

	"github.com/jackc/pgx/v5"
)

const lease = 60

type loan struct {
	id    int64
	job   string
	token int
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect(ctx context.Context) *pgx.Conn {
	con, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	return con
}

// plan is called by a scheduler. It writes down that this job is due. The key is the job and the planned time.
func plan(ctx context.Context, con *pgx.Conn, job string, planned int) int64 {
	tag, err := con.Exec(ctx, "INSERT INTO run (job, planned) VALUES ($1, $2) ON CONFLICT DO NOTHING", job, planned)
	must(err)
	return tag.RowsAffected()
}

// take borrows the oldest run that is due and that nobody holds. Rows locked by others are skipped.
func take(ctx context.Context, con *pgx.Conn, now int) *loan {
	var l loan
	err := con.QueryRow(ctx, `
		UPDATE run SET state = 'running', until = $2, token = token + 1 WHERE id = (
			SELECT id FROM run WHERE planned <= $1 AND (state = 'waiting' OR (state = 'running' AND until <= $1))
			ORDER BY planned, id LIMIT 1 FOR UPDATE SKIP LOCKED)
		RETURNING id, job, token`, now, now+lease).Scan(&l.id, &l.job, &l.token)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil
	}
	must(err)
	return &l
}

// finish writes a result. It counts only if the run still carries the number that this worker got.
func finish(ctx context.Context, con *pgx.Conn, l *loan, result string) int64 {
	tag, err := con.Exec(ctx, "UPDATE run SET state = 'done', result = $1 WHERE id = $2 AND token = $3 AND state = 'running'", result, l.id, l.token)
	must(err)
	return tag.RowsAffected()
}

func work(ctx context.Context, done chan<- int64) {
	con := connect(ctx)
	defer con.Close(ctx)
	for l := take(ctx, con, 100); l != nil; l = take(ctx, con, 100) {
		if finish(ctx, con, l, "ok") != 1 {
			log.Fatal("somebody else has this run")
		}
		done <- l.id
	}
}

func main() {
	ctx := context.Background()
	db := connect(ctx)
	defer db.Close(ctx)
	_, err := db.Exec(ctx, `CREATE TABLE run (id bigserial PRIMARY KEY, job text NOT NULL, planned int NOT NULL,
		state text NOT NULL DEFAULT 'waiting', until int NOT NULL DEFAULT 0,
		token int NOT NULL DEFAULT 0, result text, UNIQUE (job, planned))`)
	must(err)

	fmt.Println("two schedulers plan the invoice run of minute 0:", plan(ctx, db, "invoices", 0), "and", plan(ctx, db, "invoices", 0), "row")
	a := take(ctx, db, 5)
	fmt.Println("  5 s  worker A borrows", a.job, "with number", a.token, "until second 65, and then stands still")
	fmt.Println(" 30 s  worker B looks for work:", take(ctx, db, 30))
	b := take(ctx, db, 70)
	fmt.Println(" 70 s  worker B borrows", b.job, "with number", b.token)
	fmt.Println(" 90 s  worker B finishes: ", finish(ctx, db, b, "sent by B"), "row changed")
	fmt.Println(" 95 s  worker A wakes up: ", finish(ctx, db, a, "sent by A"), "rows changed")
	var state, result string
	must(db.QueryRow(ctx, "SELECT state, result FROM run").Scan(&state, &result))
	fmt.Printf("       the run says: (%s, %s)\n", state, result)

	for n := range 400 {
		plan(ctx, db, fmt.Sprintf("report %d", n), 100)
	}
	done := make(chan int64)
	var crew sync.WaitGroup
	for range 8 {
		crew.Go(func() { work(ctx, done) })
	}
	go func() {
		crew.Wait()
		close(done)
	}()
	got, different := 0, map[int64]bool{}
	for id := range done {
		got++
		different[id] = true
	}
	var waiting int
	must(db.QueryRow(ctx, "SELECT count(*) FROM run WHERE state <> 'done'").Scan(&waiting))
	fmt.Println("eight workers, 400 runs due at once: done", got, "  done twice", got-len(different), "  still waiting", waiting)
}
