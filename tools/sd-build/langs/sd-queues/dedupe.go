//@note The function pgx.BeginFunc runs a function inside a transaction. If the function returns an error, everything is taken back. The text and the table say two_steps, and in Go the function has the name twoSteps.
// The same message arrives twice. Three ways to handle it, on a real Postgres.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	ctx      = context.Background()
	db       *pgx.Conn
	errCrash = errors.New("the worker crashed")
)

// runner is the connection or an open transaction.
type runner interface {
	Exec(ctx context.Context, sql string, args ...any) (pgconn.CommandTag, error)
}

type handler func(id string, rupees int, crash bool) error

func pay(to runner, rupees int) error {
	//@ The dangerous kind of work: it adds, so twice is wrong.
	_, err := to.Exec(ctx, "UPDATE account SET rupees = rupees + $1 WHERE name = 'asha'", rupees)
	return err
}

func isNew(to runner, id string) (bool, error) {
	//@ Write the id down. If it is already there, nothing is inserted and RowsAffected is 0.
	tag, err := to.Exec(ctx, "INSERT INTO handled VALUES ($1) ON CONFLICT DO NOTHING", id)
	return tag.RowsAffected() == 1, err
}

func naive(id string, rupees int, crash bool) error {
	//@ No protection at all.
	if err := pay(db, rupees); err != nil {
		return err
	}
	if crash {
		return errCrash
	}
	return nil
}

func twoSteps(id string, rupees int, crash bool) error {
	fresh, err := isNew(db, id)
	if err != nil {
		return err
	}
	//@ The crash falls between the note and the work.
	if crash {
		return errCrash // the note is saved, the work is not
	}
	if fresh {
		return pay(db, rupees)
	}
	return nil
}

func oneTransaction(id string, rupees int, crash bool) error {
	//@ One transaction around both steps.
	return pgx.BeginFunc(ctx, db, func(tx pgx.Tx) error { // the note and the work are saved together or not at all
		fresh, err := isNew(tx, id)
		if err != nil {
			return err
		}
		if fresh {
			if err := pay(tx, rupees); err != nil {
				return err
			}
		}
		if crash {
			//@ A crash in here takes back both the money and the note.
			return errCrash
		}
		return nil
	})
}

func deliver(handle handler, crashes ...bool) (rupees int) {
	must(db.Exec(ctx, "TRUNCATE account, handled"))
	must(db.Exec(ctx, "INSERT INTO account VALUES ('asha', 0)"))
	//@ Each entry of the list is one delivery of the same message.
	for _, crash := range crashes {
		//@ After a crash the queue got no ack and will deliver again.
		if err := handle("msg-7", 500, crash); err != nil && !errors.Is(err, errCrash) {
			log.Fatal(err)
		}
	}
	if err := db.QueryRow(ctx, "SELECT rupees FROM account").Scan(&rupees); err != nil {
		log.Fatal(err)
	}
	return rupees
}

func must(_ pgconn.CommandTag, err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close(ctx)
	must(db.Exec(ctx, "CREATE TABLE account (name text PRIMARY KEY, rupees int)"))
	must(db.Exec(ctx, "CREATE TABLE handled (message_id text PRIMARY KEY)"))

	fmt.Println("asha should get 500 rupees")
	fmt.Println("handler            delivered twice   crash, then again")
	for _, h := range []struct {
		name   string
		handle handler
	}{{"naive", naive}, {"two_steps", twoSteps}, {"one_transaction", oneTransaction}} {
		fmt.Printf("%-18s %8d %19d\n", h.name, deliver(h.handle, false, false), deliver(h.handle, true, false))
	}
}
