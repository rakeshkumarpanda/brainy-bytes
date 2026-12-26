package main

import (
	"errors"
	"fmt"
	"log"
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
)

var (
	ErrNotFound = errors.New("not found")
	ErrConflict = errors.New("conflict")
)

type Problem struct {
	Type   string `json:"type"`
	Title  string `json:"title"`
	Status int    `json:"status"`
	Detail string `json:"detail,omitempty"`
}

// Errors is the one place that turns errors into replies. Handlers only call c.Error(err) and return.
func Errors() gin.HandlerFunc {
	return func(c *gin.Context) {
		c.Next()
		if len(c.Errors) == 0 || c.Writer.Written() {
			return
		}
		err := c.Errors.Last().Err
		p := Problem{Type: "about:blank", Status: http.StatusInternalServerError, Title: "Internal Server Error"}
		switch {
		case errors.Is(err, ErrNotFound):
			p.Status, p.Title, p.Detail = http.StatusNotFound, "Not Found", err.Error()
		case errors.Is(err, ErrConflict):
			p.Status, p.Title, p.Detail = http.StatusConflict, "Conflict", err.Error()
		default:
			log.Printf("%s %s: %v", c.Request.Method, c.FullPath(), err)
		}
		c.Header("Content-Type", "application/problem+json")
		c.JSON(p.Status, p)
	}
}

var stock = map[int]int{1: 3, 2: 0}

func reserve(c *gin.Context) {
	id, err := strconv.Atoi(c.Param("id"))
	if err != nil {
		c.AbortWithStatusJSON(http.StatusBadRequest, gin.H{"error": "id must be a number"})
		return
	}
	left, ok := stock[id]
	switch {
	case !ok:
		c.Error(fmt.Errorf("item %d: %w", id, ErrNotFound))
		return
	case left == 0:
		c.Error(fmt.Errorf("item %d is sold out: %w", id, ErrConflict))
		return
	case id == 1 && c.Query("db") == "down":
		c.Error(errors.New("dial tcp 10.0.0.5:5432: connection refused"))
		return
	}
	stock[id]--
	c.JSON(http.StatusOK, gin.H{"item": id, "left": stock[id]})
}

func main() {
	r := gin.New()
	r.Use(gin.Recovery(), Errors())
	r.POST("/items/:id/reserve", reserve)
	serve(r)
}
