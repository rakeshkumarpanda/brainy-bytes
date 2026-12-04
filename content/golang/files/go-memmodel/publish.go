package main

import "fmt"

type Config struct {
	Port  int
	Debug bool
}

func load(cfg *Config, ready chan<- struct{}) {
	cfg.Port = 8080
	cfg.Debug = true
	close(ready)
}

func main() {
	var cfg Config
	ready := make(chan struct{})
	go load(&cfg, ready)
	<-ready
	fmt.Println(cfg.Port, cfg.Debug)
}
