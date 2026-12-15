package main

import (
	"log"
	"log/slog"
	"os"
)

// noTime removes the time field so this page prints the same thing every run
func noTime(groups []string, a slog.Attr) slog.Attr {
	if a.Key == slog.TimeKey && len(groups) == 0 {
		return slog.Attr{}
	}
	return a
}

func main() {
	log.SetFlags(0)
	log.SetOutput(os.Stdout)
	log.Printf("order %d failed for %s: %s", 1042, "asha", "card declined")

	opts := &slog.HandlerOptions{ReplaceAttr: noTime}
	text := slog.New(slog.NewTextHandler(os.Stdout, opts))
	text.Info("order failed", "order", 1042, "user", "asha", "reason", "card declined")

	jsonLog := slog.New(slog.NewJSONHandler(os.Stdout, opts))
	jsonLog.Info("order failed", "order", 1042, "user", "asha", "reason", "card declined")

	jsonLog.Debug("cart details", "items", 3)
	jsonLog.Warn("slow payment gateway", slog.Int("ms", 2300))
	jsonLog.Error("gateway down", slog.String("gateway", "upi"), slog.Bool("retry", true))

	jsonLog.Info("odd args", "order", 1042, "lonely")
}
