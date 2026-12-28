//@note The two workers are goroutines with a connection of their own. The first WaitGroup lets both of them read before anybody writes.
// An account that is stored as the list of what happened to it.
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

var ctx = context.Background()

// Account is the state, and also the data of an event. pgx writes it into a jsonb column and reads it back.
type Account struct {
	Rupees int `json:"rupees"`
}

type event struct {
	version int
	kind    string
	data    Account
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	return db
}

func execute(db *pgx.Conn, sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

// apply is the only place that knows what an event means.
//@ All knowledge about the meaning of events is here.
func apply(state Account, e event) Account {
	switch e.kind {
	case "Opened", "PaidIn":
		state.Rupees += e.data.Rupees
	case "PaidOut":
		state.Rupees -= e.data.Rupees
	}
	//@ Old programs must survive new kinds of events.
	return state // a type we do not know changes nothing
}

func eventsAfter(db *pgx.Conn, stream string, version int) []event {
	rows, err := db.Query(ctx, "SELECT version, type, data FROM event WHERE stream = $1 AND version > $2 ORDER BY version", stream, version)
	must(err)
	events, err := pgx.CollectRows(rows, func(row pgx.CollectableRow) (e event, err error) {
		return e, row.Scan(&e.version, &e.kind, &e.data)
	})
	must(err)
	return events
}

func load(db *pgx.Conn, stream string, useSnapshot bool) (state Account, version int) {
	if useSnapshot {
		//@ Begin at the snapshot in place of an empty state.
		err := db.QueryRow(ctx, "SELECT version, state FROM snapshot WHERE stream = $1", stream).Scan(&version, &state)
		if !errors.Is(err, pgx.ErrNoRows) {
			must(err)
		}
	}
	for _, e := range eventsAfter(db, stream, version) {
		state, version = apply(state, e), e.version
	}
	return state, version
}

func add(db *pgx.Conn, stream string, expected int, kind string, rupees int) error {
	//@ I have seen everything up to expected, so mine is the next number.
	_, err := db.Exec(ctx, "INSERT INTO event (stream, version, type, data) VALUES ($1, $2, $3, $4)",
		stream, expected+1, kind, Account{rupees})
	return err
}

// payOut loads, decides and writes. If somebody else was quicker, it begins again.
func payOut(rupees int, reading *sync.WaitGroup) string {
	db := connect()
	defer db.Close(ctx)
	for attempt := 1; ; attempt++ {
		state, version := load(db, "acc-1", true)
		if attempt == 1 {
			//@ For the demonstration both read before anybody writes.
			reading.Done()
			reading.Wait() // both have read the same state
		}
		if state.Rupees < rupees {
			return fmt.Sprintf("refused at try %d, only %d left", attempt, state.Rupees)
		}
		err := add(db, "acc-1", version, "PaidOut", rupees)
		if err == nil {
			return fmt.Sprintf("paid at try %d", attempt)
		}
		//@ Somebody else wrote this number. Load again and decide again.
		var refused *pgconn.PgError
		if !errors.As(err, &refused) || refused.Code != "23505" { // 23505: the version is taken
			log.Fatal(err)
		}
	}
}

func main() {
	db := connect()
	defer db.Close(ctx)
	//@ Only one event can be number 4 of an account.
	execute(db, `CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY, stream text, version int, type text, data jsonb,
		PRIMARY KEY (stream, version))`)
	execute(db, "CREATE TABLE snapshot (stream text PRIMARY KEY, version int, state jsonb)")

	must(add(db, "acc-1", 0, "Opened", 1000))
	must(add(db, "acc-1", 1, "PaidIn", 500))
	must(add(db, "acc-1", 2, "PaidOut", 300))
	show := func() {
		state, version := load(db, "acc-1", true)
		fmt.Printf("now: %+v at version %d\n", state, version)
	}
	show()

	notes := make([]string, 2)
	var reading, working sync.WaitGroup
	reading.Add(len(notes))
	for i := range notes {
		working.Go(func() { notes[i] = payOut(700, &reading) })
	}
	working.Wait()
	slices.Sort(notes)
	fmt.Printf("two want 700 at once: %q\n", notes)
	show()
	var past Account
	for _, e := range eventsAfter(db, "acc-1", 0) {
		fmt.Println("  ", e.version, e.kind, e.data.Rupees)
		//@ Play only the first two events.
		if e.version <= 2 {
			past = apply(past, e)
		}
	}
	fmt.Printf("after event 2 it was: %+v\n", past)

	//@ A second account with 50,000 events.
	execute(db, `INSERT INTO event (stream, version, type, data)
		SELECT 'acc-2', n, CASE WHEN n = 1 THEN 'Opened' ELSE 'PaidIn' END, '{"rupees": 1}' FROM generate_series(1, 50000) n`)
	start := time.Now()
	state, version := load(db, "acc-2", false)
	slow := time.Since(start)
	execute(db, "INSERT INTO snapshot VALUES ('acc-2', $1, $2)", version, state)
	must(add(db, "acc-2", version, "PaidIn", 5))
	start = time.Now()
	state2, version2 := load(db, "acc-2", true)
	quick := time.Since(start)
	fmt.Printf("50,000 events: %d rupees, with a snapshot one event more: %d at version %d\n", state.Rupees, state2.Rupees, version2)
	fmt.Println("the snapshot is more than 10 times quicker:", slow > 10*quick)
}
