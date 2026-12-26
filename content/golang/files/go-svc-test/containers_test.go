//go:build containers

package main

import (
	"context"
	"testing"

	"github.com/testcontainers/testcontainers-go/modules/postgres"
)

// Run with: go test -tags containers ./...   (needs Docker)
func TestWithContainer(t *testing.T) {
	ctx := t.Context()
	pg, err := postgres.Run(ctx, "postgres:16-alpine",
		postgres.WithDatabase("books"),
		postgres.BasicWaitStrategies(),
	)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { pg.Terminate(context.Background()) }) // ctx is cancelled by then
	url, err := pg.ConnectionString(ctx, "sslmode=disable")
	if err != nil {
		t.Fatal(err)
	}
	t.Setenv("DATABASE_URL", url)
	// ... the same tests as pg_test.go
}
