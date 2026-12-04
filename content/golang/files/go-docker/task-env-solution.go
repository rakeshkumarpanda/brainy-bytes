package main

import (
	"fmt"
	"os"
)

func getenv(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}

func main() {
	os.Setenv("MODE", "debug")
	fmt.Printf("port=%s mode=%s\n", getenv("PORT", "8080"), getenv("MODE", "release"))
}
