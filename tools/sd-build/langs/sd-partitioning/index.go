//@note A struct with a colour and a year is the key of the index. Go compares structs by their content, so a map finds them again. Appending to an entry that is not there yet makes a new list. The seed was chosen so that there are as many red cars of 2020 as in the lesson text.
// 100,000 cars on 10 machines, divided by the number of the car. The question: all red cars of the year 2020.
package main

import (
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
)

const machines = 10

type term struct {
	colour string
	year   int
}

func (t term) home() int {
	sum := 0
	for _, letter := range fmt.Sprint(t.colour, t.year) {
		sum += int(letter)
	}
	return sum % machines
}

func main() {
	random := rand.New(rand.NewPCG(174, 174))
	colours := []string{"red", "blue", "white", "black", "green"}
	cars := make([]term, 100_000)
	for n := range cars {
		cars[n] = term{colours[random.IntN(5)], 2001 + random.IntN(25)}
	}

	var local [machines]map[term][]int  // each machine indexes only its own cars
	var forAll [machines]map[term][]int // one index for all, divided by its own key
	for i := range machines {
		local[i], forAll[i] = map[term][]int{}, map[term][]int{}
	}
	for n, car := range cars {
		mine, common := local[n%machines], forAll[car.home()]
		mine[car] = append(mine[car], n)
		common[car] = append(common[car], n)
	}

	want := term{"red", 2020}
	var a []int
	for _, index := range local {
		a = append(a, index[want]...)
	}
	slices.Sort(a)
	b := forAll[want.home()][want]
	homes := map[int]bool{}
	for _, n := range b {
		homes[n%machines] = true
	}
	fmt.Println("same answer:", slices.Equal(a, b), len(a), "cars")
	fmt.Println("asked with a local index:", machines, "machines, with a global one: 1 for the list, then",
		len(homes), "for the cars")

	fmt.Println("chance that at least one machine is slow, if each is slow in 1 of 100 cases")
	for _, asked := range []int{1, 10, 100} {
		fmt.Printf("  %3d machines: %.0f%%\n", asked, 100*(1-math.Pow(0.99, float64(asked))))
	}

	n := 4711 // one car is painted, from its colour to another one
	old, painted := cars[n], term{"blue", cars[n].year}
	if old.colour == "blue" {
		painted.colour = "red"
	}
	machinesLocal := map[int]bool{n % machines: true}
	machinesGlobal := map[int]bool{n % machines: true}
	machinesGlobal[old.home()] = true
	machinesGlobal[painted.home()] = true
	fmt.Println("painting one car writes on", len(machinesLocal), "machine with a local index and on", len(machinesGlobal), "with a global one")
}
