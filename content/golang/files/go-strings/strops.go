package main

import (
	"fmt"
	"strings"
)

func main() {
	line := "  Pune, Mumbai, Delhi  "
	clean := strings.TrimSpace(line)
	cities := strings.Split(clean, ", ")
	fmt.Println(len(cities), cities[1])
	fmt.Println(strings.Join(cities, " | "))

	fmt.Println(strings.Contains(clean, "Mumbai"), strings.Index(clean, "Delhi"))
	fmt.Println(strings.ToUpper("chai"), strings.Repeat("ab", 3))
	fmt.Println(strings.ReplaceAll("a-b-c", "-", "+"))
	fmt.Println(strings.HasPrefix("golang", "go"), strings.Fields(" one  two "))

	name, domain, ok := strings.Cut("asha@example.com", "@")
	fmt.Println(name, domain, ok)

	path := `C:\Users\asha`
	fmt.Println(path)
}
