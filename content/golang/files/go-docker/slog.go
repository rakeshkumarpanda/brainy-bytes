package main

import (
	"log/slog"
	"os"
)

func main() {
	opts := &slog.HandlerOptions{
		Level: slog.LevelInfo,
		ReplaceAttr: func(groups []string, a slog.Attr) slog.Attr {
			if a.Key == slog.TimeKey {
				return slog.Attr{}
			}
			return a
		},
	}
	log := slog.New(slog.NewJSONHandler(os.Stdout, opts))

	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	log.Info("server starting", "port", port, "version", "1.4.2")
	log.Debug("hidden because the level is Info")
	log.Warn("slow query", slog.Int("ms", 850), slog.String("table", "orders"))
	log.Error("payment failed", "order", 1042, "err", "card declined")
}
