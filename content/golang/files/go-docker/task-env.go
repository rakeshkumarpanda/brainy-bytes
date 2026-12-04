package main

import (
	"fmt"
	"os"
)

func getenv(key, def string) string {
	return ""
}

func main() {
	os.Setenv("MODE", "debug")
	fmt.Printf("port=%s mode=%s\n", getenv("PORT", "8080"), getenv("MODE", "release"))
}
