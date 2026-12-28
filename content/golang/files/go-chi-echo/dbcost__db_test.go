package main

import (
	"context"
	"log/slog"
	"net/http/httptest"
	"os"
	"testing"

	"example.com/bank/db"
	"github.com/jackc/pgx/v5/pgxpool"
)

func BenchmarkGetAccount(b *testing.B) {
	slog.SetLogLoggerLevel(slog.LevelError)
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		b.Fatal(err)
	}
	defer pool.Close()
	if err := migrate(ctx, pool); err != nil {
		b.Fatal(err)
	}
	q := db.New(pool)
	q.CreateAccount(ctx, db.CreateAccountParams{Owner: "asha", Balance: 100})

	for _, c := range []struct {
		name string
		bank Bank
	}{{"memory", newMemBank()}, {"postgres", pgBank{&Server{pool: pool, q: q}}}} {
		b.Run(c.name, func(b *testing.B) {
			h := newChi(c.bank)
			for b.Loop() {
				rec := httptest.NewRecorder()
				h.ServeHTTP(rec, httptest.NewRequest("GET", "/accounts/1", nil))
				if rec.Code != 200 {
					b.Fatal(rec.Code, rec.Body)
				}
			}
		})
	}
}
