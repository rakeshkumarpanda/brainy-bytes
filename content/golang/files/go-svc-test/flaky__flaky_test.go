package main

import (
	"net/http"
	"net/http/httptest"
	"sync"
	"testing"

	"github.com/gin-gonic/gin"
)

func router() *gin.Engine {
	hits := 0
	r := gin.New()
	r.GET("/hello", func(c *gin.Context) {
		hits++ // every request runs in its own goroutine
		c.JSON(http.StatusOK, gin.H{"hits": hits})
	})
	return r
}

func TestManyGuests(t *testing.T) {
	gin.SetMode(gin.TestMode)
	r := router()
	var wg sync.WaitGroup
	for range 50 {
		wg.Go(func() {
			rec := httptest.NewRecorder()
			r.ServeHTTP(rec, httptest.NewRequest("GET", "/hello", nil))
			if rec.Code != http.StatusOK {
				t.Errorf("got %d", rec.Code)
			}
		})
	}
	wg.Wait()
}
