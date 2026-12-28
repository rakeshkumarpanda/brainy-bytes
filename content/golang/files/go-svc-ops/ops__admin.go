package main

import (
	"context"
	"log/slog"
	"net/http"
	"net/http/pprof"
	"sync/atomic"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/collectors"
	"github.com/prometheus/client_golang/prometheus/promhttp"
)

// health answers the two questions of the platform.
type health struct {
	pool    *pgxpool.Pool
	closing atomic.Bool
}

// livez: is this process able to do anything at all. It asks nobody else.
func (h *health) livez(w http.ResponseWriter, _ *http.Request) { w.Write([]byte("alive\n")) }

// readyz: should this copy get requests now.
func (h *health) readyz(w http.ResponseWriter, r *http.Request) {
	if h.closing.Load() {
		http.Error(w, "closing", http.StatusServiceUnavailable)
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), time.Second)
	defer cancel()
	if err := h.pool.Ping(ctx); err != nil {
		slog.Warn("not ready", "err", err)
		http.Error(w, "database not reachable", http.StatusServiceUnavailable)
		return
	}
	w.Write([]byte("ready\n"))
}

// newRegistry holds the numbers of the Go runtime, of the pool and of the queue.
func newRegistry(pool *pgxpool.Pool) *prometheus.Registry {
	reg := prometheus.NewRegistry()
	gauge := func(name, help string, f func() float64) {
		reg.MustRegister(prometheus.NewGaugeFunc(prometheus.GaugeOpts{Name: name, Help: help}, f))
	}
	gauge("db_pool_in_use", "Connections that are lent out.", func() float64 { return float64(pool.Stat().AcquiredConns()) })
	gauge("db_pool_max", "The most connections of this process.", func() float64 { return float64(pool.Stat().MaxConns()) })
	gauge("jobs_oldest_wait_seconds", "Age of the oldest job that is ready and still waits.", func() float64 {
		ctx, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		var s float64
		err := pool.QueryRow(ctx, "SELECT coalesce(extract(epoch FROM now() - min(scheduled_at)), 0)::float8 FROM river_job WHERE state = 'available'").Scan(&s)
		if err != nil {
			return -1
		}
		return s
	})
	reg.MustRegister(collectors.NewGoCollector())
	return reg
}

// adminServer has the pages that no customer may see. Keep its port closed to the outside.
func adminServer(addr string, reg *prometheus.Registry) *http.Server {
	mux := http.NewServeMux()
	mux.Handle("GET /metrics", promhttp.HandlerFor(reg, promhttp.HandlerOpts{}))
	mux.HandleFunc("GET /debug/pprof/", pprof.Index)
	mux.HandleFunc("GET /debug/pprof/profile", pprof.Profile)
	mux.HandleFunc("GET /debug/pprof/trace", pprof.Trace)
	return &http.Server{Addr: addr, Handler: mux, ReadHeaderTimeout: 5 * time.Second}
}
