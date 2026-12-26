package main

import (
	"context"
	"crypto/rand"
	"errors"
	"log/slog"
	"net/http"
	"os"
	"time"

	"github.com/gin-gonic/gin"
)

type ctxKey struct{}

// logger gives the logger of this request, which already knows the request id.
func logger(ctx context.Context) *slog.Logger {
	if l, ok := ctx.Value(ctxKey{}).(*slog.Logger); ok {
		return l
	}
	return slog.Default()
}

// Log writes one line for each request, when it is over.
func Log(base *slog.Logger) gin.HandlerFunc {
	return func(c *gin.Context) {
		start := time.Now()
		id := c.GetHeader("X-Request-ID")
		if id == "" || len(id) > 64 {
			id = rand.Text()
		}
		c.Header("X-Request-ID", id)
		l := base.With("request_id", id)
		c.Request = c.Request.WithContext(context.WithValue(c.Request.Context(), ctxKey{}, l))

		c.Next()

		level := slog.LevelInfo
		if c.Writer.Status() >= 500 {
			level = slog.LevelError
		}
		l.Log(c.Request.Context(), level, "request",
			"method", c.Request.Method, "route", c.FullPath(), "status", c.Writer.Status(),
			"ms", time.Since(start).Milliseconds(), "bytes", c.Writer.Size())
	}
}

func transfer(ctx context.Context, from, to string) error {
	if to == "nobody" {
		logger(ctx).Warn("transfer refused", "from", from, "to", to, "reason", "no such account")
		return errors.New("account not found")
	}
	return nil
}

func main() {
	base := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	r := gin.New()
	r.Use(Log(base), gin.Recovery())
	r.POST("/transfers/:to", func(c *gin.Context) {
		if err := transfer(c.Request.Context(), "asha", c.Param("to")); err != nil {
			c.JSON(http.StatusNotFound, gin.H{"error": err.Error()})
			return
		}
		c.JSON(http.StatusCreated, gin.H{"ok": true})
	})
	serve(r)
}
