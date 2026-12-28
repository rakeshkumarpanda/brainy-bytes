package main

import (
	"context"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/labstack/echo/v5"
)

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	e := newEcho(newMemBank())
	sc := echo.StartConfig{
		Address:         ":" + os.Getenv("PORT"),
		HideBanner:      true,
		GracefulTimeout: 5 * time.Second,
		BeforeServeFunc: func(s *http.Server) error {
			s.ReadHeaderTimeout = 5 * time.Second
			return nil
		},
	}
	if err := sc.Start(ctx, e); err != nil {
		slog.Error("server", "err", err)
		os.Exit(1)
	}
	slog.Info("stopped cleanly")
}
