//@note Each person is a goroutine with a connection of its own. All of them wait at the channel start, and closing the channel lets them go together.
// Fifty people press Buy for the last seat in the same moment. Four ways to sell it, on a real Postgres.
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
	"github.com/jackc/pgx/v5/pgconn"
)

const think = 20 * time.Millisecond

var ctx = context.Background()

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	con, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	return con
}

// asker is a connection or a transaction, both can be asked in the same way.
type asker interface {
	Exec(ctx context.Context, sql string, values ...any) (pgconn.CommandTag, error)
}

// run sends one command and says how many rows it changed.
func run(to asker, sql string, values ...any) int64 {
	done, err := to.Exec(ctx, sql, values...)
	must(err)
	return done.RowsAffected()
}

// hope looks, thinks and writes.
func hope(tx pgx.Tx) bool {
	var state string
	must(tx.QueryRow(ctx, "SELECT state FROM seat WHERE id = 1").Scan(&state))
	//@ The dangerous walk between looking and writing.
	time.Sleep(think) // checking the name, the price, the age
	if state != "free" {
		return false
	}
	run(tx, "UPDATE seat SET state = 'sold' WHERE id = 1")
	return true
}

// lock is pessimistic: it holds the row while thinking.
func lock(tx pgx.Tx) bool {
	var state string
	//@ FOR UPDATE takes the row. The next one waits here until we are done.
	must(tx.QueryRow(ctx, "SELECT state FROM seat WHERE id = 1 FOR UPDATE").Scan(&state))
	time.Sleep(think)
	if state != "free" {
		return false
	}
	run(tx, "UPDATE seat SET state = 'sold' WHERE id = 1")
	return true
}

// version is optimistic: it thinks freely and checks when writing.
func version(tx pgx.Tx) bool {
	var state string
	var seen int
	must(tx.QueryRow(ctx, "SELECT state, version FROM seat WHERE id = 1").Scan(&state, &seen))
	time.Sleep(think)
	if state != "free" {
		return false
	}
	//@ The change happens only if the version is still the one we saw.
	return run(tx, "UPDATE seat SET state = 'sold', version = version + 1 WHERE id = 1 AND version = $1", seen) == 1
}

// oneStatement thinks first and then makes one change with a condition.
func oneStatement(tx pgx.Tx) bool {
	time.Sleep(think)
	//@ The condition is a part of the change, so nobody can come in between.
	return run(tx, "UPDATE seat SET state = 'sold' WHERE id = 1 AND state = 'free'") == 1
}

func rush(db *pgx.Conn, name string, way func(pgx.Tx) bool) {
	run(db, "TRUNCATE seat, ticket")
	run(db, "INSERT INTO seat VALUES (1, 'free', 1)")
	start := make(chan struct{})
	var ready, done sync.WaitGroup
	ready.Add(50)
	for n := range 50 {
		done.Go(func() {
			con := connect()
			defer con.Close(ctx)
			ready.Done()
			<-start
			must(pgx.BeginFunc(ctx, con, func(tx pgx.Tx) error { // commits at the end
				if way(tx) {
					run(tx, "INSERT INTO ticket VALUES (1, $1)", n)
				}
				return nil
			}))
		})
	}
	ready.Wait()
	close(start)
	began := time.Now()
	done.Wait()
	took, sold := "less", 0
	if time.Since(began) > 500*time.Millisecond {
		took = "more"
	}
	must(db.QueryRow(ctx, "SELECT count(*) FROM ticket").Scan(&sold))
	fmt.Printf("%-14s tickets sold for one seat: %2d   all 50 have an answer after %s than half a second\n", name, sold, took)
}

func main() {
	db := connect()
	defer db.Close(ctx)
	run(db, "CREATE TABLE seat (id int PRIMARY KEY, state text NOT NULL, version int NOT NULL)")
	run(db, "CREATE TABLE ticket (seat int NOT NULL, buyer int NOT NULL)")
	rush(db, "hope", hope)
	rush(db, "lock", lock)
	rush(db, "version", version)
	rush(db, "oneStatement", oneStatement)

	run(db, "TRUNCATE ticket")
	//@ A rule in the table itself. It holds even if the code above it is wrong.
	run(db, "ALTER TABLE ticket ADD UNIQUE (seat)") // the last net below all of them
	run(db, "INSERT INTO ticket VALUES (1, 7)")
	_, err := db.Exec(ctx, "INSERT INTO ticket VALUES (1, 8)")
	var refused *pgconn.PgError
	if !errors.As(err, &refused) || refused.Code != "23505" { // 23505 is the code of a unique violation
		log.Fatal("the second ticket was not refused as expected: ", err)
	}
	fmt.Println("second ticket for seat 1:", refused.Message)
}
