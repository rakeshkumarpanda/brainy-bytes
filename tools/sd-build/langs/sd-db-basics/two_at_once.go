// @note The two buyers are two goroutines, each with its own connection. A WaitGroup with the number 2 is the point where they meet: each one reports itself with Done and then waits for the other.
// Two people buy the last concert seats at the same moment. Four ways to write the same purchase.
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
	"github.com/jackc/pgx/v5/pgconn"
)

// A style is one way to buy a seat. It calls meet at the moment when both buyers shall be at the same place.
type style func(tx pgx.Tx, meet func()) error

var (
	ctx = context.Background()
	dsn = cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres")
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func readThenWrite(tx pgx.Tx, meet func()) error {
	var seats int
	if err := tx.QueryRow(ctx, "SELECT seats FROM show WHERE id = 1").Scan(&seats); err != nil {
		return err
	}
	//@ The two buyers wait for each other here, so that the race happens every time.
	meet() // both have read the same number now
	_, err := tx.Exec(ctx, "UPDATE show SET seats = $1 WHERE id = 1", seats-1)
	return err
}

func lockFirst(tx pgx.Tx, meet func()) error {
	meet()
	var seats int
	//@ FOR UPDATE locks the row until the transaction ends.
	if err := tx.QueryRow(ctx, "SELECT seats FROM show WHERE id = 1 FOR UPDATE").Scan(&seats); err != nil {
		return err
	}
	_, err := tx.Exec(ctx, "UPDATE show SET seats = $1 WHERE id = 1", seats-1)
	return err
}

func oneStatement(tx pgx.Tx, meet func()) error {
	meet()
	//@ The database reads and writes in one step.
	_, err := tx.Exec(ctx, "UPDATE show SET seats = seats - 1 WHERE id = 1")
	return err
}

// buy buys one seat and returns a note for every try that the database refused.
func buy(s style, level pgx.TxIsoLevel, meet func()) (notes []string) {
	c, err := pgx.Connect(ctx, dsn)
	must(err)
	defer c.Close(ctx)
	for range 3 {
		//@ The isolation level says how strictly this transaction is kept apart from others.
		err := pgx.BeginTxFunc(ctx, c, pgx.TxOptions{IsoLevel: level}, func(tx pgx.Tx) error { return s(tx, meet) })
		var refused *pgconn.PgError
		if errors.As(err, &refused) && refused.Code == "40001" {
			//@ A refused transaction is not a disaster. It is tried again from the start.
			notes = append(notes, fmt.Sprintf("%s %s, so it tries again", refused.Code, refused.Message))
			continue
		}
		must(err)
		break
	}
	return notes
}

func main() {
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)
	_, err = db.Exec(ctx, "CREATE TABLE show (id integer PRIMARY KEY, seats integer NOT NULL); INSERT INTO show VALUES (1, 10)")
	must(err)
	for _, v := range []struct {
		label string
		style style
		level pgx.TxIsoLevel
	}{
		{"read, then write", readThenWrite, pgx.ReadCommitted},
		{"read with FOR UPDATE", lockFirst, pgx.ReadCommitted},
		{"one UPDATE statement", oneStatement, pgx.ReadCommitted},
		{"read, then write, REPEATABLE READ", readThenWrite, pgx.RepeatableRead},
	} {
		//@ Each version starts with 10 seats and sells two of them.
		_, err := db.Exec(ctx, "UPDATE show SET seats = 10 WHERE id = 1")
		must(err)
		var here, buyers sync.WaitGroup
		here.Add(2)
		notes := make([][]string, 2)
		for i := range notes {
			buyers.Go(func() {
				arrive := sync.OnceFunc(here.Done) // a second try does not report itself again
				notes[i] = buy(v.style, v.level, func() { arrive(); here.Wait() })
			})
		}
		buyers.Wait()
		var left int
		must(db.QueryRow(ctx, "SELECT seats FROM show WHERE id = 1").Scan(&left))
		verdict := "correct"
		if left != 8 {
			verdict = "ONE SALE WAS LOST"
		}
		fmt.Printf("%-35s 2 sold, %d left   %s\n", v.label, left, verdict)
		for _, note := range append(notes[0], notes[1]...) {
			fmt.Println("    one buyer got", note)
		}
	}
}
