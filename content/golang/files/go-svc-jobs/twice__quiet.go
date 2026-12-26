package main

import "log/slog"

// quiet throws the log of River away. In a real service pass your own slog.Logger.
var quiet = slog.New(slog.DiscardHandler)
