package main

import (
	"context"
	"fmt"
)

type ctxKey string

const requestID ctxKey = "requestID"

func logLine(ctx context.Context, msg string) {
	id, _ := ctx.Value(requestID).(string)
	fmt.Printf("[%s] %s\n", id, msg)
}

func main() {
	ctx := context.WithValue(context.Background(), requestID, "req-42")
	logLine(ctx, "order received")
	logLine(ctx, "payment ok")
}
