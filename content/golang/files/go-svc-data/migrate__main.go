package main

import (
	"context"
	"embed"
	"fmt"
	"io/fs"
	"log"
	"os"

	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/jackc/pgx/v5/stdlib"
	"github.com/pressly/goose/v3"
)

//go:embed migrations/*.sql
var good embed.FS

//go:embed broken/*.sql
var broken embed.FS

func migrate(ctx context.Context, pool *pgxpool.Pool, files embed.FS, dir string) {
	sub, _ := fs.Sub(files, dir)
	db := stdlib.OpenDBFromPool(pool)
	defer db.Close()
	p, err := goose.NewProvider(goose.DialectPostgres, db, sub)
	if err != nil {
		log.Fatal(err)
	}
	results, err := p.Up(ctx)
	for _, r := range results {
		fmt.Printf("  up %s\n", r.Source.Path)
	}
	if err != nil {
		fmt.Println("  error:", err)
	}
	v, _ := p.GetDBVersion(ctx)
	fmt.Println("  database is at version", v)
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()

	fmt.Println("first deploy:")
	migrate(ctx, pool, good, "migrations")

	fmt.Println("second deploy, nothing new:")
	migrate(ctx, pool, good, "migrations")

	pool.Exec(ctx, "INSERT INTO accounts (owner, balance) VALUES ('asha', 100), ('ravi', 50)")

	fmt.Println("third deploy, with a migration that cannot work on existing rows:")
	migrate(ctx, pool, broken, "broken")

	var cols int
	pool.QueryRow(ctx, "SELECT count(*) FROM information_schema.columns WHERE table_name = 'accounts' AND column_name = 'email'").Scan(&cols)
	fmt.Println("email columns after the failed migration:", cols)
}
