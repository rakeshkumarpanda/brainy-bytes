package main

import "fmt"

func build(name, city string) (string, []any) {
	q := "SELECT * FROM users WHERE name = '" + name + "' AND city = '" + city + "'"
	return q, nil
}

func main() {
	q, args := build("asha", "Pune")
	fmt.Println(q, args)
}
