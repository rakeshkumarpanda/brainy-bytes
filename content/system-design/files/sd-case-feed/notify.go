// 8.2 News feed and notifications
// Program "notify" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run notify.go.

// Notifications on a real Postgres: a repeated event, a bundle of likes, and a worker that dies at the worst moment.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"maps"
	"os"
	"slices"

	"github.com/jackc/pgx/v5"
)

var (
	ctx    = context.Background()
	db     *pgx.Conn
	screen = map[string]string{} // what the phone shows: one line for each collapse id
	sounds = 0
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func run(sql string, values ...any) {
	_, err := db.Exec(ctx, sql, values...)
	must(err)
}

func event(eventID, user, topic, who string) {
	must(pgx.BeginFunc(ctx, db, func(tx pgx.Tx) error { // both rows or none
		fresh, err := tx.Exec(ctx, "INSERT INTO seen VALUES ($1) ON CONFLICT DO NOTHING", eventID)
		if err != nil {
			return err
		}
		if fresh.RowsAffected() == 0 {
			fmt.Printf("  %s known already, nothing to do\n", eventID)
			return nil
		}
		var n int
		err = tx.QueryRow(ctx, `
			INSERT INTO notice (user_id, topic, people, last_who) VALUES ($1, $2, 1, $3)
			ON CONFLICT (user_id, topic) WHERE state = 'waiting'
			DO UPDATE SET people = notice.people + 1, last_who = excluded.last_who
			RETURNING people`, user, topic, who).Scan(&n)
		if err != nil {
			return err
		}
		fmt.Printf("  %s %s likes %s: the bundle holds %d\n", eventID, who, topic, n)
		return nil
	}))
}

func pushService(collapseID, text string) {
	sounds++
	screen[collapseID] = text
}

func worker(name string, dies bool) {
	var number, people int
	var user, topic, who string
	err := db.QueryRow(ctx, `
		SELECT id, user_id, topic, people, last_who FROM notice
		WHERE state = 'waiting' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED`).Scan(&number, &user, &topic, &people, &who)
	if errors.Is(err, pgx.ErrNoRows) {
		fmt.Printf("  %s: nothing waits\n", name)
		return
	}
	must(err)
	text := fmt.Sprintf("%s and %d others like %s", who, people-1, topic)
	if people == 1 {
		text = fmt.Sprintf("%s likes %s", who, topic)
	}
	pushService(user+"/"+topic, text)
	fmt.Printf("  %s sent: %s\n", name, text)
	if dies {
		fmt.Printf("  %s dies before it can write that down\n", name)
		return
	}
	run("UPDATE notice SET state = 'sent' WHERE id = $1", number)
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	defer db.Close(ctx)
	run("CREATE TABLE seen (event_id text PRIMARY KEY)")
	run(`CREATE TABLE notice (
		id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
		user_id text, topic text, people int, last_who text, state text DEFAULT 'waiting')`)
	run("CREATE UNIQUE INDEX one_open_bundle ON notice (user_id, topic) WHERE state = 'waiting'")

	fmt.Println("events arrive")
	event("e1", "ben", "your photo", "asha")
	event("e2", "ben", "your photo", "carl")
	event("e2", "ben", "your photo", "carl")
	event("e3", "ben", "your photo", "dev")
	fmt.Println("the workers")
	worker("worker 1", true)
	worker("worker 2", false)
	worker("worker 2", false)
	fmt.Printf("the phone of Ben made %d sounds and shows %q\n", sounds, slices.Collect(maps.Values(screen)))
}
