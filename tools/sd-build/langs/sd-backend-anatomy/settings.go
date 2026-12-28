//@note The settings are fields of a struct, so the rest of the program cannot misspell their names. The loader gets a function that looks up a name, and in a real program this function is os.LookupEnv.
// Read the settings once, at the start, and refuse to start when they are wrong.
package main

import (
	"fmt"
	"strconv"
)

type Settings struct {
	databaseURL      string
	poolSize         int
	paymentTimeoutMS int
}

func (s Settings) String() string { // hides the address, because it contains the password
	return fmt.Sprintf("{DATABASE_URL: ***, POOL_SIZE: %d, PAYMENT_TIMEOUT_MS: %d}", s.poolSize, s.paymentTimeoutMS)
}

type Loader struct {
	lookup   func(name string) (string, bool)
	problems []string
}

func (l *Loader) report(format string, args ...any) {
	l.problems = append(l.problems, fmt.Sprintf(format, args...))
}

func (l *Loader) text(name string) string {
	value, found := l.lookup(name)
	if !found {
		l.report("%s is missing", name)
	}
	return value
}

func (l *Loader) number(name string, standard int, ok func(int) bool) int {
	raw, found := l.lookup(name)
	if !found {
		return standard
	}
	value, err := strconv.Atoi(raw)
	if err != nil {
		l.report("%s should be int, got '%s'", name, raw)
	} else if !ok(value) {
		l.report("%s has the impossible value %d", name, value)
	}
	return value
}

func load(env map[string]string) (Settings, []string) {
	l := &Loader{lookup: func(name string) (string, bool) { value, found := env[name]; return value, found }}
	settings := Settings{
		databaseURL:      l.text("DATABASE_URL"),
		poolSize:         l.number("POOL_SIZE", 10, func(v int) bool { return 1 <= v && v <= 100 }),
		paymentTimeoutMS: l.number("PAYMENT_TIMEOUT_MS", 800, func(v int) bool { return v > 0 }),
	}
	return settings, l.problems
}

func main() {
	for _, env := range []map[string]string{
		{"DATABASE_URL": "postgres://app:secret@db/shop", "POOL_SIZE": "20"},
		{"POOL_SIZE": "2O", "PAYMENT_TIMEOUT_MS": "0"},
	} {
		settings, problems := load(env)
		if len(problems) == 0 {
			fmt.Println("start with", settings.String())
			continue
		}
		fmt.Println("refuse to start:")
		for _, problem := range problems {
			fmt.Println("  -", problem)
		}
	}
}
