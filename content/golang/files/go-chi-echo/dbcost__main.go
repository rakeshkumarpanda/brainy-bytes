package main

import (
	"context"
	"embed"
	"io/fs"
	"log"
	"os"
	"time"

	"example.com/bank/db"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/jackc/pgx/v5/stdlib"
	"github.com/pressly/goose/v3"
)

//go:embed migrations/*.sql
var migrations embed.FS

func migrate(ctx context.Context, pool *pgxpool.Pool) error {
	sub, err := fs.Sub(migrations, "migrations")
	if err != nil {
		return err
	}
	p, err := goose.NewProvider(goose.DialectPostgres, stdlib.OpenDBFromPool(pool), sub)
	if err != nil {
		return err
	}
	_, err = p.Up(ctx)
	return err
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	if err := migrate(ctx, pool); err != nil {
		log.Fatal("migrations: ", err)
	}
	q := db.New(pool)
	jobs, err := newJobs(ctx, pool, &ReceiptWorker{q: q, send: logMail})
	if err != nil {
		log.Fatal("jobs: ", err)
	}
	for _, a := range []db.CreateAccountParams{{Owner: "asha", Balance: 100}, {Owner: "ravi", Balance: 50}} {
		if _, err := q.CreateAccount(ctx, a); err != nil {
			log.Print("account: ", err) // exists already from an earlier start
		}
	}
	if err := jobs.Start(ctx); err != nil {
		log.Fatal("jobs: ", err)
	}

	serve(newChi(pgBank{&Server{pool: pool, q: q, jobs: jobs}})) // newStd or newEcho would fit as well

	stop, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := jobs.Stop(stop); err != nil {
		log.Print("jobs: ", err)
	}
}
