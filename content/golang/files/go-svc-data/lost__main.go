package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"sync"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// readThenWrite reads the balance into Go, adds 10 and writes the sum back.
func readThenWrite(ctx context.Context, tx pgx.Tx, lock string) error {
	var b int
	if err := tx.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1"+lock).Scan(&b); err != nil {
		return err
	}
	_, err := tx.Exec(ctx, "UPDATE accounts SET balance = $1 WHERE id = 1", b+10)
	return err
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL")+"&pool_max_conns=10")
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	pool.Exec(ctx, "CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL)")
	pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 0)")

	ways := []struct {
		name string
		do   func(tx pgx.Tx) error
	}{
		{"read, add in Go, write", func(tx pgx.Tx) error { return readThenWrite(ctx, tx, "") }},
		{"the same with FOR UPDATE", func(tx pgx.Tx) error { return readThenWrite(ctx, tx, " FOR UPDATE") }},
		{"balance = balance + 10", func(tx pgx.Tx) error {
			_, err := tx.Exec(ctx, "UPDATE accounts SET balance = balance + 10 WHERE id = 1")
			return err
		}},
	}
	for _, w := range ways {
		pool.Exec(ctx, "UPDATE accounts SET balance = 0")
		var wg sync.WaitGroup
		for range 100 {
			wg.Go(func() {
				if err := pgx.BeginFunc(ctx, pool, w.do); err != nil {
					log.Print(err)
				}
			})
		}
		wg.Wait()
		var b int
		pool.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&b)
		fmt.Printf("%-26s 100 deposits of 10, balance %d\n", w.name, b)
	}
}
