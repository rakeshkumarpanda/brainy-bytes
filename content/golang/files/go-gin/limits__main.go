package main

import (
	"errors"
	"net/http"

	"github.com/gin-gonic/gin"
)

type PlainPrice struct {
	Price int `json:"price" binding:"required,gte=0"`
}

type PointerPrice struct {
	Price *int `json:"price" binding:"required,gte=0"`
}

func reply(c *gin.Context, price int, err error) {
	var big *http.MaxBytesError
	switch {
	case errors.As(err, &big):
		c.JSON(http.StatusRequestEntityTooLarge, gin.H{"error": "the body is too large", "limit": big.Limit})
	case err != nil:
		c.JSON(http.StatusUnprocessableEntity, gin.H{"error": err.Error()})
	default:
		c.JSON(http.StatusOK, gin.H{"price": price})
	}
}

func main() {
	r := gin.New()
	r.Use(func(c *gin.Context) {
		c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, 64) // 64 bytes, to see it happen
	})
	r.PUT("/plain", func(c *gin.Context) {
		var in PlainPrice
		err := c.ShouldBindJSON(&in)
		reply(c, in.Price, err)
	})
	r.PUT("/pointer", func(c *gin.Context) {
		var in PointerPrice
		if err := c.ShouldBindJSON(&in); err != nil {
			reply(c, 0, err)
			return
		}
		reply(c, *in.Price, nil)
	})
	serve(r)
}
