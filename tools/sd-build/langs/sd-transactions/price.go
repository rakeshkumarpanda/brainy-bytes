//@note Every worker is a goroutine with a connection of its own, because a connection can serve only one transaction at a time. The function pgx.BeginFunc commits when the inner function returns nil, and rolls back when it returns an error.
//@varies The times and the numbers of repetitions depend on the computer and on chance, so they are others in every run. The conclusion is the same.
// What does strictness cost? Eight workers move people on and off call, with and without a net.
package main

import (
	"cmp"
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
)

const wards, workers, rounds = 40, 8, 250 // 40 busy wards, two people in each

var ctx = context.Background()

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	c, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	return c
}

func run(c *pgx.Conn, sql string) {
	_, err := c.Exec(ctx, sql)
	must(err)
}

func change(c *pgx.Conn, ward, person int) error {
	return pgx.BeginFunc(ctx, c, func(tx pgx.Tx) error {
		//@ The check reads both people of the ward.
		rows, err := tx.Query(ctx, "SELECT person, on_call FROM duty WHERE ward = $1", ward)
		if err != nil {
			return err
		}
		var who int
		var on bool
		var onCall [2]bool
		_, err = pgx.ForEachRow(rows, []any{&who, &on}, func() error {
			onCall[who] = on
			return nil
		})
		if err != nil {
			return err
		}
		if onCall[person] && !onCall[1-person] {
			return nil // the last one has to stay
		}
		_, err = tx.Exec(ctx, "UPDATE duty SET on_call = $1 WHERE ward = $2 AND person = $3", !onCall[person], ward, person)
		return err
	})
}

func worker(level string, apart int, seed uint64, again *atomic.Int32) {
	rnd, c := rand.New(rand.NewPCG(seed, seed)), connect()
	defer c.Close(ctx)
	run(c, "SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL "+level)
	for range rounds {
		ward, person := rnd.IntN(wards)*apart, rnd.IntN(2)
		err := change(c, ward, person)
		var refused *pgconn.PgError
		for errors.As(err, &refused) && refused.Code == "40001" {
			//@ Refused, so again from the beginning, with a new look.
			again.Add(1)
			err = change(c, ward, person)
		}
		must(err)
	}
}

// watch looks for empty wards until somebody closes stop, and returns those that it has seen.
func watch(stop <-chan struct{}) map[int]bool {
	c := connect()
	defer c.Close(ctx)
	empty := map[int]bool{}
	for {
		select {
		case <-stop:
			return empty
		default:
		}
		//@ Finds the wards in which nobody is on call.
		rows, err := c.Query(ctx, "SELECT ward FROM duty GROUP BY ward HAVING NOT bool_or(on_call)")
		must(err)
		found, err := pgx.CollectRows(rows, pgx.RowTo[int])
		must(err)
		for _, ward := range found {
			empty[ward] = true
		}
	}
}

func test(db *pgx.Conn, level string, apart int) {
	run(db, "DROP TABLE IF EXISTS duty")
	run(db, "CREATE TABLE duty (ward int, person int, on_call boolean, PRIMARY KEY (ward, person))")
	run(db, fmt.Sprintf("INSERT INTO duty SELECT w, p, true FROM generate_series(0, %d) w, generate_series(0, 1) p", wards*apart-1))
	run(db, "ANALYZE duty")

	stop, empty := make(chan struct{}), make(chan map[int]bool)
	go func() { empty <- watch(stop) }()
	var again atomic.Int32
	var jobs sync.WaitGroup
	start := time.Now()
	for seed := range workers {
		jobs.Go(func() { worker(level, apart, uint64(seed), &again) })
	}
	jobs.Wait()
	took := time.Since(start).Seconds()
	close(stop)
	fmt.Printf("%-15s %5d wards: %d changes in %4.1f s, tried again %4d times, wards seen empty: %d\n",
		level, wards*apart, workers*rounds, took, again.Load(), len(<-empty))
}

func main() {
	db := connect()
	defer db.Close(ctx)
	test(db, "REPEATABLE READ", 1)
	test(db, "SERIALIZABLE", 1)
	//@ The third run has a large table, in which the busy wards lie far apart.
	test(db, "SERIALIZABLE", 500)
}
