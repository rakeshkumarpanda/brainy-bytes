package main

import (
	"log"
	"net/http"

	"github.com/gin-gonic/gin"
)

func logger(c *gin.Context) {
	c.Next()
	log.Printf("%s %s %d", c.Request.Method, c.Request.URL.Path, c.Writer.Status())
}

func auth(c *gin.Context) {
	if c.GetHeader("Authorization") == "" {
		c.AbortWithStatus(http.StatusUnauthorized)
	}
}

func ok(c *gin.Context) { c.Status(http.StatusOK) }

func main() {
	r := gin.New()
	good := r.Group("/good", logger, auth)
	good.GET("/orders", ok)
	blind := r.Group("/blind", auth, logger)
	blind.GET("/orders", ok)
	serve(r)
}
