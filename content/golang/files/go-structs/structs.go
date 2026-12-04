package main

import "fmt"

type Student struct {
	Name  string
	Age   int
	City  string
	Marks []int
}

func main() {
	a := Student{Name: "Asha", Age: 10, City: "Pune"}
	var b Student
	b.Name = "Ravi"
	fmt.Println(a.Name, a.Age, b.Age, b.Marks == nil)
	fmt.Printf("%+v\n", a)

	point := struct{ X, Y int }{3, 4}
	fmt.Println(point.X * point.Y)

	p := struct{ X, Y int }{3, 4}
	fmt.Println(point == p)
}
