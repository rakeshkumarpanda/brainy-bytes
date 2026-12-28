package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

var errCrash = errors.New("the machine lost power")

var sent []string // what the mail service has received

func send(text string) { sent = append(sent, text) }

// Each way saves a transfer and announces it. With crash=true the program dies between the two steps.
func mailFirst(ctx context.Context, pool *pgxpool.Pool, crash bool) error {
	return pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, "INSERT INTO transfers (amount) VALUES (30)"); err != nil {
			return err
		}
		send("30 rupees moved")
		if crash {
			return errCrash // no commit any more
		}
		return nil
	})
}

func commitFirst(ctx context.Context, pool *pgxpool.Pool, crash bool) error {
	if _, err := pool.Exec(ctx, "INSERT INTO transfers (amount) VALUES (30)"); err != nil {
		return err
	}
	if crash {
		return errCrash // nobody remembers the mail
	}
	send("30 rupees moved")
	return nil
}

func withOutbox(ctx context.Context, pool *pgxpool.Pool, crash bool) error {
	return pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, "INSERT INTO transfers (amount) VALUES (30)"); err != nil {
			return err
		}
		if crash {
			return errCrash
		}
		_, err := tx.Exec(ctx, "INSERT INTO outbox (body) VALUES ('30 rupees moved')")
		return err
	})
}

// relay sends what waits in the outbox, oldest first, and marks it.
func relay(ctx context.Context, pool *pgxpool.Pool) error {
	rows, err := pool.Query(ctx, "SELECT id, body FROM outbox WHERE sent_at IS NULL ORDER BY id")
	if err != nil {
		return err
	}
	type message struct {
		ID   int64
		Body string
	}
	list, err := pgx.CollectRows(rows, pgx.RowToStructByName[message])
	if err != nil {
		return err
	}
	for _, m := range list {
		send(m.Body)
		if _, err := pool.Exec(ctx, "UPDATE outbox SET sent_at = now() WHERE id = $1", m.ID); err != nil {
			return err
		}
	}
	return nil
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	pool.Exec(ctx, "CREATE TABLE transfers (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, amount bigint NOT NULL)")
	pool.Exec(ctx, "CREATE TABLE outbox (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, body text NOT NULL, sent_at timestamptz)")

	ways := []struct {
		name string
		do   func(context.Context, *pgxpool.Pool, bool) error
	}{{"mail, then commit", mailFirst}, {"commit, then mail", commitFirst}, {"outbox", withOutbox}}

	fmt.Println("way                 crash   transfers  mails")
	for _, w := range ways {
		for _, crash := range []bool{false, true} {
			pool.Exec(ctx, "TRUNCATE transfers, outbox")
			sent = nil
			w.do(ctx, pool, crash)
			if err := relay(ctx, pool); err != nil { // the relay runs after every restart
				log.Fatal(err)
			}
			var n int
			pool.QueryRow(ctx, "SELECT count(*) FROM transfers").Scan(&n)
			verdict := "ok"
			if n != len(sent) {
				verdict = "WRONG"
			}
			fmt.Printf("%-19s %-7v %-10d %-6d %s\n", w.name, crash, n, len(sent), verdict)
		}
	}
}
