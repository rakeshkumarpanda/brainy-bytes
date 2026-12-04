package main

import "fmt"

const Pi = 3.14159

type Level int

const (
	Debug Level = iota
	Info
	Warn
	Error
)

const (
	_  = iota
	KB = 1 << (10 * iota)
	MB
	GB
)

func main() {
	fmt.Println(Pi * 2)
	fmt.Println(Debug, Info, Warn, Error)
	fmt.Println(KB, MB, GB)
}
