package main

import (
	"fmt"
	"sort"
)

type Student struct {
	Name  string
	Marks []int
}

func (s Student) Average() float64 {
	sum := 0
	for _, m := range s.Marks {
		sum += m
	}
	return float64(sum) / float64(len(s.Marks))
}

func main() {
	students := []Student{
		{"Asha", []int{88, 92, 79}},
		{"Ravi", []int{65, 70, 81}},
		{"Meera", []int{95, 89, 99}},
	}
	sort.Slice(students, func(a, b int) bool {
		return students[a].Average() > students[b].Average()
	})
	for i, s := range students {
		fmt.Printf("%d %s %.1f\n", i+1, s.Name, s.Average())
	}
	fmt.Println("Top student:", students[0].Name)
}
