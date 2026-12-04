package main

import "fmt"

func build(name, city string) (string, []any) {
	q := "SELECT * FROM users WHERE name = ? AND city = ?"
	return q, []any{name, city}
}

func main() {
	q, args := build("asha", "Pune")
	fmt.Println(q, args)
}
