package main

import (
	"context"
	"embed"
	"io/fs"
	"log"
	"net/http"
	"os"

	"example.com/bank/db"
	"github.com/gin-gonic/gin"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/jackc/pgx/v5/stdlib"
	"github.com/pressly/goose/v3"
)

//go:embed migrations/*.sql
var migrations embed.FS

type Server struct {
	pool *pgxpool.Pool
	q    *db.Queries
}

// Transfer moves money inside one transaction. Any error rolls everything back.
func (s *Server) Transfer(ctx context.Context, from, to, amount int64) (db.Transfer, error) {
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return db.Transfer{}, err
	}
	defer tx.Rollback(ctx) // does nothing after a successful Commit

	q := s.q.WithTx(tx)
	// update the lower id first, so two opposite transfers never wait for each other in a circle
	first, second := db.AddBalanceParams{ID: from, Amount: -amount}, db.AddBalanceParams{ID: to, Amount: amount}
	if to < from {
		first, second = second, first
	}
	if _, err := q.AddBalance(ctx, first); err != nil {
		return db.Transfer{}, err
	}
	if _, err := q.AddBalance(ctx, second); err != nil {
		return db.Transfer{}, err
	}
	t, err := q.CreateTransfer(ctx, db.CreateTransferParams{FromID: from, ToID: to, Amount: amount})
	if err != nil {
		return db.Transfer{}, err
	}
	return t, tx.Commit(ctx)
}

func fail(c *gin.Context, err error) {
	code, msg := statusOf(err)
	if code == http.StatusInternalServerError {
		log.Printf("db error: %v", err)
	}
	c.JSON(code, gin.H{"error": msg})
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()

	sub, _ := fs.Sub(migrations, "migrations")
	p, err := goose.NewProvider(goose.DialectPostgres, stdlib.OpenDBFromPool(pool), sub)
	if err != nil {
		log.Fatal(err)
	}
	if _, err := p.Up(ctx); err != nil {
		log.Fatal("migrations: ", err)
	}

	s := &Server{pool: pool, q: db.New(pool)}
	r := gin.New()
	r.Use(gin.Recovery())

	r.POST("/accounts", func(c *gin.Context) {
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
		c.JSON(http.StatusCreated, a)
	})
	r.GET("/accounts", func(c *gin.Context) {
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
	})
	r.POST("/transfers", func(c *gin.Context) {
		var in struct {
			From   int64 `json:"from" binding:"required"`
			To     int64 `json:"to" binding:"required,nefield=From"`
			Amount int64 `json:"amount" binding:"required,gt=0"`
		}
		if err := c.ShouldBindJSON(&in); err != nil {
			c.JSON(http.StatusUnprocessableEntity, gin.H{"error": "from, to and a positive amount are required"})
			return
		}
		t, err := s.Transfer(c.Request.Context(), in.From, in.To, in.Amount)
		if err != nil {
			fail(c, err)
			return
		}
		c.JSON(http.StatusCreated, gin.H{"id": t.ID, "from": t.FromID, "to": t.ToID, "amount": t.Amount})
	})
	serve(r)
}
