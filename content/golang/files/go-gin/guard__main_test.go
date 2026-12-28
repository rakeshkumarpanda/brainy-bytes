package main

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/gin-gonic/gin"
)

func router() *gin.Engine {
	r := gin.New()
	ok := func(c *gin.Context) { c.Status(http.StatusOK) }
	admin := r.Group("/admin")
	admin.GET("/report", ok)
	admin.Use(func(c *gin.Context) {
		if c.GetHeader("X-Staff-Key") == "" {
			c.AbortWithStatus(http.StatusUnauthorized)
		}
	})
	admin.GET("/staff", ok)
	admin.DELETE("/staff/:id", ok)
	return r
}

func TestAdminIsClosed(t *testing.T) {
	r := router()
	for _, rt := range r.Routes() {
		if !strings.HasPrefix(rt.Path, "/admin") {
			continue
		}
		t.Run(rt.Method+rt.Path, func(t *testing.T) {
			rec := httptest.NewRecorder()
			path := strings.ReplaceAll(rt.Path, ":id", "1")
			r.ServeHTTP(rec, httptest.NewRequest(rt.Method, path, nil))
			if rec.Code != http.StatusUnauthorized {
				t.Errorf("without a key: got %d, want 401", rec.Code)
			}
		})
	}
}
