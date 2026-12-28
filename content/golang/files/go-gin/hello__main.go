package main

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

func main() {
	r := gin.Default()

	r.GET("/ping", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"message": "pong"})
	})

	r.GET("/hello/:name", func(c *gin.Context) {
		name := c.Param("name")
		lang := c.DefaultQuery("lang", "en")
		c.JSON(http.StatusOK, gin.H{"greeting": "hello " + name, "lang": lang})
	})

	serve(r)
}
