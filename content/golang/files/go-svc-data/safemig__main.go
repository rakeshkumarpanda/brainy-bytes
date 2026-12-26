package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"testing/fstest"

	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/jackc/pgx/v5/stdlib"
	"github.com/pressly/goose/v3"
)

var files = fstest.MapFS{
	"00001_accounts.sql": {Data: []byte("-- +goose Up\nCREATE TABLE accounts (id int PRIMARY KEY, owner text NOT NULL);\nINSERT INTO accounts VALUES (1, 'asha'), (2, 'ravi');\n")},
	"00002_expand.sql":   {Data: []byte("-- +goose Up\nALTER TABLE accounts ADD COLUMN email text;\n")},
	"00003_fill.sql":     {Data: []byte("-- +goose Up\nUPDATE accounts SET email = owner || '@example.com' WHERE email IS NULL;\n")},
	"00004_contract.sql": {Data: []byte("-- +goose Up\nALTER TABLE accounts ALTER COLUMN email SET NOT NULL;\n")},
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	p, err := goose.NewProvider(goose.DialectPostgres, stdlib.OpenDBFromPool(pool), files)
	if err != nil {
		log.Fatal(err)
	}

	oldInsert := func(id int64) error { // the old program is still running and knows nothing about email
		_, err := pool.Exec(ctx, "INSERT INTO accounts (id, owner) VALUES ($1, 'new')", id)
		return err
	}
	for v := int64(1); v <= 3; v++ { // one step for each release
		if _, err := p.UpTo(ctx, v); err != nil {
			log.Fatal(err)
		}
		fmt.Printf("version %d: insert by the old program: %v\n", v, oldInsert(10+v))
	}

	_, err = p.UpTo(ctx, 4)
	fmt.Println("contract too early:", err)

	// now every old program is stopped, so nobody writes empty emails any more
	pool.Exec(ctx, "UPDATE accounts SET email = owner || '@example.com' WHERE email IS NULL")
	_, err = p.UpTo(ctx, 4)
	fmt.Println("contract after a last fill:", err)
	fmt.Println("version 4: insert by the old program:", oldInsert(14))
}
