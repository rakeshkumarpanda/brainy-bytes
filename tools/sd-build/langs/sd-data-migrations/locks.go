//@note Every customer is a goroutine with a connection of its own, and a WaitGroup waits for them. When the lock does not come in time, pgx returns an error of the type PgError with the code 55P03.
// A change that takes a millisecond, a slow report, and everybody who comes after them.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"slices"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	ctx = context.Background()
	dsn = cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres")
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	return db
}

func execute(db *pgx.Conn, sql string) {
	_, err := db.Exec(ctx, sql)
	must(err)
}

func report(busy time.Duration) { // somebody reads the table in a long transaction
	db := connect()
	defer db.Close(ctx)
	execute(db, "BEGIN")
	execute(db, "SELECT sum(rupees) FROM account")
	//@ The question was answered long ago. The transaction is still open.
	time.Sleep(busy) // and still holds its harmless lock
	execute(db, "COMMIT")
}

func ask() time.Duration { // one short question on a connection of its own
	db := connect()
	defer db.Close(ctx)
	start := time.Now()
	execute(db, "SELECT rupees FROM account WHERE id = 7")
	return time.Since(start)
}

// customers sends one question every 20 ms until stop is closed, and returns how long each of them waited.
func customers(stop <-chan struct{}) []time.Duration {
	var (
		crowd sync.WaitGroup
		mutex sync.Mutex
		waits []time.Duration
	)
	//@ Fifty readers per second, a small shop.
	door := time.NewTicker(20 * time.Millisecond)
	defer door.Stop()
	for {
		select {
		case <-stop:
			crowd.Wait()
			return waits
		case <-door.C:
			crowd.Go(func() {
				wait := ask()
				mutex.Lock()
				defer mutex.Unlock()
				waits = append(waits, wait)
			})
		}
	}
}

// change returns the number of tries. patience is the longest time that we stand in the queue.
func change(db *pgx.Conn, column string, patience time.Duration) int {
	//@ Zero means to wait for ever, and this is what Postgres does by itself.
	execute(db, fmt.Sprintf("SET lock_timeout = %d", patience.Milliseconds()))
	for tries := 1; ; tries++ {
		_, err := db.Exec(ctx, fmt.Sprintf("ALTER TABLE account ADD COLUMN %s text", column))
		var refused *pgconn.PgError
		//@ We did not get the lock in time. Nothing has happened to the table.
		if errors.As(err, &refused) && refused.Code == "55P03" {
			//@ Those who had to wait behind us can go on now.
			time.Sleep(300 * time.Millisecond) // step out of the queue and let the others pass
			continue
		}
		must(err)
		return tries
	}
}

func queue() {
	db := connect()
	defer db.Close(ctx)
	//@ Look into this list when everything stands still.
	rows, err := db.Query(ctx, `SELECT mode, granted, count(*) FROM pg_locks
		WHERE relation = 'account'::regclass GROUP BY 1, 2 ORDER BY 2 DESC, 1`)
	must(err)
	var mode string
	var granted bool
	var n int
	_, err = pgx.ForEachRow(rows, []any{&mode, &granted, &n}, func() error {
		state, count := "waits   ", "many"
		if granted {
			state = "holds it"
		}
		if n == 1 {
			count = "1"
		}
		fmt.Printf("      %-20s %s %s\n", mode, state, count)
		return nil
	})
	must(err)
}

func scene(db *pgx.Conn, title, column string, busy, patience time.Duration, look bool) {
	stop, result := make(chan struct{}), make(chan []time.Duration)
	go func() { result <- customers(stop) }()
	var others sync.WaitGroup
	if busy > 0 {
		others.Go(func() { report(busy) })
	}
	time.Sleep(400 * time.Millisecond)
	if look {
		others.Go(func() { time.Sleep(800 * time.Millisecond); queue() })
	}
	start := time.Now()
	tries := change(db, column, patience)
	took := time.Since(start)
	time.Sleep(200 * time.Millisecond)
	close(stop)
	waits := <-result
	others.Wait()
	slow := 0
	for _, wait := range waits {
		if wait > 100*time.Millisecond {
			slow++
		}
	}
	fmt.Printf("%s: change took %4.1f s in %d tries, longest customer %5d ms, waited over 0.1 s: %d\n",
		title, took.Seconds(), tries, slices.Max(waits).Milliseconds(), slow)
}

func main() {
	db := connect()
	defer db.Close(ctx)
	execute(db, "CREATE TABLE account (id int PRIMARY KEY, rupees int)")
	execute(db, "INSERT INTO account SELECT n, 100 FROM generate_series(1, 1000) n")
	scene(db, "quiet table           ", "a", 0, 0, false)
	scene(db, "behind a report of 2 s", "b", 2*time.Second, 0, true)
	scene(db, "patience of 50 ms     ", "c", 2*time.Second, 50*time.Millisecond, false)
}
