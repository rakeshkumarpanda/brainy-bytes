package main

import "log/slog"

func main() {
	slog.Info("order placed", "order", 1042, "user")
	slog.Warn("low stock", 12, "items")
}
