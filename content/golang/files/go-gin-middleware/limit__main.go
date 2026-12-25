package main

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

func main() {
	r := gin.New()
	r.Use(gin.Recovery())
	r.SetTrustedProxies(nil) // nothing sits in front of this server, so ClientIP is the real peer address
	r.Use(RateLimit(1, 3))

	r.GET("/api/items", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"items": []string{"pen", "book"}})
	})
	serve(r)
}
