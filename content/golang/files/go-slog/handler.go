package main

import (
	"context"
	"log/slog"
	"os"
)

type ctxKey struct{}

// RequestID is a Handler that wraps another one and adds the request id it finds in the context
type RequestID struct{ slog.Handler }

func (h RequestID) Handle(ctx context.Context, r slog.Record) error {
	if id, ok := ctx.Value(ctxKey{}).(string); ok {
		r.AddAttrs(slog.String("request_id", id))
	}
	return h.Handler.Handle(ctx, r)
}

func (h RequestID) WithAttrs(as []slog.Attr) slog.Handler { return RequestID{h.Handler.WithAttrs(as)} }
func (h RequestID) WithGroup(name string) slog.Handler  { return RequestID{h.Handler.WithGroup(name)} }

func noTime(groups []string, a slog.Attr) slog.Attr {
	if a.Key == slog.TimeKey && len(groups) == 0 {
		return slog.Attr{}
	}
	return a
}

func main() {
	level := new(slog.LevelVar) // Info by default, can change while the program runs
	opts := &slog.HandlerOptions{Level: level, ReplaceAttr: noTime}

	screen := slog.NewTextHandler(os.Stdout, opts)
	errorsOnly := slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelError, ReplaceAttr: noTime})
	log := slog.New(RequestID{slog.NewMultiHandler(screen, errorsOnly)}) // NewMultiHandler: Go 1.26

	ctx := context.WithValue(context.Background(), ctxKey{}, "r-91c2")
	log.InfoContext(ctx, "search", "q", "running shoes")
	log.DebugContext(ctx, "cache miss", "key", "shoes:p1")

	level.Set(slog.LevelDebug) // for example after an admin call to /debug/loglevel
	log.DebugContext(ctx, "cache miss", "key", "shoes:p1")
	log.ErrorContext(ctx, "search backend timeout", "after_ms", 800)

	quiet := slog.New(slog.DiscardHandler) // Go 1.24: a logger for tests that prints nothing
	quiet.Error("never shown")
}
