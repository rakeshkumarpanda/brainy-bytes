package main

import (
	"net/http"
	"strconv"
	"time"

	"github.com/gin-gonic/gin"
	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promhttp"
)

type metrics struct {
	reg      *prometheus.Registry
	requests *prometheus.CounterVec
	seconds  *prometheus.HistogramVec
	open     prometheus.Gauge
	moved    prometheus.Counter
}

func newMetrics() *metrics {
	m := &metrics{
		reg: prometheus.NewRegistry(),
		requests: prometheus.NewCounterVec(prometheus.CounterOpts{
			Name: "http_requests_total", Help: "Requests that were answered.",
		}, []string{"method", "route", "status"}),
		seconds: prometheus.NewHistogramVec(prometheus.HistogramOpts{
			Name: "http_request_duration_seconds", Help: "Time to answer a request.",
			Buckets: []float64{0.01, 0.05, 0.1, 0.5, 1},
		}, []string{"route"}),
		open: prometheus.NewGauge(prometheus.GaugeOpts{
			Name: "http_requests_open", Help: "Requests in work right now.",
		}),
		moved: prometheus.NewCounter(prometheus.CounterOpts{
			Name: "bank_rupees_moved_total", Help: "Money moved by transfers.",
		}),
	}
	m.reg.MustRegister(m.requests, m.seconds, m.open, m.moved)
	return m
}

// Measure counts and times every request.
func (m *metrics) Measure(c *gin.Context) {
	start := time.Now()
	m.open.Inc()
	defer m.open.Dec()
	c.Next()
	route := c.FullPath() // the pattern /accounts/:id and never the path with the number
	if route == "" {
		route = "unknown"
	}
	m.requests.WithLabelValues(c.Request.Method, route, strconv.Itoa(c.Writer.Status())).Inc()
	m.seconds.WithLabelValues(route).Observe(time.Since(start).Seconds())
}

func main() {
	m := newMetrics()
	r := gin.New()
	r.GET("/metrics", gin.WrapH(promhttp.HandlerFor(m.reg, promhttp.HandlerOpts{})))
	r.Use(m.Measure, gin.Recovery()) // the routes below are measured, /metrics is not
	r.GET("/accounts/:id", func(c *gin.Context) {
		if c.Param("id") == "7" { // a slow one
			time.Sleep(200 * time.Millisecond)
		}
		c.JSON(http.StatusOK, gin.H{"id": c.Param("id")})
	})
	r.POST("/transfers", func(c *gin.Context) {
		time.Sleep(20 * time.Millisecond)
		m.moved.Add(30)
		c.JSON(http.StatusCreated, gin.H{"ok": true})
	})
	r.NoRoute(func(c *gin.Context) { c.JSON(http.StatusNotFound, gin.H{"error": "not found"}) })
	serve(r)
}
