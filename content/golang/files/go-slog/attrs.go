package main

import (
	"log/slog"
	"os"
)

type Card struct {
	Number string
	Holder string
}

// LogValue decides how a Card looks in logs, so the full number never leaks
func (c Card) LogValue() slog.Value {
	return slog.GroupValue(
		slog.String("last4", c.Number[len(c.Number)-4:]),
		slog.String("holder", c.Holder),
	)
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{
		ReplaceAttr: func(groups []string, a slog.Attr) slog.Attr {
			if a.Key == slog.TimeKey && len(groups) == 0 {
				return slog.Attr{}
			}
			return a
		},
	}))

	reqLog := log.With("request_id", "r-7f3a", "user", "asha")
	reqLog.Info("cart loaded", "items", 3)

	reqLog.Info("paying", "card", Card{Number: "4111111111111111", Holder: "Asha Rao"})

	reqLog.Info("shipped", slog.Group("address", "city", "Pune", "pin", "411001"))

	payLog := reqLog.WithGroup("payment")
	payLog.Info("charged", "amount", 499, "currency", "INR")
}
