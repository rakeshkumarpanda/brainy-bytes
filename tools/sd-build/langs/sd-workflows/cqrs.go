// One list of events, two pictures made from it. One is late, one is wrong and is painted again.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

var ctx = context.Background()

type event struct {
	nr   int
	kind string
	dish string
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func execute(db *pgx.Conn, sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

func happened(db *pgx.Conn, kind, dish string) (nr int) {
	row := db.QueryRow(ctx, "INSERT INTO event (type, data) VALUES ($1, $2) RETURNING nr", kind, map[string]string{"dish": dish})
	must(row.Scan(&nr))
	return nr
}

func counts(db *pgx.Conn, table string) map[string]int {
	rows, err := db.Query(ctx, "SELECT dish, sold FROM "+table)
	must(err)
	sold := map[string]int{}
	var dish string
	var pieces int
	_, err = pgx.ForEachRow(rows, []any{&dish, &pieces}, func() error {
		sold[dish] = pieces
		return nil
	})
	must(err)
	return sold
}

// picture reads the events in order and keeps one table. Table and place change in one transaction.
type picture struct {
	db             *pgx.Conn
	table          string
	countCancelled bool
}

func newPicture(db *pgx.Conn, table string, countCancelled bool) *picture {
	execute(db, "CREATE TABLE "+table+" (dish text PRIMARY KEY, sold int)")
	execute(db, "INSERT INTO place VALUES ($1, 0)", table)
	return &picture{db, table, countCancelled}
}

func (p *picture) place() (nr int) {
	must(p.db.QueryRow(ctx, "SELECT nr FROM place WHERE reader = $1", p.table).Scan(&nr))
	return nr
}

func (p *picture) catchUp(atMost int) (seen int) {
	//@ The table and the place change together, so nothing is counted twice after a crash.
	must(pgx.BeginFunc(ctx, p.db, func(tx pgx.Tx) error {
		rows, err := tx.Query(ctx, "SELECT nr, type, data->>'dish' FROM event WHERE nr > $1 ORDER BY nr LIMIT $2", p.place(), atMost)
		if err != nil {
			return err
		}
		events, err := pgx.CollectRows(rows, func(row pgx.CollectableRow) (e event, err error) {
			return e, row.Scan(&e.nr, &e.kind, &e.dish)
		})
		if err != nil || len(events) == 0 {
			return err
		}
		for _, e := range events {
			change := 1
			if e.kind == "Cancelled" {
				change = -1
				if p.countCancelled {
					//@ The cancellation is ignored. This is the mistake.
					change = 0
				}
			}
			sql := fmt.Sprintf("INSERT INTO %s VALUES ($1, $2) ON CONFLICT (dish) DO UPDATE SET sold = %s.sold + $2", p.table, p.table)
			if _, err := tx.Exec(ctx, sql, e.dish, change); err != nil {
				return err
			}
		}
		seen = len(events)
		//@ The same transaction as the counts.
		_, err = tx.Exec(ctx, "UPDATE place SET nr = $1 WHERE reader = $2", events[seen-1].nr, p.table)
		return err
	}))
	return seen
}

func main() {
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	execute(db, "CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, type text, data jsonb)")
	//@ How far each picture has read.
	execute(db, "CREATE TABLE place (reader text PRIMARY KEY, nr bigint)")

	sales := newPicture(db, "sales", true) // the programmer forgot that orders can be cancelled
	for _, dish := range []string{"dosa", "idli", "dosa", "vada", "dosa"} {
		happened(db, "Ordered", dish)
	}
	happened(db, "Cancelled", "dosa")
	sales.catchUp(1000)
	fmt.Println("picture:", counts(db, "sales"))

	//@ The write side returns the number of the new event.
	mine := happened(db, "Ordered", "idli")
	fmt.Printf("my order is event %d, the picture is at %d: %v\n", mine, sales.place(), counts(db, "sales"))
	//@ Wait for the picture, not for a fixed time.
	for sales.place() < mine { // wait until the picture has seen my own change
		sales.catchUp(1)
	}
	fmt.Printf("after waiting, the picture is at %d: %v\n", sales.place(), counts(db, "sales"))

	//@ A second picture, painted from event 1.
	better := newPicture(db, "sales_v2", false) // a new table beside the old one
	rounds := 0
	for better.catchUp(3) > 0 {
		rounds++
	}
	fmt.Printf("painted again in %d rounds: %v\n", rounds, counts(db, "sales_v2"))
	execute(db, "BEGIN")
	execute(db, "DROP TABLE sales")
	//@ Both changes become visible in one moment.
	execute(db, "ALTER TABLE sales_v2 RENAME TO sales")
	execute(db, "COMMIT")
	fmt.Println("readers now see:", counts(db, "sales"))
}
