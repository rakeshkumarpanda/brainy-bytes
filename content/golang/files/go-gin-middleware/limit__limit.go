package main

import (
	"math"
	"net/http"
	"strconv"
	"sync"
	"time"

	"github.com/gin-gonic/gin"
	"golang.org/x/time/rate"
)

type client struct {
	lim  *rate.Limiter
	seen time.Time
}

// limiters holds one token bucket per client IP.
type limiters struct {
	mu sync.Mutex
	m  map[string]*client
	r  rate.Limit
	b  int
}

func (l *limiters) get(ip string) *rate.Limiter {
	l.mu.Lock()
	defer l.mu.Unlock()
	now := time.Now()
	if len(l.m) > 10000 { // forget clients that were quiet for 3 minutes
		for k, v := range l.m {
			if now.Sub(v.seen) > 3*time.Minute {
				delete(l.m, k)
			}
		}
	}
	cl, ok := l.m[ip]
	if !ok {
		cl = &client{lim: rate.NewLimiter(l.r, l.b)}
		l.m[ip] = cl
	}
	cl.seen = now
	return cl.lim
}

// RateLimit allows r requests a second per client, with bursts of up to b.
func RateLimit(r rate.Limit, b int) gin.HandlerFunc {
	l := &limiters{m: map[string]*client{}, r: r, b: b}
	return func(c *gin.Context) {
		lim := l.get(c.ClientIP())
		if !lim.Allow() {
			res := lim.Reserve()
			wait := res.Delay()
			res.Cancel()
			c.Header("Retry-After", strconv.Itoa(int(math.Ceil(wait.Seconds()))))
			c.AbortWithStatusJSON(http.StatusTooManyRequests, gin.H{"error": "too many requests"})
			return
		}
		c.Next()
	}
}
