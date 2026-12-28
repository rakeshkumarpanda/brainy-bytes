package main

import (
	"context"
	"embed"
	"errors"
	"fmt"
	"io/fs"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"example.com/bank/db"
	"github.com/exaring/otelpgx"
	"github.com/gin-gonic/gin"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/jackc/pgx/v5/stdlib"
	"github.com/pressly/goose/v3"
	"go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin"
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
	if err := run(); err != nil {
		slog.Error("stopped", "err", err)
		os.Exit(1)
	}
}

func run() error {
	cfg, err := loadConfig(os.Getenv)
	if err != nil {
		return err
	}
	slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: cfg.LogLevel})))
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	stopTracing := startTracing()
	defer stopTracing(context.Background()) // last of all, so that the final spans are sent

	pc, err := pgxpool.ParseConfig(string(cfg.DatabaseURL))
	if err != nil {
		return errors.New("DATABASE_URL cannot be read") // the text of err could hold the password
	}
	pc.ConnConfig.Tracer = otelpgx.NewTracer() // a span for each query
	pool, err := pgxpool.NewWithConfig(ctx, pc)
	if err != nil {
		return err
	}
	defer pool.Close()
	if err := migrate(ctx, pool); err != nil {
		return fmt.Errorf("migrations: %w", err)
	}
	q := db.New(pool)
	jobs, err := newJobs(ctx, pool, &ReceiptWorker{q: q, send: logMail})
	if err != nil {
		return fmt.Errorf("jobs: %w", err)
	}
	// the workers must not end with ctx, they are stopped below
	if err := jobs.Start(context.WithoutCancel(ctx)); err != nil {
		return fmt.Errorf("jobs: %w", err)
	}

	s, h := &Server{pool: pool, q: q, jobs: jobs}, &health{pool: pool}
	r := gin.New()
	r.GET("/livez", gin.WrapF(h.livez))
	r.GET("/readyz", gin.WrapF(h.readyz))
	r.Use(otelgin.Middleware("bank"), gin.Recovery())
	r.POST("/accounts", s.postAccount)
	r.GET("/accounts", s.getAccounts)
	r.POST("/transfers", s.postTransfer)

	api := &http.Server{Addr: fmt.Sprintf(":%d", cfg.Port), Handler: r, ReadHeaderTimeout: 5 * time.Second}
	admin := adminServer(fmt.Sprintf(":%d", cfg.AdminPort), newRegistry(pool))
	failed := make(chan error, 2)
	go func() { failed <- api.ListenAndServe() }()
	go func() { failed <- admin.ListenAndServe() }()
	slog.Info("started", "port", cfg.Port, "admin_port", cfg.AdminPort, "database", cfg.DatabaseURL)

	select {
	case err := <-failed: // for example, the port is taken
		return err
	case <-ctx.Done():
	}

	h.closing.Store(true)
	slog.Info("closing: not ready any more", "wait", cfg.DrainDelay.String())
	time.Sleep(cfg.DrainDelay) // the load balancer notices and sends no new requests

	end, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	err = errors.Join(api.Shutdown(end), jobs.Stop(end), admin.Shutdown(end))
	slog.Info("closed", "err", err)
	return err
}
