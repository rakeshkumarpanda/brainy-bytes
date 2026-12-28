package main

import (
	"fmt"
	"log/slog"
	"os"
)

func main() {
	cfg, err := loadConfig(os.Getenv)
	if err != nil {
		fmt.Fprintln(os.Stderr, "the settings are not usable:")
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	log := slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: cfg.LogLevel, ReplaceAttr: noTime}))
	log.Info("starting", "port", cfg.Port, "admin_port", cfg.AdminPort, "workers", cfg.Workers,
		"drain_delay", cfg.DrainDelay, "level", cfg.LogLevel, "database", cfg.DatabaseURL)
	log.Debug("this line only appears with LOG_LEVEL=debug")
}

// noTime drops the time, so that the output is the same in every run of this page.
func noTime(groups []string, a slog.Attr) slog.Attr {
	if a.Key == slog.TimeKey && len(groups) == 0 {
		return slog.Attr{}
	}
	return a
}
