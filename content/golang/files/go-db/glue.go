package main

import "fmt"

func unsafeQuery(name string) string {
	return "SELECT * FROM users WHERE name = '" + name + "'"
}

func main() {
	fmt.Println(unsafeQuery("asha"))
	fmt.Println(unsafeQuery("x' OR '1'='1"))
	fmt.Println(unsafeQuery("x'; DROP TABLE users; --"))
}
