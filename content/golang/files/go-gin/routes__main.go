package main

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

func main() {
	r := gin.New()
	r.Use(gin.Recovery())
	r.HandleMethodNotAllowed = true

	r.GET("/users/new", func(c *gin.Context) {
		c.String(http.StatusOK, "the sign up form")
	})
	r.GET("/users/:id", func(c *gin.Context) {
		c.String(http.StatusOK, "user "+c.Param("id"))
	})
	r.GET("/users/:id/orders", func(c *gin.Context) {
		c.String(http.StatusOK, "orders of user "+c.Param("id"))
	})
	r.GET("/static/*filepath", func(c *gin.Context) {
		c.String(http.StatusOK, "file "+c.Param("filepath"))
	})
	r.NoRoute(func(c *gin.Context) {
		c.JSON(http.StatusNotFound, gin.H{"error": "no such page", "path": c.Request.URL.Path})
	})

	for _, rt := range r.Routes() {
		println(rt.Method, rt.Path)
	}
	serve(r)
}
