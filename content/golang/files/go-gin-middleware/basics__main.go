package main

import (
	"log/slog"
	"net/http"
	"os"

	"github.com/gin-gonic/gin"
)

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, nil))

	r := gin.New()
	r.Use(RequestID(), Logger(log), Recovery(log))

	r.GET("/orders/:id", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"order": c.Param("id"), "request_id": c.GetString("request_id")})
	})
	r.GET("/boom", func(c *gin.Context) {
		var counts map[string]int
		counts["x"]++ // writing to a nil map panics
	})
	serve(r)
}
