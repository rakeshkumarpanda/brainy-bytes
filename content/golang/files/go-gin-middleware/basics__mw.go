package main

import (
	"crypto/rand"
	"encoding/hex"
	"io"
	"log/slog"
	"net/http"
	"regexp"
	"time"

	"github.com/gin-gonic/gin"
)

const headerID = "X-Request-Id"

var goodID = regexp.MustCompile(`^[A-Za-z0-9-]{8,64}$`)

// RequestID keeps a safe incoming id or makes a new one, stores it in the context and sends it back.
func RequestID() gin.HandlerFunc {
	return func(c *gin.Context) {
		id := c.GetHeader(headerID)
		if !goodID.MatchString(id) {
			b := make([]byte, 8)
			rand.Read(b)
			id = hex.EncodeToString(b)
		}
		c.Set("request_id", id)
		c.Header(headerID, id)
		c.Next()
	}
}

// Logger writes one JSON line per request, after the handlers ran.
func Logger(log *slog.Logger) gin.HandlerFunc {
	return func(c *gin.Context) {
		start := time.Now()
		c.Next()
		log.Info("request",
			"id", c.GetString("request_id"),
			"method", c.Request.Method,
			"route", c.FullPath(),
			"status", c.Writer.Status(),
			"took", time.Since(start).String(),
		)
	}
}

// Recovery turns a panic into a 500 reply and logs it once, with the request id.
func Recovery(log *slog.Logger) gin.HandlerFunc {
	return gin.CustomRecoveryWithWriter(io.Discard, func(c *gin.Context, err any) {
		log.Error("panic", "id", c.GetString("request_id"), "error", err)
		c.AbortWithStatusJSON(http.StatusInternalServerError, gin.H{
			"title":      "Internal Server Error",
			"status":     500,
			"request_id": c.GetString("request_id"),
		})
	})
}
