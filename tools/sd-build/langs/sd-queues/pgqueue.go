//@note Each worker is a goroutine with its own connection. When there is no free row, pgx gives the error ErrNoRows, so the other worker prints that error in place of the word None.
// A job queue in one Postgres table. Four workers take jobs at the same time, first with plain row locks,
// then with SKIP LOCKED. At the end a worker dies in the middle of a job.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
)

var ctx = context.Background()

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	conn, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	return conn
}

func exec(conn *pgx.Conn, sql string) {
	_, err := conn.Exec(ctx, sql)
	must(err)
}

// querier is a connection or an open transaction.
type querier interface {
	QueryRow(ctx context.Context, sql string, args ...any) pgx.Row
}

func takeJob(from querier, skip string) (id int, err error) {
	//@ The first ready row, locked for this worker. The skip part is added for the second run.
	err = from.QueryRow(ctx, `SELECT id FROM job WHERE state = 'ready'
		ORDER BY id LIMIT 1 FOR UPDATE `+skip).Scan(&id)
	return id, err
}

func worker(skip string, done func(id int)) {
	conn := connect() // each worker has its own connection
	defer conn.Close(ctx)
	for {
		//@ The lock lives as long as this transaction.
		tx, err := conn.Begin(ctx) // one job, one transaction
		must(err)
		id, err := takeJob(tx, skip)
		if errors.Is(err, pgx.ErrNoRows) {
			return
		}
		must(err)
		time.Sleep(50 * time.Millisecond) // the work itself
		_, err = tx.Exec(ctx, "UPDATE job SET state = 'done' WHERE id = $1", id)
		must(err)
		//@ Work and state are saved together when the transaction ends.
		must(tx.Commit(ctx))
		done(id)
	}
}

func shift(db *pgx.Conn, skip string) {
	exec(db, "TRUNCATE job")
	exec(db, "INSERT INTO job SELECT n, 'send receipt ' || n FROM generate_series(1, 40) n")
	var mu sync.Mutex
	times := map[int]int{} // how often each job was done
	most := 0
	done := func(id int) {
		mu.Lock()
		defer mu.Unlock()
		times[id]++
		most = max(most, times[id])
	}
	start := time.Now()
	var team sync.WaitGroup
	for range 4 {
		team.Go(func() { worker(skip, done) })
	}
	team.Wait()
	took := time.Since(start).Seconds()
	fmt.Printf("%-12s %d jobs in %.1f s, most often done: %d time\n", cmp.Or(skip, "plain lock"), len(times), took, most)
}

func main() {
	db := connect()
	defer db.Close(ctx)
	exec(db, "CREATE TABLE job (id int PRIMARY KEY, task text, state text DEFAULT 'ready')")
	shift(db, "")
	shift(db, "SKIP LOCKED")

	var left int
	must(db.QueryRow(ctx, "SELECT count(*) FROM job WHERE state = 'ready'").Scan(&left))
	fmt.Println("jobs left:", left)
	exec(db, "INSERT INTO job VALUES (41, 'send receipt 41')")
	dying := connect() // this worker takes job 41 and will crash
	//@ This worker never commits.
	tx, err := dying.Begin(ctx)
	must(err)
	id, err := takeJob(tx, "SKIP LOCKED")
	must(err)
	fmt.Println("dying worker holds job", id)
	_, err = takeJob(db, "SKIP LOCKED")
	fmt.Println("another worker sees", err)
	//@ Postgres notices the broken connection and takes everything back.
	must(dying.Close(ctx)) // the connection breaks, no commit
	time.Sleep(200 * time.Millisecond)
	id, err = takeJob(db, "SKIP LOCKED")
	must(err)
	fmt.Println("after the crash another worker sees job", id)
}
