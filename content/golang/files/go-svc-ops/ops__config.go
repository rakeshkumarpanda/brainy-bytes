package main

import (
	"errors"
	"fmt"
	"log/slog"
	"strconv"
	"time"
)

// Secret is a text that never shows itself in a log.
type Secret string

func (Secret) LogValue() slog.Value { return slog.StringValue("(hidden)") }
func (Secret) String() string       { return "(hidden)" }

type Config struct {
	Port        int
	AdminPort   int
	DatabaseURL Secret
	Workers     int
	DrainDelay  time.Duration
	LogLevel    slog.Level
}

// loadConfig reads the environment once and reports every problem together.
func loadConfig(getenv func(string) string) (Config, error) {
	var errs []error
	bad := func(name string, err error) { errs = append(errs, fmt.Errorf("%s: %w", name, err)) }

	number := func(name string, def, min, max int) int {
		s := getenv(name)
		if s == "" {
			return def
		}
		n, err := strconv.Atoi(s)
		if err != nil {
			bad(name, fmt.Errorf("%q is not a whole number", s))
		} else if n < min || n > max {
			bad(name, fmt.Errorf("%d is outside of %d to %d", n, min, max))
		}
		return n
	}

	c := Config{
		Port:        number("PORT", 8080, 1, 65535),
		AdminPort:   number("ADMIN_PORT", 6060, 1, 65535),
		DatabaseURL: Secret(getenv("DATABASE_URL")),
		Workers:     number("WORKERS", 10, 1, 1000),
		DrainDelay:  5 * time.Second,
	}
	if c.DatabaseURL == "" {
		bad("DATABASE_URL", errors.New("is required"))
	}
	if s := getenv("DRAIN_DELAY"); s != "" {
		d, err := time.ParseDuration(s)
		if err != nil {
			bad("DRAIN_DELAY", fmt.Errorf("%q is not a duration such as 5s", s))
		}
		c.DrainDelay = d
	}
	if s := getenv("LOG_LEVEL"); s != "" {
		if err := c.LogLevel.UnmarshalText([]byte(s)); err != nil {
			bad("LOG_LEVEL", fmt.Errorf("%q is not debug, info, warn or error", s))
		}
	}
	return c, errors.Join(errs...)
}
