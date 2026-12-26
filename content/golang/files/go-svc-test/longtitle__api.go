package main

import (
	"errors"
	"log"
	"net/http"
	"strconv"
	"strings"

	"github.com/gin-gonic/gin"
)

type bookIn struct {
	Title string `json:"title"`
	Year  int    `json:"year"`
}

func (in bookIn) problem() string {
	switch {
	case strings.TrimSpace(in.Title) == "":
		return "title is required"
	case len([]rune(in.Title)) > 200:
		return "title is longer than 200 characters"
	case in.Year < 1450 || in.Year > 2026:
		return "year must be between 1450 and 2026"
	}
	return ""
}

// NewRouter builds the whole HTTP API on top of any BookStore.
func NewRouter(store BookStore) *gin.Engine {
	r := gin.New()
	r.Use(gin.Recovery())
	r.POST("/books", func(c *gin.Context) {
		var in bookIn
		if err := c.ShouldBindJSON(&in); err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "bad JSON"})
			return
		}
		if p := in.problem(); p != "" {
			c.JSON(http.StatusUnprocessableEntity, gin.H{"error": p})
			return
		}
		b, err := store.Create(c.Request.Context(), Book{Title: in.Title, Year: in.Year})
		if err != nil {
			log.Printf("create book: %v", err)
			c.JSON(http.StatusInternalServerError, gin.H{"error": "internal error"})
			return
		}
		c.Header("Location", "/books/"+strconv.FormatInt(b.ID, 10))
		c.JSON(http.StatusCreated, b)
	})
	r.GET("/books/:id", func(c *gin.Context) {
		id, err := strconv.ParseInt(c.Param("id"), 10, 64)
		if err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "id must be a number"})
			return
		}
		b, err := store.Get(c.Request.Context(), id)
		switch {
		case errors.Is(err, ErrNotFound):
			c.JSON(http.StatusNotFound, gin.H{"error": "not found"})
		case err != nil:
			log.Printf("get book: %v", err)
			c.JSON(http.StatusInternalServerError, gin.H{"error": "internal error"})
		default:
			c.JSON(http.StatusOK, b)
		}
	})
	return r
}
