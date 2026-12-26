package main

import (
	"context"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/gin-gonic/gin"
)

func init() { gin.SetMode(gin.ReleaseMode) }

type nullWriter struct{ h http.Header }

func (w *nullWriter) Header() http.Header         { return w.h }
func (w *nullWriter) Write(p []byte) (int, error) { return len(p), nil }
func (w *nullWriter) WriteHeader(int)             {}

func BenchmarkGetAccount(b *testing.B) {
	for _, r := range routers {
		b.Run(r.name, func(b *testing.B) {
			h := r.make(newMemBank())
			req := httptest.NewRequestWithContext(context.Background(), "GET", "/accounts/1", nil)
			req.Header.Set("X-Request-ID", "bench")
			w := &nullWriter{h: http.Header{}}
			b.ReportAllocs()
			for b.Loop() {
				h.ServeHTTP(w, req)
			}
		})
	}
}
