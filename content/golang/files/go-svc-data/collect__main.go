package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

type Account struct {
	ID      int64
	Owner   string
	Balance int64
}

func rich(ctx context.Context, pool *pgxpool.Pool, min int64) ([]Account, error) {
	ctx, cancel := context.WithTimeout(ctx, 300*time.Millisecond)
	defer cancel()
	rows, err := pool.Query(ctx, "SELECT id, owner, balance FROM accounts WHERE balance >= $1 ORDER BY id", min)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByName[Account]) // reads all rows and closes them
}

func main() {
	ctx := context.Background()
	cfg, err := pgxpool.ParseConfig(os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	cfg.MaxConns = 1 // one forgotten connection would stop everything
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	pool.Exec(ctx, "CREATE TABLE accounts (id bigint, owner text, balance bigint)")
	pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 'asha', 100), (2, 'ravi', 50), (3, 'mina', 70)")

	for i := 1; i <= 3; i++ {
		list, err := rich(ctx, pool, 60)
		fmt.Println("query", i, list, err, "in use:", pool.Stat().AcquiredConns())
	}
}
