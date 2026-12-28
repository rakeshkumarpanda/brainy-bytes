//@note pgx.BeginFunc runs a function in a transaction. If the function returns an error, everything is taken back. The crash is such an error, errCrash. A connection and a transaction both have Exec and Query, so one small interface fits both ways.
// 1,000 clicks lie in a log. The counter that reads them falls over three times. Two ways to remember how far it came.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"math/rand/v2"
	"os"
	"slices"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

type click struct{ id, ad, minute int } // the minute in which it happened

type key struct{ ad, minute int }

const batchSize = 100

var errCrash = errors.New("crash")

// database is a connection or a transaction.
type database interface {
	Exec(ctx context.Context, sql string, args ...any) (pgconn.CommandTag, error)
	Query(ctx context.Context, sql string, args ...any) (pgx.Rows, error)
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func addUp(ctx context.Context, db database, batch []click, dedupe bool) error {
	if dedupe { // only clicks whose id is new count
		var ids []int
		for _, c := range batch {
			ids = append(ids, c.id)
		}
		//@ Only ids that are new come back from this command.
		rows, _ := db.Query(ctx, "INSERT INTO seen SELECT unnest($1::int[]) ON CONFLICT DO NOTHING RETURNING click_id", ids)
		fresh, err := pgx.CollectRows(rows, pgx.RowTo[int]) // an error of Query comes out here
		if err != nil {
			return err
		}
		batch = slices.DeleteFunc(slices.Clone(batch), func(c click) bool { return !slices.Contains(fresh, c.id) })
	}
	sums := map[key]int{}
	for _, c := range batch {
		sums[key{c.ad, c.minute}]++
	}
	for k, n := range sums {
		_, err := db.Exec(ctx, `INSERT INTO per_minute VALUES ($1, $2, $3)
			ON CONFLICT (ad, minute) DO UPDATE SET clicks = per_minute.clicks + excluded.clicks`, k.ad, k.minute, n)
		if err != nil {
			return err
		}
	}
	return nil
}

type counter struct {
	db      *pgx.Conn
	clicks  []click // the log
	crashes map[int]bool
}

func (c *counter) step(ctx context.Context, at int, together, dedupe bool) error {
	work := func(db database) error {
		if err := addUp(ctx, db, c.clicks[at:min(at+batchSize, len(c.clicks))], dedupe); err != nil {
			return err
		}
		if c.crashes[at] {
			//@ In the careless way the sums are saved now, and the place is not.
			delete(c.crashes, at)
			return errCrash
		}
		_, err := db.Exec(ctx, "UPDATE progress SET next = $1", at+batchSize)
		return err
	}
	if together {
		//@ One stroke of the pen: the sums, the ids and the place, both or none.
		return pgx.BeginFunc(ctx, c.db, func(tx pgx.Tx) error { return work(tx) })
	}
	return work(c.db)
}

func (c *counter) count(ctx context.Context, name string, together, dedupe bool) {
	_, err := c.db.Exec(ctx, "TRUNCATE per_minute, progress, seen; INSERT INTO progress VALUES ('clicks', 0)")
	must(err)
	c.crashes = map[int]bool{200: true, 500: true, 900: true}
	restarts := 0
	for at := 0; at < len(c.clicks); {
		err := c.step(ctx, at, together, dedupe)
		if errors.Is(err, errCrash) {
			restarts++ // a new process starts and reads the table progress
		} else {
			must(err)
		}
		must(c.db.QueryRow(ctx, "SELECT next FROM progress").Scan(&at))
	}
	var total int
	must(c.db.QueryRow(ctx, "SELECT sum(clicks) FROM per_minute").Scan(&total))
	fmt.Printf("%-38s %d restarts, %5d clicks on the bill\n", name, restarts, total)
}

func main() {
	ctx := context.Background()
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	for _, table := range []string{
		//@ The sums, one row for each advertisement and minute.
		"per_minute (ad int, minute int, clicks int NOT NULL, PRIMARY KEY (ad, minute))",
		//@ The notebook: how far have we read.
		"progress (name text PRIMARY KEY, next int NOT NULL)",
		//@ Every click id that was counted.
		"seen (click_id int PRIMARY KEY)",
	} {
		_, err = db.Exec(ctx, "CREATE TABLE "+table)
		must(err)
	}

	random := rand.New(rand.NewPCG(7, 7))
	c := &counter{db: db}
	for n := range 1000 {
		c.clicks = append(c.clicks, click{n, random.IntN(5), random.IntN(3)})
	}
	//@ 40 clicks are in the log twice.
	for _, n := range random.Perm(1000)[:40] { // 40 phones got no answer and sent their click again
		c.clicks = append(c.clicks, c.clicks[n])
	}

	different := map[int]bool{}
	for _, one := range c.clicks {
		different[one.id] = true
	}
	fmt.Println("true number of clicks:", len(different), "  lines in the log:", len(c.clicks))
	c.count(ctx, "place saved after the sums", false, false)
	c.count(ctx, "place and sums in one transaction", true, false)
	c.count(ctx, "the same, and each click id once", true, true)
}
