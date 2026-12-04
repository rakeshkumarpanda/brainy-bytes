package main

import (
	"fmt"
	"runtime"
)

func main() {
	fmt.Println("Go is working")
	fmt.Println("Go version starts with go1:", runtime.Version()[:3] == "go1")
	fmt.Println("CPU cores Go can use:", runtime.NumCPU() > 0)
}
