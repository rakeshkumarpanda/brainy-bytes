// 8.6 Design ticket booking and flash sales
// Program "hold" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run hold.go.

// A seat is held for some minutes while the buyer pays. We move our own clock, the database is a real Postgres.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"strings"

	"github.com/jackc/pgx/v5"
)

const seconds = 600 // the length of a hold

var (
	ctx     = context.Background()
	db      *pgx.Conn
	errGone = errors.New("one of the seats is gone")
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func run(sql string) {
	_, err := db.Exec(ctx, sql)
	must(err)
}

// allOrNone changes all these seats or none of them, and says which of the two happened.
func allOrNone(seats []string, sql string, values pgx.NamedArgs) bool {
	err := pgx.BeginFunc(ctx, db, func(tx pgx.Tx) error {
		got, err := tx.Exec(ctx, sql, values)
		if err == nil && got.RowsAffected() < int64(len(seats)) {
			return errGone // an error makes BeginFunc give the other seats back
		}
		return err
	})
	if err != nil && !errors.Is(err, errGone) {
		log.Fatal(err)
	}
	return err == nil
}

// hold takes all seats or none. A hold that has run out counts as free, nobody has to clean up first.
func hold(who string, seats []string, now int) bool {
	return allOrNone(seats, `
		WITH mine AS (SELECT id FROM seat WHERE id = ANY(@seats)
		              AND (state = 'free' OR (state = 'held' AND until <= @now)) ORDER BY id FOR UPDATE)
		UPDATE seat SET state = 'held', holder = @who, until = @end FROM mine WHERE seat.id = mine.id`,
		pgx.NamedArgs{"seats": seats, "now": now, "who": who, "end": now + seconds})
}

// pay is called when the money has arrived. The seats are sold only if they still belong to this buyer.
func pay(who string, seats []string, now int) bool {
	return allOrNone(seats, `
		UPDATE seat SET state = 'sold', until = NULL
		WHERE id = ANY(@seats) AND holder = @who AND state = 'held' AND until > @now`,
		pgx.NamedArgs{"seats": seats, "who": who, "now": now})
}

func show(now int, what string, answer bool) {
	rows, err := db.Query(ctx, "SELECT id, state, coalesce(holder, ''), coalesce(until, 0) FROM seat ORDER BY id")
	must(err)
	var all []string
	var id, state, holder string
	var until int
	_, err = pgx.ForEachRow(rows, []any{&id, &state, &holder, &until}, func() error {
		text := state
		if state == "held" && until > now {
			text = "held by " + holder
		} else if state == "held" {
			text = "run out"
		}
		all = append(all, id+":"+text)
		return nil
	})
	must(err)
	word := "no"
	if answer {
		word = "yes"
	}
	fmt.Printf("%4d s  %-28s %-3s   %s\n", now, what, word, strings.Join(all, " "))
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	defer db.Close(ctx)
	run(`CREATE TABLE seat (id text PRIMARY KEY, state text NOT NULL DEFAULT 'free',
	                        holder text, until int, CHECK (state = 'free' OR holder IS NOT NULL))`)
	run("INSERT INTO seat (id) SELECT 'A' || n FROM generate_series(1, 5) n")

	show(0, "Asha holds A1 A2", hold("Asha", []string{"A1", "A2"}, 0))
	show(60, "Bela wants A2 A3", hold("Bela", []string{"A2", "A3"}, 60))
	show(90, "Bela holds A3 A4", hold("Bela", []string{"A3", "A4"}, 90))
	show(300, "Asha pays", pay("Asha", []string{"A1", "A2"}, 300))
	show(700, "Chen holds A3, Bela is late", hold("Chen", []string{"A3"}, 700))
	show(705, "Bela's money arrives", pay("Bela", []string{"A3", "A4"}, 705))
}
