package main

import (
	"context"
	"embed"
	"errors"
	"io/fs"
	"log"
	"net/http"
	"os"
	"time"

	"example.com/bank/db"
	"github.com/gin-gonic/gin"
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

func fail(c *gin.Context, err error) {
	if errors.Is(err, errKeyReused) {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"error": err.Error()})
		return
	}
	code, msg := statusOf(err)
	if code == http.StatusInternalServerError {
		log.Printf("db error: %v", err)
	}
	c.JSON(code, gin.H{"error": msg})
}

func (s *Server) postAccount(c *gin.Context) {
	var in struct {
		Owner   string `json:"owner" binding:"required"`
		Balance int64  `json:"balance" binding:"gte=0"`
	}
	if err := c.ShouldBindJSON(&in); err != nil {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"error": "owner is required, balance must be 0 or more"})
		return
	}
	a, err := s.q.CreateAccount(c.Request.Context(), db.CreateAccountParams{Owner: in.Owner, Balance: in.Balance})
	if err != nil {
		fail(c, err)
		return
	}
	c.JSON(http.StatusCreated, gin.H{"id": a.ID, "owner": a.Owner, "balance": a.Balance})
}

func (s *Server) getAccounts(c *gin.Context) {
	all, err := s.q.ListAccounts(c.Request.Context())
	if err != nil {
		fail(c, err)
		return
	}
	out := make([]gin.H, 0, len(all))
	for _, a := range all {
		out = append(out, gin.H{"id": a.ID, "owner": a.Owner, "balance": a.Balance})
	}
	c.JSON(http.StatusOK, out)
}

func (s *Server) postTransfer(c *gin.Context) {
	key := c.GetHeader("Idempotency-Key")
	if key == "" || len(key) > 255 {
		c.JSON(http.StatusBadRequest, gin.H{"error": "send an Idempotency-Key header with 1 to 255 characters"})
		return
	}
	var in struct {
		From   int64 `json:"from" binding:"required"`
		To     int64 `json:"to" binding:"required,nefield=From"`
		Amount int64 `json:"amount" binding:"required,gt=0"`
	}
	if err := c.ShouldBindJSON(&in); err != nil {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"error": "from, to and a positive amount are required"})
		return
	}
	t, replay, err := s.Transfer(c.Request.Context(), key, in.From, in.To, in.Amount)
	if err != nil {
		fail(c, err)
		return
	}
	if replay {
		c.Header("Idempotent-Replayed", "true")
	}
	c.JSON(http.StatusCreated, gin.H{"id": t.ID, "from": t.FromID, "to": t.ToID, "amount": t.Amount})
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
	s := &Server{pool: pool, q: q, jobs: jobs}

	r := gin.New()
	r.Use(gin.Recovery())
	r.POST("/accounts", s.postAccount)
	r.GET("/accounts", s.getAccounts)
	r.POST("/transfers", s.postTransfer)

	if err := jobs.Start(ctx); err != nil {
		log.Fatal("jobs: ", err)
	}
	serve(r) // comes back after Ctrl+C or SIGTERM, when the open requests are done

	stop, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := jobs.Stop(stop); err != nil {
		log.Print("jobs: ", err)
	}
	log.Print("workers stopped")
}
