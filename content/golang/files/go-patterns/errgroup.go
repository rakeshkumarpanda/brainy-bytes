package main

import (
	"context"
	"fmt"
	"net/http"

	"golang.org/x/sync/errgroup"
)

func main() {
	urls := []string{"https://go.dev", "https://pkg.go.dev", "https://example.com"}
	g, ctx := errgroup.WithContext(context.Background())
	g.SetLimit(2)
	for _, u := range urls {
		g.Go(func() error {
			req, err := http.NewRequestWithContext(ctx, http.MethodGet, u, nil)
			if err != nil {
				return err
			}
			resp, err := http.DefaultClient.Do(req)
			if err != nil {
				return fmt.Errorf("%s: %w", u, err)
			}
			resp.Body.Close()
			return nil
		})
	}
	if err := g.Wait(); err != nil {
		fmt.Println("first error:", err)
	}
}
