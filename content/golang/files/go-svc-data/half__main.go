package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
)

// execer is the one method that a pool and a transaction have in common here.
type execer interface {
	Exec(ctx context.Context, sql string, args ...any) (pgconn.CommandTag, error)
}

func move(ctx context.Context, db execer, from, to, amount int) error {
	if _, err := db.Exec(ctx, "UPDATE accounts SET balance = balance - $1 WHERE id = $2", amount, from); err != nil {
		return err
	}
	tag, err := db.Exec(ctx, "UPDATE accounts SET balance = balance + $1 WHERE id = $2", amount, to)
	if err != nil {
		return err
	}
	if tag.RowsAffected() == 0 {
		return errors.New("no such account")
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
	pool.Exec(ctx, "CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL)")

	reset := func() {
		pool.Exec(ctx, "TRUNCATE accounts")
		pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 100), (2, 50)")
	}
	show := func(label string) {
		var total int
		pool.QueryRow(ctx, "SELECT sum(balance) FROM accounts").Scan(&total)
		fmt.Printf("%-28s all money together: %d\n", label, total)
	}

	reset()
	show("at the start")
	err = move(ctx, pool, 1, 99, 30)
	fmt.Println("without a transaction:", err)
	show("after the failed transfer")

	reset()
	err = pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error { return move(ctx, tx, 1, 99, 30) })
	fmt.Println("with a transaction:", err)
	show("after the failed transfer")

	// who sees what while a transaction is open
	tx, err := pool.Begin(ctx)
	if err != nil {
		log.Fatal(err)
	}
	defer tx.Rollback(ctx)
	move(ctx, tx, 1, 2, 30)
	var in, out int
	tx.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&in)
	pool.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&out)
	fmt.Println("before commit: inside", in, "outside", out)
	tx.Commit(ctx)
	pool.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&out)
	fmt.Println("after commit:  outside", out)
}
