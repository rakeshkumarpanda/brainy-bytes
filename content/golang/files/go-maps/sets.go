package main

import "fmt"

type Student struct {
	Name  string
	Marks int
}

func main() {
	seen := map[string]struct{}{}
	for _, c := range []string{"red", "blue", "red", "green", "blue"} {
		seen[c] = struct{}{}
	}
	_, hasRed := seen["red"]
	fmt.Println(len(seen), hasRed)

	class := map[int]Student{1: {"Asha", 80}}
	s := class[1]
	s.Marks += 5
	class[1] = s
	fmt.Println(class[1])

	byCity := map[string][]string{}
	byCity["Pune"] = append(byCity["Pune"], "Ravi")
	byCity["Pune"] = append(byCity["Pune"], "Meera")
	fmt.Println(byCity)
}
