package main

import (
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
)

func newGin(bank Bank) http.Handler {
	r := gin.New()
	r.Use(gin.Recovery())
	fail := func(c *gin.Context, status int, text string) { c.JSON(status, gin.H{"error": text}) }
	r.Use(func(c *gin.Context) {
		id := c.GetHeader("X-Request-ID")
		if id == "" {
			id = "made-by-gin"
		}
		c.Header("X-Request-ID", id)
	})
	r.GET("/accounts/:id", func(c *gin.Context) {
		id, err := strconv.ParseInt(c.Param("id"), 10, 64)
		if err != nil {
			fail(c, http.StatusBadRequest, "id must be a number")
			return
		}
		acc, err := bank.Account(c.Request.Context(), id)
		if err != nil {
			status, text := statusOf(err)
			fail(c, status, text)
			return
		}
		c.JSON(http.StatusOK, acc)
	})
	r.POST("/transfers", func(c *gin.Context) {
		key := c.GetHeader("Idempotency-Key")
		if key == "" {
			fail(c, http.StatusBadRequest, "send an Idempotency-Key header")
			return
		}
		c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, 1<<20)
		var in Transfer
		if err := c.ShouldBindJSON(&in); err != nil {
			fail(c, http.StatusBadRequest, "the body is not readable JSON")
			return
		}
		if p := in.problem(); p != "" {
			fail(c, http.StatusUnprocessableEntity, p)
			return
		}
		t, replay, err := bank.Transfer(c.Request.Context(), key, in)
		if err != nil {
			status, text := statusOf(err)
			fail(c, status, text)
			return
		}
		if replay {
			c.Header("Idempotent-Replayed", "true")
		}
		c.JSON(http.StatusCreated, t)
	})
	return r
}
