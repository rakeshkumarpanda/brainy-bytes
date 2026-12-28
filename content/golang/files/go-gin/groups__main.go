package main

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

type book struct {
	ID    int    `json:"id"`
	Title string `json:"title"`
}

var books = []book{{1, "The Go Programming Language"}, {2, "Learning Go"}}

func listV1(c *gin.Context) {
	c.JSON(http.StatusOK, books)
}

func listV2(c *gin.Context) {
	c.JSON(http.StatusOK, gin.H{"items": books, "count": len(books)})
}

func main() {
	r := gin.New()
	r.Use(gin.Recovery())

	api := r.Group("/api")
	{
		v1 := api.Group("/v1")
		v1.GET("/books", listV1)

		v2 := api.Group("/v2")
		v2.GET("/books", listV2)
	}
	r.GET("/healthz", func(c *gin.Context) { c.Status(http.StatusNoContent) })

	serve(r)
}
