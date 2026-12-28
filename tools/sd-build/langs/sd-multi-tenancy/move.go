//@note CopyFrom of pgx sends the rows with COPY. The shop runs in a goroutine with two connections of its own, because a connection serves one goroutine at a time. An atomic number counts the sales, since both sides read it, and closing the channel stop ends the shop.
// A large customer moves from the shared database into one of its own, while people go on working.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"sync/atomic"
	"time"

	"github.com/jackc/pgx/v5"
)

const (
	table = "CREATE TABLE item (tenant_id int, id int, stock int, PRIMARY KEY (tenant_id, id))"
	sell  = "UPDATE item SET stock = stock - 1 WHERE tenant_id = 2 AND id = $1"
)

type Item struct{ Tenant, ID, Stock int }

type Sums struct {
	rows, stock int
	fingerprint string
}

var (
	ctx  = context.Background()
	sold atomic.Int64
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect(database string) *pgx.Conn {
	config, err := pgx.ParseConfig(cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	config.Database = cmp.Or(database, config.Database)
	conn, err := pgx.ConnectConfig(ctx, config)
	must(err)
	return conn
}

// db is a connection or a transaction.
type db interface {
	Query(ctx context.Context, sql string, args ...any) (pgx.Rows, error)
	CopyFrom(ctx context.Context, table pgx.Identifier, columns []string, source pgx.CopyFromSource) (int64, error)
}

func ask[T any](c db, read pgx.RowToFunc[T], sql string, args ...any) []T {
	rows, err := c.Query(ctx, sql, args...)
	must(err)
	list, err := pgx.CollectRows(rows, read)
	must(err)
	return list
}

func run(c *pgx.Conn, sql string) int64 {
	done, err := c.Exec(ctx, sql)
	must(err)
	return done.RowsAffected()
}

func copyIn(c db, items []Item) {
	row := func(i int) ([]any, error) { return []any{items[i].Tenant, items[i].ID, items[i].Stock}, nil }
	_, err := c.CopyFrom(ctx, pgx.Identifier{"item"}, []string{"tenant_id", "id", "stock"}, pgx.CopyFromSlice(len(items), row))
	must(err)
}

// shop is the application: it sells one piece after another. It gives back the time of the slowest sale.
func shop(stop <-chan struct{}, result chan<- time.Duration) {
	a, b := connect(""), connect("own_house")
	defer a.Close(ctx)
	defer b.Close(ctx)
	var slowest time.Duration
	for n := 1; ; n = n%20_000 + 1 {
		select {
		case <-stop:
			result <- slowest
			return
		default:
		}
		start, place := time.Now(), ""
		must(pgx.BeginFunc(ctx, a, func(tx pgx.Tx) error { // FOR SHARE: nobody can move the home during this sale
			//@ Each sale holds the address of the customer while it runs. Many sales can do this at the same time.
			err := tx.QueryRow(ctx, "SELECT place FROM home WHERE tenant_id = 2 FOR SHARE").Scan(&place)
			if err == nil && place == "shared" {
				_, err = tx.Exec(ctx, sell, n)
			}
			return err
		}))
		if place == "own" {
			_, err := b.Exec(ctx, sell, n)
			must(err)
		}
		sold.Add(1)
		slowest = max(slowest, time.Since(start))
	}
}

// catchUp brings every touched row to its present state.
func catchUp(source pgx.Tx, own *pgx.Conn) int {
	//@ Take the slips and remove them. Those of sales that are still running are not visible yet and come in the next round.
	ids := ask(source, pgx.RowTo[int], "DELETE FROM touched WHERE tenant_id = 2 RETURNING id")
	items := ask(source, pgx.RowToStructByPos[Item], "SELECT * FROM item WHERE tenant_id = 2 AND id = ANY($1)", ids)
	must(pgx.BeginFunc(ctx, own, func(tx pgx.Tx) error {
		_, err := tx.Exec(ctx, "DELETE FROM item WHERE tenant_id = 2 AND id = ANY($1)", ids)
		if err == nil {
			copyIn(tx, items)
		}
		return err
	}))
	return len(ids)
}

func sums(c db) Sums {
	//@ Number, sum and a fingerprint of all rows.
	sql := "SELECT count(*), sum(stock), sum(hashint8(id::bigint * 1000 + stock))::text FROM item WHERE tenant_id = 2"
	return ask(c, func(row pgx.CollectableRow) (s Sums, err error) {
		err = row.Scan(&s.rows, &s.stock, &s.fingerprint)
		return s, err
	}, sql)[0]
}

func main() {
	old := connect("")
	defer old.Close(ctx)
	run(old, "DROP DATABASE IF EXISTS own_house WITH (FORCE)")
	run(old, "CREATE DATABASE own_house")
	own := connect("own_house")
	run(old, table)
	run(own, table)
	run(old, `
		INSERT INTO item SELECT t, n, 100 FROM generate_series(1, 3) t, generate_series(1, 20000) n;
		CREATE TABLE home (tenant_id int PRIMARY KEY, place text NOT NULL);
		INSERT INTO home VALUES (1, 'shared'), (2, 'shared'), (3, 'shared');
		CREATE TABLE touched (seq bigint GENERATED ALWAYS AS IDENTITY, tenant_id int, id int);
		CREATE FUNCTION note() RETURNS trigger LANGUAGE plpgsql AS $$
		BEGIN INSERT INTO touched (tenant_id, id) VALUES (COALESCE(NEW.tenant_id, OLD.tenant_id), COALESCE(NEW.id, OLD.id)); RETURN NULL; END $$;
		//@ The slips. They are written from the start, before the first row is copied.
		CREATE TRIGGER note AFTER INSERT OR UPDATE OR DELETE ON item FOR EACH ROW EXECUTE FUNCTION note();
	`)

	stop, result := make(chan struct{}), make(chan time.Duration)
	go shop(stop, result)
	last, copied := 0, 0
	for { // 1. copy in small pieces
		//@ Small pieces with a cursor, as in the chapter on API styles.
		items := ask(old, pgx.RowToStructByPos[Item], "SELECT * FROM item WHERE tenant_id = 2 AND id > $1 ORDER BY id LIMIT 2000", last)
		if len(items) == 0 {
			break
		}
		copyIn(own, items)
		last, copied = items[len(items)-1].ID, copied+len(items)
		time.Sleep(50 * time.Millisecond)
	}
	fmt.Printf("1 copied %d,%03d rows, and meanwhile the shop went on selling: %t\n", copied/1000, copied%1000, sold.Load() > 100)

	rounds := 0
	for rest := 21; rest > 20 && rounds < 50; rounds++ { // 2. catch up until almost nothing is left
		must(pgx.BeginFunc(ctx, old, func(tx pgx.Tx) error {
			rest = catchUp(tx, own)
			return nil
		}))
	}
	fmt.Println("2 caught up, the rest is small:", rounds < 50)

	must(pgx.BeginFunc(ctx, old, func(tx pgx.Tx) error { // 3. close the door for a moment
		//@ The locked door. It waits until all running sales are finished, and new ones wait outside.
		if _, err := tx.Exec(ctx, "SELECT 1 FROM home WHERE tenant_id = 2 FOR UPDATE"); err != nil {
			return err
		}
		catchUp(tx, own)
		a, b := sums(tx), sums(own)
		fmt.Println("3 both sides equal:", a == b)
		//@ Only equal sides allow the switch. Otherwise the door opens again at the old place.
		if a == b {
			_, err := tx.Exec(ctx, "UPDATE home SET place = 'own' WHERE tenant_id = 2")
			return err
		}
		return nil
	}))
	before := sold.Load()
	time.Sleep(500 * time.Millisecond)
	close(stop)
	slowest := <-result
	fmt.Println("4 the shop sells in the new house:", sold.Load() > before)
	fmt.Println("  sold pieces missing in the books:", int(sold.Load())-(2_000_000-sums(own).stock))
	fmt.Println("  slowest sale under half a second:", slowest < 500*time.Millisecond)
	fmt.Println("  the other customers did not move:", ask(old, pgx.RowTo[int], "SELECT count(*) FROM item WHERE tenant_id <> 2")[0], "rows")
	fmt.Println("5 days later, remove the old copy: ", run(old, "DELETE FROM item WHERE tenant_id = 2"), "rows")
	own.Close(ctx)
	run(old, "DROP DATABASE own_house WITH (FORCE)")
}
