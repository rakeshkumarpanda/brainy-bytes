package main

import "fmt"

type Address struct {
	City, Pin string
}

func (a Address) Label() string {
	return a.City + " " + a.Pin
}

type Person struct {
	Name string
	Address
}

type Employee struct {
	Person
	Salary int
}

func main() {
	e := Employee{
		Person: Person{Name: "Asha", Address: Address{City: "Pune", Pin: "411001"}},
		Salary: 50000,
	}
	fmt.Println(e.Name, e.City)
	fmt.Println(e.Label())
	fmt.Println(e.Person.Address.Pin)
}
