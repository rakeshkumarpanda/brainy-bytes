package main

import (
	"fmt"
	"time"
)

type Server struct {
	port    int
	timeout time.Duration
	tls     string
}

type Option func(*Server)

func WithPort(p int) Option {
	return func(s *Server) { s.port = p }
}

func WithTimeout(d time.Duration) Option {
	return func(s *Server) { s.timeout = d }
}

func NewServer(opts ...Option) *Server {
	s := &Server{port: 8080, timeout: 30 * time.Second}
	for _, o := range opts {
		o(s)
	}
	return s
}

func main() {
	a := NewServer()
	b := NewServer(WithPort(9000), WithTimeout(5*time.Second))
	fmt.Println(a.port, a.timeout, a.tls == "")
	fmt.Println(b.port, b.timeout)
}
