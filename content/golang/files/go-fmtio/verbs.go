package main

import "fmt"

type User struct {
	Name string
	Age  int
}

func main() {
	u := User{"Asha", 30}
	fmt.Printf("%v | %+v | %T %T\n", u, u, 42, 2.5)
	fmt.Printf("%d %x %b %o\n", 255, 255, 255, 255)
	fmt.Printf("[%8.2f] [%-8.2f] [%08.3f]\n", 3.14159, 3.14159, 3.14159)
	fmt.Printf("%s %q %t\n", "tea", "tea", true)

	items := []string{"Tea", "Samosa", "Lassi"}
	prices := []float64{15, 20, 45.5}
	for i, it := range items {
		fmt.Printf("%-8s %7.2f\n", it, prices[i])
	}
	line := fmt.Sprintf("total=%.2f", 80.5)
	fmt.Println(line, len(line))
}
